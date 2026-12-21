# 数据源与执行约定

本文件记录 2026-12-21 核对的免费渠道。免费额度、接口名称和使用条款会变化；执行前以官网、实际安装版本和返回结果为准。免费软件与数据授权是不同事项。

已实测样本、依赖版本与未验证范围见 [首版验证记录](validation.md)。

## 选择渠道

| 场景 | 默认途径 | 注意 |
| --- | --- | --- |
| A 股日线 | AKShare：腾讯优先，东方财富备用 | 无需 Key；失败才切换，记录实际来源，不拼接两源为一条序列 |
| A 股三张财务报表 | AKShare：新浪财报 | 无需 Key；保留中文字段和源值，单位、累计口径及公告日需核实；不支持则报告缺口 |
| 港股、美股日线与三张报表 | yfinance / Yahoo Finance | 通常免 Key；非官方 SDK，可能限流；港股日线可尝试 AKShare 东方财富备用，财报币种不能从上市地推定 |
| 美股财报原文与 XBRL | SEC EDGAR 官方 API | 免 Key；按 SEC 规则提供可识别 User-Agent、限速；不是股价接口 |
| A 股公告 | 巨潮资讯、上交所、深交所、北交所及公司 IR | 用启用的浏览器或合法数据接口查原文；不声称存在免费无限公开 API |
| 港股公告 | 港交所披露易及公司 IR | 原文优先；年结日、币种、股本单位可能不同 |
| 已配置服务 | 用户的 Tushare、其他插件或远程 MCP | 尊重账号权限和预算，不擅自开通付费接口 |

脚本实现前三行的 Python 取数路径；SEC、公告、新闻、行业及同行选择仍通过当前可用工具完成。它不下载公告，不提供实时行情、全市场选股、估值预测或交易功能。

## 环境准备

AKShare 当前要求 64 位 Python 3.11.5+，推荐使用 SSH 环境的 Python 3.13。先检查 `python3 --version`、网络和可写目录。创建项目专用虚拟环境后按市场安装，不改系统 Python：

```sh
python3 -m venv .venv
.venv/bin/python -m pip install akshare
# 需要港美股时再安装：
.venv/bin/python -m pip install yfinance
.venv/bin/python scripts/fetch_data.py --check
```

Windows 使用 `.venv\Scripts\python.exe`。安装和升级应在用户选定环境进行，不在每次取数时重复升级。脚本将实际依赖版本记入来源信息；若接口更名，先核对官方接口文档再有针对性升级，不能猜一个接口名重试。部署、网络访问和计算资源仍可能有成本。

## 参数和返回

- `--market cn|hk|us`：必须明确市场；不会仅凭数字代码猜市场。
- `--symbol`：A 股接受 `600519`、`sh600519`、`600519.SH`，支持校验沪深京常见 A 股代码；不接收基金、指数或 B 股。港股接受 `00700`、`0700.HK`，统一成 Yahoo 格式 `0700.HK`；美国接受 Yahoo 格式如 `MSFT`、`BRK-B`。公司名称和交易所必须额外核实，代码格式校验不能证明证券身份。
- `--dataset prices|financials|all`：只取必要数据，默认 prices。`all` 包含日线和三张报表，各请求串行。不会批量扫描市场。
- `--start YYYY-MM-DD --end YYYY-MM-DD`：取日线时必须给出，均包含；休市日不补零、不前向填充。未来日期和反向区间会被拒绝。日线输出按日期排序、去除完全重复行，冲突日期报错。
- `--adjust none|forward|backward`：默认 none。A 股分别传不复权、前复权、后复权；港美股只支持 none 和 forward。Yahoo none 仍通常包含拆股调整，**不等于 A 股原始不复权价**；forward 使用 Yahoo `auto_adjust=True` 的分红／拆股调整口径，也不与 A 股前复权机械等同。
- `--frequency annual|quarterly`：默认 annual，仅用于 Yahoo 财报；A 股会保留接口返回的全部报告期，标注 mixed，不假称单季数据。财报不受 start/end 过滤，且未按历史公告日还原。不能据此做无前视偏差回测。
- `--timeout`：每个来源／报表请求的进程超时，默认 45 秒，超时终止该请求；不是整个 all 任务的总时长。A 股日线最多两源，港股日线在装有 AKShare 时可尝试东方财富备用，各尝试一次，其余数据集各尝试一次；不无限重试。
- `--out`：父目录；每次创建唯一子目录，避免覆盖旧研究。目录包含输入参数、状态、错误类别、取数时间、来源文档、实际函数、包版本和警告。不会保存 API Key。

