# novel-outline 阶段指南
上游：`eternityspring/shuohao-skills` 的 `skills/novel-outline`，固定版本 `8af10e0ea1a550e4575666884f4deef780bf38ff`。
本文件收录该阶段原 `SKILL.md` 和所有 `references/` 内容。同步到运行环境后，`<STAGE_DIR>` 或 `{baseDir}` 指 Skill 根目录下的 `scripts/novel-outline`；脚本位于其 `scripts/` 子目录。原文中的 `references/` 链接请在本文件下方对应路径标题查阅。

## 上游 SKILL.md

---
name: novel-outline
version: 2.0.0
description: |
  把一本小说改编成短剧大纲五件套：改编说明、人物表、爽点表、分集梗概、资产清单，
  产出 outline.json + Markdown + 单页评审报告（KPI 带、关键决策、爽点时间轴、调度矩阵、场景概览、质量门）。
  14 道质量门全部由脚本确定性检查（角色分档上限、主场景上限随集数动态、爽点间隔≤3集、每集钩子悬念必填……），不靠模型自觉；
  支持体检模式：贴一份现成大纲进来，只跑质量门给诊断。
  零依赖、零 API key，用当前会话额度。
  Use when asked to 改编大纲、短剧大纲、拆大纲、小说转短剧、adaptation outline。
allowed-tools:
  - Read
  - Write
  - Bash
  - Task
  - Glob
triggers:
  - novel-outline
  - 改编大纲
  - 短剧大纲
  - 拆大纲
  - 小说转短剧
  - 大纲体检
  - adaptation outline
metadata:
  license: Apache-2.0
  requires:
    bins:
      - node          # >= 18，只用标准库，无 npm 依赖
  runtimes:
    - claude-code
    - codex
---

## novel-outline

输入一本小说 + 目标参数，输出短剧改编大纲五件套。**四件模型写、一件脚本算**（资产清单从分集数据自动汇总）。

`<STAGE_DIR>` = 本文件所在目录。脚本 `<STAGE_DIR>/scripts/novel-outline.mjs`，零依赖，`node` 直接跑。

**边界（不做的事）**：不写剧本台词、不做分镜、不出图像/TTS 提示词。梗概是叙述体，出现引号对白就是越界——`validate` 会拦。想从小说拆角色设定（画像/形象提示词/设定图），那是 `novel-characters` 的活。

---

### Step 0 — 收参数 ⛔ 缺了不开工

一次问完，别轮流盘问。两件必问 + 两件给默认值待确认：

| 参数 | 处理 |
| --- | --- |
| **总集数 × 单集时长** | **必问**，没有合理默认 |
| **题材** | **必问**，决定爽点类型，猜错整份废 |
| 改编幅度 | 默认**抽核**（忠实 / 抽核 / 借壳），告知即可 |
| 已有偏好 | 默认无（想保哪个角色、哪场戏） |

平台阈值不同可以带上 `params.thresholds` 覆盖（默认：主角组 ≤ 5、重要配角 ≤ 10、功能性角色 ≤ 10、爽点间隔 ≤ 3 集）。**主场景上限不用配，随集数自动算**：4 + ⌈集数/10⌉，夹在 5–15（60 集 → 10）。这是 AI 短剧的数——场景是生成的没有搭景钱，放宽换观赏性；显式给 `maxPrimaryScenes` 才覆盖。**短篇（20–30 集）建议收紧角色档的阈值**，默认值是按 60 集以上给的。

**人物表从原文拆**——大纲是角色设定的上游，`characters` 块定下的分档、人物线与来源，下游 `novel-characters` 直接拿去当角色清单，不用再判断一遍谁重要。

例外是用户手上已经有 `cast.json`（此前单独跑过 `novel-characters`）：那就拿来当人物原料，角色、别名、关系都是现成的，不用重拆原文。分档按 `importance` 反向映射：protagonist/major → `lead`，supporting → `support`，minor → `functional`。

### Step 1 — 定位输入

材料优先级，写死：

1. 用户点名的**精读章节**
2. **章节目录 + 简介**
3. 全文**分卷摘要**（Step 2）

**禁止凭书名脑补内容**——一切判断基于给到的文本。落地手段：`adaptation.keep` 的关键取舍要附 `evidence`（原文逐字片段）。

直接粘正文的先落成 .txt。输出目录：用户指定就用，没指定用原书同级目录。

