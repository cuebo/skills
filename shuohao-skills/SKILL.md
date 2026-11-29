---
name: shuohao-skills
title: 小说改编与短剧制作
description: 用小说制作短剧：改编大纲、角色和美术设定、分集剧本、开场站位、分镜及角色参考图。按阶段读取指南；文字使用当前 Agent 模型，脚本需 Node.js，实际出图需额外生成服务。
version: 1.0.0
---

# 小说改编与短剧制作

本 Skill 整合 [shuohao-skills](https://github.com/eternityspring/shuohao-skills) 的 7 个阶段。按用户的任务读取对应 `references/<阶段>.md`；每份指南收录上游阶段说明及全部参考文档，不需要把七份一次加入上下文。

| 任务 | 读取的阶段指南 |
| --- | --- |
| 小说改编方案与分集大纲 | `references/novel-outline.md` |
| 人物拆解、角色卡与音色提示词 | `references/novel-characters.md` |
| 场景、道具与美术设定 | `references/novel-art.md` |
| 分集剧本与台词 | `references/novel-script.md` |
| 每场戏的开场站位 | `references/novel-staging.md` |
| 分镜、首帧提示词与投产包 | `references/novel-storyboard.md` |
| 实际生成角色参考图 | `references/character-refs.md` |

## 在 Cuebo 中使用

1. 用 `skill_load` 读取当前阶段指南。小说分析、剧本、设定和提示词使用当前 Agent 模型，不需要额外文本模型。
2. 确定性校验与 HTML 报告由 Node.js 脚本生成。先检查 Agent 关联的本机或 SSH 环境是否有 Node.js 18+，再用 `skill_sync` 同步本 Skill。指南中的 `<STAGE_DIR>` 指同步路径下的 `scripts/<阶段>`；例如大纲脚本是 `<STAGE_DIR>/scripts/novel-outline.mjs`。
3. 只有 `character-refs` 真正生成图片。先让用户选择可用出图方式，检查其配置与额度；缺少 ComfyUI、出图 API 或其他生成服务时，可交付角色设定和提示词，不要声称已出图。
4. 各阶段的数据主要是 JSON，报告是 HTML。把文件保存在用户指定的同一个项目目录；需要回到 Cuebo 时使用目标环境的文件导出工具。

原作者、固定提交、许可证和改编方式见 `references/UPSTREAM.md`。阶段指南中的上游 `references/` 内容已汇入该指南下方，可按对应的“上游参考文件”标题查找。
