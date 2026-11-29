---
name: drama-skills
title: 短剧与漫剧制作
description: 从创意或小说制作短剧、漫剧：原著分析、分集剧本、视觉设定、分镜、图片与视频提示词、素材生成、剪辑和审查。按需读取阶段指南；写作使用当前 Agent 模型，媒体生成需要另行配置服务。
version: 1.0.0
---

# 短剧与漫剧制作

本 Skill 整合 [Drama Skills](https://github.com/zenstory-ai/drama-skills) 的 12 个阶段。按用户当前要做的事，只读取对应的 `references/<阶段>.md`，不要一次加载全部。每份阶段指南收录了上游的 `SKILL.md` 和该阶段全部参考文档。

| 任务 | 读取的阶段指南 |
| --- | --- |
| 建项目、配置、创作台、统筹阶段 | `references/short-drama.md` |
| 拆解长篇小说 | `references/short-drama-novel-analyze.md` |
| 拆解参考短剧或视频 | `references/short-drama-breakdown.md` |
| 开发创意与分集大纲 | `references/short-drama-develop.md` |
| 写或修改分集剧本 | `references/short-drama-write.md` |
| 人物、场景、道具和声线设定 | `references/short-drama-assets.md` |
| 图片与首尾帧提示词 | `references/short-drama-image-prompts.md` |
| 分镜设计 | `references/short-drama-storyboard.md` |
| 视频动态与运镜提示词 | `references/short-drama-video-prompts.md` |
| 调用生成服务制作图、视频、配音或配乐 | `references/short-drama-produce.md` |
| 写剪辑单和渲染成片 | `references/short-drama-edit.md` |
| 审核剧本、设定、分镜与成片 | `references/short-drama-review.md` |

## 在 Cuebo 中使用

1. 先用 `skill_load` 读取当前阶段指南，再按其中的格式与检查规则工作。写作、设定和提示词使用当前 Agent 配置的模型，无需另配模型。
2. 需要运行脚本时，先检查 Agent 是否关联本机或 SSH 环境，使用 `skill_sync` 同步本 Skill。阶段指南中的 `<STAGE_DIR>` 指同步路径下的 `scripts/<阶段>`；例如 `short-drama` 的项目脚本位于 `<STAGE_DIR>/scripts/project_tool.py`。
3. 带脚本的阶段要求 Python 3.9+；视频测量和剪辑还需要 FFmpeg、FFprobe。本包保留普通字幕和字卡的 FFmpeg 路径；复杂图文叠层所需的可选 Remotion 工程没有收入本包，需要时按固定上游提交单独安装。缺少依赖时说明缺口，不要声称脚本已执行。
4. `short-drama-produce` 的实际图片、视频、配音和配乐生成需要用户配置相应服务凭据。先展示任务预览、费用或调用数量，再按阶段指南要求等待用户明确确认。
5. 产物写入用户指定的项目目录；需要带回 Cuebo 时使用目标环境的文件导出工具。不要把服务密钥写入项目文档。

原作者、固定提交、许可证和改编方式见 `references/UPSTREAM.md`。阶段指南中的上游 `references/` 链接已汇入该指南下方，按对应的“上游参考文件”标题查找。
