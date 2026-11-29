# novel-art 阶段指南
上游：`eternityspring/shuohao-skills` 的 `skills/novel-art`，固定版本 `8af10e0ea1a550e4575666884f4deef780bf38ff`。
本文件收录该阶段原 `SKILL.md` 和所有 `references/` 内容。同步到运行环境后，`<STAGE_DIR>` 或 `{baseDir}` 指 Skill 根目录下的 `scripts/novel-art`；脚本位于其 `scripts/` 子目录。原文中的 `references/` 链接请在本文件下方对应路径标题查阅。

## 上游 SKILL.md

---
name: novel-art
version: 2.0.0
description: |
  给 AI 短剧出美术设定集（场景 + 叙事道具）：场景的设计意图、一致性锚点、光照时段变体、
  空景提示词；道具的戏剧功能、状态变体、尺度参照、白底无手提示词。
  产出 art.json + Markdown + 单页评审报告（含导出 JSON）。
  为 AI 生成而设计，不是实拍——环境和道具都是生成资产，交付的是让它们跨集长一样的一致性方案；
  10 道质量门全部由脚本确定性检查（锚点 3–5、无人无手、白底可抠、尺度短语、提示词英文……）。
  有 novel-outline 的 outline.json 就用 seed 预填场景清单与出现集。
  零依赖、零 API key、不出图——交付的是提示词，出图在下游。
  Use when asked to 场景设定、出场景、环境设定集、场景一致性、scene bibles for AI short drama。
allowed-tools:
  - Read
  - Write
  - Bash
  - Task
  - Glob
triggers:
  - novel-art
  - 美术设定
  - 场景设定
  - 场景道具
  - 出场景
  - 道具设定
  - 环境设定
  - scene bible
  - prop sheet
metadata:
  license: Apache-2.0
  requires:
    bins:
      - node          # >= 18，只用标准库，无 npm 依赖
  runtimes:
    - claude-code
    - codex
---

## novel-art

给 AI 短剧出**美术设定集**：场景 + 叙事道具。**前提刻在骨子里：这是 AI 生成，不是实拍**——没有堪景搭景置景采买，环境和道具都是要被生成几十次还得长一样的资产，所以交付物全部围绕一致性：

| 交付 | 解决什么 |
| --- | --- |
| 一致性锚点（每景 3–5 个） | 观众靠它认场景，QC 靠它核对生成镜头有没有漂 |
| 光照时段变体 | AI 换时段是重新生成不是重新打灯，每个状态落成完整提示词 |
| 空景出图提示词 | 环境和角色是两层资产，参考图里混进人，一致性全毁 |
| 变体机制（variantOf） | 生成新景便宜，但变体复用母场景资产更一致 |
| 道具状态变体 | 皮箱的合上与打开是两张参考图——道具有状态弧，场景没有 |
| 道具尺度参照 | AI 经常把手持道具画成家具尺寸，提示词必须带尺度短语 |
| 道具白底无手 | 道具图要被贴进各种镜头，必须可抠；拿着道具的手是最常见污染 |

`<STAGE_DIR>` = 本文件所在目录。脚本 `<STAGE_DIR>/scripts/novel-art.mjs`，零依赖，`node` 直接跑。

**边界（不做的事）**：不做分镜、不写剧本、不管角色（`novel-characters` 的活）、不排大纲（`novel-outline` 的活）。**道具只收叙事道具**（有特写、跨集、承载剧情的，通常 3–8 件）——场景陈设归场景锚点，一次性手部道具镜头级提示词解决，都不单独建资产。

---

### Step 0 — 定输入

三种输入，优先级从高到低：

1. **outline.json**（novel-outline 的产出）——最优，场景清单、出现集、承载爽点、复用方案都是现成的
2. 小说原文——自己归纳场景清单（主舞台优先，参考 novel-outline 的主场景上限思路：别贪多）
3. 用户手写的场景清单

有 cast.json（novel-characters 的产出）也带上——校验「提示词不含角色名」要用。

### Step 1 — seed 骨架（有 outline.json 才有这步）