### Step 2 — 分卷摘要（长文本才需要）

**这一步是脚手架，不是交付物**——分卷摘要是给没读过原文的模型压缩用的。两种情况直接跳到 Step 3：

- 短篇，单卷装得下
- **当前会话已经通读过原文**——不用再压缩一遍，也不用事后补档

长篇且没读过原文：

```bash
node <STAGE_DIR>/scripts/novel-outline.mjs chunk <book.txt> <workdir>
```

按章节标题分卷（默认每卷 15 章，`--per-volume` 可调），识别不出章节就按字数切。打印 `{"volumes": N, ...}`；`truncated: true` 就明确告诉用户尾部没扫到，别闷着。

每卷一个子代理（支持并发就**同一条消息里全部发出**）：读 `<STAGE_DIR>/references/volume-pass.md`，读 `<workdir>/vol-NN.txt`，把卷摘要写到 `<workdir>/summary-NN.json`，只回一句「done NN」。

### Step 3 — 快版骨架 → 用户拍板 ⛔

读 `<STAGE_DIR>/references/outline-pass.md` 和 `<STAGE_DIR>/references/schema.md`，照着做。产出骨架四块（adaptation / characters / scenes / beats），写成 `<workdir>/outline.json`。

```bash
node <STAGE_DIR>/scripts/novel-outline.mjs validate <workdir>/outline.json --stage beats
```

过了 beats 档，**把三件事摆给用户拍板：砍了哪条线、合了哪些人、大爆点落在第几集**。不点头不进 Step 4——快版错了只损失一轮骨架，分集写完才发现方向错，全废。

### Step 4 — 细版骨架

吸收用户意见改骨架，再过一次 `validate --stage beats`。用户没意见就直接进 Step 5。

### Step 5 — 分集梗概（分批）

**每批 ≤ 10 集**，能并发就并发。每个子代理拿到：拍板后的骨架四块、自己负责的集数区间、区间内的爽点，读 `<STAGE_DIR>/references/episode-pass.md` 照着写，产出写到 `<workdir>/eps-NN.json`。

合并时按 ep 排序拼进 outline.json 的 `episodes`。

### Step 6 — 校验 ⛔ 不能跳

```bash
node <STAGE_DIR>/scripts/novel-outline.mjs validate <输出目录>/<书名>-outline.json
```

14 道质量门全部是代码，不是给你读的清单：主角组 1–5 人、重要配角 ≤ 10、功能性角色 ≤ 10、主场景不超上限（随集数动态，60 集 → 10）、叙事道具 ≤ 8 件、一次性场景有规避方案、爽点间隔 ≤ 3 集无真空、第 1 集有钩子、大爆点不压最后一集、每集三栏齐全、三人同框有拆解、生成难点进预警、引用完整无失业角色无空转场景无零集道具、叙述体无对白。

**有违规逐条修，改完重跑，直到通过。**

### Step 7 — 输出与汇报

```bash
cd <输出目录>
node <STAGE_DIR>/scripts/novel-outline.mjs render <书名>-outline.json --md   > <书名>-outline.md
node <STAGE_DIR>/scripts/novel-outline.mjs render <书名>-outline.json --html > outline-report.html
```

报告界面默认中文；用户要英文界面就加 `--lang en`（或在 outline.json 顶层写 `lang` 字段，`--lang` 优先）。只翻译界面文案，数据内容（爽点类型、梗概、质量门文案）原样出。

report 里自带：KPI 带、关键决策（拍板三件事，大爆点列表和角色位统计自动算）、爽点时间轴（空档标在轴上，超阈值变红）、每集调度矩阵、场景概览卡、资产量折算、质量门（✓/✗ 烘进页面，未过弹病灶横幅）、导出 JSON 按钮（下载的就是 outline.json 原样）。

汇报一句话说清：几集、几个角色几个场景、爽点分布、报告路径；被截断或有没过的门要明说。

最终落地：

```
<输出目录>/
├── <书名>-outline.json
├── <书名>-outline.md
└── outline-report.html            ← 双击就能开
```

---

## 体检模式

用户贴一份**已有大纲**只想要诊断：转成 outline.json（缺的字段问用户或标注缺失），然后：

```bash
node <STAGE_DIR>/scripts/novel-outline.mjs checkup <outline.json>   # 终端 ✓/✗
node <STAGE_DIR>/scripts/novel-outline.mjs render <outline.json> --html > outline-report.html
```

