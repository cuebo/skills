# novel-storyboard 阶段指南
上游：`eternityspring/shuohao-skills` 的 `skills/novel-storyboard`，固定版本 `8af10e0ea1a550e4575666884f4deef780bf38ff`。
本文件收录该阶段原 `SKILL.md` 和所有 `references/` 内容。同步到运行环境后，`<STAGE_DIR>` 或 `{baseDir}` 指 Skill 根目录下的 `scripts/novel-storyboard`；脚本位于其 `scripts/` 子目录。原文中的 `references/` 链接请在本文件下方对应路径标题查阅。

## 上游 SKILL.md

---
name: novel-storyboard
version: 2.0.0
description: |
  给 AI 短剧出分镜：三层结构——段（一次视频生成，≤15 秒）→ 分镜（段内 2–5 秒的剪切，认领剧本节拍）
  → 分镜图（每切一张关键帧：主分镜图钉 0.00 秒，子分镜图钉各自切点）。
  每段自带一条 MiniMax H3 视频提示词（官方口径默认英文、逐镜换行，promptLang 可切中文）：对齐指令和
  [Shot k] 切点时刻由分镜结构推导、逐字对账，台词逐字进 <d> 块（写法规范已内化为
  references/h3-prompt.md，不依赖外部 skill）。
  产出 storyboard.json + Markdown + 单页评审报告（分镜节奏带 / 分集分镜表 / 生成批次单 /
  配音对齐单，含导出 JSON）。不出图——交付的是每格的画面提示词和它该挂哪些参考图。
  18 道质量门全部由脚本确定性检查（第 18 道 shot-recipe 可选：挂上 shot-recipes 卡库才查，不挂就明说跳过）；
  export 一键导出 H3 投产包（每段提示词 + 按 Picture 序的分镜图清单）。零依赖、零 API key，用当前会话额度。
  Use when asked to 分镜、出分镜、镜头表、切镜、storyboard for AI short drama。
allowed-tools:
  - Read
  - Write
  - Bash
  - Task
  - Glob
triggers:
  - novel-storyboard
  - 分镜
  - 出分镜
  - 镜头表
  - 切镜
  - 首帧
  - storyboard
  - shot list
metadata:
  license: Apache-2.0
  requires:
    bins:
      - node          # >= 18，只用标准库，无 npm 依赖
  runtimes:
    - claude-code
    - codex
---

## novel-storyboard

给 AI 短剧出**分镜**——管线里第一个直接面对视频模型的层。**前提刻在骨子里：镜头是生成出来的，多切一镜的成本几乎为零**，所以这里不心疼镜头数量，上限只有一个：视频模型单段生成的时长（默认 15 秒）。

**核心机制：镜头认领节拍。** 每个镜头声明它覆盖剧本某场的哪几个连续节拍（`sceneIndex` + `beats: [起, 止]`），镜头不许跨场次——换景必换镜。这让分镜和剧本的关系变成可机械对账的：

| 交付 | 解决什么 |
| --- | --- |
| 节拍认领 | 每个节拍被恰好一个镜头认领、顺序不乱——剧本改了重跑 validate，失效的镜头当场点名 |
| 单镜头 ≤ 15 秒 | AI 视频单段生成上限，长对话在这里被强制拆镜（`params.maxShotSeconds` 按模型改） |
| 台词装得下 | 认领节拍的台词秒数 ≤ 镜头秒数——逐镜检查，不是拍脑袋 |
| 分镜图提示词 + 镜头正文 | 分镜图提示词（`frame`，中文，直呼角色名）给图像模型配合设定图出图；镜头正文（`shot`，中文，通用身份）写这几秒发生什么。景别是枚举，中文景别词必须写进分镜图提示词 |
| **H3 视频提示词（每段一条）** | MiniMax H3 的 I2VA 结构：固定对齐指令 + integrated_multimodal_description + overall_soundscape + non_diegetic_music。**认领节拍的台词逐字进 `<d>[Chinese] …</d>` 块**——对白、声景、配乐一段提示词全带上 |
| **Seedance 视频提示词（每段一条，程序拼）** | 跟 H3 并列。由脚本按官方结构拼：参考图声明、段级走位、逐镜量化字段、台词 `{}`、音效 `<>`、配乐 `（）`、编号约束。模型只写每切的 `shot`，不写秒数、编号和图片引用 |
| 构图量化字段 | 每段 `blocking`（谁在左谁在右、间距），每镜焦距／机位／构图／视线落点／焦点／稳定性——不出分镜图时，它们就是构图的全部来源 |
| 生成批次单 | 同场景 + 同光照的镜头归一批，共用同一张环境参考图——AI 版的顺场表，脚本自动汇总 |
| 配音对齐单 | 每句台词对到镜号——TTS 音频贴到哪一段视频，脚本自动汇总 |

`<STAGE_DIR>` = 本文件所在目录。脚本 `<STAGE_DIR>/scripts/novel-storyboard.mjs`，零依赖，`node` 直接跑。

**边界（不做的事）**：不写戏不改台词（`novel-script` 的活）、不出场景/角色/道具设定图（`novel-art` / `novel-characters` 的活）、不做视频生成与剪辑合成。口型/唇形同步暂不管——那是生成管线的事。

---

### Step 0 — 定输入与范围

**script.json 是硬前提**——分镜离开剧本没有意义，validate/render 都必须给 `--script`。其余上游按有则用：

- `--outline` / `--cast`：提示词禁人名检查 + 报告里 C01 显示成人名
- `--art`：报告里 S01 显示成场景名 + 批次单嵌场景设定图
- `--shots <卡片目录>`：**可选**挂载 shot-recipes 的镜头配方卡库（指向 `shot-recipes/references/cards`，只接受目录不接受导出的 JSON），开第 18 道 `shot-recipe` 门。没装 shot-recipes 就别给——本 skill 自包含，不依赖它

**一次切几集**：跟剧本的批次走（剧本写到哪就分到哪），默认一批 ≤ 3 集。

**先定画幅**：storyboard.json 顶层 `aspectRatio` 是分镜与下游出图共同遵守的正式合同，只接受 `16:9` 或 `9:16`。没有特别要求时使用 `16:9`；竖屏短剧明确写 `9:16`。

### Step 1 — seed 工作底稿

```bash
node <STAGE_DIR>/scripts/novel-storyboard.mjs seed <script.json> --eps 1-3 --aspect 16:9 > <workdir>/storyboard.json
```

确定性展开：每场的节拍清单（编号、动作/台词、每拍秒数、说话人）进 `seedScenes`，这就是切镜时的工作底稿；同时把 `--aspect` 写进顶层 `aspectRatio`，省略时默认 `16:9`。**每拍几秒是算出来的，不要让模型重新估。** shots 留空，切镜才是模型的活。

### Step 2 — 逐集分段切镜

每集一份任务，能并发就并发。每份任务拿到：

- `<STAGE_DIR>/references/storyboard-pass.md` 和 `<STAGE_DIR>/references/schema.md`（读它们，照着做）
- 该集的 seedScenes 底稿 + 场景卡（art.json 的锚点与光照提示词）+ 角色卡（cast.json 的形象要点）

流程：**先按剧情单元分段**（每段 9–15 秒、不跨场），**段内切 2–5 秒的分镜**（对话正反打、关键动作插入特写、进场三件套——切镜语法都在 storyboard-pass.md），每切写一条分镜图提示词（中文，直呼角色名）、一段镜头正文 `shot`（中文，通用身份）和六个构图字段；每段写 `blocking`、`soundscape`，有配乐再写 `music`。全部分镜图与下游生成图必须保持顶层 `aspectRatio` 指定的同一画幅。

**每段的镜头正文照 `<STAGE_DIR>/references/shot-writing.md` 写**（协议无关：一切一个运镜、动作要做得完、台词逐字、声音分层、不写画风）。发给哪个视频服务，就再套哪份协议语法：MiniMax H3 见 `<STAGE_DIR>/references/h3-prompt.md`，Seedance 见 `<STAGE_DIR>/references/seedance-prompt.md`。

**每段写一条 `h3Prompt`**，照 `<STAGE_DIR>/references/h3-prompt.md` 写（官方方法论的内化版，**不依赖任何外部 skill**）。官方口径默认英文（`promptLang` 可切中文），**每个镜头独立一行**。要点：首行对齐指令和 `[Shot k]` 切点时刻**由分镜秒数推导，一个字符都不许漂**（validate 逐字对账）；认领台词**逐字**进 `<d>[Chinese] …</d>`；每切的运镜词写进自己那一行；声景与配乐分进后两个字段——**声景也是动作指令，画面改了声景一起改**。

**Seedance 提示词不用写**：`render` 报告的提示词面板和 `export --protocol seedance` 都会从上面这些字段现拼。视觉风格由调用方提交时附加，全局约束用 `--constraints <文件>` 给。

切完把 `seedScenes` 删掉。

### Step 3 — 校验 ⛔ 不能跳

```bash
node <STAGE_DIR>/scripts/novel-storyboard.mjs validate <storyboard.json> \
  --script <script.json> --outline <outline.json> --cast <cast.json> \
  [--shots </path/to/cards>]
```

18 道质量门全是代码：节拍全覆盖（分镜级，恰好一次、按顺序、连续）、段 0 < 总秒 ≤ 15、**每切 2–5 秒**、台词装得进分镜、每集总时长在剧本目标 ±15% 内、同框 ≤ 3 人（超了必须带拆解说明）、段号 E01-01 格式连号、中文景别词在分镜图提示词里、运镜用 H3 词表且在自己的 [Shot k] 段落里、**H3 对齐指令由分镜结构推导逐字对账 + 切点时刻逐个对**、**认领台词逐字进 `<d>` 块**、**提示词语言与 promptLang 一致**（双向查：中文写成英文、英文混进中文都拦）、分镜图提示词中文非空、**视频提示词不含角色名**（H3 正文不分语言、Seedance 镜头正文都查；分镜图提示词直呼其名放行）、**构图量化字段齐全**、**Seedance 镜头正文合规**（中文非空，不写时间、镜头编号、图片引用和协议符号）、场次/人物/道具对账剧本、**镜头配方对账**（可选门，见下）。

结构检查还会校验可选的 `aspectRatio`：只接受 `16:9` 或 `9:16`。它属于 storyboard.json 合同检查，不另算质量门。

**有违规逐条修，改完重跑，直到通过。**

**第 18 道 `shot-recipe`（可选挂载）**：给了 `--shots` 才查，不给就明说跳过。cut 上可以写一个可选的 `recipe`（配方卡 id，**cut 级不是 segment 级**，**多格配方靠连续同 id 的分镜表达**，不是数组），门查三条——id 在卡库里、卡片的每条 `must_phrases` 出现在该切的 `frame` 里（两边小写化后 `includes`）、卡片 `cuts` 下限 ≥ 2 时连续同 id 的分镜数不得低于该下限。卡片的**建议景别与运镜不设门**，只在报告的「配方」列和 `checkup` 末尾提示偏离：配方是语汇不是法条，可选挂载的东西一旦变严就没人挂。

### Step 4 — 输出与汇报

```bash
cd <输出目录>
node <STAGE_DIR>/scripts/novel-storyboard.mjs render <剧名>-storyboard.json --md \
  --script <script.json> --outline <outline.json> --art <art.json> > <剧名>-storyboard.md
node <STAGE_DIR>/scripts/novel-storyboard.mjs render <剧名>-storyboard.json --html \
  --script <script.json> --outline <outline.json> --art <art.json> > storyboard-report.html
```

报告界面语言用 `--lang zh|en` 指定（优先级 `--lang` > JSON 顶层 `lang` 字段 > 默认中文）——只切界面标签，与 `promptLang`（H3 提示词语言）互相独立。主分镜图与子分镜条按顶层 `aspectRatio` 排版；旧数据的 `_meta.orientation` 与 frame 末尾画幅标签只作兼容。`render` 用 `--frames <目录>` 找分镜图（`<目录>/<段号>/f<切序>.png`，默认当前目录）、用 `--images <目录>` 找批次单的场景设定图（`<目录>/<场景 slug>-sheet.png`，默认 `./images`），两个都可以指到任意路径——**本 skill 不产生这些文件**，下游出完图重跑一次 render 就能嵌进报告。`export --frames <目录>` 会把找得到的分镜图拷进投产包，不用手动往包里放。报告含：KPI 带、分镜节奏带（粗分隔 = 段边界、片宽 = 分镜时长占比、颜色深浅 = 景别远近、点击跳段卡）、分集分镜表（主分镜图 + 子分镜条 + 逐切分镜行 + 分镜图/H3 提示词复制按钮）、生成批次单、配音对齐单、质量门、导出 JSON。Markdown 版每段附完整 H3 提示词，直接复制可用。

汇报一句话说清：几集几镜、总时长 vs 目标、几个生成批次、报告路径；没过的门明说。

**不要说「已出图」**——这一步不存在了，交付的是提示词和挂图清单。

最终落地：

```
<输出目录>/
├── <剧名>-storyboard.json
├── <剧名>-storyboard.md
├── storyboard-report.html         ← 双击就能开
├── manifest.json                  ← export 生成
└── E01-01/                        ← 一段一个文件夹 = 一次 H3 生成的全部材料
    ├── f1.png                     ← 主分镜图（下游出完放这儿）
    ├── f2.png …                   ← 子分镜图
    └── prompt.md                  ← H3 提示词（export 生成）
```

---

## 五个 skill 的接力（管线到此闭环）

```
novel-outline    → outline.json    （什么：结构与分集）
novel-characters → cast.json       （谁：角色设定图）
novel-art        → art.json        （哪里：场景/道具设定图）
novel-script     → script.json     （戏：场次、节拍、台词）
novel-storyboard → storyboard.json （怎么拍：镜头、首帧、批次）
```

分镜是消费端：seed 吃 script.json，分镜图出图（在下游）吃 art 和 characters 的设定图当参考，H3 提示词直接下单给视频模型，配音对齐单接 script 台词本的 TTS 产物。五份 JSON 各自的报告都带导出按钮，改完都能喂回各自的 render/validate。

## 边界

- 报告界面内置中英（`--lang`，默认中文）；提示词语言由 `promptLang` 单独控制（默认英文）
- 秒数是**下给视频模型的生成时长**不是估算——段上限按你的模型改 `params.maxSegmentSeconds`，切的节奏区间改 `min/maxCutSeconds`
- 口型/唇形同步暂不管——那是生成管线的事
- 分镜图不追求一次到位——它是给视频模型的构图锚，构图对、资产对就够，微调交给重生成

## 门失败会累积

`validate` 与 `checkup` 每次都把门的结果追加到**当前目录**的 `.gates.jsonl`；跑 `stats` 汇总：

```bash
node <STAGE_DIR>/scripts/novel-storyboard.mjs stats
```

回答三件事：**哪道门最常响**（那条规则模型最常无视，该改的是措辞）、**哪道门从没响过**（可能是死门，也可能规则已被内化）、**失败详情长什么样**（反复出现却没有门的那类问题，只能靠人看）。

不想记加 `--no-log`；写不进去静默跳过，不影响校验。

## 自测

```bash
node <STAGE_DIR>/scripts/selftest.mjs
```

336 项断言，不调模型、不花额度。18 道质量门每一道都有击穿用例。改完脚本先跑这个。

## 自带样例

`<STAGE_DIR>/examples/渡口-storyboard.json`：《渡口》第 1 集完整分镜——10 段 34 切认领剧本全部 35 拍，平均 3.5 秒一切，共 119 秒 / 目标 120 秒，2 个生成批次，每段带完整的 H3 视频提示词（多图对齐 + 切点时刻全部对账通过）。当质量基准，也是自测夹具。


## 上游参考文件：references/frame.md

# 分镜图的提示词与挂图合同

本 skill **不出图**，交付的是每一格的画面提示词和它该挂哪些参考图。出图在下游；
模型与画风由下游选择，画幅必须遵守 storyboard.json 顶层的 `aspectRatio`。

下面两节是给下游的合同：「挂图挂什么」决定这一格能不能跟上游资产对上，
漏挂哪怕一件都会让模型当场发明一个（踩过）。

## 分镜图是什么

一个分镜一张关键帧，画幅取 storyboard.json 顶层 `aspectRatio`：默认 `16:9`，竖屏剧使用 `9:16`。同一份 storyboard 的全部分镜图必须保持同一画幅。**每段一个文件夹**：`<段号>/f<切序>.png`（f1 = 主分镜图），H3 提示词由 `export` 写成同文件夹里的 `prompt.md`（头部对照表明确 f1.png 是首帧、各图钉在第几秒）——整个文件夹拖给 H3 就是一次生成。第 1 切的是**主分镜图**（H3 对齐指令把它钉在 0.00 秒），其余是**子分镜图**（各钉在自己的切点时刻）——一段的每一格构图都由图控制，不靠文字赌。**它是资产合成，不是凭空画**：场景、角色、道具长什么样已经由上游设定图定死，分镜图只负责把它们按这一格的构图摆进同一帧。

## 参考图挂载（命根子）

每一格出图时要挂的参考图清单——这份清单是本 skill 的交付物之一，报告里的「生成批次单」就是它：

1. **场景设定图**（`novel-art` 的 `images/<场景名>-sheet.png`）——必挂，环境、材质、光的唯一标准
2. **画内每个角色的设定图**（`novel-characters` 的 `images/<角色名>-sheet.png`）——有几个挂几个
3. **画内叙事道具的设定图**（`novel-art` 的 `images/<道具名>-sheet.png`）——有就挂
4. **链式参考**：某角色没有设定图时，先出他看得最清的那一格，之后所有带他的格都拿这张当身份参考（提示词明写 the SAME face, same clothes as this reference）——同集的脸不许换人。段的主分镜图也值得一直挂着，锁世界观和雾的浓度
5. **挂图按「画面里有什么」，不按「段属于哪个场」**：段在栈桥场，但画面里出现了渡船，就必须把渡船的设定图也挂上——不挂 = 每帧发明一条新船（踩过）。船、马车、宅门这类「会入画的大资产」都同理
6. **提示词必须写明人物此刻的位置状态**：已上船 / 在舱内 / 站在桥头——切镜时人物位置是连续的剧情状态，只写构图不写状态，模型会把上了船的人又画回岸上（踩过）

提示词开头明说每张参考图的用途（which is the environment / whose face to match / which prop to match），别让模型猜。

## 提示词末尾固定一句

`No text, no watermark, no borders — a single clean full-bleed frame.`

分镜图是干净的一帧，不是设定图——不要格子边框。这句不写，模型会照着上游那些
带分隔线的设定板画。

## 下游出图时（写给消费方）

- **一镜一次调用，绝不批量**
- **默认先出第一段的整套**（主 + 子共 3–5 张）给用户看效果——画风、资产一致性、
  正反打构图对了再往后补。一集约 30–40 格就是同样次数的调用，方向错了整批重来
- 单个失败跳过不阻断，最后汇总说明

## 拿到图先扫一眼（验收口径）

- 和场景设定图是不是同一个世界（材质、光、旧化程度）
- 角色的脸和衣服对不对得上角色设定图
- 景别对不对（提示词写 close-up 出来却是全景 → 重生成）
- 有没有多出来的人（背景围观群众是最常见污染）——多人就重生成