```bash
node <STAGE_DIR>/scripts/novel-art.mjs seed <outline.json> > <workdir>/art.json
```

确定性搬运：场景 id/名称/主场景标记/出现集/承载爽点，带复用方案的场景会有 `seedNote` 提示做成变体。**这些事实不要让模型重新想一遍。**

没有 outline.json 就自己按 `references/schema.md` 建清单。

### Step 2 — 逐场景填设定 + 提取叙事道具

每个场景一份，能并发就并发。每份任务拿到：

- `<STAGE_DIR>/references/scene-pass.md` 和 `<STAGE_DIR>/references/schema.md`（读它们，照着做）
- 该场景的骨架 + 原文/大纲里关于这个空间的全部信息
- **同批其他场景的名字**（空间气质要区分开，别都写成同一种破旧）

核心要求都在 scene-pass.md 里，最重的三条：锚点要**可画可认可核对**（「补丁船篷」是锚点，「陈旧的氛围」是形容词）；光照状态**从分集反推**，不写用不上的全家桶；**能做变体就别开新景**。

**叙事道具优先吃大纲**：`outline.json` 从 1.1.0 起带 `props`，`seed` 会把道具表连同「承载什么」「托起哪几个爽点」「哪几集出现」一起搬过来，这一层只填设计字段（尺度、锚点、状态变体、白底提示词）。**大纲没有 props 就从原文提取**，那时这步是模型的活：只收**有特写、跨集出现、承载剧情**的，通常 3–8 件，跟主角数量一个量级。每件按 `references/prop-pass.md` 填：戏剧功能、锚点、状态变体、尺度、白底无手提示词。皮箱这种「跟人走的道具」就该在这——塞进场景锚点和角色画像都不对。

### Step 3 — 校验 ⛔ 不能跳

```bash
node <STAGE_DIR>/scripts/novel-art.mjs validate <art.json> --cast <cast.json>
```

10 道质量门全是代码。场景 + 共用 6 道：锚点 3–5、光照状态 ≥1、**无人**、提示词全英文、不含角色名（给了 --cast 才查）、变体引用完整。道具专属 4 道：**状态 ≥1**、**尺度短语写进提示词**、**反向词禁手**、**设定图纯白背景**。

**有违规逐条修，改完重跑，直到通过。**

### Step 4 — 输出与汇报

```bash
cd <输出目录>
node <STAGE_DIR>/scripts/novel-art.mjs render <剧名>-art.json --md   > <剧名>-art.md
node <STAGE_DIR>/scripts/novel-art.mjs render <剧名>-art.json --html > art-report.html
```

报告界面默认中文；用户要英文界面就加 `--lang en`（或在 art.json 顶层写 `"lang": "en"`，`--lang` 优先）。`render` 默认去 art.json 同级的 `images/<slug>-sheet.png` 找图（场景和道具都找），图在别处就用 `--images <目录>` 指过去——**本 skill 不产生这些文件**，下游出完图重跑一次 render 就能嵌进报告。报告含：KPI 带、场景清单、场景设定卡、道具清单、道具设定卡（锚点核对表 / 状态变体 / 提示词包全带复制按钮）、质量门面板、导出 JSON（下载的就是 art.json 原样）。

汇报一句话说清：几个场景（主场景/变体各几）、几件道具、锚点总数、报告路径；没过的门明说。

**不要说「已出图」**——这一步不存在了，交付的是提示词。

最终落地：

```
<输出目录>/
├── <剧名>-art.json
├── <剧名>-art.md
├── art-report.html                ← 双击就能开
└── images/                        ← 本 skill 不写这个目录
    └── <slug>-sheet.png           ← 下游出完图放这儿，render 会捡起来
```

---

## 三个 skill 的接力

```
novel-outline    → outline.json （什么：结构与分集）
novel-characters → cast.json    （谁：角色资产）
novel-art        → art.json     （哪里 + 手里拿的：美术资产）
```

seed 吃 outline.json 的场景与道具两块（大纲没有 `props` 时道具留空，模型从原文提取），`--cast` 吃 cast.json。三份 JSON 各自的报告都带导出按钮，改完都能喂回各自的 render/validate。

