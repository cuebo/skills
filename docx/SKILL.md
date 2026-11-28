---
name: docx
title: Word 文档
version: 1.0.0
description: 创建、阅读、编辑和校验 DOCX、DOTX Word 文档；适用于报告、方案、合同批注和正式排版。
---

# Word 文档

本 Skill 改编自 Anthropic `docx`。原版技术参考在 `references/upstream-guide.md`，保留的处理与校验脚本在 `scripts/`，来源和许可见 `references/upstream.md`。参考中的“已预装”仅适用于原作者环境；cuebo 必须现场探测。

## cuebo 工作流

1. 确认是阅读、编辑已有文档还是创建新文档；记录受众、语言、纸张、模板、页眉页脚、目录及交付格式。已有文件从附件或指定位置取得；必要时用 `request_file` 或 `request_file_in_environment` 将其复制到用户选定环境。
2. 只在用户选定且已关联的环境处理文件。需要脚本时先 `skill_sync(skill_id="docx", environment_id=...)`，使用返回的 Skill 目录。`skill_load` 只负责读取说明和脚本文本。
3. 在该环境检查 `python3`、`node`、`pandoc`、`soffice`、`pdftoppm`，及 Node `docx`、Python `defusedxml`、`lxml` 等依赖；按当前任务在隔离目录安装缺失项。iSH 未必能运行完整渲染流程，不能假设已有依赖。
4. 阅读可用 `pandoc -t markdown /path/input.docx`；创建可按 `references/upstream-guide.md` 使用 Node `docx`。编辑已有文件时保留原件，优先定点修改，避免整篇重建导致样式、批注或修订丢失。需要处理碎片化文本、批注或修订时参照 `scripts/merge_runs.py`、`scripts/comment.py`、`scripts/accept_changes.py` 的适用范围。
5. 创建或编辑后运行 `python3 scripts/office/validate.py /path/output.docx`；源于模板时加 `--original /path/input.docx`。该上游 XSD 校验器可能对其他库生成的合法属性报错，遇到错误需检查具体 XML 和 Word/LibreOffice 的打开结果，不要仅凭一个 XSD 错误断言文件损坏。能渲染时转换成 PDF 并逐页检查分页、表格、图片、目录及页眉页脚。修订和批注的法律或业务含义需逐项核对。
6. 文件存在且检查完成后，通过 `export_file` 或 `export_file_from_environment` 将 DOCX 交付到 App 产物库。用户要求 PDF 时再单独导出。说明未完成的视觉或兼容性检查。

## 注意

- 不覆盖原文件；修改既有文档时明确保留和改变了哪些结构。
- 不把 Markdown 文本或 PDF 当成已交付的可编辑 DOCX。
- 旧 `.doc` 和 `.dot` 格式要先验证转换工具及转换后的版式。