## 上游参考文件：references/h3-prompt.md

# H3 视频提示词 · 写法规范（内化版）

方法论学自 MiniMax-H3 官方提示词指南（I2VA / 多图对齐模式），**内化成本 skill 自带文档——不依赖任何外部 skill**。写每段的 `h3Prompt` 照这份做，结构部分有质量门逐字对账。

**正文内容怎么写（一个运镜、动作要做得完、台词逐字、声音分层、不写画风）见 `shot-writing.md`，本文只讲 H3 特有的语法和字段。**

## 语言分工

- **默认整条英文**（`promptLang: 'en'`）——官方规范的口径：正文、对齐指令、字段名、镜头标记全英文，禁角色名（用 an old ferryman 这类通用身份）
- 三样东西保留原文语言（官方规定）：**台词**（`<d>[Chinese] …</d>` 逐字原文，一个标点都不许动，门盯着）、歌词、画面里可见的文字（英文双引号原样引用）
- `promptLang: 'zh'` 可切整条中文（对齐指令、字段名、镜头标记都有中文版）——偏离官方推荐的备选项，实测中文效果不稳就回英文。**禁角色名这一条不跟着语言变**：它来自官方规范，中文版同样用通用身份

## 结构（validate 逐字对账的部分）

```text
How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from Shot 2) aligns with the 3.00-second mark of the target video; ….
（单分镜的段改用官方 I2VA 固定句：For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.）

integrated_multimodal_description:
[Shot 1] 按 <Picture 1> 的构图锚定人物与状态，再写这几秒发生什么、镜头怎么动、谁说了什么（全英文，**不写画风句**——画风由调用方统一附加）。
[Shot 2] At 00:03.000, the camera cuts to <Picture 2>: ……（**每个镜头独立一行**，切点时刻开头，等于前面分镜秒数的累计）

overall_soundscape: 1–4 句英文：环境声、动作声、非语言人声。不复述台词。

non_diegetic_music: 1–3 句英文写配器与速度（角色听不见、只有观众听得见）。没有就写 N/A。
```

中文模式（promptLang=zh）的对应 token：`参考图与目标视频的对齐——` / `整体视听描述：` / `[镜头 k] 于 00:0X.XXX，`，配乐没有写「无」。

首行对齐指令和切点时刻**由分镜秒数推导**，改了秒数忘改提示词，validate 当场拦。

## 运镜词按语言

内容规则（一切一个运镜、写成动作句）见 `shot-writing.md`。H3 特有的是**词的语言**：英文模式用官方词（static shot / push in / tracking shot……），中文模式用词表的中文词（固定/推/拉/跟拍……）——门按 `promptLang` 检查，且**必须落在自己那一行里**。

## 说话人与台词

- 台词逐字、身份写在台词外面（见 `shot-writing.md`）。H3 特有的是**标记方式**：台词进 `<d>[Chinese] …</d>`，`<d>` 里只放语言标签和台词原文
- 说话人编号 `(S1)` `(S2)` 全段稳定，第一次出现给足辨识信息（身份、年龄段、音色、语速）；同说不同人用 `(S1,S2)`
- **画外音**：中文写「以画外音说（唇形完全闭合）」；英文用官方句式 `says in an off-screen voiceover … while their lips remain completely closed`
- 画面里真实可见的文字（招牌、字条）用英文双引号原样引用，不翻译

## 声音字段名

三层怎么分见 `shot-writing.md`。落到 H3 的字段：台词、歌声、剧内音乐 → `integrated_multimodal_description` 的镜头行；环境与动作声 → `overall_soundscape`；配乐 → `non_diegetic_music`（没有写 `N/A`，中文模式写「无」）。

## 关键帧在 H3 里怎么引用

主分镜图（f1）钉 0.00 秒，是这一段世界观的完全参照；每个 `[Shot k]` 先写 `<Picture k>` 锚定这一切的构图与人物状态，再写动作展开。动作能不能做完、人物此刻在哪要和图一致，见 `shot-writing.md`。


## 上游参考文件：references/report-style.md

# storyboard-report.html 设计约定

与另外四份报告同一套视觉语言。改样式前先读这份，别凭感觉发挥。

## 基调

- 冷灰印张 + 铁锈红印记：`--paper:#eceded` `--panel:#f5f6f5` `--seal:#8a3324` `--seal-2:#c56a4e` `--ok:#3d6b4f`。配色跑过可视化验证器，别私自换色
- 页宽 1600，衬线标题 + 无衬线正文，零外部依赖，离线双击能开
- 模型产出的每一个字都过 `esc()`；内嵌 JSON 的 `<` 转 `<` 防 `</script` 截断

## 区块顺序

KPI 带 → 01 镜头节奏带 → 02 分集分镜表 → 03 生成批次单 → 04 配音对齐单 → 05 质量门。

## 分镜节奏带（招牌图）

- 每集一行：`E01 | 色带 | 合计`。色带按**生成段**分组（`.rseg` 粗分隔 = 段边界 = 一次生成），组内每个分镜一片，**片宽 = 分镜时长 ÷ 全集时长**，颜色 = 铁锈红按景别透明度分档（大远景 0.25 → 大特写 1.0）——深浅相间、长短相间就是好节奏，一眼可读
- 片是 `<a href="#seg-段号">`，点击跳到段卡；悬停 title 带段号#切序/秒数/景别/运镜

## 分集分镜表

- 每集一个块，**段卡**两列网格（`repeat(2,minmax(0,1fr))`，窄屏降档）；段卡区默认最多 760px 截断 + 渐隐 + 「展开全部段 / 收起」开关，加载后不超高的集自动放开并移除按钮
- 段卡：段头（段号 + 总秒·切数徽章 + 场景/光照 chips + 节拍认领范围）→ **主分镜图**按顶层 `aspectRatio` 排版（默认 16:9，竖屏剧 9:16；竖屏主图收窄居中，批次卡的场景设定图始终 16:9；旧数据的 `_meta.orientation` 与 frame 末尾标签只作兼容）（`<段号>/f1.png`，缺图显示「主分镜图 · #1 未生成」+ 提示词占位——**不猜、不骗**）→ **子分镜条**（`.subs` 四列缩略格，f2 起逐格，缺图小占位。类名是 `subf`——`sub` 会撞页眉的 `.sub`，踩过）→ **五五分栏**（`.duo`，`repeat(2,minmax(0,1fr))`）：左列分镜行（#序号、`0.00s 起 · 3s`、景别·运镜、人物道具 chips、画面摘要**从剧本认领的节拍自动带出**、悬停出现分镜图提示词复制），右列**提示词面板**——两个页签并列：H3（`h3Prompt` 原样）与 Seedance（程序现拼），默认 H3，复制键读当前激活的页签，列表超高自带细滚动条。分镜行在切头下方多一行构图量化字段（`.scomp`，焦距 · 机位 · 构图 · 视线 · 焦点 · 稳定性）；段卡在分镜图下方显示走位（`.seg-block`）
- `imageExists` 由 CLI 注入（render 时检查工作目录），renderHtml 本体不碰文件系统——可测性

## 生成批次单

- 同场景 + 同光照一批，两列卡片；有 `--art` 且在 `--images` 指定的目录（默认 `./images`）里找到场景设定图就嵌图（点击放大）
- 批次卡：编号 + 场景/光照 chips + 段号 chips（可点跳转）+ 一句「需要：谁的角色设定图 · 哪些道具」

## 配音对齐单

- 一张表：段号#切序（可点）/ 说话人 / 台词（衬线）/ 台词秒数——TTS 音频对到哪一段的第几切，全部自动汇总

## 质量门与交互

- 页眉徽章 + 病灶横幅 + 文末清单，对账门缺上游时「跳过（视为通过）」小字明说
- lightbox 点图放大（首帧图 + 批次场景图共用），Esc 关闭
- 复制按钮 `.copy[data-copy]` 事件委托；导出 JSON 内嵌 Blob 下载，`revokeObjectURL` 延迟 10 秒
- `@media print`：截断全展开、按钮隐藏、镜头卡双列、白底；`prefers-reduced-motion` 关动效


## 上游参考文件：references/schema.md

# storyboard.json 结构

三层：**集 → 段（segment）→ 分镜（cut）**。

- **段** = 一次视频生成调用，总时长 ≤ `maxSegmentSeconds`（默认 15 秒），不跨场次——换景必开新段
- **分镜** = 段内的一次剪切，`minCutSeconds`–`maxCutSeconds`（默认 2–5 秒），各自认领剧本节拍、带景别运镜和一张分镜图
- **分镜图** = 每个分镜一张关键帧：第 1 切的是**主分镜图**（钉在 0.00 秒），其余是**子分镜图**（各钉在自己的切点时刻）。**每段一个文件夹**：`<段号>/f<切序>.png` + `prompt.md`（export 生成，内容就是 h3Prompt）

```json
{
  "source": "渡口",
  "aspectRatio": "16:9",
  "promptLang": "zh",
  "params": { "maxSegmentSeconds": 15, "minCutSeconds": 2, "maxCutSeconds": 5, "maxOnScreen": 3, "tolerance": 0.15 },
  "episodes": [ { "ep": 1, "segments": [ ... ] } ]
}
```

`aspectRatio` 是分镜与下游出图共同遵守的正式画幅合同，只接受 `"16:9"` 或 `"9:16"`；可省略，默认 `"16:9"`。报告的主分镜图与子分镜条按它排版，下游生成的每张分镜图也必须使用同一画幅。旧数据里的 `_meta.orientation` 和 `frame` 末尾画幅标签只作兼容，不要在新数据里继续写。

`promptLang` 可省略（**默认 `en`——官方规范口径**）：整条英文，台词在 `<d>[Chinese]` 里保留原文。设成 `zh` 可切整条中文（对齐指令、字段名、镜头标记都有中文版）——偏离官方推荐的备选项。**禁角色名不跟着语言变**：两种模式的 H3 正文都用通用身份。

**Seedance 视频提示词不存在 JSON 里**：它由程序从 `shot`、构图量化字段、`blocking`、`soundscape`、`music` 和剧本台词现拼（结构见 `references/seedance-prompt.md`），报告和 `export --protocol seedance` 都用同一个拼法。

## segment（段）

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | string | 段号 `E01-01`：集号 + 两位序号，**按顺序连号**。它就是素材文件名（`E01-01.mp4` / `E01-01-f1.png`） |
| `sceneIndex` | int | 这一段在剧本该集的第几场（1 起）。段内全部分镜同场 |
| `cuts` | cut[] | 段内分镜，按时间顺序。段总秒数 = 分镜秒数之和，**不单独存**——少一处会漂的冗余 |
| `h3Prompt` | string | **一段一条 H3 视频提示词**，正文语言跟 `promptLang`（默认中文），结构见 `references/h3-prompt.md` |
| `blocking` | string | **人物关系与构图逻辑**：开场那一瞬谁在画面左、谁在右、面朝哪、相距多远（厘米或步数）。一段一份，各镜从它出发。纯参考图出片时这是唯一说清「人在哪」的地方。**必填**（`composition` 门） |
| `soundscape` | string | **Seedance 用的音景**（中文）：环境声、动作声、非语言人声，不复述台词。程序套上 `<>`，字段里别自己写 |
| `music` | string | **Seedance 用的配乐**（中文），写配器与速度。没有就省略这个字段。程序套上 `（）` |
| `note` | string | 备注，可选 |

## cut（分镜）

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `beats` | [int, int] | 认领该场第几拍到第几拍（含两端）。**每个节拍必须被恰好一个分镜认领**，按顺序、连续 |
| `seconds` | number | 分镜时长，2–5 秒——短剧的注意力节奏是硬门。认领节拍的台词秒数必须装得下 |
| `size` | enum | 景别：`extreme-wide` 大远景 / `wide` 全景 / `medium` 中景 / `close` 特写 / `extreme-close` 大特写 |
| `camera` | enum | 运镜，**直接用 H3 官方词表**（原样字符串）：`Static Shot` `Push In` `Pull Out` `Zoom In/Out` `Pan Left/Right` `Truck Left/Right` `Tilt Up/Down` `Pedestal Up/Down` `Arc Shot` `Tracking Shot` `Shake Slightly/Strongly` `POV` `Roll Clockwise/Counterclockwise` |
| `characters` | string[] | 画内人物（C 编号），必须 ⊆ 剧本该场人物；空镜给空数组。> `maxOnScreen` 时必须带 `note` |
| `props` | string[] | 画内道具（P 编号），必须 ⊆ 剧本该场道具。可省略 |
| `frame` | string | **分镜图提示词**（中文）：这一格的主体、位置状态、动作瞬间、光线与氛围。景别中文词必须在里面；**直呼角色名**（它指的是挂上去的设定图） |
| `shot` | string | **镜头正文**（中文）：这几秒发生什么——运镜或切换方式 → 主体动作与表情 → 位置或空间变化，写法见 `shot-writing.md`。**用通用身份，不写角色名**；不写秒数、镜头编号、图片引用、台词和 `{}` `<>` `（）`——这些由程序加。Seedance 提示词的「画面：」行就是它 |
| `lens` | string | 焦距 + 景深：`50mm 标准，中浅景深` / `85mm 长焦，极浅景深`。这六个构图字段**每镜必填**（`composition` 门） |
| `cameraPosition` | string | 机位：对着谁 + 什么角度，`李四 + 平视正面` / `双人 + 俯视 30°` |
| `composition` | string | 构图法：`三分法` / `中心构图` / `对角线` / `对称` |
| `eyeline` | string | 视线落点：`对方面部` / `手中衬衫` / `闭眼` |
| `focus` | string | 焦点锁定什么：`锁定李四上半身` |
| `stability` | enum | `stable` 稳定 / `slight-shake` 微晃 / `handheld` 手持 |
| `sfx` | string | 这一镜自己的音效，段级音景之外，可选 |
| `lighting` | string | 这一镜特有的光影，场景级之外，可选 |
| `recipe` | string | 镜头配方卡 id，可选。挂了 `--shots <卡片目录>` 才查（`shot-recipe` 门）。**cut 级不是 segment 级**——一段可以跨多种配方；**多格配方靠连续同 id 的分镜表达**，不是数组 |
| `note` | string | 备注，可选 |

`recipe` 是**可选挂载**：不给 `--shots` 就整门跳过。给了就查三条——id 在卡库里、卡片的每条 `must_phrases` 出现在该切的 `frame` 里（两边小写化后 `includes`）、卡片 `cuts` 下限 ≥ 2 时连续同 id 的分镜数不得低于该下限。卡片的**建议景别与运镜不设门**，只在报告里提示偏离：配方是语汇不是法条。

## h3Prompt 的结构（三道门盯着，两处逐字对账）

写法见 `references/h3-prompt.md`（官方方法论的内化版，本 skill 自包含不依赖外部 skill）。骨架：

```text
How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from Shot 2) aligns with the 3.00-second mark of the target video; ….

integrated_multimodal_description:
[Shot 1] …（首格锚定 → 动作 → 运镜 → 对白；不写画风句）
[Shot 2] At 00:03.000, the camera cuts to …（每个镜头独立一行，切点时刻开头）

overall_soundscape: …（环境声与动作声，1–4 句）

non_diegetic_music: …（1–3 句，没有就 N/A）
```

确定性检查的五条：

1. **首行对齐指令整行由分镜结构按 `promptLang` 推导**（`h3AlignmentLine`）：多分镜的段把每张分镜图钉在自己的切点秒数上；单分镜的段用固定句式。validate **逐字对账**——分镜秒数一改，旧指令立刻对不上
2. 三个字段名齐全且按序；描述正文有 `[Shot 1]`
3. **每个 `[Shot k]`（k ≥ 2）必须带切点时刻 `At 00:0X.XXX,`，且等于前面分镜秒数的累计**——节奏写在纸上就必须和提示词一致
4. 认领节拍的每句台词**逐字**进 `<d>[Chinese] …</d>`；说话人身份音色语气用英文写在 `<d>` 外；画外音用 `says in an off-screen voiceover` 并注明唇形闭合
5. `<d>` 块之外的正文语言与 `promptLang` 一致（中文写成英文、英文混进中文都拦）；两种模式都禁角色名（官方规范，不跟着语言变）；每个分镜的运镜词（中文用词表中文词如「推」「固定」，英文用官方词）必须出现在**自己的 [Shot k] 段落**里

## 时长约束链

台词秒数（按剧本语速折算）≤ 分镜 `seconds` ≤ 5 秒；段 Σ分镜 ≤ 15 秒；集 Σ段 落在剧本 `targetSeconds` ±15%。全部由 validate 逐级对账。


## 上游参考文件：references/seedance-prompt.md

# Seedance 视频提示词 · 写法规范（内化版）

方法论学自火山引擎《Doubao Seedance 2.0 系列提示词指南》，**内化成本 skill 自带文档，不依赖外部页面**。**正文内容怎么写见 `shot-writing.md`**（一切一个运镜、动作要做得完、台词逐字、声音分层、不写画风），本文只讲 Seedance 特有的语法、符号和禁忌。

跟 H3 的差别不是措辞偏好，是协议：H3 靠正文把参考图钉到秒数上；Seedance 是一个「全模态导演」，把输入拆成空间层（画面里有什么）和时间层（怎么随时间变化），**时间层用镜头顺序表达，不用秒数**。

## 语言：整条中文

官方示例全部是中文，台词、音效、音乐的符号约定也是按中文设计的。整条正文写中文，运镜词用 `schema.md` 词表的中文词。**台词语言要统一，避免中英混用**（专有名词除外）。

## 官方进阶公式

> 精准主体 + 动作细节 + 场景环境 + 光影色调 + 镜头运镜 + 视觉风格 + 画质 + 约束条件

在本管线里各项的归属：

| 公式项 | 落在哪 |
| --- | --- |
| 精准主体、动作细节、场景环境、镜头运镜 | **每一切的正文**（本文管这个） |
| 光影色调 | 每一切的正文里写光线方向与氛围，**不写色调名**——色调属于画风层 |
| 视觉风格、画质 | **画风层**，由调用方在提交时附加，正文不写 |
| 约束条件 | **全局约束**，程序拼在末尾：调用方用 `--constraints <文件>` 给（一行一条），程序再补上「无字幕」和多人同框的「禁双胞胎」 |

## 时间层：镜头顺序，不写秒数

官方原话：「模型对精确时间（如 0–3 秒）的支持不稳定，强行限制时长可能导致生成结果异常」，「不强制限制每段时长，优先让模型根据剧情自然生成节奏」。

所以正文里：

- **不写** `0–3 秒`、`第 3 秒`、`00:03.000` 这类时间——总时长由接口参数控制，节奏交给模型
- **不写** `【镜头1】` 这类标题——程序按切的顺序加，写了会重复
- **不写** `@图片N`、`<Picture k>`、`[Shot k]`——参考图编号由程序按真实附件顺序加
- 每一切只写这几秒发生什么：**运镜或切换方式 → 主体动作与表情 → 位置或空间变化**。构图不靠形容词，靠 `schema.md` 的量化字段（焦距 / 机位 / 构图 / 视线落点 / 焦点 / 稳定性）；声音归声景/配乐字段