## 边界

- 报告界面内置中英（`--lang`，默认中文、或跟 art.json 的 `lang` 字段）；出图提示词永远英文
- **本 skill 不出图。**`image.sheet` 是给下游的版面指令，版面规格见 `references/sheet.md`
- 场景数量不设硬上限——上限在 novel-outline 的主场景门那里管；这里管的是每个资产的质量
- 道具只收叙事道具，3–8 件为宜——每多一件就多一份跨集一致性维护

## 自测

```bash
node <STAGE_DIR>/scripts/selftest.mjs
```

151 项断言，不调模型、不花额度。10 道质量门每一道都有击穿用例。改完脚本先跑这个。

## 自带样例

`<STAGE_DIR>/examples/渡口-art.json`：《渡口》三场景 + 两件叙事道具（旧皮箱、县衙旧砚）的完整设定，全部质量门通过（含对着 novel-characters 样例 cast 的角色名检查）。当质量基准，也是自测夹具。


## 上游参考文件：references/prop-pass.md

# 道具设定 · 怎么填

给你原文/大纲里与道具相关的全部信息，先**选**再**填**。**只输出 JSON，不要解释、不要围栏。**结构见 `schema.md` 的 props 段。

## 先选：什么配当叙事道具

三个条件**同时满足**才入选：**有特写、跨集出现、承载剧情**。一部剧通常 3–8 件，跟主角数量一个量级。

| 类型 | 归属 | 例子 |
| --- | --- | --- |
| **叙事道具** | 入选，单独建资产 | 皮箱（全剧悬念）、旧砚（爆点实体） |
| 场景陈设 | 场景锚点已覆盖，不入选 | 铜铃、纸灯笼、系缆石桩 |
| 一次性手部道具 | 镜头级提示词解决，不入选 | 一碗茶、一份报纸 |

拿不准就问一句：这件东西被镜头怼着拍过吗？观众记得住它吗？剧情少了它转不动吗？三个都不是就不入选。

## 硬规则

1. **道具的形制按本剧朝代写。**`art.json` 顶层的 `dynasty` 已经定好了，直接沿用——器型、材质、工艺、纹样、装裱方式都有朝代差别，一件道具漂一个世纪，跟它同框的场景就穿帮了。**不许写「古代」这类含糊词**（理由见 `scene-pass.md` 第 1 条）。还没有 `dynasty` 时，从现有场景里推断一个具体的。

2. **`summary` 写戏剧功能，不写商品描述。**「谁碰翻谁的脸的悬念核心」是戏剧功能；「棕色牛皮材质」只是材质。先说它在剧里干什么。

3. **锚点要经得起特写。**道具的锚点比场景的更小更细：绿锈铜扣上的一道新划痕、墨池边的月牙磨痕。特写镜头会把这些放大到全屏，**缺了立刻穿帮，多了核对不过来**——照旧 3–5 个。

4. **状态变体从剧情反推。**皮箱有合上/打开，状纸有藏着/摊开——道具的状态弧跟着剧情走，每个状态一条英文提示词，会各生成一张参考。没有状态变化的道具写一个主状态即可。

5. **尺度必须写死。**`scale` 三档（手持级/桌面级/家具级），`image.prompt` 和 `image.sheet` 里**必须出现对应英文短语**（handheld scale / tabletop scale / furniture scale）——AI 把手持道具画成家具尺寸是高频事故，validate 会对着查。

6. **白底、无人、无手。**道具参考图要被贴进各种镜头，必须纯白背景可抠；**拿着道具的手是最常见的污染**，反向提示词必须禁 hands/fingers。validate 三样都查。

7. **关联要挂上。**`relatedScenes` 挂它主要出现的场景（id 必须存在），`carriedBy` 写谁带着它（自由文本）。这两样进报告，是排生成任务时查「这场戏桌上该有什么」的索引。

8. **提示词永远英文，绝不出现角色名**——图像模型会把它认识的名字画进去。表面处理句跟场景是同一套两档，照抄 `scene-pass.md` 里「要整段带上的是表面处理」那两段之一——按这件东西的保养水平选，御赐的印信和船家的竹篙不是同一档；画风同样不写进提示词。

