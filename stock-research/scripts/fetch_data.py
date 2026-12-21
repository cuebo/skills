#!/usr/bin/env python3
"""Fetch small, traceable stock-research snapshots. No credentials or trading.

Optional dependencies are imported in bounded worker processes. Source table
values remain in JSON; normalized prices never combine multiple providers.
"""

import argparse
import csv
import importlib.metadata
import json
import math
import multiprocessing
import re
import sys
import tempfile
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path


class DataError(ValueError):
    pass


def now():
    return datetime.now(timezone.utc).isoformat()


def package_versions():
    result = {}
    for package in ("akshare", "yfinance"):
        try:
            result[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            result[package] = None
    return result


def normalize_symbol(market, value):
    value = value.strip().upper()
    if market == "cn":
        match = re.fullmatch(r"(?:(SH|SZ|BJ))?(\d{6})(?:\.(SH|SZ|BJ))?", value)
        if not match:
            raise DataError("A 股代码应为 600519.SH、sh600519 或 600519")
        prefix, code, suffix = match.groups()
        expected = ("SH" if code.startswith("6") else "SZ" if code.startswith(("0", "3"))
                    else "BJ" if code.startswith(("4", "8", "92")) else None)
        if expected is None or any(x and x != expected for x in (prefix, suffix)):
            raise DataError("代码与交易所不匹配，或不是脚本支持的常见 A 股代码")
        return f"{code}.{expected}"
    if market == "hk":
        match = re.fullmatch(r"(\d{1,5})(?:\.HK)?", value)
        if not match or not 0 < int(match[1]) <= 9999:
            raise DataError("港股请输入 Yahoo 支持的 1–9999 代码，如 00700 或 0700.HK")
        return f"{int(match[1]):04d}.HK"
    if not re.fullmatch(r"[A-Z][A-Z0-9-]{0,14}", value):
        raise DataError("美股请输入 Yahoo 股票代码，如 MSFT 或 BRK-B")
    return value


def read_date(value):
    try:
        return date.fromisoformat(value)
    except (ValueError, TypeError) as exc:
        raise DataError("日期必须为 YYYY-MM-DD") from exc


def frame_table(frame):
    if frame is None or frame.empty:
        raise DataError("empty_data")
    # pandas serializes missing and non-finite values as null, not NaN JSON.
    data = json.loads(frame.to_json(orient="split", date_format="iso", index=False))
    data["columns"] = [str(x) for x in data["columns"]]
    return {"columns": data["columns"], "rows": data["data"]}


def fetch(provider, dataset, options):
    """Called in an isolated worker; never install dependencies here."""
    symbol = options["symbol"]
    if provider.startswith("akshare"):
        import akshare as ak
        code, exchange = symbol.split(".")
        upstream_symbol = exchange.lower() + code
        if dataset == "prices":
            function = ("stock_hk_hist_em" if options["market"] == "hk" else
                        "stock_zh_a_hist_tx" if provider == "akshare-tx" else "stock_zh_a_hist_em")
            kwargs = dict(symbol=upstream_symbol if provider == "akshare-tx" else code.zfill(5) if options["market"] == "hk" else code,
                          start_date=options["start"].replace("-", ""),
                          end_date=options["end"].replace("-", ""),
                          adjust={"none": "", "forward": "qfq", "backward": "hfq"}[options["adjust"]])
            frame = getattr(ak, function)(**kwargs)
            upstream_symbol = kwargs["symbol"]
            volume_unit = ("unverified" if options["market"] == "hk" else
                           "shares" if provider == "akshare-tx" else "lots")
            unit_note = ("港股成交量单位、价格币种未核实；不从上市地直接推定。" if options["market"] == "hk"
                         else "腾讯成交量通常为股；A 股东方财富通常为手，未跨来源换算，使用前核对。")
        else:
            function = "stock_financial_report_sina"
            indicator = {"balance-sheet": "资产负债表", "income-statement": "利润表",
                         "cash-flow": "现金流量表"}[dataset]
            frame = getattr(ak, function)(symbol=upstream_symbol, indicator=indicator)
            volume_unit, unit_note = None, "财报单位、累计／单季、合并口径与披露日未自动核实。"
        return {"table": frame_table(frame), "source": {
            "provider": provider, "function": function, "symbol": upstream_symbol,
            "documentation_url": "https://github.com/akfamily/akshare",
            "source_url": ("https://gu.qq.com/" + upstream_symbol if provider == "akshare-tx"
                           else "https://quote.eastmoney.com/" if provider == "akshare-em"
                           else f"https://money.finance.sina.com.cn/corp/go.php/vFD_FinanceSummary/stockid/{code}.phtml"),
            "package_version": importlib.metadata.version("akshare"),
            "price_currency": "CNY" if dataset == "prices" and options["market"] == "cn" else None,
            "volume_unit": volume_unit, "unit_note": unit_note,
            "frequency": "daily" if dataset == "prices" else "mixed_report_periods",
        }}
    import yfinance as yf
    ticker = yf.Ticker(symbol)
    currency = None
    if dataset == "prices":
        frame = ticker.history(start=options["start"],
                               end=(read_date(options["end"]) + timedelta(days=1)).isoformat(),
                               interval="1d", auto_adjust=options["adjust"] == "forward",
                               actions=False, repair=False, timeout=20, raise_errors=True)
        # Preserve exchange-local trading dates before pandas converts timezone-
        # aware timestamps to UTC JSON (Hong Kong midnight is the previous UTC day).
        frame.index = frame.index.strftime("%Y-%m-%d")
        frame.index.name = "Date"
        frame = frame.reset_index()
        # Metadata is supplementary; missing currency must not become an assumption.
        try:
            currency = ticker.history_metadata.get("currency")
        except Exception:
            pass
        function = "Ticker.history"
    else:
        function = {"balance-sheet": "get_balance_sheet", "income-statement": "get_income_stmt",
                    "cash-flow": "get_cash_flow"}[dataset]
        frame = getattr(ticker, function)(freq="yearly" if options["frequency"] == "annual" else "quarterly")
        if frame is None or frame.empty:
            raise DataError("empty_data")
        frame.index.name = "metric"
        frame = frame.reset_index()
    return {"table": frame_table(frame), "source": {
        "provider": "yfinance", "function": function, "symbol": symbol,
        "documentation_url": "https://ranaroussi.github.io/yfinance/",
        "source_url": f"https://finance.yahoo.com/quote/{symbol}/",
        "package_version": importlib.metadata.version("yfinance"),
        "price_currency": currency, "volume_unit": "shares" if dataset == "prices" else None,
        "unit_note": ("Yahoo none 仍通常拆股调整；forward 使用 auto_adjust。核对币种与源定义。"
                      if dataset == "prices" else "保留来源指标和期间；报表币种及单位需由正式披露核实。"),
        "frequency": "daily" if dataset == "prices" else options["frequency"],
    }}


def worker(connection, provider, dataset, options):
    try:
        result = fetch(provider, dataset, options)
        result["retrieved_at_utc"] = now()
        connection.send({"ok": True, "result": result})
    except Exception as exc:
        # Provider exceptions can embed URLs/session details. Persist categories only.
        kind = "missing_dependency" if isinstance(exc, ModuleNotFoundError) else (
            str(exc) if isinstance(exc, DataError) else type(exc).__name__)
        connection.send({"ok": False, "error": kind})
    finally:
        connection.close()


def bounded_fetch(provider, dataset, options, timeout):
    context = multiprocessing.get_context("spawn")
    receiver, sender = context.Pipe(duplex=False)
    process = context.Process(target=worker, args=(sender, provider, dataset, options))
    process.start()
    sender.close()
    try:
        if not receiver.poll(timeout):
            return {"ok": False, "error": "timeout"}
        try:
            return receiver.recv()
        except EOFError:
            return {"ok": False, "error": "worker_exited"}
    finally:
        receiver.close()
        process.join(timeout=0.2)
        if process.is_alive():
            process.terminate()
            process.join(timeout=2)
        if process.is_alive():
            process.kill()
            process.join()


ALIASES = {
    "date": ("date", "日期"), "open": ("open", "开盘"), "high": ("high", "最高"),
    "low": ("low", "最低"), "close": ("close", "收盘"), "volume": ("volume", "成交量"),
}


def normalize_prices(table, start, end):
    columns = [str(x).strip().lower() for x in table["columns"]]
    positions = {}
    for field, aliases in ALIASES.items():
        matches = [i for i, column in enumerate(columns) if column in aliases]
        if len(matches) != 1:
            raise DataError(f"missing_or_ambiguous_column:{field}")
        positions[field] = matches[0]
    result = {}
    for row in table["rows"]:
        trading_day = str(row[positions["date"]])[:10]
        read_date(trading_day)
        if not start <= trading_day <= end:
            continue
        item = {"date": trading_day}
        for field in ("open", "high", "low", "close", "volume"):
            try:
                value = float(row[positions[field]])
            except (TypeError, ValueError, IndexError) as exc:
                raise DataError(f"invalid_number:{field}") from exc
            if not math.isfinite(value) or value < 0 or (field != "volume" and value == 0):
                raise DataError(f"invalid_number:{field}")
            item[field] = value
        if item["high"] < max(item["open"], item["close"], item["low"]) or item["low"] > min(item["open"], item["close"]):
            raise DataError("inconsistent_ohlc")
        if trading_day in result and result[trading_day] != item:
            raise DataError("conflicting_duplicate_date")
        result[trading_day] = item
    if not result:
        raise DataError("empty_price_range")
    return [result[key] for key in sorted(result)]


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def csv_cell(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def write_csv(path, columns, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as output:
        writer = csv.writer(output)
        writer.writerow([csv_cell(x) for x in columns])
        writer.writerows([[csv_cell(x) for x in row] for row in rows])


def save_dataset(directory, name, result, prices=None):
    table = result["table"]
    write_json(directory / f"{name}.source.json", table)
    write_csv(directory / f"{name}.source.csv", table["columns"], table["rows"])
    metadata = {key: value for key, value in result.items() if key != "table"}
    metadata.update(status="ok", row_count=len(table["rows"]),
                    source_files=[f"{name}.source.json", f"{name}.source.csv"])
    if prices is not None:
        write_json(directory / "prices.json", prices)
        write_csv(directory / "prices.csv", list(ALIASES), [[row[key] for key in ALIASES] for row in prices])
        metadata.update(row_count=len(prices), first_date=prices[0]["date"], last_date=prices[-1]["date"],
                        normalized_files=["prices.json", "prices.csv"])
    return metadata


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Show installed dependency versions without network access")
    parser.add_argument("--market", choices=("cn", "hk", "us"))
    parser.add_argument("--symbol")
    parser.add_argument("--dataset", choices=("prices", "financials", "all"), default="prices")
    parser.add_argument("--start")
    parser.add_argument("--end")
    parser.add_argument("--adjust", choices=("none", "forward", "backward"), default="none")
    parser.add_argument("--frequency", choices=("annual", "quarterly"), default="annual")
    parser.add_argument("--timeout", type=int, default=45)
    parser.add_argument("--out", type=Path, default=Path("research-data"))
    args = parser.parse_args(argv)
    if args.check:
        print(json.dumps({"python": sys.version.split()[0], "packages": package_versions()}, ensure_ascii=False))
        return 0
    if not args.market or not args.symbol:
        parser.error("--market 和 --symbol 必填")
    try:
        args.symbol = normalize_symbol(args.market, args.symbol)
        if not 1 <= args.timeout <= 300:
            raise DataError("timeout 必须为 1–300 秒")
        if args.market != "cn" and args.adjust == "backward":
            raise DataError("Yahoo 路径不支持 backward，请选择 none 或 forward")
        if args.dataset != "financials":
            start, end = read_date(args.start), read_date(args.end)
            if start > end or end > datetime.now(timezone(timedelta(hours=8))).date():
                raise DataError("开始日期不能晚于结束日期，结束日期不能在未来")
    except DataError as exc:
        parser.error(str(exc))
    args.out.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix=args.symbol + "-", dir=args.out)).resolve()
    options = {key: value for key, value in vars(args).items() if key not in ("out", "check")}
    manifest = {"schema_version": 1, "started_at_utc": now(), "request": options,
                "packages": package_versions(), "status": "running", "datasets": {},
                "warnings": ["免费渠道不保证完整、实时或商业再分发权；公司身份、币种和财报口径须另行核实。",
                             "财报为来源当前可得数据，不按 start/end 或历史披露日筛选；不可直接用于历史回测。"]}
    write_json(directory / "manifest.json", manifest)
    names = (["prices"] if args.dataset != "financials" else []) + (
        ["balance-sheet", "income-statement", "cash-flow"] if args.dataset != "prices" else [])
    for name in names:
        providers = ((["akshare-tx", "akshare-em"] if name == "prices" else ["akshare-sina"])
                     if args.market == "cn" else ["yfinance", "akshare-hk-em"]
                     if args.market == "hk" and name == "prices" else ["yfinance"])
        attempts = []
        for provider in providers:
            response = bounded_fetch(provider, name, options, args.timeout)
            if response["ok"]:
                result = response["result"]
                try:
                    prices = normalize_prices(result["table"], args.start, args.end) if name == "prices" else None
                except (DataError, KeyError, IndexError) as exc:
                    response = {"ok": False, "error": str(exc) if isinstance(exc, DataError) else "invalid_table"}
                else:
                    manifest["datasets"][name] = save_dataset(directory, name, result, prices)
                    manifest["datasets"][name]["failed_attempts"] = attempts
                    break
            attempts.append({"provider": provider, "error": response["error"]})
            if provider != providers[-1]:
                time.sleep(1)
        else:
            manifest["datasets"][name] = {"status": "error", "failed_attempts": attempts}
        write_json(directory / "manifest.json", manifest)
    successes = sum(item["status"] == "ok" for item in manifest["datasets"].values())
    manifest.update(status="ok" if successes == len(names) else "partial" if successes else "error", finished_at_utc=now())
    write_json(directory / "manifest.json", manifest)
    print(json.dumps({"status": manifest["status"], "directory": str(directory), "datasets": manifest["datasets"]}, ensure_ascii=False))
    return 0 if manifest["status"] == "ok" else 2 if successes else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError) as exc:
        print(json.dumps({"status": "error", "error": type(exc).__name__,
                          "message": "执行失败；检查依赖、可写目录和进程权限，已有 running 快照不代表成功。"}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