## 你写哪几个字段

| 提示词里的位置 | 字段 |
| --- | --- |
| 「画面：」行 | 每切的 `shot`（中文，通用身份） |
| 【人物关系与构图逻辑】 | 每段的 `blocking` |
| 焦距 / 机位 / 构图 / 视线落点 / 焦点 / 稳定性 | 每切的 `lens` / `cameraPosition` / `composition` / `eyeline` / `focus` / `stability` |
| 音效行、光影行 | 每切可选的 `sfx` / `lighting` |
| `<音景>` / `（配乐）` | 每段的 `soundscape` / `music`（不带符号，程序套） |
| 运镜、景别 | 每切的 `camera` / `size` 枚举，程序转成中文词 |
| 台词 `{}` | 不用写——程序从剧本认领的节拍逐字取 |

`render --html` 的提示词面板有 Seedance 页签，`export --protocol seedance` 出投产包（每段 `seedance.md` + 附件，根部 `seedance-manifest.json`）。

## 程序拼出来的形状（示意，你不用写）

一段一份结构化镜头表。参考图先声明，再是段级走位，再逐镜按固定字段展开，末尾是编号约束：

```
@[图片1] = 正厅
@[图片2] = 张三
@[图片3] = 李四

【人物关系与构图逻辑】
张三坐于榻沿，李四立于榻前约两步，两人面对面。张三在画面左侧，李四在右侧。

【镜头1】
焦距：50mm 标准，中浅景深
机位：双人 + 平视正面
构图：三分法
运镜：缓慢推镜
景别：中景
画面：一名年轻书生猛地从榻上坐起，双肩后缩；一名铁灰袍中年男子举刀立于榻前。
台词：{}
视线落点：对方手中的刀
焦点：锁定年轻书生上半身
稳定性：稳定
音效：被褥摩擦声

【镜头2】
焦距：85mm 长焦，极浅景深
机位：中年男子 + 平视正面
构图：中心构图
运镜：固定镜头
景别：近景
画面：中年男子举刀不动，下颌绷紧。
台词：{逆子！连状元都敢买，你要江家满门陪你掉脑袋？}
视线落点：对方面部
焦点：锁定中年男子面部
稳定性：稳定

<被褥摩擦声、压抑的呼吸声，刀刃细微的金属颤音>
（低沉鼓点与克制的弓弦持续音）

视觉风格：<画风层>

【约束】
1. <video.seedance.prompt 逐句拆成编号>
```

每一行只在有内容时出现：没填 `sfx` 就没有「音效：」行，没有台词写 `台词：{}`。`画面：` 后面括号里的 `（构图参考 @图片N）` 只在这一镜有分镜图时出现；纯参考图出片时没有它，构图全靠上面那几行字段——这正是它们存在的原因。

## 符号规范（官方规定，程序与门都按这个查）

| 信息类型 | 符号 | 例 |
| --- | --- | --- |
| 台词 | `{}` | 舍友笑着问 {考得怎么样呀，过了吗} |
| 音效 | `<>` | `<远处传来狗叫声>` |
| 音乐 | `（）` | `（背景中播放着快节奏的摇滚乐）` |
| 字幕 | `【】` | **不用**——本管线不要字幕，全局约束里禁了 |

- **台词逐字进 `{}`**，一个标点都不动；说话人身份、语气、是否画外音写在 `{}` 外面（画外音写「以画外音说」）。不加 `<d>`、语言标签、`(S1)` 编号
- 小语种台词要标注语种：`用日语说道{こんにちは}`
- 音效与音乐由程序从声景/配乐字段套上符号，正文里不重复写

## 运镜

直接用标准术语（中景、特写、全景、缓慢推镜、平稳横移、固定镜头……）。**一个镜头只指定一种运镜**——官方原话「不要同时要求推拉摇移，会增加画面的不稳定性」。

## 动作（官方四条，已并入 `shot-writing.md`）

肢体细化 + 程度量化；优先低缓连续小动作；补充动作过渡衔接；情绪具象外化。这些跟协议无关，H3 同样适用，所以住在共同层。

## 参考图与主体

- 分镜路径传的是**分镜图 + 上一段尾帧**，每张只承担程序在「素材职责」里指定的用途
- **不用三视图 / 多视图当人物参考**——官方明说会被识别成多个主体，加剧 ID 漂移和「双胞胎」。人物参考用大头照 + 全身照，本管线出的分镜图本来就是单视角
- 素材总数建议 4–5 个，**不要用满上限**，多了模型分不清优先级
- 越需要精准参考的素材越靠前
- 多人同框时全局约束里禁双胞胎：「视频全程禁止出现外形、着装、配饰完全一致的人物」

## 已知坑（来自官方常见问题）

- **风格漂移**：参考图写实而没写风格词，输出会漂成真人写实。所以画风层必须附加，即便是「写实」也要写明
- **字幕**：无法 100% 避免，只能降低概率——约束词「保持无字幕」「避免生成任何文字或字幕」；横屏出字幕的概率明显低于竖屏
- **中文发音**：多音字、生僻字易读错，台词里可换同音常用字（「螭龙山」→「吃龙山」）
- **片尾噪音**：带旁白的视频片尾可能有截断杂音，后期做淡出


## 上游参考文件：references/shot-writing.md

# 镜头正文 · 写法规范（协议无关）

每一切的正文写的是**这几秒发生了什么**。它跟视频服务无关：同一段正文，发给 MiniMax H3 就套 `h3-prompt.md` 的语法，发给 Seedance 就套 `seedance-prompt.md` 的语法。**协议语法归那两份，这一份只管内容。** 两份协议规范都以本文为前提，不再各自复述。

## 每一切只有一个主运镜

从 `schema.md` 的 camera 词表里选一个，写进这一切自己的正文里，写成自然的动作句（「镜头小幅缓推向掐白的指节」），可加幅度（小幅/大幅）与速度（缓/快）。**一切一个运镜，不叠加**——推完再摇、边跟边环绕，模型只会挑一个做，还未必是你要的那个。

## 动作要能在这几秒内做完

这一切有几秒，动作就只能是几秒能做完的事。**遵守 novel-script 的常见动作原则**：挑担上船、搭手卸担、抬头看向岸边这类模型见过千万次的动作；精确的物理交互、微表情、手指的细小动作不要写——写了也不会被画对，只会挤掉真正要演的那一下。

**动作怎么写**（学自 Seedance 官方指南，对 H3 同样成立）：

- **肢体细化 + 程度量化**：具体到手、腿、头、肩背，并带幅度与速度——「缓慢抬手」「快速转头」「用力蹬地」「微微低头」
- **优先低缓连续的小动作**：缓慢行走、轻轻抬手、顺势坐下；狂奔、大跳、剧烈翻滚这类高爆发动作尽量规避
- **写出前后动作的承接**：「借着转身惯性顺势抬手」「从停顿状态自然过渡到举手」，动作才连贯
- **情绪外化成身体细节**，不写「很悲伤」「非常愤怒」：悲伤是低头、肩膀微颤、手指攥紧衣角；紧张是频繁看表、手指敲桌、眼神闪躲；愤怒是双拳紧握、下颌绷紧、胸口起伏

## 人物此刻在哪，要和分镜图一致

正文里人物的**位置状态**（已上船 / 还在岸上 / 在舱内）必须和这一切的分镜图一致。图与文对不上时模型听图的，动作就乱。分镜图钉的是这一切开始的那一瞬，正文从那一瞬往后写。

## 台词逐字保留，身份写在台词外面

认领的台词**一个标点都不许动**，逐字进正文。说话人的身份、年龄段、音色、语气、是否画外音写在台词**外面**，不塞进台词里。怎么标记台词（`<d>` 标签还是中文引号）由协议规范决定，这里只管「原文不许变」。

## 不写角色姓名，用通用身份

正文里写「一名铁灰袍中年男子抬头看向门口」，不写「张三抬头看向门口」。

**这是视频服务自己的规范，不是我们的偏好**：MiniMax H3 和 Seedance 的官方提示词规范都要求
用通用身份指代人物。姓名只许出现在台词原文里（怎么包住由协议规范决定），台词逐字保留，
里面的称呼是剧本的事。

注意跟**分镜图提示词**区分开：那一侧恰好相反，要直呼其名——分镜图是带着角色设定图一起生成的，
名字在那里指的是挂上去的那张参考图。两侧的规矩不一样，因为两侧的规范不是同一个人定的。

## 构图要量化，不能只写景别

分镜图一直在悄悄替正文干一件事：说清**多近、多满、谁在哪、眼睛看哪**。纯参考图出片时没有那张图，
这些信息要么写成字，要么就地消失——实测消失的正是它们：景别偏远、动作偏小、人物摆位随意。

所以每一镜除了正文，还要填这几个字段（`schema.md`）：

- **焦距 + 景深**（`lens`）：`50mm 标准，中浅景深`、`85mm 长焦，极浅景深`。焦距决定"多近"，景深决定"背景虚不虚"
- **机位**（`cameraPosition`）：对着谁 + 什么角度。`李四 + 平视正面`、`双人 + 俯视 30°`
- **构图**（`composition`）：三分法 / 中心构图 / 对角线 / 对称——一镜一个
- **视线落点**（`eyeline`）：对方面部 / 手中之物 / 闭眼。视线是表演的一半
- **焦点**（`focus`）：锁定什么。跟视线落点常常不同：眼睛看对方，焦点在手里的刀
- **稳定性**（`stability`）：稳定 / 微晃 / 手持。它跟运镜是两件事——固定机位也可以微晃

段级再加一条**人物关系与构图逻辑**（`blocking`）：开场那一瞬谁在画面左、谁在右、面朝哪、
相距多远（用厘米或步数）。它是整段的空间地基，各镜从它出发；只写一次。

正文（`frame` / 镜头正文）照旧写此刻的动作与状态，**不再靠形容词承担构图**——
「近景」「特写」这类词留给 `size`，「多近」交给 `lens`。

## 参考图只锁身份，不锁构图

人物、场景、道具的参考图用来锁定**身份、脸型、服装、场景结构、道具造型**。正文不要照搬参考图的构图、排版、视角——这一切的构图由这一切的分镜图和正文决定。怎么在正文里引用参考图（`<Picture k>` 还是 `@图片N`，还是由程序加）由协议规范决定。

## 声音分三层，各归各

- **台词、歌声、剧内音乐**（角色听得见的）→ 写在镜头正文里
- **环境声、动作声、非语言人声**（喘气、脚步、铜铃）→ 声景字段，不复述台词
- **配乐**（角色听不见、只有观众听得见）→ 配乐字段，写配器与速度；没有就按协议规范写「无」

**声景也是动作指令**：画面动作改了，声景必须一起改。声景里写「铜铃在撞击时炸响」，视频就真会把撞击演出来。

## 不写的东西

- **不新增剧本没有的**人物、道具、动作、对白、画面上的可见文字。分镜是资产合成，不是凭空画。
- **不写画风**。「电影感」「冷灰绿色调」「半写实」这类是渲染层的事，由调用方在出图/出片时统一附加；写进正文只会跟当时选的画风打架。
- **不写朝代之外的年代词**。「古代」「古装」不是画面；服制、器物、建筑形制才是，而这些已经在设定图里定了。


## 上游参考文件：references/storyboard-pass.md

# 切镜：一集怎么分段、怎么切

一次任务切一集。你拿到 seedScenes 工作底稿（每场的节拍清单：编号、动作/台词、每拍秒数、说话人）、场景卡、角色卡。产出：把这一集的 `segments` 从空切满，然后删掉 `seedScenes`。

## 先分段，再切镜

1. **段 = 一次生成调用**，≤ 15 秒，不跨场次。先把每场的节拍按剧情单元分组（一次交锋、一次进场、一次收尾），每组 9–15 秒就是一段。
2. **段内切分镜**，每切 2–5 秒（硬门），围着 3 秒打。一段通常 3–5 切。
3. **每切一张分镜图**：第 1 切的是主分镜图（钉 0.00 秒），其余子分镜图钉在各自切点。生成时全套喂给 H3，段内每一格的构图都由图控制，不靠文字赌。

## 硬规则

1. **认领是地基。** 每个分镜声明 `beats:[起,止]`，全场连续区间、不重不漏。切完在心里过一遍：每场第 1 拍到最后一拍都有主吗？
2. **秒数是下单不是估算。** 分镜秒数直接决定切点时刻和对齐指令——改秒数必须同步改 `h3Prompt`，validate 逐字对账，改一边必被拦。
3. **台词装得下。** 认领节拍的台词秒数 ≤ 分镜秒数。4.4 秒的台词就给 5 秒的切。
4. **景别短语进分镜图提示词，运镜词进这一切自己的镜头正文里。** 一切一个运镜，写成自然的动作句。**用哪种语言的运镜词，跟着这份分镜的 `promptLang` 走**：英文模式用官方英文词（Push In / Pan Left / Tracking Shot…，`a slow push in toward…`），中文模式用 `schema.md` 词表的中文词（推 / 摇 / 跟拍…，「镜头小幅缓推向掐白的指节」）。门按 `promptLang` 逐切对账，写错语言当场拦——别把一种协议的语言当成所有分镜的默认。
5. **分镜图提示词直呼角色名；视频正文一律用通用身份。** 两半的规矩相反，因为定规矩的不是同一个人：
   - **分镜图提示词（frame）写名字**（张三、王五）。它是唯一带着设定图一起生成的那张——场景图、角色设定图、道具图都挂在提示词上并按名字列出，名字因此是**指向某张参考图的地址**，不是省略了外貌描写。同框两个年轻男子时，通用身份说不清哪张脸配哪句动作。
   - **视频正文（`h3Prompt` 的镜头行、Seedance 的 `shot`）不写名字**，用通用身份（an old ferryman、一名铁灰袍中年男子）。**这是 MiniMax H3 和 Seedance 官方提示词规范的硬性要求**，不是我们能放宽的。姓名只许出现在台词原文里。
   角色设定图、场景图、道具图的提示词同样禁名字——那几张是**从文字长出来的**，没有参考图可指，名字在那里就是一个本该写外貌的空洞。
6. **构图量化进字段，段有走位。** 每镜填 `lens` / `cameraPosition` / `composition` / `eyeline` / `focus` / `stability`；每段填 `blocking`（开场谁在左谁在右、朝向、间距）。写法见 `shot-writing.md`「构图要量化」。这是替代分镜图的那部分信息：不出分镜图时它们就是构图的全部来源，出分镜图时它们让图和正文说的是同一个镜头。

## 导演运镜手感（不设门，但决定像不像专业分镜）

- **3 秒一切是短剧的呼吸。** 竖屏观众的注意力就这个粒度——切快了信息断，切慢了人走。节奏带上应该深浅相间、长短相间。
- **对话切正反打。** 问话给问话人的近景，答话切答话人的近景，来回跳；谁的台词信息量大，谁的脸给得近。同一段里解决，一次生成。
- **进场三件套，第一切给运动主体。** 每集第一切必须有主体运动（跟拍雾中奔跑，或固定机位里的人在动）——静物特写开场是死画面，留给第二落点。新空间随后再定场：运动主体 → 大远景定场 → 关键局部特写。观众三秒内知道谁在动、在哪、看什么。
- **关键动作独立成切。**「她一把按住箱盖」这种拍值得单独一格 2 秒的特写插入（insert）——它是节奏的重音。
- **反应镜头是免费的戏。** 一句重台词之后，切听者的脸 2–3 秒，不用写词。VO 盖空镜或特写，天然省口型。
- **动接动。** 上一切结尾的动势（手伸向箱子）接下一切开头的动势（手被按住），段内连贯性交给 H3，切点选在动作中间而不是动作完成后。
- **段的最后一切留钩。** 每段结尾的分镜要么是悬念的具象（口袋、铜扣、灯），要么是下一段的引子——段与段之间也是剪辑点。
- **运镜克制。** 固定镜头是默认；推给情绪、拉给收场、跟给移动。一段里超过两种运镜就该问自己是不是在炫技。

## 参考图纪律（分镜图质量的一半在这）

分镜图生成 = 提示词 + 参考图。切镜时就想好每格要挂哪些参考：

- 场景设定图（该段场景 + 光照状态）——必挂
- 画内每个角色的设定图——有几个挂几个
- 画内叙事道具的设定图——有就挂

提示词与参考图冲突时，模型听参考图的——所以提示词专心写构图、**此刻的位置状态**（已上船 / 在舱内 / 在桥头）和姿态，长相材质交给参考图。画面里出现的大资产（船、车、宅门）也要挂它自己的设定图，不挂就每帧长得不一样。

## 常见病

| 病 | 症状 | 治法 |
| --- | --- | --- |
| 舞台剧病 | 一段一切杵到底 | 对话切正反打，动作给插入特写 |
| 均匀病 | 每切都是 3 秒中景 | 深浅相间、长短相间才是节奏 |
| 秒数漂移 | 改了分镜秒数忘改提示词 | validate 会拦：对齐指令和切点时刻逐字对账 |
| 台词爆仓 | 4.4 秒的台词塞 3 秒的切 | 加秒或拆切 |
| 声景漏改 | 画面改成搭手卸担，环境音还写着铜铃撞击 | **声景也是动作指令**——剧本动作一改，描述、声景、中文对照三处一起改（踩过：视频真把撞击演出来了） |
| 特写失忆 | 大特写的道具和设定图长得不一样 | 挂道具设定图当参考，提示词提锚点特征 |
| 换景不换段 | 一段里从栈桥切进船舱 | 换景必开新段——一段一个环境锚 |
| 改切不读邻切 | 第 1 切改成岸路奔跑，第 2 切还写着栈桥才露出来，图却画在栈桥上 | 改一切连读前后切，分镜图和文字逐格对照——位置是连续状态 |


## 上游参考文件：references/test-fixtures/shot-recipes/hands-tell.md

---
id: hands-tell
name: 手部代言
name_en: Hands tell it
cuts: [1, 2]
sizes: [close, extreme-close]
cameras: [Static Shot, Push In]
must_phrases: [只拍手部, 不露脸]
---


## 上游参考文件：references/test-fixtures/shot-recipes/insert-beat.md

---
id: insert-beat
name: 插入重音
name_en: Insert beat
cuts: [1, 1]
sizes: [close, extreme-close]
cameras: [Static Shot, Push In]
must_phrases: [动作进行中, 孤立细节]
---


## 上游参考文件：references/test-fixtures/shot-recipes/ots-shot-reverse.md

---
id: ots-shot-reverse
name: 过肩正反打
name_en: Over-the-shoulder reverse
cuts: [2, 3]
sizes: [medium, close]
cameras: [Static Shot, Push In]
must_phrases: [over-the-shoulder, blurred foreground shoulder]
---


## 上游参考文件：references/test-fixtures/upstream/README.md

# 上游产物夹具

这几份 JSON 是上游 skill 样例的**拷贝**，只给 `scripts/selftest.mjs` 当输入使用，让本 skill 单独拷走也能跑自测。