## 输入格式

```
候选道具线索（从原文/大纲摘出）：
- 沈知微始终抱着一只旧皮箱，指节发白（第 1–6 集，开箱是收束爆点）
- 陆行远口袋里的硬东西，第 3 集掏出是一方旧砚，砚底刻着县衙的印
- 胡二爷的两箱货（挑着走，无特写）
已有场景：S01 渡船船舱、S02 渡口栈桥、S03 对岸芦苇滩
```

上面第三条就该落选——有出场无特写，不承载剧情转折。


## 上游参考文件：references/report-style.md

# 美术报告的设计约定

报告由 `scripts/novel-art.mjs render --html` 生成，样式全部内联在 `renderHtml()` 里。**改样式只改那一处。**

与另外两份报告同一套视觉语言：冷灰印张 + 铁锈红印记，1600 宽，全部平铺可 Cmd+F，零外部依赖，离线双击能开。

## 结构

```
页眉      剧名 · 场景设定集 · 画风 · 质量门徽章 · 导出 JSON
KPI 带    场景数（主场景 + 变体）/ 一致性锚点 / 光照状态 / 复用变体
（病灶横幅）质量门有未过项才出现
01 场景清单    一张总表：ID/类型/出现集/锚点数/光照/变体改动
03 道具清单 04 道具设定卡    有 props 才渲染；道具卡与场景卡同构（状态变体替代光照，徽章显示尺度）
02 场景设定卡  每场景一张大卡（报告的主体）
03 质量门     完整 ✓/✗ 清单
```

## 场景设定卡

**一排两张**（1100px 以下降一列），卡内纵排——这个排法是给截图宣传定的：设定图占满卡宽、位置靠上，两张卡并排截出来就是一张能发的图。

卡内从上到下：卡头（ID + 名称 + 徽章 + 出现集）→ 设计意图（宋体，它是叙事不是参数）→ **环境设定图**（可点，弹层看大图，Esc 或点背景关闭；没出图就占位）→ 变体来源标注（铁锈红底）→ **一致性锚点**（编号列表，`01 02 03` 等宽序号——它是核对表，编号是给 QC 念的）→ **光照与时段**（状态名 + 提示词，每行带复制按钮） → 提示词包（折叠 + 复制，主视角/设定图/反向 + 整卡 JSON）。

## 质量门

11 道（场景与共用 7 + 道具 4），`gateReport()` 渲染时算好烘进页面。无道具的文档四道道具门直接放行并照常显示。特殊处理一条：「提示词不含角色名」在没给 cast.json 时**明说跳过**（面板上写「未提供 cast.json，本门跳过」），不装作查过——静默通过和撒谎只差一步。

## 导出 JSON

与另外两个 skill 同一套：`<script type="application/json" id="scenes-data">` 内嵌原样数据 + 页眉按钮下载。两个坑照旧：`<` 转 `<` 防 `</script` 截断；`revokeObjectURL` 延后调防 Safari 存出空文件。

## 质量底线

- 模型生成的数据一律 `esc()` 转义
- `@media print`：隐藏按钮、提示词全展开、卡片不跨页断
- `prefers-reduced-motion` 关动效
- 中文文案不用单字词（复制/展开/主场景，不写单字）


## 上游参考文件：references/scene-pass.md

# 场景设定 · 怎么填

给你一个场景的骨架（seed 预填了 id/名称/主场景标记/出现集/承载爽点）+ 原文或大纲里关于这个空间的全部信息，产出完整的场景设定。**只输出 JSON，不要解释、不要围栏。**结构见 `schema.md`。

## 先想清楚：这是 AI 短剧，不是实拍

场景不是「找个地方拍」，是**要被生成几十次还得长一样的环境资产**。你写的每个字段都在为一致性服务：