质量门面板就是诊断书。未过的门不阻止渲染——要的就是把病灶摆出来看。

## 联动更新

用户改了上游就跑一次 `validate`，报错会点名下游哪里断了：合并人物后哪些集还引用着被删的 ID、砍场景后哪些集空转、爽点挪动后哪里出现真空区。**不要靠记忆提示联动，靠校验器。**

## 边界

- 单次上限 60 卷（每卷 15 章约 900 章）。超了明确报 `truncated`，不静默截断
- 阈值是参数不是圣旨：平台不同就用 `params.thresholds` 覆盖，别改代码
- 报告界面内置中英（`--lang`，默认中文、或跟 outline.json 的 `lang` 字段）：界面文案与质量门标签翻译，数据内容（爽点类型、梗概、人名）与门的失败详情保持原文
- 五件套的第五件（资产清单）永远是算出来的，模型手写必漏

## 自测

```bash
node <STAGE_DIR>/scripts/selftest.mjs
```

249 项断言，不调模型、不花额度。14 道质量门每一道都有击穿用例——证明它真的会拦。改完脚本先跑这个。

## 自带样例

`<STAGE_DIR>/examples/渡口-outline.json`：把短故事《渡口》（novel-characters 的自带样例）改编成 6 集 × 2 分钟的微型大纲，四角色三场景四爽点，全部质量门通过。当质量基准，也是自测夹具。


## 上游参考文件：references/episode-pass.md

# 分集梗概 · 分批写

骨架拍板之后才有这一步。给你：拍板后的骨架四块 + 你负责的集数区间（比如第 11–20 集）+ 这个区间内落着的爽点。产出这些集的 `episodes` 条目。**只输出 JSON 数组，不要解释、不要围栏。**

## 每集三栏，缺一栏就是没写完

| 栏 | 写什么 |
| --- | --- |
| `synopsis` | 这一集发生了什么。**叙述体**——出现 `「」“”` 引号对白就是在写剧本，validate 会拦 |
| `hook` | 【钩子】让人点下一集的那个问题 |
| `suspense` | 【悬念】埋着没解的线 |

## 硬规则

- 落在你区间里的每个爽点（`beats[].episode`），对应那一集的梗概必须真的把 setup/payoff 演出来——爽点表说第 13 集打脸，第 13 集的梗概里就得有打脸
- `sceneIds` / `characterIds` 只能用骨架里登记过的 id
- 三人以上同框写 `crowdPlan`（拆解方案：机位怎么分、谁用背影和过肩带过）。校验按 `characterIds` 人数判，是代理指标——三人实际不同框的过场集，把事实写成方案即可（「三人分处两场，无同框，分场拍」），别空着
- 梗概里出现雨、拥抱、人群、手部特写这类生成难点，写进 `warnings`（枚举：雨戏 / 肢体接触 / 人群 / 手部特写）。宁可多报
- 只写你负责的区间，别越界补别人的集——合并时按 ep 排序拼接

## 批次大小

每批 ≤ 10 集。60 集一口气写，后半段一定崩——节奏塌、钩子重复、人物漂移。批与批之间靠骨架和爽点表对齐，不靠上一批的原文。


## 上游参考文件：references/outline-pass.md

# 骨架 · 砍线 / 合人 / 排爽点

拿全部卷摘要（或短篇原文）+ 用户参数，产出 outline.json 的**骨架四块**：`adaptation` / `characters` / `scenes` / `beats`。分集梗概**这一步不写**——骨架没拍板就写分集，方向错了全废。

## 顺序就是方法

