# 设计来源

- 参考：https://github.com/anthropics/skills/tree/main/skills/doc-coauthoring
- 查看快照：`e4bb5d960d87126ff3b3a8af1a104b7db67560ba`（2026-11-28 获取）
- cuebo 版本按“收集上下文 → 分段撰写 → 读者检查”的思路重新编写，没有复制上游脚本或原文。移除了 Claude 专用连接器、`create_file`、强制新对话和子 Agent 步骤，并改为按本轮已授权工具工作。