| 字段 | 它在解决什么 |
| --- | --- |
| 锚点 | 观众靠什么认出「又回到这里了」；QC 靠什么判断生成的镜头没漂 |
| 光照状态 | 换时段 = 换提示词重新生成，不是现场重新打灯 |
| 空景 | 人是另一层资产（novel-characters 管），环境参考图里有人，一致性全毁 |
| 朝代 | 建筑形制、家具、器物、纹样共用的那个基准；不定它，每个场景各挑一个世纪 |

## 硬规则

1. **先定朝代，再写场景。**整部剧**一个**具体的真实朝代或年代，写进文档级的 `dynasty`：`明`、`北宋`、`民国`、`唐`。

   **不许写「古代」「古装」「某朝」「架空」这类词。**它们在画面上没有任何对应物——模型读到「古代府邸」只能自己挑一个，于是庭院出成宋、书房出成明、道具出成清，摆在一起不像同一部戏。这跟不许写「架空」是同一条：关于设定的话进不了画面，设定本身才进。

   原文没明说就按线索推断，**推断出一个具体的，不要因为不确定就写含糊的**：官职名、服制、器物、货币、称谓、建筑形制、节令风俗、度量衡都是线索。原著是架空设定时，写它**像**哪个朝代——`明代风格`——而不是写它是架空的。

   定好之后，`image.prompt`、`image.sheet`、锚点描述、光照状态全部按这个朝代写：斗拱样式、家具腿型、窗棂纹样、灯具形制、地面铺装，都有朝代差别。

2. **`summary` 写设计意图，不写户型说明。**「小到人与人躲不开视线的审讯室」是设计意图；「约十平米，六排坐板」只是测量数据。空间要为戏服务，先说它为哪场戏存在。

3. **锚点要「可画、可认、可核对」。**好锚点：补丁船篷、断裂的第七块桥板、绿锈铜铃——生成图里一眼找得到，缺了立刻发现。坏锚点：「陈旧的氛围」「岁月的痕迹」——没法核对的不是锚点是形容词。每个锚点 `name` 短到能进核对表，`desc` 写清位置和特征。

4. **光照状态从分集反推。**这个场景在出现的那些集里经历了什么时段和天气，就写哪些状态。别凭空写一套「白天/夜晚/黄昏」全家桶——用不上的状态是维护负担。

5. **提示词永远英文，永远空景。**`image.prompt` 里明写 empty scene / no people，`negativePrompt` 必须禁人。**绝不出现角色名、作者名、作品名**——图像模型会把它认识的东西画进去。

6. **提示词里不写渲染风格，只写这个地方的状态。**不要出现 `Semi-realistic environment concept art` / `painterly rendering` 这类句子，也不要给 `image.tags` 打 `semi-realistic`、`painterly` 这种风格标。画风是出图那一刻才定的，整批共用一段风格指令由调用方附加——写进每条提示词只会跟当时选的风格打架，而且换风格要逐条改。

   要整段带上的是**表面处理**，它讲的是这个空间被谁在用、用了多久，换任何画风都成立。
   **两档二选一，按这个空间的实际保养水平选**——不是两种画风，是两种事实：

   **A · 日常使用**（民居、客栈、码头、作坊、久无人修的宅子）：
   ```
   Weathered, lived-in materials: chipped paint, water stains, patina on metal, worn wood grain, dust in corners and light shafts; fabric and paper props show creases and age; nothing looks factory-new. Atmospheric depth with haze or volumetric light where the space allows
   ```

   **B · 持续维护**（宫殿、官署、显贵府邸的前厅、新建或刚整修的空间）：
   ```
   Well-kept, actively maintained materials: sound lacquer with an even sheen, swept stone and timber, polished metal fittings, tight joinery, no peeling paint and no water staining; wear confined to the traffic a space like this really takes — thresholds, handrails, the stone directly inside a doorway. Atmospheric depth with haze or volumetric light where the space allows
   ```

   **别把 A 当默认。**一整部戏全上 A，金銮殿会出成漏雨的废殿——实测《状元是买的》里 S06 金銮殿拿到了「漆面剥落」和「门框下部有浅淡水渍」，那是全国维护最勤的一栋建筑。这跟「每条提示词必须逐字包含同一句画风」是同一个错误：把一个该按对象决定的事实，写成了一句对谁都成立的常量。

   选了 B 仍然要写磨损，只是**磨在该磨的地方**：门槛正中、栏杆扶手、台阶踏面——人走出来的，不是年久失修出来的。

   反向提示词打底（按场景再补）：
   ```
   people, human figures, characters, crowds, silhouettes of people, oversaturated colours, sterile showroom cleanliness, warped perspective, melted geometry, floating objects, text, watermark, signature
   ```

   `image.tags` 打底：`environment sheet`、`weathered materials`、`cinematic`——描述这是什么图、什么状态，不描述它用什么笔法画。

   **反向提示词里绝不能禁画风词**（`photorealistic`、`3d render`、`anime` 这些）——出图时选的就可能正是它，禁掉等于自己跟自己打架。