1. **砍线**。短剧只装得下一条主线 + 至多一条副线。砍掉的写进 `adaptation.cut`，每条都要有 why。`adaptMode` 不是忠实时一条不砍会被 validate 拦。
2. **合人**。功能重复的角色合成一张脸（两个报信的 → 一个），合并进 `characters[].from` 的 ← 改动记录。然后**分档**（`tier`）：主角组 `lead` 1–5 人、有名字的重要配角 `support` ≤ 10、功能性角色 `functional` ≤ 10。功能性角色占脸不占名——`name` 用称呼标签（「急诊医生」），也不用写人物弧。无名背景人不进表。
3. **收场景**。主场景上限随集数走（4 + ⌈集数/10⌉，夹在 5–15：6 集给 5 个，60 集给 10 个），以 `validate` 报的数为准。这是 AI 短剧的宽松版——场景是生成的，多开几个景换观赏性是划算的，别把戏都憋在一个屋里。原著里只出现一次的场景，要么砍掉、要么写 `reusePlan`（复用哪个现有环境资产、换什么时段天气改出来）。
4. **排爽点**。先定 major（大爆点）落在哪几集，再拿 minor 填缝。硬规则：相邻间隔 ≤ 3 集、开头结尾无真空、最早的 major 不能在最后一集。`type` 跟着题材走——女频打脸和男频战神的爽点不是一种东西，看 `params.genre`。
5. **收道具**。**排在爽点之后不是随便排的**——叙事道具的判据是「它托起哪个爽点」，爽点没定就分不清哪件物件是道具、哪件只是陈设。上限 8 件，跟主角数量一个量级。每件写 `function`（它在戏里承载什么）与 `beatIds`（托起哪几个爽点），分集用 `propIds` 引用。

   **一件东西该不该进这张表，问一句就够了：它坏了、丢了、被换掉，剧情会不会塌。** 会塌就是叙事道具（皮箱、砚台、那封信）；不会塌就是场景陈设（船舱的挂灯、桌上的茶碗），归 `novel-art` 的场景锚点管，不进这张表。填不出 `function` 的一律不收——**填不出来的不是道具，是背景**。

每一步都基于卷摘要里的原料。**关键取舍在 `adaptation.keep` 里附 `evidence`（原文逐字片段）**——大纲要能指回原文，不是凭印象改编。

砍完、合完之后各补一句结论：`adaptation.cutNote` 写砍线的含义（「这意味着：全剧终点是……」），`adaptation.mergeNote` 写主角组入选理由（谁有完整转变弧）。这两句会出现在报告最前面的「关键决策」区块，也是拍板时给用户看的核心内容。

## 两轮规则 ⛔

骨架必须跑两轮：

- **第一轮快版**：四块填齐、能过 `validate --stage beats` 就停，**交给用户拍板**。砍了哪条线、合了哪些人、大爆点在第几集——这三件事用户不点头，后面全是白干。
- **第二轮细版**：吸收用户意见后细化，再过一次 `validate --stage beats`。

快版的意义是便宜——错了只损失一轮骨架，不是 60 集梗概。

## 自检

写完跑：

```bash
node scripts/novel-outline.mjs validate <outline.json> --stage beats
```

有违规逐条修，改完重跑，直到通过才允许进分集。


## 上游参考文件：references/report-style.md

# 大纲报告的设计约定

报告由 `scripts/novel-outline.mjs render --html` 生成，样式全部内联在 `renderHtml()` 里。**改样式只改那一处。**

## 它是什么

一份**业内评审用的单页报告**：读者拿它拍板砍不砍、排产备不备。页宽 1600，全部平铺可 Cmd+F，没有侧栏、没有折叠。视觉语言与 novel-characters 同一套：冷灰印张 + 铁锈红印记。

## 区块顺序（先交付后存档）

```
页眉        书名 · 参数行 · 质量门徽章（13/13）· 导出 JSON
KPI 带      六张统计卡：总集数 / 爽点 / 角色分档 / 主场景 / 生成难点 / 改编幅度
（病灶横幅） 质量门有未过项时才出现，列出每一条
01 爽点节奏  图/表 tab：默认时间轴，切到明细表看铺垫与兑现
02 分集概览  三列卡片（430px 起自适应），默认只显示前三集：
             底部渐隐 + 「▾ 展开全部 N 集」，点一下全展开不再收起；≤3 集不收
03 场景概览  整行，卡片多列网格（380px 起自适应）
04 关键决策  拍板过的三件事：砍了哪条线 / 合了哪些人 / 大爆点落在第几集
05 每集调度矩阵  整行——60 集 × 25 角色的矩阵天然吃满宽
06 资产量折算
07 人物表
08 改编说明  一句话核心 + 保留/砍掉/合并/风险四张表（evidence 用「」引文样式）
09 质量门    完整 ✓/✗ 清单
```

改编说明放最后是有意的：它是「为什么这么改」的存档，不是每次都要读的交付。

**屏幕上收，纸上全展开**：tab 只是屏幕上的收纳，`@media print` 里两个面板都打印、分集全部展开、tab 条和展开按钮隐藏。改折叠相关样式时 print 段要一起改，自测有断言盯着。

## 图表口径（按 dataviz 方法定的）

