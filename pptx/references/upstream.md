# 上游来源

- 来源：https://github.com/anthropics/skills/tree/main/skills/pptx
- 快照：`e4bb5d960d87126ff3b3a8af1a104b7db67560ba`（2026-11-28 获取）
- 许可：Apache License 2.0，完整条款在包根目录 `LICENSE.txt`。
- cuebo 改动：重写 `SKILL.md`，明确运行环境、文件导入导出、依赖探测和验收；原入口说明移至 `references/upstream-guide.md` 并加适配提示。为符合 App 的目录深度限制，将 `scripts/office/schemas/ecma/fouth-edition/` 中的 XSD 上移到 `ecma/`，同步修改 `scripts/office/validators/base.py` 的映射。其余上游脚本仅清理了行尾空白。