7. **能做变体就别开新景。**AI 生成一个新环境很便宜，但**每多一个独立环境就多一份一致性维护**。outline 里带复用方案的场景（seedNote 会提示），用 `variantOf` + `changes` 挂到母场景上：改时段、换天气、换前景、删道具，桥板细节这类资产直接复用。

8. **不要把角色 skill 的表面处理带进来。**毛孔、皮下散射是皮肤的事；环境的可信度来自**用旧的材质**——掉漆、水渍、包浆、磨白的木纹。「要整段带上的是表面处理」那两档已经写好了，按这个空间的保养水平选一档照抄。

## 输入格式

```
Scene: S01 渡船船舱（主场景）
出现集：1–6　承载爽点：悬念钩、身份揭破、反转、收束

原文/大纲里关于这个空间的信息：
- ……
- ……

同批其他场景：S02 渡口栈桥、S03 对岸芦苇滩
```

同批其他场景要知道名字——空间气质要能区分开，别把每个景都写成同一种「破旧」。


## 上游参考文件：references/schema.md

# art.json 结构

美术设定集（场景 + 叙事道具）的载体。`dynasty` 是文档级的——整部剧一个具体的真实朝代或年代（`明` / `北宋` / `民国`），场景、道具的形制与纹样都按它写；不许填「古代」「架空」这类含糊词，理由见 `scene-pass.md` 第 1 条。**模型只填设计字段**，场景与道具的出现集、承载爽点都由 `seed` 从 outline.json 搬运；大纲没有 `props` 时道具表留空，由模型按 `prop-pass.md` 从原文提取。Markdown 和报告由 `render` 渲染。

```json
{
  "source": "渡口",
  "dynasty": "民国",
  "scenes": [{
    "id": "S01", "name": "渡船船舱", "primary": true,
    "summary": "设计意图：这个空间讲什么故事……",
    "anchors": [{ "name": "补丁船篷", "desc": "……" }],
    "lighting": [{ "state": "晨雾", "prompt": "dense white morning fog ..." }],
    "image": { "prompt": "…", "negativePrompt": "…", "sheet": "…", "tags": [] },
    "variantOf": "S02", "changes": "换背板 + 芦苇前景",
    "usage": { "episodes": [1, 6], "beats": ["悬念钩"] }
  }],
  "props": [{
    "id": "P01", "name": "旧皮箱", "scale": "手持级",
    "summary": "戏剧功能：全剧悬念核心……",
    "anchors": [{ "name": "绿锈铜扣", "desc": "……" }],
    "states": [{ "state": "合上", "prompt": "the suitcase closed ..." }],
    "relatedScenes": ["S01"], "carriedBy": ["沈知微"],
    "image": { "prompt": "…", "negativePrompt": "…", "sheet": "…", "tags": [] },
    "usage": { "episodes": [1, 6], "beats": ["悬念钩"] }
  }]
}
```

## 顶层

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `source` | 是 | 剧名/书名 |
| `scenes` | 是 | 场景数组 |
| `props` | 否 | **叙事道具**数组——只收有特写、跨集、承载剧情的（3–8 件为宜），场景陈设归场景锚点。选法见 `prop-pass.md` |

## 单个场景（以校验器为准）

