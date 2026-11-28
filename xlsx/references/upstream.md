# 上游来源

- 来源：https://github.com/anthropics/skills/tree/main/skills/xlsx
- 快照：`e4bb5d960d87126ff3b3a8af1a104b7db67560ba`（2026-11-28 获取）
- 许可：Apache License 2.0，完整条款在包根目录 `LICENSE.txt`。
- cuebo 改动：重写 `SKILL.md`，明确运行环境、文件导入导出、依赖探测和公式验收；原入口说明移至 `references/upstream-guide.md` 并加适配提示。只保留公式重算所需的 `scripts/recalc.py` 和 `scripts/office/soffice.py`；其他与表格任务无关的上游 Office 校验器及 schema 未收录。这两个保留脚本仅清理了行尾空白。
