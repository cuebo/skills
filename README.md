# cuebo Skills

这里维护 cuebo App 的 Skill 商店清单。App 读取根目录的 [`index.json`](index.json) 展示列表，按 `sourceURL` 下载对应仓库的 Skill，校验后让用户预览并安装。也可直接收录本仓库的一级目录。

## 目录

| Skill | 用途 |
| --- | --- |
| [`pptx`](pptx/) | 演示文稿的阅读、制作、修改及渲染检查；改编自 Anthropic |
| [`pdf`](pdf/) | PDF 阅读、整理、OCR 与表单处理；改编自 Anthropic |
| [`docx`](docx/) | Word 文档的创建、修改、批注及版式检查；改编自 Anthropic |
| [`xlsx`](xlsx/) | 电子表格处理、公式重算与结果检查；改编自 Anthropic |
| [`doc-coauthoring`](doc-coauthoring/) | 方案、PRD 和规格说明的协作写作与读者检查；借鉴 Anthropic 工作流 |
| [`deep-research`](deep-research/) | 基于 [199 Biotechnologies 原版](https://github.com/199-biotechnologies/claude-deep-research-skill)的兼容版；多来源研究、证据记录和报告校验 |
| [`stock-research`](stock-research/) | 股票研究；免费渠道获取 A 股、港美股日线与财报，保留来源与口径，输出公司分析、情景估值和观点跟踪；需在选定环境安装 Python 数据依赖 |
| [`screenshot-device-frame`](screenshot-device-frame/) | 把手机/平板截图套进 iPhone、iPad、MacBook 机壳，生成 App Store 预览图或社媒配图 |
| [`peekaboo`](https://github.com/openclaw/Peekaboo/tree/v4.9.12/skills/peekaboo) | Peekaboo 官方 Skill，通过 SSH 查看和操作 Mac 应用窗口、回传截图。见 [Mac 配置](#peekaboo)。 |
| [`scrapling-official`](scrapling-official/) | Scrapling 官方网页采集 Skill 的 Cuebo 适配版；按需读取抓取、解析、爬取文档与示例，需在关联运行环境另装 Scrapling |
| [`asc-cli-usage`](asc-cli-usage/) | App Store Connect `asc` CLI 使用指南的 Cuebo 适配版；查询构建、TestFlight、审核等状态，需在选定运行环境另装 CLI 并配置 Apple 凭据 |
| [`fnos-cli`](fnos-cli/) | 飞牛官方 fnos-cli Skill v0.7.0 的 Cuebo 适配版；管理文件、照片、应用、Docker、下载、监控、存储和用户，需在选定运行环境安装官方 CLI 并单独授权 |
| [`drama-skills`](drama-skills/) | 一个 Skill 入口整合 Drama Skills 的 12 个短剧制作阶段；MIT 许可证 |
| [`shuohao-skills`](shuohao-skills/) | 一个 Skill 入口整合 shuohao-skills 的 7 个小说改编与短剧制作阶段；Apache-2.0 许可证 |

## Peekaboo

商店直接下载 [Peekaboo v4.9.12 随附的官方 Skill](https://github.com/openclaw/Peekaboo/blob/v4.9.12/skills/peekaboo/SKILL.md)。安装 Skill 只会添加操作指南。

1. 在目标 Mac 上按[官方安装指南](https://github.com/openclaw/Peekaboo/blob/v4.9.12/docs/install.md)安装 CLI 和 Peekaboo.app。保持桌面已登录且可操作，启动 Peekaboo.app，在「系统设置 → 隐私与安全性」中为它开启「辅助功能」和「屏幕与系统音频录制」。
2. 在 Cuebo 中给 Agent 关联这台 Mac 的 SSH 环境并启用 `peekaboo`。用同一 SSH 账号执行下面的检查。若 CLI 不在 SSH 的搜索路径中，请使用它的绝对路径。

   ```sh
   peekaboo --version
   peekaboo permissions status --bridge-socket "$HOME/Library/Application Support/Peekaboo/bridge.sock"
   ```

3. 试着问「用 Peekaboo 查看这台 Mac 上的计算器，只把计算器窗口的截图发给我」。使用 App 持有的权限时，观察和操作命令都指定上面的 `--bridge-socket`。截图保存在远端工作目录后，用同一环境的 `export_file_from_environment` 将文件导入对话产物库。

## 编写和发布

1. 在自己的公开 GitHub 仓库中新建 Skill 目录，例如 `my-skill/`；也可以直接在本仓库新建一级目录。
2. 在目录根部写 `SKILL.md`。首部必须有 `name` 和 `description`，其中 `name` 是小写字母、数字、连字符组成的稳定 ID，且与目录名一致；`description` 是 Agent 在列表和提示中看到的简短用途。建议填写 `version`（例如 `1.0.0`），发布新版本时递增；商店据此提示升级。
3. 需要补充材料时放进 `references/`；需要脚本时放进 `scripts/`。`SKILL.md` 可引用这些相对路径。不要把密钥或个人数据提交到仓库。
4. 外部 Skill 在 [`external-skills.json`](external-skills.json) 登记 `id`、`name`、`description`、`fileCount` 和 `sourceURL`。若上游 `SKILL.md` 有版本号，可同时登记相同的 `version`。`sourceURL` 指向 `https://github.com/owner/repo/tree/branch/my-skill`，也可以是公开的 HTTPS ZIP 链接；App 当前不支持私有仓库凭据或带斜杠的分支名。内部 Skill 无需登记该文件。
5. 运行 `python3 scripts/generate-index.py` 更新列表，再运行 `python3 scripts/generate-index.py --check` 检查。

```text
my-skill/
├── SKILL.md
├── references/       # 可选
│   └── guide.md
└── scripts/          # 可选
    └── helper.sh
```

App 会下载并检查 Skill 文件的路径、数量和 `SKILL.md`。安装 Skill 不会运行脚本；Agent 只在启用该 Skill 后收到其元信息，需要正文时才调用 `skill_load`。如果 Skill 需要浏览器、插件、日历等能力，仍以用户当前启用的能力和授权为准。

`index.json` 中的 `sourceURL` 优先于 `path`。纯外部 Skill 可以只提供 `sourceURL`，无需复制文件到这里。PPTX、PDF、DOCX、XLSX 适配版保留了 Anthropic 的脚本和 Apache-2.0 许可证，出处和改动记录位于各 Skill 的 `references/upstream.md`；上游原版技术说明位于 `references/upstream-guide.md`，以各 Skill 的 `SKILL.md` 中 cuebo 运行方式为准。协作文档 Skill 借鉴上游流程并重写了入口。Deep Research 基于 [199 Biotechnologies 原仓库](https://github.com/199-biotechnologies/claude-deep-research-skill)，适配和来源信息见 [`UPSTREAM.md`](deep-research/UPSTREAM.md)。

上述办公 Skill 需按用户选定的运行环境检查 Python、Node、LibreOffice 等依赖。商店可安装并读取 Skill，不代表任一环境都能直接执行所有脚本。完成文件后应通过 `export_file` 导入 App 产物库；多环境时使用目标环境对应的工具。

Skill 已安装后可以在「我的 Skill」中查看文件。仓库发布更新时，当前版本不会自动覆盖用户的本地修改。

Drama Skills 和 shuohao-skills 各作为一个本仓库 Skill 上架。阶段说明和参考文档按阶段合并为 `references/` 下的指南，运行脚本和主要资源保留在 `scripts/` 下；Drama Skills 可选的 Remotion 复杂叠层工程未收入。来源、固定上游提交与许可证见各自的 `references/UPSTREAM.md`。文字创作使用当前 Agent 模型；脚本需在 Agent 关联的环境中按 Skill 说明准备 Python、Node.js 或 FFmpeg。实际生成图片、视频、配音和配乐时，还需用户自行配置相应的生成服务。两套 Skill 的项目数据格式不同，建议同一短剧项目选择一套流程。