| 字段 | 必填 | 语言 | 说明 |
| --- | --- | --- | --- |
| `id` | 是 | — | `S01` 格式，全局唯一。用 seed 时沿用 outline 的场景 id |
| `name` | 是 | 中文 | 场景名 |
| `primary` | 是 | — | 是不是主场景 |
| `summary` | 是 | 中文 | **设计意图**：这个空间讲什么故事、要什么感觉，不是户型说明 |
| `anchors` | 3–5 个 | 中文 | **一致性锚点** `{name, desc}`：每次生成都必须出现的可辨识特征。认场景靠它，QC 生成镜头也靠它 |
| `lighting` | ≥1 个 | state 中文 / prompt 英文 | **光照状态**：AI 换时段是重新生成不是重新打灯，每个状态必须落成完整提示词 |
| `image.prompt` | 是 | **英文** | 主视角单图提示词，**必须写明空景无人** |
| `image.negativePrompt` | 是 | **英文** | **必须禁人**（people/figure/…），这是空景的硬保证 |
| `image.sheet` | 是 | **英文** | 环境设定图完整版面指令（见 `sheet.md`），必须整段包含 `scene-pass.md` 两档表面处理句之一 |
| `image.tags` | 是 | 英文 | 标签数组：题材、材质、光照、色板。不打画风标，见 `scene-pass.md` |
| `variantOf` | 否 | — | 变体的母场景 id。AI 生成一个新景很便宜，但**变体复用母场景资产更一致**——outline 里带 reusePlan 的场景优先做成变体 |
| `changes` | variantOf 时必填 | 中文 | 相对母场景改了什么（换时段/换天气/换前景/删道具） |
| `usage` | 否 | — | `{episodes, beats}`，seed 自动填，手写也行 |

## 单件道具（以校验器为准）

| 字段 | 必填 | 语言 | 说明 |
| --- | --- | --- | --- |
| `id` | 是 | — | `P01` 格式，全局唯一 |
| `name` | 是 | 中文 | 道具名 |
| `scale` | 是 | 枚举 | `手持级` / `桌面级` / `家具级`，对应英文短语必须出现在提示词里 |
| `summary` | 是 | 中文 | **戏剧功能**：这件道具承载什么剧情 |
| `anchors` | 3–5 个 | 中文 | 经得起特写的细节特征（铜扣的新划痕、墨池的月牙磨痕） |
| `states` | ≥1 个 | state 中文 / prompt 英文 | **状态变体**：合上/打开、藏着/摊开——每个状态一张参考 |
| `relatedScenes` | 否 | — | 主要出现的场景 id，必须存在 |
| `carriedBy` | 否 | 中文 | 谁带着它，自由文本 |
| `image.prompt` | 是 | **英文** | 白底主视角，**必须带尺度短语、无人无手** |
| `image.negativePrompt` | 是 | **英文** | **必须禁人且禁手**（hands/fingers） |
| `image.sheet` | 是 | **英文** | 设定图版面指令，**必须写明 pure white background** + 同一套两档表面处理句之一 |
| `usage` | 否 | — | `{episodes, beats}` |

## 硬规则（10 道质量门，全是代码）

1. 锚点 3–5 个——少了认不出，多了核对不过来
2. 光照状态 ≥1 且都有英文提示词
3. **空景**：反向提示词必须禁人。环境和角色是两层资产，混在一张图里一致性全毁
4. 出图提示词（主图/反向/设定图/光照）全部英文
5. 提示词不含角色名（`validate --cast cast.json` 才查，不给就明说跳过）
6. 变体引用完整：`variantOf` 指向存在的场景且带 `changes`

道具专属四道：

7. 状态 ≥1 且都有英文提示词
8. 尺度参照写进提示词（scale 枚举对应的英文短语）
9. 反向提示词禁手——拿着道具的手是最常见污染
10. 设定图纯白背景可抠

## 校验

```bash
node scripts/novel-art.mjs validate art.json --cast cast.json
node scripts/novel-art.mjs checkup art.json               # 只打印 10 道门 ✓/✗
```


## 上游参考文件：references/sheet.md