- `渡口-art.json` ← `novel-art/examples/渡口-art.json`
- `渡口-cast.json` ← `novel-characters/examples/渡口-cast.json`
- `渡口-outline.json` ← `novel-outline/examples/渡口-outline.json`
- `渡口-script.json` ← `novel-script/examples/渡口-script.json`

- 它们不是本 skill 的样例，不要在文档里当样例引用
- 上游样例改了字段，这里不会自动跟上。需要时整份重新拷贝，再跑自测


## 上游参考文件：references/test-fixtures/upstream/渡口-art.json

{
  "source": "渡口",
  "scenes": [
    {
      "id": "S01",
      "name": "渡船船舱",
      "primary": true,
      "summary": "全剧的主舞台：一条老木船的敞篷客舱，六排坐板，篷布漏光。空间要小到人与人躲不开视线，又要有足够的前后景层次给正反打留位置。所有秘密都在这里被逼出来，舱体本身要像个沉默的审讯室。",
      "anchors": [
        {
          "name": "补丁船篷",
          "desc": "篷布右后角一块颜色更深的方形补丁，漏下一道光缝"
        },
        {
          "name": "磨白的坐板",
          "desc": "第二排坐板中段被四十年乘客磨出浅色包浆，木纹发亮"
        },
        {
          "name": "船头铜铃",
          "desc": "拳头大的旧铜铃挂在篷杆前端，绿锈斑驳，缆绳打着水手结"
        },
        {
          "name": "舱底积水线",
          "desc": "舱板接缝处一条深色水渍线，随戏可见微微反光"
        }
      ],
      "lighting": [
        {
          "state": "晨雾",
          "prompt": "dense white morning fog outside the canopy, soft diffuse light with no shadows, cool grey palette, visibility beyond the gunwale fading to white"
        },
        {
          "state": "雾散近岸",
          "prompt": "fog thinning to warm haze, low golden sunlight entering through the canopy seam, long soft shadows across the benches, mood lifting"
        }
      ],
      "image": {
        "prompt": "Interior of an old wooden ferry passenger cabin under a canvas canopy, Republican-era China, six worn bench rows, patched canopy corner leaking a seam of light, verdigris bronze bell at the bow, morning fog beyond the gunwale, empty scene with no people",
        "negativePrompt": "people, human figures, characters, crowds, silhouettes of people, plastic CG look, oversaturated colours, sterile showroom cleanliness, warped perspective, melted geometry, floating objects, text, watermark, signature",
        "sheet": "Environment reference sheet on ONE 16:9 landscape canvas, panels separated by thin hairline rules. MAIN ZONE, top-left, about 72% of the canvas width and 70% of its height: the master establishing view: wide shot of the old wooden ferry passenger cabin from the bow looking aft, six worn bench rows under the canvas canopy, dense white morning fog beyond the gunwale — the canonical look of this location. RIGHT COLUMN, full height along the right edge, stacked small panels: close-up detail studies of the patched canopy corner leaking a seam of light and the verdigris bronze bell with its rope knot. BOTTOM ROW, spanning beneath the main zone: close-up detail studies of the polished pale mid-section of the second bench, the dark waterline stain along the deck seam, worn wood grain and joinery of the bench legs. Every detail panel is a close-up crop of the SAME space shown in the master view — same geometry, same materials, same wear marks; nothing invented that is not present in the master view. Absolutely no people anywhere on the sheet. Weathered, lived-in materials: chipped paint, water stains, patina on metal, worn wood grain, dust in corners and light shafts; fabric and paper props show creases and age; nothing looks factory-new. Atmospheric depth with haze or volumetric light where the space allows",
        "tags": [
          "environment sheet",
          "weathered materials",
          "ferry cabin interior"
        ]
      },
      "usage": {
        "episodes": [
          1,
          2,
          3,
          4,
          5,
          6
        ],
        "beats": [
          "悬念钩",
          "身份揭破",
          "反转",
          "收束"
        ]
      }
    },
    {
      "id": "S02",
      "name": "渡口栈桥",
      "primary": true,
      "summary": "开场与收尾的门面景：一条探进雾里的旧木栈桥，岸端连着土坡，水端消失在白雾里。它承担「进入故事」和「离开故事」两个仪式性时刻，构图要有明确的纵深引导——栈桥就是一条通往未知的走廊。",
      "anchors": [
        {
          "name": "断裂的第七块桥板",
          "desc": "从岸边数第七块桥板断了一角，用麻绳捆着一截圆木补上"
        },
        {
          "name": "系缆石桩",
          "desc": "岸端一只矮石桩，缆绳勒出深槽，顶面被磨得发亮"
        },
        {
          "name": "挑灯木杆",
          "desc": "栈桥中段一根歪斜的木杆，铁钩上挂一盏熄着的纸灯笼"
        }
      ],
      "lighting": [
        {
          "state": "浓雾清晨",
          "prompt": "thick white fog swallowing the far end of the pier, flat shadowless light, wet plank surfaces with faint sheen, cold desaturated palette"
        }
      ],
      "image": {
        "prompt": "An old wooden ferry pier reaching into dense white fog, Republican-era southern China riverside, broken seventh plank patched with a rope-bound log, worn mooring stone, tilted lantern pole with an unlit paper lantern, wet planks, empty scene with no people",
        "negativePrompt": "people, human figures, characters, crowds, silhouettes of people, plastic CG look, oversaturated colours, sterile showroom cleanliness, warped perspective, melted geometry, floating objects, text, watermark, signature",
        "sheet": "Environment reference sheet on ONE 16:9 landscape canvas, panels separated by thin hairline rules. MAIN ZONE, top-left, about 72% of the canvas width and 70% of its height: the master establishing view: low wide shot from the bank end of the old wooden ferry pier, planks leading straight into white fog, tilted lantern pole midway — the canonical look of this location. RIGHT COLUMN, full height along the right edge, stacked small panels: close-up detail studies of the rope-bound log patching the broken seventh plank and the unlit paper lantern on its iron hook. BOTTOM ROW, spanning beneath the main zone: close-up detail studies of the grooved mooring stone worn shiny on top, wet plank surfaces with faint sheen, rope fibres and knots on the mooring line. Every detail panel is a close-up crop of the SAME space shown in the master view — same geometry, same materials, same wear marks; nothing invented that is not present in the master view. Absolutely no people anywhere on the sheet. Weathered, lived-in materials: chipped paint, water stains, patina on metal, worn wood grain, dust in corners and light shafts; fabric and paper props show creases and age; nothing looks factory-new. Atmospheric depth with haze or volumetric light where the space allows",
        "tags": [
          "environment sheet",
          "foggy riverside",
          "wooden pier"
        ]
      },
      "usage": {
        "episodes": [
          1,
          6
        ],
        "beats": [
          "悬念钩",
          "收束"
        ]
      }
    },
    {
      "id": "S03",
      "name": "对岸芦苇滩",
      "primary": false,
      "variantOf": "S02",
      "changes": "栈桥同一机位换背板：水端方向替换成大片芦苇荡前景，去掉挑灯木杆，雾更薄、色温更暖，桥板细节复用 S02 的资产",
      "summary": "第 5 集反转戏的远景背板：船过河心时隐约可见的对岸。它只需要「存在感」不需要细节——一片被雾泡软的芦苇剪影，暗示彼岸并不比此岸更可靠。作为 S02 的变体生成，省一套环境资产。",
      "anchors": [
        {
          "name": "芦苇浪线",
          "desc": "芦苇顶端在雾中连成一条起伏的灰线，是画面唯一的轮廓"
        },
        {
          "name": "半沉的旧船骨",
          "desc": "滩涂近水处露出一截朽烂的船肋骨，黑色，挂着水草"
        },
        {
          "name": "一线滩涂反光",
          "desc": "退潮泥滩在薄雾下泛一条冷光，分开水面与苇丛"
        }
      ],
      "lighting": [
        {
          "state": "薄雾午前",
          "prompt": "thin warm haze, diffuse pale gold light, reed silhouettes soft-edged, mudflat sheen catching the brightest value in frame"
        }
      ],
      "image": {
        "prompt": "A desolate reed marsh riverbank seen across the water, Republican-era southern China, soft grey band of reeds in thinning warm haze, rotten wooden boat ribs half-buried in the mudflat, cold glint on wet mud, empty scene with no people",
        "negativePrompt": "people, human figures, characters, crowds, silhouettes of people, plastic CG look, oversaturated colours, sterile showroom cleanliness, warped perspective, melted geometry, floating objects, text, watermark, signature",
        "sheet": "Environment reference sheet on ONE 16:9 landscape canvas, panels separated by thin hairline rules. MAIN ZONE, top-left, about 72% of the canvas width and 70% of its height: the master establishing view: the reed marsh bank seen across the water from mid-river, soft grey reed band in thinning warm haze, mudflat glint separating water and reeds — the canonical look of this location. RIGHT COLUMN, full height along the right edge, stacked small panels: close-up detail studies of the rotten boat rib skeleton draped with waterweed and the undulating reed skyline dissolving into haze. BOTTOM ROW, spanning beneath the main zone: close-up detail studies of the cold glint line on the wet mudflat, reed stems and seed heads at close range, dark silt texture with shallow tide pools. Every detail panel is a close-up crop of the SAME space shown in the master view — same geometry, same materials, same wear marks; nothing invented that is not present in the master view. Absolutely no people anywhere on the sheet. Weathered, lived-in materials: chipped paint, water stains, patina on metal, worn wood grain, dust in corners and light shafts; fabric and paper props show creases and age; nothing looks factory-new. Atmospheric depth with haze or volumetric light where the space allows",
        "tags": [
          "environment sheet",
          "reed marsh",
          "foggy river"
        ]
      },
      "usage": {
        "episodes": [
          5
        ],
        "beats": [
          "反转"
        ]
      }
    }
  ],
  "props": [
    {
      "id": "P01",
      "name": "旧皮箱",
      "scale": "手持级",
      "summary": "全剧最强的悬念道具：沈知微从第 1 集抱到第 6 集，谁碰翻谁的脸。观众要在六集里反复看到它的每个细节，最后开箱那一刻它就是主角——一致性崩了整部剧的底牌就穿帮。",
      "anchors": [
        {
          "name": "绿锈铜扣",
          "desc": "两只方形铜搭扣，绿锈从缝里渗出来，右边那只有一道新划痕"
        },
        {
          "name": "磨白的边角",
          "desc": "四个包角的牛皮磨得发白起毛，右下角最重"
        },
        {
          "name": "提手缠布",
          "desc": "皮质提手断过，用靛蓝土布缠了两圈，布头塞在内侧"
        }
      ],
      "states": [
        {
          "state": "合上",
          "prompt": "the suitcase closed and latched, resting upright, brass clasps fastened, worn leather surfaces catching soft light"
        },
        {
          "state": "打开",
          "prompt": "the suitcase lying open, lid at full angle, revealing a stack of folded petition papers and a small wooden memorial tablet inside, dark fabric lining creased"
        }
      ],
      "relatedScenes": [
        "S01"
      ],
      "carriedBy": [
        "沈知微"
      ],
      "image": {
        "prompt": "A weathered Republican-era Chinese leather suitcase at handheld scale, worn brown cowhide with whitened corners, two square verdigris brass clasps, broken handle wrapped in indigo cloth, isolated on a pure white background, no people, no hands",
        "negativePrompt": "people, human figures, characters, crowds, silhouettes of people, hands, fingers, plastic CG look, oversaturated colours, warped perspective, melted geometry, floating objects, text, watermark, signature",
        "sheet": "Prop reference sheet on ONE 16:9 landscape canvas on a pure white background, panels separated by thin hairline rules. MAIN ZONE, top-left, about 72% of the canvas width and 70% of its height: the suitcase closed, three-quarter hero view at handheld scale — the canonical look of this prop. RIGHT COLUMN, stacked small panels: close-up detail studies of the verdigris brass clasps with the fresh scratch and the whitened worn corner. BOTTOM ROW beneath the main zone: the suitcase in its open state showing petition papers and the memorial tablet inside, a straight-on side profile, and a close-up of the indigo cloth-wrapped handle. Every panel shows the SAME suitcase — same wear, same scratches, same proportions. Absolutely no people and no hands anywhere. Pure white background in every panel for clean cut-out. Weathered, lived-in materials: chipped paint, water stains, patina on metal, worn wood grain, dust in corners and light shafts; fabric and paper props show creases and age; nothing looks factory-new. Atmospheric depth with haze or volumetric light where the space allows",
        "tags": [
          "prop sheet",
          "leather suitcase",
          "white background"
        ]
      },
      "usage": {
        "episodes": [
          1,
          2,
          3,
          4,
          5,
          6
        ],
        "beats": [
          "悬念钩",
          "收束"
        ]
      }
    },
    {
      "id": "P02",
      "name": "县衙旧砚",
      "scale": "手持级",
      "summary": "第 3 集大爆点的实体：陆行远口袋里的「硬东西」。掏出来之前它是威胁，掏出来之后它是冤案的钥匙——砚底的县衙刻印是全剧最重要的一个特写镜头。",
      "anchors": [
        {
          "name": "砚底县衙刻印",
          "desc": "底面阴刻两行小字官印，笔画里积着旧墨"
        },
        {
          "name": "缺角",
          "desc": "右上角磕掉指甲盖大小一块，断面颜色更深"
        },
        {
          "name": "墨池月痕",
          "desc": "墨池边缘磨出一圈月牙形浅痕，用了几十年的证据"
        }
      ],
      "states": [
        {
          "state": "正面",
          "prompt": "the inkstone face up, moon-shaped wear ring around the ink pool visible, chipped corner facing camera"
        },
        {
          "state": "底面刻印",
          "prompt": "the inkstone flipped bottom up, two lines of carved official seal characters filled with dried ink, raking light making the carving legible"
        }
      ],
      "relatedScenes": [
        "S01"
      ],
      "carriedBy": [
        "陆行远"
      ],
      "image": {
        "prompt": "An old Chinese ink stone at handheld scale, dark grey duan stone with a chipped upper corner, moon-shaped wear ring around the ink pool, two lines of carved official seal characters on its underside, isolated on a pure white background, no people, no hands",
        "negativePrompt": "people, human figures, characters, crowds, silhouettes of people, hands, fingers, plastic CG look, oversaturated colours, warped perspective, melted geometry, floating objects, text, watermark, signature",
        "sheet": "Prop reference sheet on ONE 16:9 landscape canvas on a pure white background, panels separated by thin hairline rules. MAIN ZONE, top-left, about 72% of the canvas width and 70% of its height: the ink stone face up in three-quarter hero view at handheld scale — the canonical look of this prop. RIGHT COLUMN, stacked small panels: close-up detail studies of the chipped corner with its darker fracture face and the moon-shaped wear ring around the ink pool. BOTTOM ROW beneath the main zone: the inkstone flipped to show the carved official seal characters on the underside under raking light, a straight-on side profile showing its thickness, and a macro close-up of dried ink caught in the carved strokes. Every panel shows the SAME ink stone — same chip, same wear, same proportions. Absolutely no people and no hands anywhere. Pure white background in every panel for clean cut-out. Weathered, lived-in materials: chipped paint, water stains, patina on metal, worn wood grain, dust in corners and light shafts; fabric and paper props show creases and age; nothing looks factory-new. Atmospheric depth with haze or volumetric light where the space allows",
        "tags": [
          "prop sheet",
          "ink stone",
          "white background"
        ]
      },
      "usage": {
        "episodes": [
          3,
          4,
          6
        ],
        "beats": [
          "身份揭破"
        ]
      }
    }
  ]
}


## 上游参考文件：references/test-fixtures/upstream/渡口-cast.json

