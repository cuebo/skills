---
name: pptx
title: PPTX 演示文稿
version: 1.0.0
description: 创建、阅读或修改 PowerPoint 演示文稿，并检查内容、文件结构和页面效果；适用于 PPTX、POTX、幻灯片和演示稿任务。
---

# PPTX 演示文稿

本 Skill 改编自 Anthropic 的 `pptx`。可用脚本和完整技术参考位于 `scripts/` 与 `references/upstream-guide.md`，来源及许可见 `references/upstream.md`。原版参考中的“依赖已预装”“当前沙箱”等说法不适用于 cuebo；以下运行方式优先。

## cuebo 工作流

1. 确定用户要阅读、编辑现有文件，还是新建演示稿；确认页数、受众、语言、比例、已有模板和交付格式。已有材料可从本轮附件或用户指定位置取得。缺少文件时用 `request_file`，有多个环境时用 `request_file_in_environment` 放入用户为 Agent 选定的环境。
2. 只在**用户选定且已关联的环境**运行命令。需要本包脚本时，先用 `skill_sync(skill_id="pptx", environment_id=...)`，记录返回的实际路径。`skill_load` 只读取文本，不会执行脚本。进入同步后的 Skill 目录运行脚本，输入和输出文件使用明确的绝对路径。
3. 先探测依赖：`python3`、`node`、`soffice`、`pdftoppm`，以及 Python 的 `pptx`、`PIL`、`defusedxml`、`lxml` 和 Node 的 `pptxgenjs`。按具体任务安装缺少的依赖到该环境的项目目录或虚拟环境；不要假设 iSH、SSH、云环境预装相同软件，也不要悄悄切换环境。无法满足依赖时说明能完成的步骤和缺口。
4. 阅读可运行 `python3 scripts/slide_text.py /path/input.pptx`。需要看版式时，在有 LibreOffice 和 Pillow 的环境运行 `python3 scripts/thumbnail.py /path/input.pptx /path/input-thumbs`。创建可用 `pptxgenjs`；修改现有文件时保留原件，先复制到工作目录，再按 `references/upstream-guide.md` 的结构化编辑方式操作。
5. 为成品运行 `python3 scripts/office/validate.py /path/output.pptx`；模板改编时加 `--original /path/input.pptx`。能渲染时再用 `python3 scripts/office/soffice.py --headless --convert-to pdf /path/output.pptx`，逐页检查溢出、缺图、错位、占位文字和对比度。验证工具无法运行时，不要声称已完成视觉验收。
6. 仅在成品存在且验证结果已说明后，用 `export_file` 或 `export_file_from_environment` 将最终 PPTX 保存到 App 产物库。若用户也要 PDF，单独导出 PDF。保留原文件；不要覆盖模板或用户提供的文件。

## 质量要求

- 新建内容先做大纲和每页信息层级，随后生成可编辑的文本、图表和形状；有模板时沿用其版式与品牌要求。
- 处理现有 PPTX 时同时看文本和页面图，不要把截图当成可编辑演示稿。
- 需要复杂图表、字体或 Office 专属特性时，按实际环境能力验证，无法保真时明确指出。
- 只交付实际生成并导出的文件；汇报已验证的页数和未能验证的效果。
