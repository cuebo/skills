# 上游来源

- 仓库：https://github.com/zenstory-ai/drama-skills
- 固定提交：`9d5406fe11249a76aa4039c819e1b9f8d6ee245c`
- 许可证：见 `LICENSE.txt`。
- 改编：把各阶段 `SKILL.md` 与 `references/` 合并为按需读取的阶段指南；保留运行脚本及其相对资源目录，移除仅供上游自测的脚本。`short-drama-edit` 的可选 Remotion 叠层工程超过 Cuebo 的目录深度上限，未收入本包；基本 FFmpeg 剪辑仍保留。
- 运行脚本需先在 Cuebo 中通过 `skill_sync` 同步到 Agent 关联的本机或 SSH 环境，并检查所需工具。