{
  "source": "渡口",
  "lang": "zh",
  "summary": "民国年间的清晨，一条河的渡口浓雾未散。摆渡四十年的老船夫照常开船，先后上船的是抱着旧皮箱、独自要过河北上县城的女学生沈知微，穿褪色军呢大衣、右手始终揣在口袋里的男人陆行远，以及挑着货担、嗓门能穿透雾气的货郎胡二爷。四个人同船过河，各自揣着没有说出口的来路与去处，雾越来越浓，船离岸时河面上什么都看不见。",
  "characters": [
    {
      "name": "沈知微",
      "aliases": [
        "姑娘"
      ],
      "importance": "protagonist",
      "oneLiner": "十九岁，抱着一只旧皮箱独自过河北上，把所有害怕都攥在发白的指节里。",
      "persona": {
        "gender": "女",
        "ageRange": "十九岁",
        "identity": "学生，独自北上县城的旅人",
        "appearance": "身形单薄，习惯性地往内缩。梳两条长辫，辫梢系着褪色的红绳。穿藏青色学生装，衣领洗得发白。怀里始终抱着一只旧皮箱，指节因为用力而发白。（推断）面容清秀，眼睛偏大，看人时带着戒备。",
        "personality": [
          "拘谨",
          "警觉",
          "倔强",
          "不善求助"
        ],
        "temperament": "说话很轻，尾音总往上挑，像是在向每个人确认什么——既是礼貌，也是不确定。全程低头看水面，极少与人对视。被问及去向时点头又摇头，是那种宁可含糊其辞也不愿把处境说出口的性格。",
        "motivation": "过河往北去县城。至于为什么必须一个人去、去了做什么，她始终没说。",
        "arc": "在这一段里是静止的——雾中的一船人里，她是唯一什么都没交代的那个。（推断）",
        "relationships": [
          {
            "name": "老周",
            "relation": "向他问路的渡客"
          },
          {
            "name": "胡二爷",
            "relation": "被他搭话关心的同船人"
          },
          {
            "name": "陆行远",
            "relation": "同船陌生人，彼此各看过对方一眼"
          }
        ],
        "evidence": [
          "她十九岁，梳着两条辫子，辫梢用褪色的红绳系着。",
          "她把一只旧皮箱抱在怀里，指节因为用力而发白。",
          "她说话很轻，尾音总往上挑一点，像是在向每个人确认什么。",
          "沈知微点了点头，又摇了摇头。"
        ]
      },
      "image": {
        "prompt": "A slender nineteen-year-old Chinese girl of the 1930s with shoulders drawn slightly inward, wearing a dark navy-blue student tunic with a plain white collar and a mid-calf skirt, holding a battered brown leather suitcase in one hand. oval face with soft rounded cheeks and a delicate jaw, large dark wary eyes with slightly heavy lower lids, straight fine eyebrows, small straight nose, thin lips held lightly closed, a quiet apprehensive expression; centre-parted black hair drawn back into two long braids tied at the tips with faded red string. Young skin with visible pores across the nose and cheeks, uneven tone, faint capillaries at the nostrils and ear rims, subtle subsurface scattering where light passes the ear edge; eyes with a wet specular highlight, moist lower lid, visible iris fibres and a soft limbal ring; eyelids and eyebrows slightly asymmetric — no two sides identical; individual flyaway hair strands breaking the silhouette at the hairline and along the braids. Cotton twill with a visible weave, softened and slightly shiny at the elbows and cuffs from wear, the skirt falling with real weight and self-shadowing inside the pleats; the leather suitcase scuffed to a paler tone at the corners with the grain still readable. Three-quarter view, waist-up, plain neutral background. Soft directional key light from the upper left with a cool fill, gentle falloff, ambient occlusion under the chin and in the folds; shallow depth of field with the face in sharpest focus. muted ink-blue and cold grey palette, 1930s Republican-era China, soft misty morning light, readable silhouette from every angle.",
        "promptLocal": "一九三〇年代的中国少女，十九岁，身形单薄、肩膀微微内收，穿藏青色学生装配素白衣领与及小腿的裙子，手里提着一只磨旧的棕色皮箱。鹅蛋脸颊线柔和，一双警觉的大眼睛，眼睑略厚，眉细而直，鼻梁小而挺，双唇轻抿，神情安静而不安；中分黑发梳成两条长辫，辫梢系褪色红绳。年轻皮肤，鼻翼与脸颊可见毛孔、肤色不匀，鼻翼与耳缘有细微毛细血管，耳廓边缘透光；眼睛有湿润高光、下眼睑水光、虹膜纤维与柔和虹膜环；眼睑和眉毛左右略不对称；发际线与辫子边缘有细碎碎发破开轮廓。棉斜纹布可见织纹，肘部与袖口因磨损而发亮，裙褶下垂有真实重量与自阴影；皮箱四角磨白、皮纹仍可辨。四分之三视角，半身，纯中性背景。左上方柔和主光配冷调补光，光线衰减自然，下巴下方与衣褶处有环境遮蔽；浅景深，面部最实。",
        "negativePrompt": "plastic or waxy skin, over-smoothed airbrushed complexion, poreless doll face, perfectly symmetrical face, dead flat eyes without specular highlight, helmet-like hair with no loose strands, flat untextured fabric with no weave or wear, stiff mannequin posing, extra fingers, malformed hands, text, watermark, signature, busy or patterned background, harsh cast shadows on the backdrop",
        "tags": [
          "character sheet",
          "muted ink-blue palette",
          "1930s china",
          "subsurface skin",
          "directional key light"
        ],
        "sheet": "Single character model sheet on ONE 16:9 landscape canvas (widescreen, width to height exactly 16:9). The canvas is divided into three zones by thin hairline rules. LEFT ZONE — a vertical column occupying about 34% of the canvas width, separated from the rest by a thin vertical rule: one bust portrait, head and shoulders, front-facing, centred, framed like an ID photograph. BOTH SHOULDERS ARE FULLY VISIBLE with clear space on either side; do not crop the shoulders at the sides, and do not fade, vignette or round off the bottom edge — the portrait ends in a clean straight horizontal cut just below the chest. The figure wears a dark navy-blue student tunic with a plain white collar, with the face rendered in full detail: oval face with soft rounded cheeks and a delicate jaw, large dark wary eyes with slightly heavy lower lids, straight fine eyebrows, small straight nose, thin lips held lightly closed, a quiet apprehensive expression; centre-parted black hair drawn back into two long braids tied at the tips with faded red string. Young skin with visible pores across the nose and cheeks, uneven tone, faint capillaries at the nostrils and ear rims, subtle subsurface scattering where light passes the ear edge; eyes with a wet specular highlight, moist lower lid, visible iris fibres and a soft limbal ring; eyelids and eyebrows slightly asymmetric — no two sides identical; individual flyaway hair strands breaking the silhouette at the hairline and along the braids. LIGHTING IN THE LEFT ZONE ONLY: a soft directional key light from the upper left with gentle falloff, subtle ambient occlusion under the chin, in the eye sockets and where the collar meets the neck, giving the head real volume. RIGHT-TOP ZONE — the upper part of the remaining 66%, separated from the zone beneath it by a thin horizontal rule: three FULL-BODY views of the SAME character standing side by side — front view, left side profile, and back view — aligned on one shared ground line. PROPORTIONS ARE CRITICAL: all three figures share exactly the same height, head-to-body ratio and costume details; anatomy must be correct and natural — correct limb lengths, correct head size relative to the body, feet planted on the ground line; no stretching, squashing or foreshortening to make a figure fit the space. Each figure is drawn head to toe with clear margin above the head and below the feet. Neutral relaxed standing posture, arms at the sides. The figure is a slender nineteen-year-old Chinese girl of the 1930s with shoulders drawn slightly inward, wearing a dark navy-blue student tunic with a plain white collar and a mid-calf skirt, holding a battered brown leather suitcase in one hand. Cotton twill with a visible weave, softened and slightly shiny at the elbows and cuffs from wear, the skirt falling with real weight and self-shadowing inside the pleats; the leather suitcase scuffed to a paler tone at the corners with the grain still readable. The faces on all three full-body views are fully drawn and must match the bust portrait exactly — same features, same hairstyle, same expression. LIGHTING IN THE RIGHT ZONES: flat even orthographic lighting with no directional key and no cast shadows, so the figures stay measurable and cleanly cut out — only the left bust portrait is dramatically lit. RIGHT-BOTTOM ZONE — a detail strip beneath the three views, above which sits the thin horizontal rule: four to five small isolated close-up studies of the character's key details, evenly spaced in a row and clearly smaller than the full-body figures: the braid tip with its faded red string binding; the worn brass latch and scuffed corner of the leather suitcase; the plain white collar and its cloth knot fastening; one hand gripping the suitcase handle with whitened knuckles; the buckled Mary-Jane shoe and folded white sock. If these details do not fit comfortably in one row along the bottom, continue them in a narrow vertical column down the right-hand edge of the canvas — but NEVER shrink or distort the three full-body figures to make room; the detail studies give way, not the figures. Plain pure white background (#FFFFFF) throughout, suitable for clean cut-out. Balanced composition with generous, even white margins; nothing crowded against an edge. muted ink-blue and cold grey palette, 1930s Republican-era China, soft misty morning light, readable silhouette from every angle."
      },
      "voice": {
        "timbre": "轻而带气声的年轻女声，胸腔支撑薄",
        "pitch": "中高",
        "pace": "偏慢，重要的词前会有一个小停顿",
        "accent": "标准官话，无明显地域色彩",
        "emotion": "试探、戒备，有所保留",
        "prompt": "19-year-old female, light breathy soprano, mid-to-high pitch, thin chest support, narrow dynamic range. Quiet volume, slightly hesitant pace, rising inflection at phrase ends. Standard Mandarin, no regional accent. Tentative and watchful.",
        "referenceHint": "像一个在陌生地方问路、又怕对方追问下去的人"
      }
    },
    {
      "name": "陆行远",
      "aliases": [
        "陆"
      ],
      "importance": "major",
      "oneLiner": "二十七八岁的男人，右手一路揣在大衣口袋里，隔着布也能看出握着什么硬东西。",
      "persona": {
        "gender": "男",
        "ageRange": "二十七八岁",
        "identity": "身份不明的旅人，举止像行伍出身",
        "appearance": "身形精瘦挺拔。脸很瘦，颧骨很高，右边眉骨上有一道两寸长的旧疤。穿一件洗得发灰的军呢大衣，肩上落着一层湿雾，领子拉起来遮住半张脸。（推断）短发，靴子磨损严重。",
        "personality": [
          "戒备",
          "果断",
          "沉默",
          "有威慑感"
        ],
        "temperament": "上船不扶任何人，一步跨过一尺宽的水面，靴底把船板踩得咚一声响。说话又快又干脆，像在下命令。整段航程站在船头一动不动，右手始终插在口袋里。看沈知微的两眼都很短，什么也没说——他在观察，但不参与。",
        "motivation": "要过河，而且要快。他口袋里那件硬东西的用途，文本没有交代。（推断）",
        "arc": "静止。唯一的松动是最后回头看了沈知微一眼——比第一次那一眼多了点什么。（推断）",
        "relationships": [
          {
            "name": "老周",
            "relation": "催他开船的乘客"
          },
          {
            "name": "沈知微",
            "relation": "同船陌生人，两次注意到她"
          },
          {
            "name": "胡二爷",
            "relation": "同船人，未有交流"
          }
        ],
        "evidence": [
          "穿一件洗得发灰的军呢大衣，肩上落了一层湿雾。",
          "他的脸很瘦，颧骨很高，右边眉骨上有一道两寸长的旧疤。",
          "他说话又快又干脆，像在下命令：\"开船。\"",
          "右手始终插在大衣口袋里，隔着布，能看出握着什么硬东西的形状。"
        ]
      },
      "image": {
        "prompt": "A lean, rigidly upright Chinese man in his late twenties, wearing a washed-out grey military wool greatcoat with the collar turned up, worn leather boots, right hand in the coat pocket. gaunt angular face, high sharp cheekbones, hollow cheeks, square set jaw, flat unblinking dark eyes under a heavy brow, a two-inch pale old scar cutting across the right brow ridge, straight thin mouth, hard guarded expression; short cropped black hair with high shaved sides. Weather-toughened skin with visible pores, uneven tone and a coarse shaved-stubble shadow along the jaw, faint capillaries at the nostrils; the brow scar sits slightly raised with paler, shinier tissue than the skin around it; eyes with a wet specular highlight, visible iris fibres, reddened inner corners; eyelids and brows noticeably asymmetric; short hair with individual flyaway hair strands breaking the crown silhouette. Heavy wool melton with a visible weave and nap and pilling at the cuffs, shine worn into the elbows and the seat of the coat, the skirt of the greatcoat hanging with real weight and deep self-shadowed folds; leather boots creased across the instep and polished dull at the toe. Three-quarter view, waist-up, plain neutral background. Soft directional key light from the upper left with a cool fill, gentle falloff, ambient occlusion under the chin and in the folds; shallow depth of field with the face in sharpest focus. muted ink-blue and cold grey palette, 1930s Republican-era China, soft misty morning light, readable silhouette from every angle.",
        "promptLocal": "二十七八岁的精瘦中国男子，身形挺拔僵直，穿洗得发灰的军呢大衣、领子竖起，皮靴磨损，右手插在大衣口袋里。脸颊消瘦、颧骨高而锋利，眼窝深，眼神平直冷硬，眉骨沉重，右眉骨横着一道两寸长的旧疤，嘴唇薄而直；短寸黑发，两侧推得很高。风吹日晒的粗糙皮肤，毛孔可见、肤色不匀，下颌有青色胡茬阴影，鼻翼有细微毛细血管；疤痕微微隆起，颜色比周围更淡也更亮；眼睛有湿润高光与虹膜纤维，眼角发红；眼睑与眉毛明显不对称；短发有单根发丝破开头顶轮廓。厚重羊毛呢可见绒面与袖口起球，肘部和下摆磨出光泽，大衣下摆垂坠有重量、褶皱深处有自阴影；皮靴脚背处有折痕，鞋头抛光已钝。四分之三视角，半身，纯中性背景。左上方柔和主光配冷调补光，下巴与衣褶处有环境遮蔽；浅景深，面部最实。",
        "negativePrompt": "plastic or waxy skin, over-smoothed airbrushed complexion, poreless doll face, perfectly symmetrical face, dead flat eyes without specular highlight, helmet-like hair with no loose strands, flat untextured fabric with no weave or wear, stiff mannequin posing, extra fingers, malformed hands, text, watermark, signature, busy or patterned background, harsh cast shadows on the backdrop",
        "tags": [
          "character sheet",
          "muted cold grey palette",
          "military greatcoat",
          "weathered skin",
          "wool nap texture"
        ],
        "sheet": "Single character model sheet on ONE 16:9 landscape canvas (widescreen, width to height exactly 16:9). The canvas is divided into three zones by thin hairline rules. LEFT ZONE — a vertical column occupying about 34% of the canvas width, separated from the rest by a thin vertical rule: one bust portrait, head and shoulders, front-facing, centred, framed like an ID photograph. BOTH SHOULDERS ARE FULLY VISIBLE with clear space on either side; do not crop the shoulders at the sides, and do not fade, vignette or round off the bottom edge — the portrait ends in a clean straight horizontal cut just below the chest. The figure wears a washed-out grey military wool greatcoat with the collar turned up, with the face rendered in full detail: gaunt angular face, high sharp cheekbones, hollow cheeks, square set jaw, flat unblinking dark eyes under a heavy brow, a two-inch pale old scar cutting across the right brow ridge, straight thin mouth, hard guarded expression; short cropped black hair with high shaved sides. Weather-toughened skin with visible pores, uneven tone and a coarse shaved-stubble shadow along the jaw, faint capillaries at the nostrils; the brow scar sits slightly raised with paler, shinier tissue than the skin around it; eyes with a wet specular highlight, visible iris fibres, reddened inner corners; eyelids and brows noticeably asymmetric; short hair with individual flyaway hair strands breaking the crown silhouette. LIGHTING IN THE LEFT ZONE ONLY: a soft directional key light from the upper left with gentle falloff, subtle ambient occlusion under the chin, in the eye sockets and where the collar meets the neck, giving the head real volume. RIGHT-TOP ZONE — the upper part of the remaining 66%, separated from the zone beneath it by a thin horizontal rule: three FULL-BODY views of the SAME character standing side by side — front view, left side profile, and back view — aligned on one shared ground line. PROPORTIONS ARE CRITICAL: all three figures share exactly the same height, head-to-body ratio and costume details; anatomy must be correct and natural — correct limb lengths, correct head size relative to the body, feet planted on the ground line; no stretching, squashing or foreshortening to make a figure fit the space. Each figure is drawn head to toe with clear margin above the head and below the feet. Neutral relaxed standing posture, arms at the sides. The figure is a lean, rigidly upright Chinese man in his late twenties, wearing a washed-out grey military wool greatcoat with the collar turned up, worn leather boots, right hand in the coat pocket. Heavy wool melton with a visible weave and nap and pilling at the cuffs, shine worn into the elbows and the seat of the coat, the skirt of the greatcoat hanging with real weight and deep self-shadowed folds; leather boots creased across the instep and polished dull at the toe. The faces on all three full-body views are fully drawn and must match the bust portrait exactly — same features, same hairstyle, same expression. LIGHTING IN THE RIGHT ZONES: flat even orthographic lighting with no directional key and no cast shadows, so the figures stay measurable and cleanly cut out — only the left bust portrait is dramatically lit. RIGHT-BOTTOM ZONE — a detail strip beneath the three views, above which sits the thin horizontal rule: four to five small isolated close-up studies of the character's key details, evenly spaced in a row and clearly smaller than the full-body figures: the two-inch scar across the right brow ridge in close-up; the greatcoat collar turned up, showing its lining and stitching; the double-breasted button row and worn buttonholes; the right hand inside the coat pocket, fabric strained over something hard; the scuffed leather boot with its buckle. If these details do not fit comfortably in one row along the bottom, continue them in a narrow vertical column down the right-hand edge of the canvas — but NEVER shrink or distort the three full-body figures to make room; the detail studies give way, not the figures. Plain pure white background (#FFFFFF) throughout, suitable for clean cut-out. Balanced composition with generous, even white margins; nothing crowded against an edge. muted ink-blue and cold grey palette, 1930s Republican-era China, soft misty morning light, readable silhouette from every angle."
      },
      "voice": {
        "timbre": "干涩、聚焦的男中音，共鸣窄，几乎没有暖度",
        "pitch": "中低",
        "pace": "快而短促，句子说完即止",
        "accent": "带北方腔的官话，咬字清脆",
        "emotion": "表面无波澜，底下绷着",
        "prompt": "Late-20s male, dry tight baritone, mid-low pitch, narrow resonant core, hard forward consonants. Low volume, fast clipped pace, abrupt full stops, minimal filler. Northern Mandarin, crisp. Controlled with held tension.",
        "referenceHint": "像一个习惯了下达指令、不需要对方回话的人"
      }
    },
    {
      "name": "老周",
      "aliases": [
        "老伯"
      ],
      "importance": "major",
      "oneLiner": "在这条河上摆了四十年渡的老船夫，一只眼睛是白的，一船人的来去他都看在另一只里。",
      "persona": {
        "gender": "男",
        "ageRange": "七十上下（推断）",
        "identity": "渡口船夫，在这条河上摆渡四十年",
        "appearance": "背驼得像一张拉满的弓。左眼被早年的风沙磨得只剩一层白翳。笑起来牙齿只剩几颗。（推断）面皮被风水侵成深褐色，沟壑纵横，手掌因常年握篙而粗厚变形。",
        "personality": [
          "沉默",
          "耐性",
          "老练",
          "不动声色"
        ],
        "temperament": "开口时嗓子里总像卡着半口没咽下去的江水，含混、发沉。被问路时不答话，只用篙子点了点对岸——四十年里同样的问题他听过太多遍。全程只笑过一次，是被胡二爷的浑话逗的。",
        "motivation": "把船开过去。雾再厚也照常开船，这是他四十年的日常。",
        "arc": "静止。他是这条河的一部分，不是被这一程改变的人。",
        "relationships": [
          {
            "name": "沈知微",
            "relation": "向他问路的年轻渡客"
          },
          {
            "name": "胡二爷",
            "relation": "相熟的老主顾，被他打趣"
          },
          {
            "name": "陆行远",
            "relation": "催他开船的乘客"
          }
        ],
        "evidence": [
          "他在这条河上摆了四十年渡，背驼得像一张拉满的弓，左眼被早年的风沙磨得只剩一层白翳。",
          "开口的时候，嗓子里总像卡着半口没咽下去的江水，含混、发沉。",
          "雾一厚，连自己的手都看不清。",
          "老周终于笑了一下，牙齿只剩下几颗。"
        ]
      },
      "image": {
        "prompt": "An elderly Chinese ferryman around seventy with a heavily hunched back, wearing a faded indigo padded jacket with frayed cuffs, rolled trousers and worn straw sandals, holding a long bamboo punting pole. deeply weathered face, sunken cheeks, prominent cheekbones, the left eye clouded a pale milky white while the right stays sharp, sparse grey stubble, a nearly toothless mouth caught in a faint weary smile; thin grey hair cropped close to a balding scalp. Old sun-damaged skin: age spots across the cheekbones and the backs of the hands, slack sagging under the jaw and eyes, visible pores and uneven pigmentation. Eyelids and brows are noticeably asymmetric. Wrinkles follow the expression muscles — nasolabial folds, crow’s feet fanning from the outer eye corners, horizontal forehead lines — never randomly scored. The clouded left eye is dulled and slightly sunken with a bluish-white film, while the right keeps a wet specular highlight and visible iris fibres. Sparse grey stubble with individual hairs; thin flyaway hair strands breaking the silhouette at the balding crown. Coarse hand-woven cotton with a visible weave, quilted and pilled, the indigo faded unevenly and rubbed pale at the shoulders and cuffs, patches sewn on in mismatched thread; the fabric hangs heavy and slack with deep self-shadowing in the folds; straw sandals frayed at the weave. Three-quarter view, waist-up, plain neutral background. Soft directional key light from the upper left with a cool fill, gentle falloff, ambient occlusion under the chin and in the folds; shallow depth of field with the face in sharpest focus. muted ink-blue and cold grey palette, 1930s Republican-era China, soft misty morning light, muted ink-blue and cold grey palette, 1930s Republican-era China, soft misty morning light, readable silhouette from every angle.",
        "promptLocal": "约七十岁的中国老船夫，背驼得厉害，穿褪色靛蓝棉袄、袖口磨破，裤脚挽起，脚踏磨旧草鞋，手握一根长竹篙。面皮饱经风霜，脸颊凹陷、颧骨突出，左眼蒙着一层灰白翳，右眼仍清亮，灰白胡茬稀疏，几乎无牙的嘴带着一丝疲惫的笑；灰发稀薄，贴着谢顶的头皮。老年日晒受损的皮肤：颧骨和手背有老年斑，下颌与眼下松弛，毛孔与色素沉着可见。皱纹顺着表情肌走——法令纹、外眼角放射的鱼尾纹、额头横纹，绝不是随机刻线。左眼浑浊发暗、略微凹陷、覆一层青白薄膜，右眼有湿润高光与虹膜纤维。胡茬根根分明；谢顶处有细碎飘发。粗糙手织棉，绗缝起球，靛蓝褪色不匀，肩部与袖口磨白，补丁用不同颜色的线缝上；布料垂坠沉重松垮，褶皱深处有自阴影；草鞋编织处已磨散。四分之三视角，半身，纯中性背景。左上方柔和主光配冷调补光，下巴与衣褶处有环境遮蔽；浅景深，面部最实。",
        "negativePrompt": "plastic or waxy skin, over-smoothed airbrushed complexion, poreless doll face, perfectly symmetrical face, dead flat eyes without specular highlight, helmet-like hair with no loose strands, flat untextured fabric with no weave or wear, stiff mannequin posing, extra fingers, malformed hands, text, watermark, signature, busy or patterned background, harsh cast shadows on the backdrop",
        "tags": [
          "character sheet",
          "muted earth palette",
          "aged skin",
          "expression-line wrinkles",
          "faded indigo cotton"
        ],
        "sheet": "Single character model sheet on ONE 16:9 landscape canvas (widescreen, width to height exactly 16:9). The canvas is divided into three zones by thin hairline rules. LEFT ZONE — a vertical column occupying about 34% of the canvas width, separated from the rest by a thin vertical rule: one bust portrait, head and shoulders, front-facing, centred, framed like an ID photograph. BOTH SHOULDERS ARE FULLY VISIBLE with clear space on either side; do not crop the shoulders at the sides, and do not fade, vignette or round off the bottom edge — the portrait ends in a clean straight horizontal cut just below the chest. The figure wears a faded indigo padded jacket with frayed cuffs, with the face rendered in full detail: deeply weathered face, sunken cheeks, prominent cheekbones, the left eye clouded a pale milky white while the right stays sharp, sparse grey stubble, a nearly toothless mouth caught in a faint weary smile; thin grey hair cropped close to a balding scalp. Old sun-damaged skin: age spots across the cheekbones and the backs of the hands, slack sagging under the jaw and eyes, visible pores and uneven pigmentation. Eyelids and brows are noticeably asymmetric. Wrinkles follow the expression muscles — nasolabial folds, crow’s feet fanning from the outer eye corners, horizontal forehead lines — never randomly scored. The clouded left eye is dulled and slightly sunken with a bluish-white film, while the right keeps a wet specular highlight and visible iris fibres. Sparse grey stubble with individual hairs; thin flyaway hair strands breaking the silhouette at the balding crown. LIGHTING IN THE LEFT ZONE ONLY: a soft directional key light from the upper left with gentle falloff, subtle ambient occlusion under the chin, in the eye sockets and where the collar meets the neck, giving the head real volume. RIGHT-TOP ZONE — the upper part of the remaining 66%, separated from the zone beneath it by a thin horizontal rule: three FULL-BODY views of the SAME character standing side by side — front view, left side profile, and back view — aligned on one shared ground line. PROPORTIONS ARE CRITICAL: all three figures share exactly the same height, head-to-body ratio and costume details; anatomy must be correct and natural — correct limb lengths, correct head size relative to the body, feet planted on the ground line; no stretching, squashing or foreshortening to make a figure fit the space. Each figure is drawn head to toe with clear margin above the head and below the feet. Neutral relaxed standing posture, arms at the sides. The figure is an elderly Chinese ferryman around seventy with a heavily hunched back, wearing a faded indigo padded jacket with frayed cuffs, rolled trousers and worn straw sandals, holding a long bamboo punting pole. Coarse hand-woven cotton with a visible weave, quilted and pilled, the indigo faded unevenly and rubbed pale at the shoulders and cuffs, patches sewn on in mismatched thread; the fabric hangs heavy and slack with deep self-shadowing in the folds; straw sandals frayed at the weave. The faces on all three full-body views are fully drawn and must match the bust portrait exactly — same features, same hairstyle, same expression. LIGHTING IN THE RIGHT ZONES: flat even orthographic lighting with no directional key and no cast shadows, so the figures stay measurable and cleanly cut out — only the left bust portrait is dramatically lit. RIGHT-BOTTOM ZONE — a detail strip beneath the three views, above which sits the thin horizontal rule: four to five small isolated close-up studies of the character's key details, evenly spaced in a row and clearly smaller than the full-body figures: the clouded left eye in close-up beside the clear right one; the gnarled hand gripping the bamboo pole; the patched elbow of the padded jacket with frayed cuff; the worn straw sandal on a bare weathered foot; the rolled trouser hem above the ankle. If these details do not fit comfortably in one row along the bottom, continue them in a narrow vertical column down the right-hand edge of the canvas — but NEVER shrink or distort the three full-body figures to make room; the detail studies give way, not the figures. Plain pure white background (#FFFFFF) throughout, suitable for clean cut-out. Balanced composition with generous, even white margins; nothing crowded against an edge. muted ink-blue and cold grey palette, 1930s Republican-era China, soft misty morning light, muted ink-blue and cold grey palette, 1930s Republican-era China, soft misty morning light, readable silhouette from every angle."
      },
      "voice": {
        "timbre": "沙哑低沉的男中低音，喉音重，带水汽感",
        "pitch": "低",
        "pace": "缓慢，字与字之间拖着气口",
        "accent": "南方水乡口音，尾音含混",
        "emotion": "疲惫而平静，几乎没有起伏",
        "prompt": "75-year-old male, gravelled husky bass-baritone, low pitch, thick chest resonance, blurred word endings. Low volume, slow pace, long breath pauses, minimal pitch variation. Southern riverside accent, worn-smooth consonants. Settled and weary.",
        "referenceHint": "像一个在同一个渡口喊了四十年\"开船\"、嗓子早就磨平的人"
      }
    },
    {
      "name": "胡二爷",
      "aliases": [
        "胡"
      ],
      "importance": "supporting",
      "oneLiner": "挑着两箱货、走一步响三声的胖货郎，一船人的沉默全靠他一个人填。",
      "persona": {
        "gender": "男",
        "ageRange": "四十来岁",
        "identity": "走街串巷的货郎",
        "appearance": "胖乎乎的，四十来岁。满头是汗，笑起来眼睛眯成两条缝。挑着两只货箱，箱角挂着一串小铜铃，走一步响三声。（推断）短褐布衣，袖子挽到肘部，腰间束带。",
        "personality": [
          "自来熟",
          "话密",
          "热心",
          "市井通达"
        ],
        "temperament": "嗓门亮得能穿透雾气，人还没到声音先到。上船后一路不停地说话——县城新开的绸缎庄、北边打仗的消息、他那个不成器的儿子。看似只是聒噪，却是全船唯一主动问沈知微\"你一个人去县城？\"的人，那一句\"这世道，一个人不好走\"落得比玩笑重。",
        "motivation": "赶上这班船，把货挑到对岸去卖。",
        "arc": "从纯粹的插科打诨，到最后那声叹息——他是船上唯一说破处境的人。（推断）",
        "relationships": [
          {
            "name": "老周",
            "relation": "相熟的老主顾，敢开他玩笑"
          },
          {
            "name": "沈知微",
            "relation": "主动搭话、表示关心的同船人"
          },
          {
            "name": "陆行远",
            "relation": "同船人，未有交流"
          }
        ],
        "evidence": [
          "他挑着两只货箱，箱角挂着一串小铜铃，走一步响三声。",
          "他满头是汗，笑起来眼睛眯成两条缝，嗓门亮得能穿透雾气",
          "老周，你这船开得比我娘子的脾气还急！",
          "胡二爷坐在货箱上，一路不停地说话",
          "一个人不好走。"
        ]
      },
      "image": {
        "prompt": "A plump Chinese travelling peddler in his mid-forties, round soft body on stout short legs, wearing a short russet cotton jacket with sleeves rolled to the elbow and a cloth waist sash, carrying a shoulder pole with two wooden crates hung with small brass bells. round full face with fat cheeks pushed up so the eyes crease into thin happy slits, broad flat nose, wide grinning mouth, double chin, sweat beading on a high balding forehead with thinning hair at the sides. Ruddy sun-exposed skin with visible pores, broken capillaries across the cheeks and nose, a sheen of sweat on the forehead catching the light; eyelids and brows slightly asymmetric; laugh lines fanning deep from the eye corners and around the mouth, following the expression muscles; eyes nearly closed by the raised cheeks, with a wet specular highlight in the visible sliver; thinning hair with individual flyaway hair strands breaking the silhouette at the temples. Coarse cotton with a visible weave, sweat-darkened at the collar and under the arms, shine worn into the shoulder where the carrying pole rests, rolled cuffs holding a permanent crease, the cloth hanging with real weight and self-shadowing in the folds; the wooden crates worn smooth and pale at the handled edges. Three-quarter view, waist-up, plain neutral background. Soft directional key light from the upper left with a cool fill, gentle falloff, ambient occlusion under the chin and in the folds; shallow depth of field with the face in sharpest focus. warm palette of russet, mustard and brass, muted ink-blue and cold grey palette, 1930s Republican-era China, soft misty morning light, readable silhouette from every angle.",
        "promptLocal": "四十来岁的中国走乡货郎，体态圆胖，腿短敦实，穿赭红色短布褂、袖子挽到手肘、腰间束布带，肩挑扁担，两只木货箱角上挂着小铜铃。圆脸丰满，脸颊高高鼓起把眼睛挤成细缝，鼻子宽扁，嘴大而咧开，双下巴，谢顶的高额头上渗着汗珠，两侧头发稀疏。日晒的红润皮肤，毛孔可见，脸颊和鼻子有破裂的毛细血管，额头一层汗光反着光；笑纹从眼角和嘴周深深散开，顺着表情肌走；眼睛几乎被鼓起的脸颊挤闭，露出的一线里有湿润高光；稀疏头发在鬓角有细碎飘发。粗棉布可见织纹，领口和腋下被汗浸深，肩上扁担压处磨出光泽，挽起的袖口留着固定折痕；木箱被手握处磨得光滑发白。四分之三视角，半身，纯中性背景。左上方柔和主光配冷调补光，下巴与衣褶处有环境遮蔽；浅景深，面部最实。",
        "negativePrompt": "plastic or waxy skin, over-smoothed airbrushed complexion, poreless doll face, perfectly symmetrical face, dead flat eyes without specular highlight, helmet-like hair with no loose strands, flat untextured fabric with no weave or wear, stiff mannequin posing, extra fingers, malformed hands, text, watermark, signature, busy or patterned background, harsh cast shadows on the backdrop",
        "tags": [
          "character sheet",
          "muted ink-blue palette",
          "ruddy skin",
          "sweat sheen",
          "coarse cotton weave"
        ],
        "sheet": "Single character model sheet on ONE 16:9 landscape canvas (widescreen, width to height exactly 16:9). The canvas is divided into three zones by thin hairline rules. LEFT ZONE — a vertical column occupying about 34% of the canvas width, separated from the rest by a thin vertical rule: one bust portrait, head and shoulders, front-facing, centred, framed like an ID photograph. BOTH SHOULDERS ARE FULLY VISIBLE with clear space on either side; do not crop the shoulders at the sides, and do not fade, vignette or round off the bottom edge — the portrait ends in a clean straight horizontal cut just below the chest. The figure wears a short russet cotton jacket with a cloth waist sash, with the face rendered in full detail: round full face with fat cheeks pushed up so the eyes crease into thin happy slits, broad flat nose, wide grinning mouth, double chin, sweat beading on a high balding forehead with thinning hair at the sides. Ruddy sun-exposed skin with visible pores, broken capillaries across the cheeks and nose, a sheen of sweat on the forehead catching the light; eyelids and brows slightly asymmetric; laugh lines fanning deep from the eye corners and around the mouth, following the expression muscles; eyes nearly closed by the raised cheeks, with a wet specular highlight in the visible sliver; thinning hair with individual flyaway hair strands breaking the silhouette at the temples. LIGHTING IN THE LEFT ZONE ONLY: a soft directional key light from the upper left with gentle falloff, subtle ambient occlusion under the chin, in the eye sockets and where the collar meets the neck, giving the head real volume. RIGHT-TOP ZONE — the upper part of the remaining 66%, separated from the zone beneath it by a thin horizontal rule: three FULL-BODY views of the SAME character standing side by side — front view, left side profile, and back view — aligned on one shared ground line. PROPORTIONS ARE CRITICAL: all three figures share exactly the same height, head-to-body ratio and costume details; anatomy must be correct and natural — correct limb lengths, correct head size relative to the body, feet planted on the ground line; no stretching, squashing or foreshortening to make a figure fit the space. Each figure is drawn head to toe with clear margin above the head and below the feet. Neutral relaxed standing posture, arms at the sides. The figure is a plump Chinese travelling peddler in his mid-forties, round soft body on stout short legs, wearing a short russet cotton jacket with sleeves rolled to the elbow and a cloth waist sash, carrying a shoulder pole with two wooden crates hung with small brass bells. Coarse cotton with a visible weave, sweat-darkened at the collar and under the arms, shine worn into the shoulder where the carrying pole rests, rolled cuffs holding a permanent crease, the cloth hanging with real weight and self-shadowing in the folds; the wooden crates worn smooth and pale at the handled edges. The faces on all three full-body views are fully drawn and must match the bust portrait exactly — same features, same hairstyle, same expression. LIGHTING IN THE RIGHT ZONES: flat even orthographic lighting with no directional key and no cast shadows, so the figures stay measurable and cleanly cut out — only the left bust portrait is dramatically lit. RIGHT-BOTTOM ZONE — a detail strip beneath the three views, above which sits the thin horizontal rule: four to five small isolated close-up studies of the character's key details, evenly spaced in a row and clearly smaller than the full-body figures: the small brass bells hung on the crate corner; the shoulder pole where it rests on the padded shoulder; the sweat-beaded forehead and thinning hairline in close-up; one wooden goods crate with its lid latch and worn edges; the cloth waist sash and its knot. If these details do not fit comfortably in one row along the bottom, continue them in a narrow vertical column down the right-hand edge of the canvas — but NEVER shrink or distort the three full-body figures to make room; the detail studies give way, not the figures. Plain pure white background (#FFFFFF) throughout, suitable for clean cut-out. Balanced composition with generous, even white margins; nothing crowded against an edge. warm palette of russet, mustard and brass, muted ink-blue and cold grey palette, 1930s Republican-era China, soft misty morning light, readable silhouette from every angle."
      },
      "voice": {
        "timbre": "明亮、带金属芒的男高音，穿透力强",
        "pitch": "中高",
        "pace": "快，句子连成一片，几乎不换气",
        "accent": "北方乡音，元音开阔",
        "emotion": "外放、乐呵，毫无防备",
        "prompt": "Mid-40s male, bright brassy tenor, mid-high pitch, broad forward ring, strong breath support. Loud carrying volume, fast tumbling pace, wide springy intonation, laughter breaking in. Rural northern accent, wide open vowels. Unguardedly cheerful.",
        "referenceHint": "像一个隔着两条街就能听见他招呼你的人"
      }
    }
  ]
}


