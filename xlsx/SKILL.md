---
name: xlsx
title: Excel 表格
version: 1.0.0
description: 读取、清洗、创建和编辑 XLSX、XLSM、CSV、TSV 表格，处理公式、格式与图表并核验结果。
---

# Excel 表格

本 Skill 改编自 Anthropic `xlsx`。详细公式、格式和校验方法在 `references/upstream-guide.md`，重算脚本在 `scripts/`，来源与许可见 `references/upstream.md`。原版关于已预装依赖和特定 LibreOffice 行为的描述必须按用户选定环境重新验证。

## cuebo 工作流

1. 明确文件格式、需要的工作表、输入数据、公式、图表和输出格式。已有文件从本轮附件或用户指定位置取得；必要时使用 `request_file` 或 `request_file_in_environment` 放入用户选定环境。
2. 只在用户选定且已关联的环境运行。要使用包内重算脚本时先 `skill_sync(skill_id="xlsx", environment_id=...)`，记录返回的目录。`skill_load` 不会执行脚本。
3. 在环境中检查 `python3`、`openpyxl`、`pandas`，需要公式缓存和渲染时还要检查 `soffice`。按具体任务在隔离目录安装依赖；如果 LibreOffice 不可用，不声称已核验公式计算结果。
4. 阅读带公式的工作簿时分别加载公式版与 `data_only=True` 的缓存值版；**不能保存 `data_only=True` 载入的工作簿**。编辑现有 XLSM 时检查宏保留需求并使用 `keep_vba=True`。先对几行样本确认列含义、类型和公式引用，再批量处理。
5. 对新文件或改动后的文件检查工作表名、行列数、关键公式、数值格式和错误单元格。需要重算时在同步目录运行 `python3 scripts/recalc.py /path/output.xlsx 90`（末尾数字为秒数，可按环境启动时间调整），查看输出中的错误及未计算公式；超时或不支持的公式、外部链接要明确列出，不能把公式字符串当成已算出的结果。保留原件，输出到新路径。
6. 需要视觉排版时用可用的表格渲染工具检查标题、列宽、冻结窗格和图表。确认文件存在后用 `export_file` 或 `export_file_from_environment` 保存到 App 产物库，并报告是否完成公式重算。

## 范围

本 Skill 处理文件型电子表格。若用户操作的是在线 Google Sheets 或正在打开的桌面 Excel，应优先使用对应连接器或现场工具，而不是假定本 Skill 可以远程控制它们。