全部单色系，**配色跑过验证器**：大爆点 `#8a3324`、常规爽点 `#c56a4e`，在面板底色上六项检查全过。全部内联 SVG/CSS，**不引任何库**。

### 关键决策（04）

三栏卡。砍线/合人清单来自 `adaptation.cut/merge`；**角色位统计、主角组名单、大爆点列表是算出来的**。可选的 `adaptation.cutNote / mergeNote` 是模型写的结论句（"这意味着……"），铁锈红底。大爆点列表首末带「首个／终局」标记。

### 爽点节奏（01，图/表 tab）

剧情时间轴：一条地平线，爽点是轴上的节点（大爆点 r9 实心、常规 r6，带 2px 面板色描边圈），节点上标类型 + 铺垫摘句，**标签上下交替防撞**，同一集多个爽点时翻到对面。**空档直接标在轴上**（「— n 集空档 —」），超过 `maxBeatGap` 的空档变铁锈红——违规在图上自己喊。超过 20 集按每行 20 集折行。

⚠ **集刻度必须最后绘制**——它带面板色底衬（`paint-order:stroke`），压在节点竖线上仍可读；先画的话会被竖线盖住。

### 每集调度矩阵（05）

角色 + 场景同一张网格，**一列竖着读就是那一集的需求单**（要谁出场、在哪拍）。角色格深锈红、场景格浅锈色，分带行「场　景」隔开。一次性场景在合计列带 ⚠，复用方案落脚注。格宽随集数收（≤20 集 26px / ≤40 集 20px / ≤60 集 16px / 更多 12px），超宽横向滚动。

⚠ **矩阵和场景概览必须各占整行，不要并排。** 并排在小样例上好看，真实量级（60 集 × 25 角色 + 12 场景）下矩阵吃掉全部宽度、场景卡被挤成一条缝。另外 grid 里放内容超宽的滚动容器时列宽要用 `minmax(0,1fr)`——grid item 默认 `min-width:auto`，会被内容撑爆。

### 场景概览（03）

每场景一张卡：右上**浅灰剧集编号**（连续合写 `1–6`、离散 `1 · 6`、太散只报数量，见 `fmtEps`）、出现集微条、**承载爽点**（算出来的：爽点落点 × 场景出现集）、主场景列出场角色 / 一次性场景列复用方案（铁锈红）。**不用占比环**——比例不驱动决策，落在哪几集才驱动。

### 资产量折算（06）

纯表格。角色三档 + 场景环境 + 生成难点，全部由 `computeAssets` 折算，模型一个字不写。

## 质量门

页眉徽章常驻（通过绿、未过红）；有未过项时 KPI 带下方弹**病灶横幅**逐条列出；文末 09 是完整清单。✓/✗ 由 `gateReport()` 渲染时算好烘进页面，**不是模型自评**。未过不阻止渲染——体检模式要的就是把病灶摆出来。

## 界面文案

全部收在 `T` 表里，**别把字符串散进模板**。中文文案不用单字词（保留/砍掉/合并，不写保/砍/合）。v1 只有中文；要加语言时把 `T` 换成按 lang 取值的表。

## 导出 JSON

页眉按钮，下载的**就是 outline.json 原样**——内嵌在 `<script type="application/json" id="outline-data">`。两个坑：JSON 里的 `<` 要转成 `<`（防 `</script` 截断）；`revokeObjectURL` 要延后调（防 Safari 抢跑存出空文件）。

## 质量底线

- 不引任何外部资源，离线双击能开，自测正反两面盯着
- 大纲数据是模型生成的，一律 `esc()` 转义后拼进 HTML
- `@media print`：隐藏导出按钮、卡片不跨页断
- `prefers-reduced-motion` 关动效


## 上游参考文件：references/schema.md

# outline.json 结构

五件套的载体。**模型只管填这份 JSON**，Markdown 和 report.html 由 `render` 渲染出来，资产清单由脚本汇总——五件套是四件模型写 + 一件算出来的。

