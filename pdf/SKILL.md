---
name: pdf
title: PDF 文档
version: 1.0.0
description: 阅读、提取、创建、合并、拆分、填写和 OCR 处理 PDF；按实际运行环境选择工具并核验成品。
---

# PDF 文档

本 Skill 是 Anthropic `pdf` 的 cuebo 适配版。原版进阶说明已移到可由 `skill_load` 读取的 `references/advanced.md` 和 `references/forms.md`；脚本保留在 `scripts/`。技术示例见 `references/upstream-guide.md`，来源与许可见 `references/upstream.md`。

## cuebo 工作流

1. 先明确任务是阅读、提取表格、OCR、创建、合并拆分、页面处理，还是填写表单。已有 PDF 优先从本轮附件或用户指定位置取得；缺少文件时用 `request_file`，多环境时用 `request_file_in_environment` 放到用户选定环境。
2. 只在用户选定且已关联的环境运行。需要包内脚本时先调用 `skill_sync(skill_id="pdf", environment_id=...)`，进入返回的路径执行。`skill_load` 只能阅读 `SKILL.md`、`references/` 和 `scripts/` 的文本，不执行脚本。
3. 先检查 `python3`、`pypdf`、`pdfplumber`、`reportlab`；OCR 或渲染还需检查 `tesseract`、`pdftoppm`、`pdf2image` 等。按任务在该环境的隔离目录安装缺少的依赖。没有 OCR 时先判断 PDF 是否已有文本层，不要将空文本当作无内容。
4. 读取与整理可参照 `references/upstream-guide.md`；填表必须先读 `references/forms.md` 并检查是否有可填写字段，确认字段含义后再写入。扫描件和复杂排版需要渲染逐页核对。表格提取要核对行列和金额，避免只凭连续文本推断结构。
5. 对任何写操作都从原件复制出新文件，检查页数、可打开性和关键页面。涉及加密 PDF 时只处理用户已提供权限的文件；无法读取或输出的部分如实说明。
6. 成品存在后用 `export_file` 或 `export_file_from_environment` 保存到 App 产物库，并报告实际完成的处理与验证。

## 参考路径

- 基础和进阶处理：`references/upstream-guide.md`、`references/advanced.md`
- 可填写和非可填写表单：`references/forms.md`
- 表单检查、结构提取、填写及图片转换：`scripts/`