# 设定图的版面规格（场景 + 道具）

`image.sheet` 是**给出图模型的完整版面指令**，本 skill 只负责把它写对，**不负责出图**。
出图在下游（要选模型、画风、画幅，这三件事在这一层一个都答不了）。

下面这些约束必须逐条写进 `image.sheet` 的英文正文。

## 每个场景、每件道具各一张图

### 场景

一张 16:9 横构图，主视角大图 + **底部和右侧的 L 形细节边框**，细线分隔：

```
┌─────────────────────────────┬───────┐
│                             │ 细节 1 │
│      主视角（标准取景）        ├───────┤
│      场景的标准长相            │ 细节 2 │
│      ~72% 宽 × 70% 高        │       │
├─────────┬─────────┬─────────┼───────┤
│  细节 3  │  细节 4  │  细节 5  │       │
└─────────┴─────────┴─────────┴───────┘
```

- **主区（左上，约 72% 宽 × 70% 高）**：主视角 = 这个场景的标准取景 + 第一个光照状态，这就是「这个场景长什么样」的唯一标准答案
- **右列 + 底行**：全部是**细节特写**——一致性锚点和关键材质的近景，右列 2 格、底行 3 格左右
- 每个细节格都必须是主视角那个空间的裁切放大，**不许出现主视角里没有的东西**——提示词里写死 `nothing invented that is not present in the master view`

### 道具

同一套 L 形版面，差别三处：**纯白背景**（每个面板都是，要抠图）、主视角是主状态的四分之三角度、底行放**其他状态 + 侧面正交视图**。全图**无人且无手**——拿着道具的手是最常见污染，出现就重生成。尺度短语（handheld scale 等）必须在提示词里，否则皮箱会被画成衣柜。

提示词字段 `image.sheet`。`render` 默认去 art.json 同级的 `images/<slug>-sheet.png` 找图（`slug` 命令生成安全文件名），
图在别处就用 `--images <目录>` 指过去。本 skill 不产生这些文件，下游出完图重跑 `render` 就能捡起来。

## 三条硬要求

1. **全图空景无人。**提示词里 `Absolutely no people anywhere` 必须在，反向提示词禁人必须在。生成图里出现一个人影就重生成——环境资产里的人洗不掉。
2. **一张图里只能有一个空间。**角色设定图最容易出「一张图两个长相」，环境图的对应崩法是**面板之间空间对不上**（左边六排坐板、右上变成四排）。提示词里写死 `THE SPACE MUST BE IDENTICAL ACROSS ALL PANELS`。拿到图先核对锚点：每个锚点在主视角里找得到吗？
3. **透视要稳。**环境图最常见的废图是几何融化、透视歪斜。反向提示词里 `warped perspective, melted geometry` 必须在（预设自带）。

## 变体场景：提示词里要挂住母场景

`variantOf` 的场景，`image.sheet` 写的是**母场景主视角 + `changes` 的改动描述**，外加一句
`keep the structure, materials and wear identical to the reference image`——那句是写给下游的：
出这张图时要把母场景的成图当参考图挂上去。**变体机制的意义就在这**，从零生成一致不了。

## 画风不在这里

同一部剧的所有场景应该像同一个美术组画的。这靠两件事，**两件都不写进单条提示词**：
表面处理句是写死的一套（见 `scene-pass.md` 里「要整段带上的是表面处理」那一条），
画风则由下游在出图时整批附加同一段指令。写进这里只会跟当时选的那一档打架，
而且换风格要逐条改。


## 上游参考文件：references/test-fixtures/upstream/README.md

# 上游产物夹具

这几份 JSON 是上游 skill 样例的**拷贝**，只给 `scripts/selftest.mjs` 当输入使用，让本 skill 单独拷走也能跑自测。

- `渡口-cast.json` ← `novel-characters/examples/渡口-cast.json`
- `渡口-outline.json` ← `novel-outline/examples/渡口-outline.json`

- 它们不是本 skill 的样例，不要在文档里当样例引用
- 上游样例改了字段，这里不会自动跟上。需要时整份重新拷贝，再跑自测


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