```json
{
  "source": "书名",
  "lang": "zh",
  "params": { "episodes": 60, "minutesPerEpisode": 2, "genre": "女频逆袭", "adaptMode": "抽核", "preferences": [] },
  "adaptation": { "core": "…", "keep": [], "cut": [], "merge": [], "risks": [] },
  "characters": [ { "id": "C01", "name": "…", "role": "…", "arc": "…", "from": ["原著…", "合并：…"] } ],
  "scenes": [ { "id": "S01", "name": "…", "primary": true, "reusePlan": "…" } ],
  "beats": [ { "id": "B01", "type": "打脸", "weight": "major", "episode": 3, "setup": "…", "payoff": "…" } ],
  "episodes": [ { "ep": 1, "synopsis": "…", "hook": "…", "suspense": "…", "sceneIds": ["S01"], "characterIds": ["C01"], "propIds": ["P01"], "crowdPlan": "…", "warnings": [] } ]
}
```

## params

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `episodes` | 是 | 总集数，正整数。分集数量必须与它一致 |
| `minutesPerEpisode` | 是 | 单集时长（分钟） |
| `genre` | 是 | 题材，**决定爽点类型**，不许缺。投放平台的差异不单设字段，直接体现在 `thresholds` 上 |
| `adaptMode` | 是 | `忠实` / `抽核` / `借壳`，只能这三个 |
| `preferences` | 否 | 用户点名要保的角色、戏 |
| `thresholds` | 否 | 逐项覆盖质量门阈值：`maxLeads`(5) / `maxSupport`(10) / `maxFunctional`(10) / `maxBeatGap`(3) / `maxPrimaryScenes`（缺省不是常数，**随集数动态**：4 + ⌈集数/10⌉ 夹在 5–15，60 集 → 10。按 AI 短剧定的——场景是生成的，上限守的是一致性资产不是搭景钱）。短篇建议收紧角色档 |

## adaptation 改编说明

`core` 一句话核心，必填。`keep` / `cut` / `merge` 每条 `{what, why}`，`keep` 至少一条；**`adaptMode` 不是忠实时 `cut` 不能为空**。`keep` 可带 `evidence`——**原文逐字片段**，禁止凭书名脑补的对策就在这：关键取舍要能指回原文。`risks` 每条 `{what, plan}`。

两个可选的**决策补注**，报告的「关键决策」区块会展示：

- `cutNote` — 砍线的结论句（「这意味着：全剧终点是……原著后 30 章基本不用」这种），说清砍完之后故事的终点变成了什么
- `mergeNote` — 合人的补注，通常写主角组入选理由（谁有完整转变弧）

给了就不能是空字符串，`validate` 会拦。大爆点落点列表**不用写**——报告从 `beats` 里自动算。

## characters 人物表

每个字段都以校验器为准，一个不多一个不少：

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `id` | 是 | `C01` 格式，全局唯一，分集靠它引用 |
| `name` | 是 | 姓名；功能性角色用称呼标签（「急诊医生」） |
| `role` | 是 | 定位一句话：女主 / 搅局配角 / 渡口的报时人…… |
| `tier` | 是 | 三档之一，见下表 |
| `arc` | lead / support 必填 | 人物弧；functional 可省——医生就是来缝针的 |
| `from` | 是 | **← 改动记录**，非空数组：原著对应谁、合并了谁、纯原创写 `["原创"]` |

- `tier` 只能三档——一刀切的角色上限混淆了「观众要记住谁」和「制作要维护多少张脸」，分档把它拆开：

  | tier | 是谁 | 上限 | 规则 |
  | --- | --- | --- | --- |
  | `lead` | 主角组（男女主 + 主反派） | 1–5 人 | `arc` 必填 |
  | `support` | 有名字的重要配角（亲属、闺蜜、副反派） | ≤ 10 | `arc` 必填 |
  | `functional` | 功能性角色（医生、秘书、店员） | ≤ 10 | **占脸不占名**：`name` 用称呼标签（「急诊医生」）；`arc` 可省——医生就是来缝针的 |

  无名背景人不进表、不追踪、不限量。

  **这份表是下游 novel-characters 的角色清单**：谁进谁不进、谁是主角组在这里定死，角色设定照着做，不用再判断一遍轻重（`tier` 对应过去就是 `importance`：`lead` → protagonist、`support` → supporting、`functional` → minor）。反过来，手上已经有 cast.json 的话也能映射进来：protagonist/major → `lead`，supporting → `support`，minor → `functional`

## scenes

- `id` 格式 `S01`，全局唯一；`name` 必填；`primary` 必填布尔（主场景上限随集数动态，见 `thresholds`）
- **在全剧只出现一次的场景必须带 `reusePlan`**（规避方案：复用哪个现有环境资产、换什么时段天气改出来）

## props 叙事道具