## 上游参考文件：references/test-fixtures/upstream/渡口-outline.json

{
  "source": "渡口",
  "lang": "zh",
  "params": {
    "episodes": 6,
    "minutesPerEpisode": 2,
    "genre": "民国情感悬疑",
    "adaptMode": "抽核",
    "preferences": [
      "保留浓雾开船的意象",
      "老周不能改成反派"
    ]
  },
  "adaptation": {
    "core": "浓雾渡口的一船陌生人，各自揣着说不出口的来路，雾散之前每个人都得亮一次底。",
    "keep": [
      {
        "what": "浓雾渡口的封闭空间",
        "why": "天然的单场景悬疑舞台，省景又聚戏",
        "evidence": "雾一厚，连自己的手都看不清。"
      },
      {
        "what": "沈知微怀里的旧皮箱",
        "why": "全剧最强的悬念道具，每集都能给一眼",
        "evidence": "她把一只旧皮箱抱在怀里，指节因为用力而发白。"
      }
    ],
    "cut": [
      {
        "what": "县城当铺的支线",
        "why": "空间跳出渡口，两分钟一集装不下第二个舞台"
      }
    ],
    "merge": [
      {
        "what": "岸边问路的路人甲乙并入胡二爷",
        "why": "同一个功能（打探消息）不需要三张脸"
      }
    ],
    "risks": [
      {
        "what": "全剧困在船上，节奏容易闷",
        "plan": "每集固定一次外部威胁打进来：汽笛、巡查、涨水"
      }
    ],
    "cutNote": "这意味着：全剧困在渡口一夜之内，当铺、县城全部场外处理，终点是开箱翻案，不是进城打官司。",
    "mergeNote": "主角组定的是沈知微与陆行远——全篇只有这两个人有完整的转变弧。"
  },
  "characters": [
    {
      "id": "C01",
      "name": "沈知微",
      "role": "女主",
      "arc": "从抱箱防备到当着全船开箱，把最怕被看见的东西变成翻盘的底牌",
      "from": [
        "原著沈知微"
      ],
      "tier": "lead"
    },
    {
      "id": "C02",
      "name": "陆行远",
      "role": "男主",
      "arc": "大衣口袋里的硬东西从威胁翻成守护，最后一集摊开手心",
      "from": [
        "原著陆行远"
      ],
      "tier": "lead"
    },
    {
      "id": "C03",
      "name": "老周",
      "role": "关键配角",
      "arc": "静止的锚，四十年不问客人来路，最后用一句话掀翻全船的谎",
      "from": [
        "原著老周",
        "合并：岸边艄公的台词功能"
      ],
      "tier": "support"
    },
    {
      "id": "C04",
      "name": "胡二爷",
      "role": "搅局配角",
      "arc": "自来熟的货郎，每集戳一个人的痛处，自己反而是藏得最深的",
      "from": [
        "原著胡二爷",
        "合并：岸边问路的路人甲乙"
      ],
      "tier": "support"
    },
    {
      "id": "C05",
      "name": "岸上挑灯的更夫",
      "tier": "functional",
      "role": "渡口的报时人，雾里只闻梆子声",
      "from": [
        "原创：把原著里「岸上远远的灯火」拟人化成可拍的角色"
      ]
    }
  ],
  "scenes": [
    {
      "id": "S01",
      "name": "渡船船舱",
      "primary": true
    },
    {
      "id": "S02",
      "name": "渡口栈桥",
      "primary": true
    },
    {
      "id": "S03",
      "name": "对岸芦苇滩",
      "primary": false,
      "reusePlan": "栈桥同一机位换背板，芦苇前景遮挡"
    }
  ],
  "props": [
    {
      "id": "P01",
      "name": "旧皮箱",
      "function": "沈知微的底牌与软肋：里面是一摞状纸和一块灵位。从「谁都不许碰」到当众打开，开箱即翻案——全剧最重的一件物证",
      "beatIds": [
        "B01",
        "B04"
      ]
    },
    {
      "id": "P02",
      "name": "县衙旧砚",
      "function": "陆行远的身份物证：砚底刻着县衙的印。掏出即揭破他不是揣枪的人，压到状纸上即与皮箱合成同一桩冤案",
      "beatIds": [
        "B02",
        "B04"
      ]
    }
  ],
  "beats": [
    {
      "id": "B01",
      "type": "悬念钩",
      "weight": "minor",
      "episode": 1,
      "setup": "皮箱谁都不许碰",
      "payoff": "胡二爷伸手要帮忙拎箱，被沈知微一把按住，全船瞬间安静"
    },
    {
      "id": "B02",
      "type": "身份揭破",
      "weight": "major",
      "episode": 3,
      "setup": "陆行远的右手始终揣在大衣口袋里",
      "payoff": "胡二爷一句玩笑逼得他当众掏出口袋——是一方旧砚，不是枪，可砚底刻着县衙的印"
    },
    {
      "id": "B03",
      "type": "反转",
      "weight": "major",
      "episode": 5,
      "setup": "老周四十年不问客人来路",
      "payoff": "老周头一次开口，点破沈知微要去的县城根本没有接应她的人"
    },
    {
      "id": "B04",
      "type": "收束",
      "weight": "minor",
      "episode": 6,
      "setup": "雾开始散",
      "payoff": "皮箱当众打开，船上每个人的谎都落了地，船也到了岸"
    }
  ],
  "episodes": [
    {
      "ep": 1,
      "synopsis": "浓雾清晨，老周照常开船。沈知微抱着旧皮箱最后一个踏上跳板，找了个离所有人最远的位置坐下。胡二爷自来熟地凑过去搭话，顺势伸手要帮她安置箱子，被她死死按住，船舱里的闲谈声戛然而止。",
      "hook": "皮箱里到底装了什么，值得她指节发白",
      "suspense": "陆行远的右手从上船起就没离开过大衣口袋",
      "sceneIds": [
        "S01",
        "S02"
      ],
      "characterIds": [
        "C01",
        "C02",
        "C03",
        "C04"
      ],
      "propIds": [
        "P01"
      ],
      "crowdPlan": "四人同船拆成三个机位区：船头老周单切、舱内沈胡对手戏、船尾陆行远远景",
      "warnings": []
    },
    {
      "ep": 2,
      "synopsis": "船离岸，雾更浓。胡二爷讲起县城集市的见闻探各人口风，说到县衙最近在查一桩旧案，眼睛却始终瞟着沈知微的皮箱。沈知微低头不接话，陆行远却突然接了一句，说那案子查错了人。",
      "hook": "陆行远为什么替一桩旧案说话",
      "suspense": "胡二爷讲见闻时，指名道姓提了沈家",
      "sceneIds": [
        "S01"
      ],
      "characterIds": [
        "C01",
        "C02",
        "C04"
      ],
      "propIds": [
        "P01"
      ],
      "crowdPlan": "三人对话拆成两两正反打，胡二爷居中转场",
      "warnings": [
        "人群"
      ]
    },
    {
      "ep": 3,
      "synopsis": "汽笛声从雾里传来，像是巡查船。胡二爷故意高声打趣，说船上要是有人揣着硬家伙可就说不清了。全船的目光落到陆行远的口袋上。他沉默片刻，当众掏出——一方旧砚，砚底刻着县衙的印。",
      "hook": "县衙的砚台为什么在他身上",
      "suspense": "巡查船的汽笛越来越近，老周却把船往雾更深处撑",
      "sceneIds": [
        "S01"
      ],
      "characterIds": [
        "C01",
        "C02",
        "C03",
        "C04"
      ],
      "propIds": [
        "P02"
      ],
      "crowdPlan": "全员反应戏拆成逐人特写接力，不拍四人同框全景",
      "warnings": []
    },
    {
      "ep": 4,
      "synopsis": "巡查的汽笛擦着船尾远去。陆行远压低声音说明来意：他是替人送还这方砚，物归原主，了一桩冤案的首尾。沈知微听到冤案两个字，抱箱的手臂收得更紧。胡二爷笑着圆场，眼里的算计却淡了下去。",
      "hook": "冤案两个字为什么让她瞬间失态",
      "suspense": "老周在船头咳了一声，像是提醒，又像是警告",
      "sceneIds": [
        "S01"
      ],
      "characterIds": [
        "C01",
        "C02",
        "C04"
      ],
      "propIds": [
        "P01",
        "P02"
      ],
      "crowdPlan": "三人戏收进舱内长凳一条轴线，避免多机位穿帮",
      "warnings": []
    },
    {
      "ep": 5,
      "synopsis": "船过河心，对岸芦苇滩隐约可见。四十年不问客人来路的老周头一次开口，只对沈知微说了一句话：县城北门外早就没有姓沈的接应了。沈知微如遭雷击——她此行投奔的门路，原来是空的。",
      "hook": "老周怎么会知道她要投奔谁",
      "suspense": "胡二爷听到沈姓接应四个字，笑容第一次挂不住",
      "sceneIds": [
        "S01",
        "S03"
      ],
      "characterIds": [
        "C01",
        "C03",
        "C04"
      ],
      "propIds": [],
      "crowdPlan": "老周与沈知微一对一定机位，胡二爷反应用前景虚化带过",
      "warnings": []
    },
    {
      "ep": 6,
      "synopsis": "雾散，岸近。沈知微当着全船打开皮箱：里面是一摞状纸和一块灵位。她不是去投亲，是去翻案。陆行远把旧砚放到状纸上，砚与状纸原属同一桩冤案。胡二爷长叹一声，报出自己在县衙当差的真身份，愿意领他们走侧门。船靠岸，三个人先后踏上跳板，老周撑篙调头，渡口又只剩雾散后的空栈桥。",
      "hook": "状纸和旧砚拼出的到底是谁的冤案",
      "suspense": "胡二爷这个身份是真交底，还是又一层伪装",
      "sceneIds": [
        "S01",
        "S02"
      ],
      "characterIds": [
        "C01",
        "C02",
        "C03",
        "C04",
        "C05"
      ],
      "propIds": [
        "P01",
        "P02"
      ],
      "crowdPlan": "开箱主戏沈知微单人特写扛住，其余三人用过肩与背影分摊",
      "warnings": []
    }
  ]
}