退出码：`0` 请求的数据集均有有效结果，`2` 部分失败，`1` 全部失败／运行失败；参数错误由 argparse 返回 `2`。以 manifest 的 status 和 datasets 为准，不能仅凭文件存在判断成功。`--check` 不联网，输出包是否已安装，不意味着来源可达。

每个数据集包含：

- `*.source.json`：来源字段顺序和原始单元格值，结构为 columns / rows；JSON 空值保持为 null。这里的“来源表格”是 SDK 返回的数据，不是上游 HTTP 原始响应。
- `*.source.csv`：同一表格，UTF-8 BOM。以 JSON 为计算依据；CSV 的危险公式前缀加单引号，避免外部文本被表格软件当公式执行。
- 日线另有 `prices.csv` 与 `prices.json`，统一字段 `date/open/high/low/close/volume`，日期保留交易所当地交易日，不转成 UTC 日期。manifest 记录 volume 单位：腾讯和 Yahoo 通常为股，A 股东方财富为手，港股备用源标为未核验，**脚本不转换成交量单位**。财报仍保留来源字段，不能直接比较未经确认单位的数值。

脚本发现空表、缺 OHLCV 列、非数字价格、负成交量、矛盾 OHLC、冲突日期时不会标记成功。它不能独立证明数据真实、公司匹配或已披露完整，仍需人工／Agent 的来源核验。

## 限流与缺失

遇到 429、网络不可达、接口改版或空数据，不反复请求同一来源。A 股及港股日线可使用已列出的备用源；其他部分保留缺口并查公告，或使用用户已有数据。切换来源时保留新的口径，尤其不能把 Yahoo 的调整价与东方财富的调整价混为同一序列。复用同次研究已保存的数据；更新时另建快照，注明截至时间，不能把旧缓存描述为实时行情。财报缺少一张时整体 partial，其余两张可用于有条件分析。

## 官方链接与授权边界

- [AKShare](https://github.com/akfamily/akshare)、[安装要求](https://github.com/akfamily/akshare/blob/main/docs/installation.md)、[AKTools MCP](https://github.com/akfamily/akshare/blob/main/docs/mcp.md)：AKShare 声明数据仅供学术研究使用；公开原型、商业展示或数据再分发需单独确认适用权利，不能由开源代码许可证推导。
- [yfinance](https://ranaroussi.github.io/yfinance/)：非 Yahoo 官方产品，文档强调数据接口面向个人使用；免费访问不代表商业授权。
- [SEC 数据 API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)、[访问规则](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data)：submissions 和 companyfacts 免 Key；不要与用于提交监管文件的 Filer API 混淆。
- [Tushare 权限表](https://tushare.pro/document/2?doc_id=290)：免费 120 积分档主要是非复权日线，财报等需对应权限；[远程 MCP](https://tushare.pro/document/1?doc_id=553)不改变账号权限。
- [Finnhub 套餐](https://www.finnhub.io/pricing)：有免费额度，但不是完整历史行情和财报服务，免费个人套餐不能默认用于商业分发。
- [Alpha Vantage 免费额度](https://www.alphavantage.co/support/api-key/)：当前普通免费额度为每日 25 次，实时／15 分钟延迟美股为付费功能；运行时重新核对。