- **可选字段**。没写照常通过全部质量门（`prop-cap` 与 `refs` 两道会明说跳过）；写了就按下面查
- `id` 格式 `P01`，全局唯一；`name` 必填
- **`function` 必填——这一层唯一要拍板的东西：这件物件在戏里承载什么。** 填不出来说明它不是叙事道具，是场景陈设，那归 `novel-art` 的场景锚点管，不进这张表
- `beatIds` 可选：它托起哪几个爽点。写了就必须指向 `beats` 里真实存在的 id
- 上限 `maxProps` 默认 8 件（进 `params.thresholds` 可覆盖）。跟主角数量一个量级——**只收有特写、跨集出现、承载剧情的**
- 分集用 `episodes[].propIds` 引用。**没有任何一集引用的道具会被 `refs` 门点名**——跟失业角色、空转场景同一个判据

边界：尺度、锚点、状态变体、白底提示词都是 `novel-art` 的活，不在这里定。这张表回答「哪几件物件承载剧情、各自承载什么」，美术层回答「它长什么样、怎么保证六集都长一样」。

## beats 爽点表

- `id` 格式 `B01`；`type` 自由文本（打脸/揭破/反转…）；`weight` 只能 `major` / `minor`（缺省算 minor）
- `episode` 是**唯一数据源**——分集不再列 beatIds，节奏条和资产清单都从这里算
- 硬规则：相邻爽点间隔 ≤ `maxBeatGap`，开头结尾无真空；**至少一个 major，且最早的 major 不能落在最后一集**

## episodes 分集梗概

- `ep` 从 1 连续编号，总数等于 `params.episodes`
- `synopsis` / `hook` / `suspense` 三栏**都必填**——【钩子】【悬念】空了视为未完成
- **叙述体**：三栏里出现 `「」『』“”` 引号对白就是在写剧本，越界，validate 会拦
- `sceneIds` / `characterIds` 必填且必须指向已登记的 id；每个角色至少出现一集、每个场景至少用一次
- `propIds` 可选（写了 `props` 才有意义），必须指向已登记的道具 id；每件道具至少出现一集
- `characterIds` ≥ 3 的集必须写 `crowdPlan`（同框拆解方案）。**校验按人数判，是代理指标**——如果这一集三人实际不同框（分处不同场次），把这个事实写成方案即可：「三人分处两场，无同框，分场拍」，照样通过
- `warnings`：梗概里扫到生成难点关键词（雨戏/肢体接触/人群/手部特写）就必须列进来，宁可多报

## 校验

```bash
node scripts/novel-outline.mjs validate outline.json --stage skeleton|beats|full
node scripts/novel-outline.mjs checkup outline.json   # 只打印 14 道质量门 ✓/✗
```

stage 就是流程门：骨架拍板前过 `skeleton`，**写分集之前必须过 `beats`**（爽点间隔和 major 时机错了，分集写完全废），交付前过 `full`。


## 上游参考文件：references/volume-pass.md

# 分卷摘要 · 中间产物

给你一卷原文（若干章），产出这一卷的改编原料。**只输出 JSON，不要任何解释、不要 markdown 围栏。**

后面做大纲的人**看不到原文，只看得到你写的摘要**——所以线索必须落在纸面上，不能指望"到时候再翻书"。

## 输出格式

```json
{
  "plotlines": [
    { "name": "沈知微翻案线", "events": "这一卷里该线发生了什么，按顺序，写具体", "hookPotential": "这条线里能当爽点用的时刻" }
  ],
  "characters": [
    { "name": "老周", "aliases": ["老伯"], "doing": "这一卷里他做了什么、和谁产生了关系" }
  ],
  "beatMaterial": [
    { "moment": "陆行远当众掏出口袋", "type": "身份揭破", "evidence": "口袋里是一方旧砚，不是枪" }
  ],
  "settings": ["渡船船舱", "县城当铺"]
}
```

## 规则

- `plotlines` 按线整理不按章——章是物理切分，线才是改编单位
- `beatMaterial.evidence` **逐字复制原文片段，保持原文语言**。爽点素材必须能指回原文，这是「禁止凭书名脑补」的落地
- `characters.aliases` 把这一卷里出现的所有称谓都收进来，跨卷归并靠它
- `settings` 只列实际发生过戏的地点，提到但没进行动作的不算
- 不做取舍判断——砍线合人是下一步的事，这一步只负责让原料齐全