## 上游参考文件：references/test-fixtures/upstream/渡口-script.json

{
  "source": "渡口",
  "episodes": [
    {
      "ep": 1,
      "targetSeconds": 120,
      "hook": "皮箱里到底装了什么，值得她指节发白",
      "cliff": "陆行远的右手从上船起就没离开过大衣口袋",
      "beatsClaimed": [
        "悬念钩"
      ],
      "scenes": [
        {
          "sceneId": "S02",
          "lighting": "浓雾清晨",
          "characters": [
            "C01",
            "C03",
            "C04"
          ],
          "props": [
            "P01"
          ],
          "flow": [
            {
              "action": "冷开场：一个年轻女人抱着旧皮箱，在雾里的河岸土路上跑，鞋底踏得水洼直响，箱子搂得死紧。雾把她的背影吞掉。"
            },
            {
              "action": "跑到头，雾里才露出栈桥，只剩三步能见。老周把篙靠在船帮上，蹲在船头吧嗒旱烟，梆子声闷得像隔了层棉絮。"
            },
            {
              "speaker": "C03",
              "line": "上船喽——过河的抓紧，雾要变天。",
              "delivery": "扯着嗓子，不急不躁"
            },
            {
              "action": "跳板尽头传来担子的响动，胡二爷挑着货担赶上来，嗓门比人先到。"
            },
            {
              "speaker": "C04",
              "line": "等等二爷我！这雾天赶船，命都得跑掉半条。",
              "delivery": "气喘吁吁，自来熟"
            },
            {
              "action": "胡二爷挑着担子上船，老周搭手帮他把担子卸进舱里。"
            },
            {
              "speaker": "C03",
              "line": "胡二爷，你这担子比人金贵。",
              "delivery": "旱烟不离嘴"
            },
            {
              "speaker": "C04",
              "line": "那可不——吃饭的家伙，比命金贵。",
              "delivery": "拍着担子笑"
            },
            {
              "action": "沈知微最后一个踏上跳板。旧皮箱抱在怀里，指节因为用力而发白。"
            },
            {
              "speaker": "C03",
              "line": "箱子沉就搁船头，掉河里我可不捞。",
              "delivery": "眼皮都没抬"
            },
            {
              "speaker": "C01",
              "line": "不劳烦。它跟我。",
              "delivery": "声音很轻，却没商量"
            },
            {
              "action": "老周看了她一眼，没说话。他收了跳板，撑篙离岸，栈桥缩回雾里。"
            },
            {
              "speaker": "C03",
              "line": "坐稳——开船。",
              "delivery": "篙一点岸"
            }
          ]
        },
        {
          "sceneId": "S01",
          "lighting": "晨雾",
          "characters": [
            "C01",
            "C02",
            "C03",
            "C04"
          ],
          "props": [
            "P01"
          ],
          "flow": [
            {
              "action": "舱里坐着两个人。胡二爷的货担占了半条长凳，陆行远靠着舱壁，右手揣在大衣口袋里没动过。"
            },
            {
              "speaker": "C04",
              "line": "姑娘头回走这条水路吧？我一看一个准。",
              "delivery": "自来熟地凑近"
            },
            {
              "action": "沈知微拣了离所有人最远的角落坐下，皮箱搁在膝上，双臂环着。"
            },
            {
              "speaker": "C04",
              "line": "城里亲戚接站，还是投店？二爷我熟门熟路。",
              "delivery": "追着问"
            },
            {
              "speaker": "C01",
              "line": "借过就好，不敢劳动。",
              "delivery": "不抬眼"
            },
            {
              "speaker": "C04",
              "line": "嗨，出门在外别客气——箱子给我，搁上头稳当。",
              "delivery": "笑着，手已经伸向皮箱"
            },
            {
              "action": "沈知微一把按住箱盖，动作快得吓人。"
            },
            {
              "action": "满舱的闲谈声戛然而止。胡二爷的手停在半空，笑僵在脸上。"
            },
            {
              "speaker": "C03",
              "line": "船上有个规矩——不问来路，不碰行李。",
              "delivery": "从船头传来，不紧不慢"
            },
            {
              "speaker": "C04",
              "line": "是是，二爷我多嘴，多嘴。",
              "delivery": "讪讪收手"
            },
            {
              "action": "船行河心，雾贴着水皮走。胡二爷东张西望，眼睛老往皮箱上瞟。"
            },
            {
              "speaker": "C04",
              "line": "老周，今儿这雾邪性，走得完吗？",
              "delivery": "没话找话"
            },
            {
              "speaker": "C03",
              "line": "走了四十年，没有走不完的河。",
              "delivery": "篙声不停"
            },
            {
              "speaker": "C04",
              "line": "这位先生面生得很，也是去县城？",
              "delivery": "转头找新话头"
            },
            {
              "action": "陆行远点了点头，眼睛却看着舱外的雾，没接这个话头。"
            },
            {
              "speaker": "C04",
              "line": "得，一船的闷葫芦，就我一个人长嘴。",
              "delivery": "自讨没趣"
            },
            {
              "action": "老周在船头笑了一声，没回头。水声在船底一下一下，像谁在数着到岸的时辰。"
            },
            {
              "action": "陆行远从头到尾没看这场热闹，可他口袋里的右手，攥紧了一下。"
            },
            {
              "speaker": "C02",
              "line": "这条河，今晚怕是不太平。",
              "delivery": "低声，几乎自语"
            },
            {
              "action": "汽笛在雾深处闷闷响了一声，没人接话。"
            },
            {
              "speaker": "VO",
              "line": "谁都别碰它。到了县城，它就是我全部的话。",
              "delivery": "沈知微的心声，冷"
            },
            {
              "action": "雾从舱口漫进来，皮箱上的铜扣绿锈在昏光里一闪。栈桥的灯缩成一粒黄豆，灭了。"
            }
          ]
        }
      ],
      "hookBeat": [
        1,
        1
      ]
    },
    {
      "ep": 2,
      "targetSeconds": 120,
      "hook": "陆行远为什么替一桩旧案说话",
      "cliff": "胡二爷讲见闻时，指名道姓提了沈家",
      "beatsClaimed": [],
      "scenes": [
        {
          "sceneId": "S01",
          "lighting": "晨雾",
          "characters": [
            "C01",
            "C02",
            "C04"
          ],
          "props": [
            "P01"
          ],
          "flow": [
            {
              "action": "冷开场：船身猛一晃，陆行远的右手在大衣口袋里攥紧了什么，眼睛始终盯着雾外。船进了河心的雾档，胡二爷从货担里摸出一包炒豆，挨个让。"
            },
            {
              "speaker": "C04",
              "line": "尝尝？县城东街炒的，隔着雾都香。",
              "delivery": "殷勤"
            },
            {
              "action": "沈知微摇头。陆行远像没听见。胡二爷自己嚼上了，越嚼话越多。"
            },
            {
              "speaker": "C04",
              "line": "这趟进城你们可赶巧了，集市比年根还热闹。",
              "delivery": "眉飞色舞"
            },
            {
              "speaker": "C04",
              "line": "为啥？县衙在翻一桩十年前的旧案，全城都在看戏。",
              "delivery": "压低声音卖关子"
            },
            {
              "action": "他说着话，眼睛却直往沈知微怀里的皮箱看。"
            },
            {
              "action": "沈知微把箱子抱得更紧，头垂得更低。"
            },
            {
              "speaker": "C04",
              "line": "听说当年错杀了人，如今苦主的后人要翻案。",
              "delivery": "咂着嘴"
            },
            {
              "speaker": "C04",
              "line": "沈家啊——城里老户，说没就没了大半门。",
              "delivery": "叹一声，眼却瞟着皮箱"
            },
            {
              "action": "沈字一出口，舱里静了一瞬。沈知微垂着头，肩膀绷紧了。"
            },
            {
              "speaker": "C02",
              "line": "那案子，查错了人。",
              "delivery": "突然开口"
            },
            {
              "action": "满舱静了。胡二爷嚼豆的嘴停在半空。"
            },
            {
              "speaker": "C04",
              "line": "哟，先生知道内情？",
              "delivery": "眯起眼"
            },
            {
              "speaker": "C02",
              "line": "卷宗我读过。人证是屈打成招，物证对不上。",
              "delivery": "语气平得像念书"
            },
            {
              "speaker": "C04",
              "line": "卷宗那是衙门里的东西，先生贵姓？",
              "delivery": "笑里藏针"
            },
            {
              "action": "陆行远不答。右手在大衣口袋里，轻轻动了一下。"
            },
            {
              "speaker": "C02",
              "line": "姓什么不要紧。要紧的是错案就是错案。",
              "delivery": "不接招"
            },
            {
              "action": "沈知微抬起头，第一次正眼看向这个沉默的男人。"
            },
            {
              "speaker": "VO",
              "line": "他是谁？他为什么替沈家说话？",
              "delivery": "沈知微的心声"
            },
            {
              "speaker": "C04",
              "line": "姑娘也姓沈？我瞧你上船就没说过几句话。",
              "delivery": "冷不丁转向她"
            },
            {
              "speaker": "C01",
              "line": "出门人，姓什么都是过客。",
              "delivery": "平静得过了头"
            },
            {
              "speaker": "C04",
              "line": "好好好，是二爷我多问。",
              "delivery": "拍腿笑"
            },
            {
              "action": "他笑着，身子却往沈知微那边又挪了半条凳。"
            },
            {
              "speaker": "C02",
              "line": "胡老板，你的豆撒了。",
              "delivery": "淡淡地"
            },
            {
              "action": "胡二爷低头去捡豆，挪过去的半条凳又缩了回来。"
            },
            {
              "speaker": "C04",
              "line": "邪性，今儿这船上人人都护着人人。",
              "delivery": "捡着豆嘟囔"
            },
            {
              "action": "篙声从船头传来，一下，又一下，稳得让人心慌。"
            },
            {
              "speaker": "C04",
              "line": "你们说句公道话，那旧案到底冤不冤？",
              "delivery": "不死心"
            },
            {
              "action": "没人回答，只有篙点进水里的闷响。"
            },
            {
              "speaker": "C04",
              "line": "得，问了也白问——这船上的规矩，不问来路。",
              "delivery": "自己接上"
            },
            {
              "speaker": "C02",
              "line": "也不问去处。",
              "delivery": "低声补了半句"
            },
            {
              "action": "陆行远说完这四个字，目光落回舱外。雾里隐约有另一条船的影子，一晃就没了。"
            },
            {
              "speaker": "VO",
              "line": "一个护箱的，一个懂案的，这船有意思了。",
              "delivery": "胡二爷的心声，算盘声"
            },
            {
              "action": "沈知微顺着他的目光看向雾里，什么都没看见，抱箱的手又紧了紧。"
            }
          ]
        }
      ],
      "hookBeat": [
        1,
        1
      ]
    },
    {
      "ep": 3,
      "targetSeconds": 120,
      "hook": "县衙的砚台为什么在他身上",
      "cliff": "巡查船的汽笛越来越近，老周却把船往雾更深处撑",
      "beatsClaimed": [
        "身份揭破"
      ],
      "scenes": [
        {
          "sceneId": "S01",
          "lighting": "晨雾",
          "characters": [
            "C01",
            "C02",
            "C03",
            "C04"
          ],
          "props": [
            "P01",
            "P02"
          ],
          "flow": [
            {
              "action": "冷开场：一声汽笛从雾里剜出来，陆行远的手猛地按住大衣口袋——那里鼓着一块方硬的轮廓。满舱的人都直了背。"
            },
            {
              "speaker": "C04",
              "line": "听听，这动静——巡查的船。",
              "delivery": "竖起耳朵"
            },
            {
              "speaker": "C03",
              "line": "商船改的巡查船，烧的煤不一样，听声就知道。",
              "delivery": "从船头，声音没起伏"
            },
            {
              "action": "老周说着，篙却往雾更深的地方点。船身一偏，离了主航道。"
            },
            {
              "speaker": "C04",
              "line": "老周哥这是躲啊？咱船上又没人揣着硬家伙。",
              "delivery": "嗓门故意抬高"
            },
            {
              "action": "舱里一下没了声。胡二爷笑着，眼睛盯住了陆行远的大衣口袋。"
            },
            {
              "speaker": "C04",
              "line": "先生，你说是不是？这年头查得严，说不清可就麻烦了。",
              "delivery": "步步紧逼"
            },
            {
              "action": "满舱的目光跟着聚过去。那只从上船就没露过面的右手，正揣在口袋里。"
            },
            {
              "action": "沈知微也在看。她自己抱着箱子，最懂被人盯着的滋味，可她还是看了。"
            },
            {
              "speaker": "C03",
              "line": "胡二爷，船上的规矩。",
              "delivery": "声音沉了下来"
            },
            {
              "speaker": "C04",
              "line": "规矩是不问来路——可没说不问口袋。汽笛在催了。",
              "delivery": "摊着手"
            },
            {
              "action": "汽笛又是一声，近得能听出船头破水的哗声。"
            },
            {
              "speaker": "C02",
              "line": "好。",
              "delivery": "很轻地笑了一下"
            },
            {
              "action": "陆行远站起身。右手从口袋里抽出来的那一瞬，半船人屏住了呼吸。"
            },
            {
              "action": "摊开的手心里没有枪。是一方旧砚，砚身乌沉，边角磕出了茬口。"
            },
            {
              "speaker": "C04",
              "line": "砚台？先生你揣块砚台过河？",
              "delivery": "愣住"
            },
            {
              "speaker": "C02",
              "line": "物归原主。就这四个字，多的没有。",
              "delivery": "把砚举到光下"
            },
            {
              "action": "他把砚翻过来。砚底一方刻印，在昏光里露出笔画——县衙的印。"
            },
            {
              "speaker": "VO",
              "line": "县衙的东西，在一个不肯报姓的人手里。",
              "delivery": "胡二爷的心声"
            },
            {
              "speaker": "C01",
              "line": "这砚……是县衙大堂的？",
              "delivery": "声音发紧"
            },
            {
              "speaker": "C02",
              "line": "姑娘认得？",
              "delivery": "看她一眼"
            },
            {
              "action": "沈知微抱紧箱子别开脸，像是刚才那句话不是她问的。"
            },
            {
              "speaker": "C04",
              "line": "认不认得不打紧，打紧的是巡查船来了怎么说。",
              "delivery": "打圆场，眼神却亮了"
            },
            {
              "speaker": "C03",
              "line": "说什么？一船过客，一块石头。",
              "delivery": "篙不停"
            },
            {
              "action": "老周把船撑进更浓的雾里，贴着芦苇的影子走。汽笛声从船尾远去。"
            },
            {
              "action": "满舱人不约而同松了口气，又不约而同互相看了一眼——谁也没资格笑话谁。"
            },
            {
              "speaker": "C04",
              "line": "邪门，二爷我走这条河十几年，头回盼着雾再大点。",
              "delivery": "抹了把汗"
            },
            {
              "speaker": "C02",
              "line": "雾大，才好赶路。",
              "delivery": "收砚入袋"
            },
            {
              "speaker": "C04",
              "line": "先生这砚少说值些银子，就不怕船上有黑手？",
              "delivery": "贼心不死"
            },
            {
              "speaker": "C02",
              "line": "值钱的不是砚，是砚底那方印。",
              "delivery": "看都不看他"
            },
            {
              "speaker": "C04",
              "line": "那更得小心——有人连印带命一起收。",
              "delivery": "嘿嘿一笑"
            },
            {
              "action": "这话说完，舱里又静了。胡二爷自己也觉出说过了头，讪讪去摸他的炒豆。"
            },
            {
              "speaker": "C03",
              "line": "到岸之前，都是船客。到了岸，各归各命。",
              "delivery": "慢悠悠，像说给全船听"
            },
            {
              "action": "陆行远坐回舱壁边，右手又揣回口袋。只是这一次，没人再觉得那里藏着凶器。"
            },
            {
              "speaker": "VO",
              "line": "县衙的砚，冤案的年份——他是来送东西的，还是来找人的？",
              "delivery": "沈知微的心声"
            },
            {
              "action": "船在雾里继续往前走，四下只剩水声。"
            }
          ]
        }
      ],
      "hookBeat": [
        1,
        1
      ]
    },
    {
      "ep": 4,
      "targetSeconds": 120,
      "hook": "冤案两个字为什么让她瞬间失态",
      "cliff": "老周在船头咳了一声，像是提醒，又像是警告",
      "beatsClaimed": [],
      "scenes": [
        {
          "sceneId": "S01",
          "lighting": "晨雾",
          "characters": [
            "C01",
            "C02",
            "C04"
          ],
          "props": [
            "P01",
            "P02"
          ],
          "flow": [
            {
              "action": "冷开场一闪：沈知微抱箱的手臂猛地收紧，指节又白了一层。汽笛声擦着船尾远去，雾里只剩水声，舱里没有一个人放松下来。"
            },
            {
              "speaker": "C04",
              "line": "先生，二爷我嘴碎，可眼不瞎——你那砚，来路不一般。",
              "delivery": "压低嗓门"
            },
            {
              "action": "陆行远沉默片刻。开口时，声音压得只有舱内三个人听得见。"
            },
            {
              "speaker": "C02",
              "line": "十年前县衙断过一桩案，断错了。",
              "delivery": "一字一顿"
            },
            {
              "speaker": "C02",
              "line": "主审的师爷收了这方砚，案子就歪了。",
              "delivery": "手按着口袋"
            },
            {
              "action": "沈知微把箱子抱得更紧了。"
            },
            {
              "speaker": "C02",
              "line": "师爷临终托我把砚送回去。冤案的首尾，总要有人来了。",
              "delivery": "平静，却压着分量"
            },
            {
              "speaker": "C04",
              "line": "送回去？衙门的东西送回衙门，那不是自投罗网？",
              "delivery": "咂舌"
            },
            {
              "speaker": "C02",
              "line": "砚不回去，案翻不动。",
              "delivery": "只有这一句"
            },
            {
              "action": "冤案两个字第二次出口的时候，沈知微的指节又掐白了。"
            },
            {
              "speaker": "C04",
              "line": "姑娘？姑娘你脸色不对。",
              "delivery": "眼尖"
            },
            {
              "speaker": "C01",
              "line": "舱里闷，没事。",
              "delivery": "声音绷着"
            },
            {
              "action": "她说没事，人却往角落的阴影里缩了缩，把箱子搂在身前。"
            },
            {
              "action": "胡二爷看看她，又看看陆行远，脸上的笑淡了下来。"
            },
            {
              "speaker": "C04",
              "line": "二爷我见天琢磨人心。可有的心，琢磨着琢磨着就不忍了。",
              "delivery": "笑容淡了"
            },
            {
              "speaker": "C02",
              "line": "不忍，就别琢磨。",
              "delivery": "接得很快"
            },
            {
              "speaker": "C04",
              "line": "做不到啊先生。这一船的心事，比我一担子的货还沉。",
              "delivery": "摆手苦笑"
            },
            {
              "action": "船头传来一声咳。不重，却让舱里三个人同时停了话头。"
            },
            {
              "speaker": "C04",
              "line": "听见没？老周哥这一嗓子，是提醒咱们雾里有耳朵。",
              "delivery": "压得更低"
            },
            {
              "speaker": "C02",
              "line": "也可能是警告——别把到不了岸的话说出口。",
              "delivery": "摇头"
            },
            {
              "action": "沈知微在阴影里抬眼，飞快地看了陆行远一眼，又垂下去。"
            },
            {
              "speaker": "VO",
              "line": "他说的那桩案，年份对得上。可我不能问，一问就全露了。",
              "delivery": "沈知微的心声"
            },
            {
              "action": "胡二爷把货担往里挪了挪，给沈知微让出半条凳的空，什么也没说。"
            },
            {
              "action": "让完地方，他自己愣了一下，挠了挠头。"
            },
            {
              "speaker": "C04",
              "line": "凳子硌得慌，二爷我换个坐处。",
              "delivery": "给自己找补"
            },
            {
              "action": "没人拆穿他。船身在雾里轻轻晃。"
            },
            {
              "speaker": "C02",
              "line": "雾要到晌午才散。散之前，各自把话想清楚。",
              "delivery": "望着舱外"
            },
            {
              "speaker": "C01",
              "line": "先生方才说，砚不回去，案翻不动。",
              "delivery": "忽然开口"
            },
            {
              "speaker": "C01",
              "line": "那要是……有人连状纸都备好了呢？",
              "delivery": "轻得像自言自语"
            },
            {
              "action": "陆行远猛地转头，第一次正眼看她。"
            },
            {
              "action": "两人对视了一眼，谁都没有再问。"
            },
            {
              "speaker": "VO",
              "line": "状纸？好家伙，这船上没有一个人是过客。",
              "delivery": "胡二爷的心声"
            }
          ]
        }
      ],
      "hookBeat": [
        1,
        1
      ]
    },
    {
      "ep": 5,
      "targetSeconds": 120,
      "hook": "老周怎么会知道她要投奔谁",
      "cliff": "胡二爷听到沈姓接应四个字，笑容第一次挂不住",
      "beatsClaimed": [
        "反转"
      ],
      "scenes": [
        {
          "sceneId": "S03",
          "lighting": "薄雾午前",
          "characters": [
            "C01",
            "C03"
          ],
          "props": [
            "P01"
          ],
          "flow": [
            {
              "action": "冷开场：撑了四十年篙、从不开口问客的船夫收住篙，转头看向船舷边的沈知微，嘴唇动了。薄雾的午前，对岸芦苇滩第一次露出轮廓，像一道灰绿的堤。"
            },
            {
              "action": "沈知微不知何时到了船舷边，抱着箱子，望着那道越来越近的岸线出神。"
            },
            {
              "speaker": "C03",
              "line": "姑娘，到了岸，往哪儿去？",
              "delivery": "身后，忽然"
            },
            {
              "action": "四十年不问来路的船夫，头一回开了口。沈知微的背僵住了。"
            },
            {
              "speaker": "C01",
              "line": "北门外，投亲。",
              "delivery": "稳住声音"
            },
            {
              "speaker": "C03",
              "line": "投谁？",
              "delivery": "篙没停"
            },
            {
              "speaker": "C01",
              "line": "……姓沈的本家。",
              "delivery": "指节收紧"
            },
            {
              "action": "老周撑篙的手没停，船擦着芦苇缓缓地走，惊起两只水鸟。"
            },
            {
              "speaker": "C03",
              "line": "县城北门外，早就没有姓沈的接应了。",
              "delivery": "声音很平"
            },
            {
              "action": "沈知微猛地回头。"
            },
            {
              "speaker": "C01",
              "line": "你说什么？",
              "delivery": "声音变了"
            },
            {
              "speaker": "C03",
              "line": "三年前就走绝了。走的走，没的没。姑娘，你投的是空门。",
              "delivery": "不看她"
            },
            {
              "action": "风从芦苇滩那边吹过来，她抱着箱子站在船舷边，一动不动。"
            },
            {
              "speaker": "C01",
              "line": "你怎么知道我要投谁？你到底是谁？",
              "delivery": "逼近一步"
            },
            {
              "speaker": "C03",
              "line": "我就是个摆渡的。四十年，什么人没渡过。",
              "delivery": "撑篙，望着河面"
            },
            {
              "action": "他顿了顿，篙尖从水里提起来，滴着水。"
            },
            {
              "speaker": "C03",
              "line": "渡过去的人多了，回来的少。回来的里头，有人说过沈家的事。",
              "delivery": "像在说别人的故事"
            },
            {
              "action": "说完这句，老周不再开口，一篙一篙，照旧撑船。"
            }
          ]
        },
        {
          "sceneId": "S01",
          "lighting": "晨雾",
          "characters": [
            "C01",
            "C04"
          ],
          "props": [
            "P01"
          ],
          "flow": [
            {
              "action": "沈知微抱着箱子回到舱里，脚步发飘，在角落坐下。"
            },
            {
              "speaker": "C04",
              "line": "姑娘，喝口水。脸白成这样，可不像晕船。",
              "delivery": "递过水囊"
            },
            {
              "speaker": "C01",
              "line": "不用。",
              "delivery": "机械地摇头"
            },
            {
              "speaker": "C04",
              "line": "方才船头的话，二爷我隔着舱板，听见了几个字。",
              "delivery": "收回水囊，状似无意"
            },
            {
              "action": "沈知微猛地抬头。胡二爷的笑还挂在脸上，手却停在了半空。"
            },
            {
              "speaker": "C04",
              "line": "沈姓、接应——就这四个字。",
              "delivery": "说得很慢"
            },
            {
              "action": "说出这四个字，他脸上的笑挂不住了。"
            },
            {
              "speaker": "C01",
              "line": "胡老板听见了，打算怎么样？",
              "delivery": "盯着他"
            },
            {
              "speaker": "C04",
              "line": "不怎么样。二爷我就是忽然想起来，我也有对不住沈家的地方。",
              "delivery": "半晌，苦笑"
            },
            {
              "action": "他说完就去理货担，理了半天，一件货也没理出来。"
            },
            {
              "speaker": "C04",
              "line": "当年沈家出事，满城看热闹的人里，有二爷我一个。",
              "delivery": "背对着她，忽然"
            },
            {
              "speaker": "C04",
              "line": "看了，没说话。这就是对不住。",
              "delivery": "声音哑了半度"
            },
            {
              "speaker": "C01",
              "line": "说话的人，后来都怎么样了？",
              "delivery": "轻声"
            },
            {
              "speaker": "C04",
              "line": "没有说话的人。一个都没有。",
              "delivery": "半天才答"
            },
            {
              "action": "舱里静得能听见雾珠子从篷顶滴下来的声音。"
            },
            {
              "speaker": "VO",
              "line": "接应没了，路断了。可这箱子，拼了命也得送进县城。",
              "delivery": "沈知微的心声"
            },
            {
              "speaker": "VO",
              "line": "满城没有一个人说话。所以状纸只能我自己送。",
              "delivery": "沈知微的心声，一字一钉"
            },
            {
              "action": "舱外的芦苇影子从船舷滑过去，岸越来越近，雾越来越薄。"
            }
          ]
        }
      ],
      "hookBeat": [
        1,
        1
      ]
    },
    {
      "ep": 6,
      "targetSeconds": 120,
      "hook": "状纸和旧砚拼出的到底是谁的冤案",
      "cliff": "胡二爷这个身份是真交底，还是又一层伪装",
      "beatsClaimed": [
        "收束"
      ],
      "scenes": [
        {
          "sceneId": "S01",
          "lighting": "雾散近岸",
          "characters": [
            "C01",
            "C02",
            "C03",
            "C04"
          ],
          "props": [
            "P01",
            "P02"
          ],
          "flow": [
            {
              "action": "冷开场特写：皮箱铜扣被一根拇指推开的一瞬。雾开始散了，舱里第一次照进真正的天光，每个人脸上的影子都藏不住了。"
            },
            {
              "speaker": "C03",
              "line": "前头就是渡口，一炷香靠岸。",
              "delivery": "从船头"
            },
            {
              "action": "沈知微站起来。她把皮箱放在舱板正中，当着所有人，打开了铜扣。"
            },
            {
              "action": "没有金银。一摞压得整整齐齐的状纸，状纸上头，一方小小的灵位。"
            },
            {
              "speaker": "C04",
              "line": "状纸……姑娘，你这是要去翻案？",
              "delivery": "倒吸一口气"
            },
            {
              "speaker": "C01",
              "line": "十年前的沈家案。人证物证，我收了十年。",
              "delivery": "声音不大，字字清楚"
            },
            {
              "action": "陆行远走过来，从大衣口袋里取出那方旧砚，轻轻放在状纸上面。"
            },
            {
              "speaker": "C02",
              "line": "砚归原案。证物齐了。",
              "delivery": "像落下一枚棋子"
            },
            {
              "action": "砚底的刻印和状纸上的案号摆在一起，正好对上。"
            },
            {
              "speaker": "C04",
              "line": "这位是……？",
              "delivery": "指着灵位，声音小了"
            },
            {
              "speaker": "C01",
              "line": "我爹。当年顶罪的人。",
              "delivery": "平静得吓人"
            },
            {
              "action": "舱里没人再说话，只有水声从船底流过。"
            },
            {
              "speaker": "C01",
              "line": "你早知道我是谁。",
              "delivery": "看着陆行远"
            },
            {
              "speaker": "C02",
              "line": "船到河心就猜到了。雾里认不出脸，认得出十年不肯放手的人。",
              "delivery": "把话说开了"
            },
            {
              "action": "胡二爷盯着那摞状纸看了很久，忽然长长叹了一口气。"
            },
            {
              "speaker": "C04",
              "line": "得，二爷我也交个底。",
              "delivery": "把货担一放"
            },
            {
              "speaker": "C04",
              "line": "我在县衙当差，管的就是案牍。这趟出来，本是盯着这条水路。",
              "delivery": "说得又快又狠"
            },
            {
              "action": "满舱一静。老周的篙声都停了半拍。"
            },
            {
              "speaker": "C01",
              "line": "盯谁？",
              "delivery": "后退半步"
            },
            {
              "speaker": "C04",
              "line": "盯一个可能带着旧案证物过河的人。可盯了一路，我改主意了。",
              "delivery": "苦笑"
            },
            {
              "speaker": "C04",
              "line": "北门进不去，我领你们走侧门。案牍房的门，我熟。",
              "delivery": "一拍胸口"
            },
            {
              "speaker": "C03",
              "line": "都定了？定了就把话收好——岸上人多。",
              "delivery": "忽然从船头开口"
            },
            {
              "action": "这是老周在船上说的最后一句话。天光照在摊开的状纸上。"
            },
            {
              "speaker": "VO",
              "line": "一船的伪装，到了岸倒都成了同路人。",
              "delivery": "陆行远的心声"
            }
          ]
        },
        {
          "sceneId": "S02",
          "characters": [
            "C01",
            "C02",
            "C03",
            "C04",
            "C05"
          ],
          "props": [
            "P01"
          ],
          "flow": [
            {
              "action": "船帮碰上栈桥的旧木，闷闷一声。岸上的更夫挑着灯笼站在桥头，梆子别在腰里。"
            },
            {
              "speaker": "C05",
              "line": "渡船靠岸——雾散了，各走各路喽。",
              "delivery": "扬声报岸"
            },
            {
              "action": "更夫凑近了打量三人，灯笼抬了抬，又什么都没问地放下了。"
            },
            {
              "speaker": "C05",
              "line": "城门口新添了岗，几位走西巷绕一绕稳当。",
              "delivery": "压低声，像随口一提"
            },
            {
              "speaker": "C04",
              "line": "老哥懂行。",
              "delivery": "笑着拱手"
            },
            {
              "action": "沈知微抱着重新合上的皮箱，第一个踏上跳板。这一次，指节没有发白。"
            },
            {
              "speaker": "C02",
              "line": "走吧。状纸在，路就在。",
              "delivery": "在她身后"
            },
            {
              "action": "胡二爷挑起货担跟上，走两步又回头，朝船头拱了拱手。"
            },
            {
              "speaker": "C04",
              "line": "老周哥，回见。",
              "delivery": "难得正经"
            },
            {
              "speaker": "C03",
              "line": "河上不说回见。要过河，我都在。",
              "delivery": "撑篙调头，头也不回"
            },
            {
              "action": "三个人的影子一前一后进了城门方向的路。更夫的灯笼在他们身后晃了晃，梆子敲了两下。"
            },
            {
              "speaker": "C05",
              "line": "这一船渡的，怕不只是人。",
              "delivery": "望着背影，自语"
            },
            {
              "action": "老周把船撑回河心。雾散后的渡口空空荡荡，只剩栈桥上一串湿脚印，朝着县城。"
            }
          ]
        }
      ],
      "hookBeat": [
        1,
        1
      ]
    }
  ]
}
