#!/usr/bin/env python3
"""Offline regression checks for stock data identity, integrity and delivery."""
import csv
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
SCRIPT = Path(__file__).resolve().parents[1] / "stock-research/scripts/fetch_data.py"
spec = importlib.util.spec_from_file_location("stock_data", SCRIPT)
stock = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stock)


def price_table(rows=None):
    return {"columns": ["日期", "开盘", "最高", "最低", "收盘", "成交量"],
            "rows": rows if rows is not None else [["2025-01-02", 10, 12, 9, 11, 100]]}


class StockDataTests(unittest.TestCase):
    def test_security_identity_and_leading_zeroes(self):
        for raw, expected in [("600519", "600519.SH"), ("sz000001", "000001.SZ"),
                              ("920001.BJ", "920001.BJ")]:
            self.assertEqual(stock.normalize_symbol("cn", raw), expected)
        self.assertEqual(stock.normalize_symbol("hk", "00700"), "0700.HK")
        self.assertEqual(stock.normalize_symbol("us", "brk-b"), "BRK-B")
        for raw in ["sh000001", "600519.SZ", "sh600519.SZ", "510300", "../600519", "900001"]:
            with self.subTest(raw=raw), self.assertRaises(stock.DataError):
                stock.normalize_symbol("cn", raw)
        for market, raw in [("hk", "0"), ("hk", "80000"), ("us", "0700.HK")]:
            with self.assertRaises(stock.DataError):
                stock.normalize_symbol(market, raw)

    def test_price_sort_filter_and_exact_duplicate(self):
        a = ["2025-01-02", "10", "12", "9", "11", "100"]
        b = ["2025-01-03", 11, 13, 10, 12, 200]
        rows = stock.normalize_prices(price_table([b, a, a, ["2024-12-31", 9, 10, 8, 9, 10]]), "2025-01-01", "2025-01-03")
        self.assertEqual([x["date"] for x in rows], ["2025-01-02", "2025-01-03"])
        self.assertEqual(rows[0]["volume"], 100)

    def test_bad_prices_do_not_become_success(self):
        cases = [price_table([["2025-01-02", 10, 9, 8, 11, 100]]),
                 price_table([["2025-01-02", 10, 12, 9, None, 100]]),
                 price_table([["2025-01-02", 10, 12, 9, 11, -1]]),
                 price_table([["2025-01-02", 10, 12, 9, float("nan"), 100]]),
                 price_table([["2025-01-02", 10, 12, 9, 11, 100], ["2025-01-02", 10, 12, 9, 11, 101]]),
                 {"columns": ["date", "close"], "rows": [["2025-01-02", 10]]},
                 price_table([])]
        for table in cases:
            with self.subTest(table=table), self.assertRaises(stock.DataError):
                stock.normalize_prices(table, "2025-01-01", "2025-01-03")

    def test_json_retains_source_values_csv_cannot_execute_them(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            result = {"table": {"columns": ["metric", "value"], "rows": [["=1+1", None], ["cash", -3]]},
                      "source": {"provider": "fixture"}, "retrieved_at_utc": "2025-01-03T00:00:00Z"}
            metadata = stock.save_dataset(directory, "balance-sheet", result)
            saved = json.loads((directory / "balance-sheet.source.json").read_text())
            self.assertEqual(saved["rows"], [["=1+1", None], ["cash", -3]])
            with (directory / "balance-sheet.source.csv").open(encoding="utf-8-sig") as file:
                rows = list(csv.reader(file))
            self.assertEqual(rows[1][0], "'=1+1")
            self.assertEqual(rows[2][1], "-3")
            self.assertEqual(metadata["source"]["provider"], "fixture")

    def test_hong_kong_daily_bars_keep_local_trading_date(self):
        try:
            import pandas as pd
            import yfinance
        except ImportError:
            self.skipTest("Install optional pandas/yfinance for timezone regression")
        frame = pd.DataFrame({"Open": [10], "High": [12], "Low": [9], "Close": [11], "Volume": [100]},
                             index=pd.DatetimeIndex(["2025-01-02"], tz="Asia/Hong_Kong"))
        class Ticker:
            history_metadata = {"currency": "HKD"}
            def history(self, **kwargs):
                # The public end date is inclusive; Yahoo's end is exclusive.
                self.end = kwargs["end"]
                return frame.copy()
        ticker = Ticker()
        with patch.object(yfinance, "Ticker", return_value=ticker):
            result = stock.fetch("yfinance", "prices", {"symbol": "0700.HK", "market": "hk",
                                 "start": "2025-01-01", "end": "2025-01-02", "adjust": "none"})
        rows = stock.normalize_prices(result["table"], "2025-01-01", "2025-01-02")
        self.assertEqual(rows[0]["date"], "2025-01-02")
        self.assertEqual(ticker.end, "2025-01-03")

    def test_partial_bundle_keeps_failure_and_success_separate(self):
        def response(provider, dataset, options, timeout):
            if dataset == "income-statement":
                return {"ok": False, "error": "timeout"}
            return {"ok": True, "result": {"table": {"columns": ["metric", "2024-12-31"], "rows": [["cash", 12]]},
                    "source": {"provider": provider}, "retrieved_at_utc": "2025-01-03T00:00:00Z"}}
        with tempfile.TemporaryDirectory() as temp, patch.object(stock, "bounded_fetch", side_effect=response):
            args = ["--market", "us", "--symbol", "MSFT", "--dataset", "financials", "--out", temp]
            self.assertEqual(stock.main(args), 2)
            self.assertEqual(stock.main(args), 2)
            snapshots = list(Path(temp).glob("*/manifest.json"))
            self.assertEqual(len(snapshots), 2)
            manifest = json.loads(snapshots[0].read_text())
            self.assertEqual(manifest["status"], "partial")
            self.assertEqual(manifest["datasets"]["balance-sheet"]["status"], "ok")
            self.assertEqual(manifest["datasets"]["income-statement"]["status"], "error")
            self.assertFalse((snapshots[0].parent / "income-statement.source.csv").exists())

    def test_fallback_records_source_and_does_not_stitch(self):
        def response(provider, dataset, options, timeout):
            if provider == "akshare-tx":
                return {"ok": False, "error": "timeout"}
            return {"ok": True, "result": {"table": price_table(), "source": {"provider": provider},
                                           "retrieved_at_utc": "2025-01-03T00:00:00Z"}}
        with tempfile.TemporaryDirectory() as temp, patch.object(stock, "bounded_fetch", side_effect=response), patch.object(stock.time, "sleep"):
            status = stock.main(["--market", "cn", "--symbol", "600519", "--start", "2025-01-01", "--end", "2025-01-03", "--out", temp])
            self.assertEqual(status, 0)
            manifest = json.loads(next(Path(temp).glob("*/manifest.json")).read_text())
            item = manifest["datasets"]["prices"]
            self.assertEqual(item["source"]["provider"], "akshare-em")
            self.assertEqual(item["failed_attempts"], [{"provider": "akshare-tx", "error": "timeout"}])
            self.assertEqual(item["row_count"], 1)


if __name__ == "__main__":
    unittest.main()
