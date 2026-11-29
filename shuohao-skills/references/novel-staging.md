# novel-staging 阶段指南
上游：`eternityspring/shuohao-skills` 的 `skills/novel-staging`，固定版本 `8af10e0ea1a550e4575666884f4deef780bf38ff`。
本文件收录该阶段原 `SKILL.md` 和所有 `references/` 内容。同步到运行环境后，`<STAGE_DIR>` 或 `{baseDir}` 指 Skill 根目录下的 `scripts/novel-staging`；脚本位于其 `scripts/` 子目录。原文中的 `references/` 链接请在本文件下方对应路径标题查阅。

## 上游 SKILL.md

---
name: novel-staging
version: 1.0.1
description: |
  给 AI 短剧的每一场排开场站位：先从场景图里认出能站能坐的东西（推算到俯视平面上），
  再按剧本给每一场排谁在哪件东西的哪一侧、坐还是站、面朝哪、有没有群演，
  程序写出每一场的开场走位句，分镜这一场第一段照抄它。
  默认交付能拖动调整站位的 HTML 工具报告，页面内可导出 staging.json；JSON 同时作为工作数据保存，Markdown 按需导出。
  8 道质量门全部由脚本确定性检查（认图件数、东西在图上、出场人物不多不少、在场的人落在认出来的东西上、
  同一侧不叠人、群演写明在哪……）。吃 novel-script 的 script.json 和 novel-art 的 art.json 预填骨架。
  零依赖、零 API key。
  Use when asked to 站位、开场站位、群戏站位、谁坐在哪、排座位、走位、blocking、staging for AI short drama。
allowed-tools:
  - Read
  - Write
  - Bash
  - Task
  - Glob
triggers:
  - novel-staging
  - 站位
  - 开场站位
  - 群戏站位
  - 排座位
  - 走位
  - blocking
  - staging
metadata:
  license: Apache-2.0
  requires:
    bins:
      - node          # >= 18，只用标准库，无 npm 依赖
  runtimes:
    - claude-code
    - codex
---

## novel-staging

给 AI 短剧的每一场排**开场站位**：这一场一开始，每个出场的人在哪件东西旁、坐还是站、面朝哪。

**为什么要单独排**：短剧的每一段视频是一次独立生成，各段自己决定谁坐哪。群戏里六个人围一张长桌，第一段桌边多出五个没名字的宾客，第三段端酒坐着的人穿着主角的衣服。分镜的走位句一段接一段地交接，可每一场**第一段**的那一句是分镜自己编的，人看不到、改不动。所以在分镜之前，每场先定一份站位，分镜照抄。

| 交付 | 解决什么 |
| --- | --- |
| 认图结果（每个地点 4–20 件东西） | 站位只落在图上真有的东西旁——提示词里写了、图上没画的高台，人坐上去，每段视频都不一样 |
| 俯视平面 | 在透视的场景图上「桌子北侧」只是桌子后面一小条，前后深浅说不清；摆平了从上往下看，方位一目了然 |
| 开场站位（每场） | 谁开场就在、谁后来才进；坐还是站跟着剧本；主位、对立、孤立用位置说出来 |
| 开场走位句 | 程序按站位写，一字不差交给分镜：「胡二爷坐在第三排坐板上，面朝北；其余座位空着，没有其他人。」 |
| 能调整的报告 | 人在页面上拖动、改坐站和朝向，改完导出就是新的 staging.json，不用手改 JSON |

`<STAGE_DIR>` = 本文件所在目录。脚本 `<STAGE_DIR>/scripts/novel-staging.mjs`，零依赖，`node` 直接跑。

**边界（不做的事）**：不写分镜、不写剧本、不出图。只管**开场那一刻**——中途谁站起来、走到哪，是分镜的事，分镜从这一刻往后接着写。

---

### Step 0 — 定输入

- **script.json**（novel-script 的产出）——硬前提：有哪几场、每场在哪个地点、谁出场、剧本怎么写的
- **art.json**（novel-art 的产出）——地点的名字；还没有图时，按它的锚点和主视角提示词推算
- **outline.json**（novel-outline 的产出）——人物编号对应的名字（C01 → 沈知微）
- **场景图**——每个地点一张，放在 `images/<地点名>-sheet.png`（novel-art 的设定图版面，主视角在左上）。**最好有**：站位要落在图上真有的东西旁。没有图也能先排，但只是草稿（见 Step 2）

### Step 1 — seed 骨架

```bash
node <STAGE_DIR>/scripts/novel-staging.mjs seed <script.json> --art <art.json> --outline <outline.json> > <workdir>/staging.json
```

确定性搬运：地点（按第一次出现的顺序）、每一场的集号场号、在哪个地点、光照时段、出场人物，每个人一条空的站位。**这些事实不要让模型重新想一遍。** 只要其中几集就加 `--eps 1-3`。

### Step 2 — 认图（每个地点一次）

每个地点一份任务，能并发就并发。读 `<STAGE_DIR>/references/read-pass.md`，照着做：看场景图的主视角，认出人会站在旁边、坐在上面的东西，每件写名字、另一种语言、图上的框（`box`）、平面上的位置（`plan`）、能不能坐（`on`）、是不是圆的（`round`），4–20 件，`readFrom` 写 `picture`。

最重的两条：**图里看不到的不写**（提示词里有、图上没有的一律不写）；**`plan` 按透视推算**，不是照抄 `box`。

**还没有图**：按 art.json 的锚点和主视角提示词推算，`readFrom` 写 `prompt`、不写 `box`。报告会标出来；图出来以后重新认一遍、核对站位。

### Step 3 — 排站位（每场一次）

每场一份任务，能并发就并发（同一个地点连着几场的，按顺序排，保持位置连贯）。读 `<STAGE_DIR>/references/staging-pass.md`，拿这一场的剧本、出场人物和这个地点认出来的东西，给 `places` 里每个人填：开场在不在（`present`）、在哪件东西（`item`）的哪一侧（`side`）、沿这一侧多远（`along`）、坐还是站（`posture`）、面朝哪（`facing`）；再填群演（`extras` / `extrasWhere`）和一句 `why`。

最重的三条：**后来才进来的人开场不在**；**剧本没写有别人就没有群演**；**只使用认出来的那些东西**。

### Step 4 — 校验 ⛔ 不能跳

```bash
node <STAGE_DIR>/scripts/novel-staging.mjs validate <staging.json> --script <script.json> --art <art.json>
```

8 道质量门全是代码：每个地点认了图且 4–20 件、东西的名字不重复且框合法（按图认的必须有 `box`）、每一场的地点都有认图结果、出场人物不多不少（给了 `--script` 还核对跟剧本一致）、每个人都定了在不在场且至少一人在场、在场的人落在认出来的东西上且方位坐站朝向合法、同一侧不叠人、群演人数是整数且写明在哪。

**有违规逐条修，改完重跑，直到通过。**

### Step 5 — 默认交付 HTML 工具报告

```bash
cd <输出目录>
node <STAGE_DIR>/scripts/novel-staging.mjs render staging.json > staging-report.html
```

**默认主交付是 `staging-report.html`，完成后直接给用户报告链接或路径，不要只返回 JSON、Markdown 或一段聊天摘要。** `render` 不指定格式时直接输出 HTML，显式 `--html` 仍然支持。`staging.json` 作为工作数据保存，供校验、再次渲染和后续交接；仅在用户需要文本版时执行 `render staging.json --md > staging.md`。

`staging-report.html` 双击就能开，每一场一张俯视平面：

- **拖动**一个人换位置，松手时落在最近那件东西最近的一侧；拖回下面的托盘就是开场不在，从托盘拖进来就是在场
- **点一下**一个人，调整坐着／站着、朝向（八个方位）
- 群演加减、写在哪；开场走位句和这一场的检查跟着实时更新
- 改动存在浏览器里，刷新不丢；**「导出 JSON」**下载改过的 staging.json

把导出的文件覆盖回 `staging.json`，**再跑一次 Step 4**。报告界面默认中文，`--lang en` 出英文界面（走位句改用认图时写的另一种语言名字）。图在别处就用 `--images <目录>` 指过去。

用户也可以用一句话要求调整（「把胡二爷挪到船头」）：照 `staging-pass.md`「按一句话调整」改，只动说到的人，再校验。

### Step 6 — 交给分镜

```bash
node <STAGE_DIR>/scripts/novel-staging.mjs blocking staging.json            # 每场一行：场次 + 开场走位句
node <STAGE_DIR>/scripts/novel-staging.mjs blocking staging.json --lang en  # 英文
```

分镜写每一场**第一段**的开场走位（novel-storyboard 的 `blocking`）时，照抄这一句；之后各段照旧由上一段的段末走位接下去。

先提供 HTML 工具报告链接或路径，再用一句话说清：几个地点（几个按图认的、几个按提示词推算的）、几场、几场有人开场不在、群演多少；没过的门明说。JSON 是配套工作数据，Markdown 不是默认交付项。

最终落地：

```
<输出目录>/
├── staging-report.html            ← 默认主交付，双击打开，拖动调整并导出 JSON
├── staging.json                   ← 工作数据，供校验、渲染和后续交接
└── images/                        ← 本 skill 不写这个目录
    └── <地点名>-sheet.png          ← novel-art 的场景设定图放这儿，认图和报告都使用它
```

---

## 在管线里的位置

```
novel-outline    → outline.json （人物名字）
novel-art        → art.json     （地点 + 场景图）
novel-script     → script.json  （每一场谁出场、怎么演）
novel-staging    → staging.json （每一场开场谁在哪）
novel-storyboard → storyboard.json（每一场第一段的开场走位照抄 staging）
```

seed 吃 script.json，`--art` 给地点名字，`--outline` 给人物名字。novel-storyboard 目前**不自动读** staging.json：使用 `blocking` 命令打出的句子，写进分镜每场第一段的 `blocking`。

## 边界

- 只排开场那一刻；中途换位置归分镜
- 本 skill 不出图；场景图是 novel-art 的设定图出完以后放进 `images/`
- 方位一律按场景说（东南西北、在哪件东西旁），不按画面说（左右）——画面左右由机位推出，机位一换就翻

## 自测

```bash
node <STAGE_DIR>/scripts/selftest.mjs
```

99 项断言，不调模型、不花额度。8 道质量门每一道都有击穿用例；平面几何、拖动落点、走位句、seed、报告（中英界面、转义、嵌图）都覆盖；还会单独拿嵌进页面的那份算法的源码重建一份，核对跟命令行算的一样。改完脚本先跑这个。

## 自带样例

`<STAGE_DIR>/examples/渡口-staging.json`：《渡口》三个地点（渡口栈桥、渡船船舱、对岸芦苇滩）、九场的开场站位，全部质量门通过（对着样例剧本和美术）。样例没有场景图，三个地点都是按设定提示词推算的（`readFrom: prompt`）。当质量基准，也是自测夹具。


## 上游参考文件：references/read-pass.md

# 认图：从场景图里认出能站能坐的东西

每个地点（美术场景）认一次，同一个地点的每一场都使用这一份。认出来的清单就是排站位时能使用的全部东西：每个人落在其中一件东西的哪一侧。所以清单要跟图一致，**图里有的才写**。

为什么看图、不看提示词：图只照提示词画了一部分，提示词里写了、图上没画出来的东西很常见（实测：提示词里有北端主位高台，图上没有，站位就让人坐在一个不存在的高台上，出来的视频每一段都不一样）。视频和分镜图都是照着这张图出的，站位就得落在这张图上。

## 看哪一块

novel-art 的场景设定图是一张 16:9 的版面：**左上约 72% 宽 × 70% 高是主视角**，右列和底行是细节特写。只看主视角那一块认东西；`box` 仍然按**整张图**的宽高量（左上角 0,0，右下角 1,1），报告会把框画在整张图上。

主视角的机位在南侧向北看：图的左边是西、右边是东，越往上（越远）越靠北，越往下（越近）越靠南。

## 写什么

1. **只写人会站在旁边、坐在上面、走过去的东西**：桌、椅、长凳、沙发、床、柜台、台子、台阶、门、窗、屏风、楼梯、栏杆、柱子、船板、大件摆设。墙上的画、桌上的茶杯、灯这类小东西不写，除非它是这个空间里唯一能当参照的东西。
2. **图里看不到的不写。** art.json 的场景提示词和锚点只用来帮你认图里那件东西叫什么——提示词里写了、图上没有的，一律不写；图上有、提示词没写的，照写。
3. **一件东西一条。** 围着桌子摆的一圈椅子不单独写——坐在桌边的人就写在桌子的哪一侧，桌子替它们说了；只有主位那一把、离开桌子单独摆着的椅子、沙发、凳子单独一条（主位决定谁坐主位）。
4. **名字写成走位里说得出口的叫法**，十个字以内，同类的东西用方位或特征分开（「北端主位太师椅」「东侧落地窗」「西墙边的沙发」）。不写人名。另一种语言写进 `alt`。
5. 房间中间一大片空地、门口一块地方，如果没有家具可以当参照，可以写成一条（「大厅中央空地」），框住那块地面。
6. **`box`** 框住这件东西在图上占的地方；被前面的东西挡住一部分的，框看得见的那部分加上被挡住的大致范围。
7. **`plan`** 是把整个房间摆平以后从正上方看：北在上、南在下（机位那一侧）、西在左、东在右。按透视推算真实位置和大小——图上越小、越靠上的东西在平面上越靠北；一张从近处一直伸到远处的长桌，图上是个梯形，平面上是一条南北走向的长条；贴着左墙的东西在平面上靠西。**同一个地点里的东西之间别重叠**，桌子和围着它的椅子之间留出人坐的地方。
8. **`on`**：人能坐在、站在它上面写 true（椅子、长凳、床、台子、台阶、甲板），其余写 false。
9. **`round`**：从正上方往下看是圆的或椭圆的写 true（圆桌、圆地毯、圆形花坛）。人会围着圆的东西一圈站或坐。

数量：4 到 20 件，按从北（图的上方、远处）到南（下方、近处）排。少了排不开人，多了多半是把杯子碗碟也写进来了。

## 写完

`readFrom` 写 `picture`。

```json
{"sceneId":"S01","name":"渡船船舱","readFrom":"picture","items":[
  {"name":"船头撑篙台","alt":"bow poling deck","box":[0.30,0.10,0.55,0.22],"plan":[0.30,0.02,0.70,0.10],"on":true}
]}
```

## 还没有图

novel-art 只交提示词，不出图。图还没出时可以先**按 art.json 推算**：主视角提示词里写了的、锚点里有的大件东西，按提示词里的方位摆到平面上。这样排出来的站位只是草稿——图出来以后，场景里的东西不一定跟提示词一样，要重新认一遍、核对站位。

推算的写法：`readFrom` 写 `prompt`，不写 `box`（没有图可框），其余规则照旧。报告会在这个地点上标「没有图，按设定提示词推算」。


## 上游参考文件：references/report-style.md

# 站位报告的设计约定

报告由 `scripts/novel-staging.mjs render --html` 生成，样式和页面脚本全部内联在 `renderHtml()` 里。**改样式只改那一处。**

跟其余几份报告同一套视觉语言：冷灰印张 + 铁锈红印记，1600 宽，零外部依赖，离线双击能开。跟它们不一样的是**这份报告能调整**：每一场一张俯视平面，人可以拖动，改完导出就是新的 staging.json。

## 结构

```
页眉      剧名 · 开场站位 · 改动状态 · 质量门徽章 ·（有改动才出现）还原 · 导出 JSON
KPI 带    场次（几场有人开场不在）/ 地点（几个按图认的）/ 开场在场人次 / 群演
（病灶横幅）质量门有未过项才出现
01 各场开场站位   每场一张大卡（报告的主体）
02 地点与认出来的东西   每个地点一张卡：场景图 + 东西清单
03 质量门     render 那一刻的 ✓/✗ 清单
```

## 每场一张卡

左边是**俯视平面**（16:10，上北下南、左西右东，方位字在平面外面一圈），右边从上到下：这个地点的场景图（小图）→ 选中的人 → 群演 → 开场走位句（带复制按钮）→ 为什么这么排 → 这一场的实时检查。

- **东西**按 `plan` 画成框，能坐能站的框是铁锈色；圆的画成圆。名字贴在框的左上角、不折行：人站在东西中间时不挡名字。
- **人**是圆点，点上写名字的第一个字，下面写全名；坐着的颜色浅一点；一个小三角指着他面朝的方向。点的位置由「东西 + 哪一侧 + 沿着多远」算出来（`placePoints`），跟走位句永远是一回事。
- **拖动**：按住一个人拖到平面上别处，松手时落在最近那件东西最近的一侧（`nearestPlace`）；松在能坐的东西里面就坐在它上面。拖的时候目标那件东西亮起来，右边场景图上同一件东西的框也亮。换了东西或换了一侧，人自动转过去面朝它；从托盘拖进来的人站着，落在能坐的东西上就坐下（`moveTo`）。
- **托盘**在平面下面：开场不在场的人。拖进平面就是在场，拖回托盘就是开场不在。
- **点一下**一个人：右边出现坐着／站着、朝向（八个方位的罗盘）、移出。
- **群演**：加减按钮 + 「在哪」一行字；人数变成 0 时「在哪」自动清空。
- **实时检查**：每改一次，这一场按跟 `validate` 同一份规则（`sceneProblems`）重算，有问题用铁锈红列出来。

页面上的算法跟命令行是同一份：`stagingCore()` 整个用 `toString()` 嵌进页面。所以 `stagingCore` 的函数体里不许引用外面的任何东西，自测会单独拿它的源码重建一份来核对。

## 改动、保存、导出

- 每次改动存进这台电脑的浏览器（`localStorage`，按文件内容区分），刷新不丢；文件重新 render 过、内容变了，就不再套用旧的改动。隐私模式下存不了，照样能改能导出。
- 页眉显示「页面上改过，还没导出」，导出按钮变成铁锈红实底。
- **导出 JSON** 下载的是改过的 staging.json，喂回 `validate` / `render` / `blocking` 照样能用。两个坑照旧：嵌入的数据里 `<` 转义防 `</script` 截断；`revokeObjectURL` 延后调防 Safari 存出空文件。
- **还原到文件里的版本** 要点两次（第一次变成「再点一次还原」，三秒内再点才还原），防手滑；不使用浏览器的确认弹窗。

## 地点卡

一排两张。场景图（有图才有）上按 `box` 画出认出来的每件东西，鼠标移到清单的某一行或平面上的某件东西，图上对应的框亮起并标出名字。没有图时是占位，写明图应该放在 `images/<地点名>-sheet.png`。`readFrom` 是 `prompt` 的地点标「没有图，按设定提示词推算」。

## 质量底线

- 模型生成的数据一律 `esc()` 转义
- 中文文案不用单字词（坐着／站着、正北／正东，不写单字）
- `@media print`：隐藏按钮、托盘和选中面板
- `prefers-reduced-motion` 关动效


## 上游参考文件：references/schema.md

# staging.json 格式

一份 staging.json 记一部剧（或其中几集）每一场**开场那一刻**谁在哪。中途换位置不记——那是分镜的事，分镜从这一刻往后接着写。

```json
{
  "source": "渡口",
  "lang": "zh",
  "locations": [ … ],
  "scenes": [ … ]
}
```

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `source` | string | 剧名，`seed` 从 script.json 搬过来 |
| `lang` | `zh` / `en` | 工作语言：东西的名字、人名、走位句用哪种语言写。报告界面默认也跟它 |
| `locations` | location[] | 每个地点（美术场景）一条：从它的场景图里认出来的东西 |
| `scenes` | scene[] | 每一场（剧本的场次）一条：开场站位 |

## 坐标系

所有方位都按**场景**说，不按画面说：

- **主视角**（场景图的标准取景）的机位在**南侧**，向北看。所以图的左边是西、右边是东，越往上（越远）越靠北，越往下（越近）越靠南。
- **平面**（`plan`）是把整个房间摆平以后从正上方看：北在上、西在左，0 到 1，从西北角量起——横向从西墙（0）到东墙（1），纵向从北墙（0）到南边机位那一侧（1）。
- 人的位置写成「在哪件东西的哪一侧、沿着这一侧多远」，不写平面坐标。平面上的点由程序按这句话算出来，所以画出来的和写出来的永远是一回事。

## location

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `sceneId` | string | `S01` 格式，对账 art.json 的场景 |
| `name` | string | 地点名，`seed` 从 art.json 搬过来；报告按它找图（`images/<名字>-sheet.png`） |
| `readFrom` | `picture` / `prompt` / null | `picture`：看着场景图认的；`prompt`：还没有图，按 art.json 的锚点和主视角提示词推算的。null = 还没认 |
| `items` | item[] | 4–20 件，按从北到南排 |

### item

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `name` | string | 用工作语言写，十个字以内，写成走位里说得出口的叫法；同类的东西带上方位或特征区分（「北端主位太师椅」「东侧落地窗」）。不重复 |
| `alt` | string | 同一件东西的另一种语言，英文走位句用它 |
| `box` | [左, 上, 右, 下] | 它在图上的位置，0–1，以整张图的宽高为 1。`readFrom` 是 `picture` 时必填；`prompt` 时没有图，不写 |
| `plan` | [西, 北, 东, 南] | 它在平面上占的地方，0–1。按透视推算，不是照抄 box |
| `on` | boolean | 人能坐在、站在它上面（椅子、长凳、床、台子、台阶、船板） |
| `round` | boolean，可选 | 从正上方看是圆的（圆桌、圆地毯）：画成圆，人围着它一圈；不写就看名字里有没有「圆」 |

## scene

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `ep` | number | 集号 |
| `scene` | number | 这一集的第几场，从 1 开始，对账 script.json 的 `episodes[].scenes[]` 顺序 |
| `sceneId` | string | 在哪个地点，对账 `locations[].sceneId` |
| `lighting` | string，可选 | 剧本写的时段光照，`seed` 搬过来，只给人看 |
| `cast` | {id, name}[] | 这一场的出场人物，`seed` 从剧本搬过来，不改 |
| `places` | place[] | 出场人物每人正好一条，顺序就是走位句的顺序 |
| `extras` | number | 除了出场人物还有几个群演。剧本没写有别人就是 0 |
| `extrasWhere` | string / null | 群演在哪（「长桌西侧南端」）；`extras` 是 0 时写 null |
| `why` | string，可选 | 一句话：为什么这么排。报告里显示，给人改的时候参考 |

### place

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` / `name` | string | 照抄 `cast` |
| `present` | boolean | 开场时这个人在不在。后面才进来的写 false |
| `item` | string / null | 照抄这个地点 `items` 里的一个名字；不在场写 null |
| `side` | `north` / `east` / `south` / `west` / `on` / null | 在这件东西的哪一侧；在它上面写 `on`（只有 `on: true` 的东西可以） |
| `along` | number / null | 沿这一侧的位置，0–1：东侧、西侧从北端（0）到南端（1）；北侧、南侧从西端（0）到东端（1）。`side` 是 `on` 时写 0.5 |
| `posture` | `sit` / `stand` | 坐还是站；不在场可以写 null |
| `facing` | 八个方位之一 | `north` / `northeast` / `east` / `southeast` / `south` / `southwest` / `west` / `northwest`；不在场可以写 null |

## 开场走位句

`blocking` 命令和报告按上面的数据写出每一场的开场走位：在场的每个人一句，按 `places` 的顺序，最后一句交代还有没有别人。

> 沈知微站在岸端土坡上，面朝北；老周坐在靠岸的渡船上，面朝南；其余座位空着，没有其他人。

同一件东西同一侧落在同一段的几个人，后面的人会带上「、XX 南侧」说清先后。分镜写这一场第一段的开场走位时，照抄这一句。


## 上游参考文件：references/staging-pass.md

# 排站位：一场戏开场时谁在哪

给每一场排开场站位：这一场一开始，每个出场的人在这个地点的哪件东西旁、坐还是站、面朝哪。分镜这一场第一段的开场走位就照抄它，之后各段的走位从这一句接着往下写——它定下来以后，同一场里谁坐在哪就不会每段变一次。

为什么要先排：短剧的每一段视频是一次独立生成，各段自己决定谁坐哪。群戏里六个人围一张长桌，第一段桌边多出五个没名字的宾客，第三段端酒坐着的人穿着主角的衣服——走位句一字不差地交接也没用，因为每一场第一段的那一句是分镜自己编的。

每场拿到：这一场的剧本（场次的 `flow`）、出场人物（`cast`）、这个地点认出来的东西（`locations[].items`）。

## 规则

1. **先读这一场的剧本，分清谁开场就在、谁是后来才进来的。** 后来才进来的人开场不在（`present: false`）。剧本没写某人进场，就当他开场就在。
2. **坐还是站跟着剧本走**：一开场大家在吃饭、开会、喝茶、乘船，就坐着；站着的人要有理由——刚进门、在伺候、在撑船、被罚站、正要发难。不要为了画面好看让坐着的戏站起来。
3. **按身份和关系排位置**，让观众一眼看懂权力关系：
   - 长辈、掌权的人坐主位（正对入口、地势最高或最中间的那个位置）。
   - 对立的两方隔着桌子相对，或者一坐一站；主角和站在他那边的人在同一侧。
   - 被孤立、被看不起的人坐在最末的位置（离主位最远、靠门的一端），或者干脆站着。
4. **给镜头留路**：这场戏里对话最多的两个人之间不要隔着第三个人；不要把所有重要的人都排在同一侧背对入口。
5. **朝向**：坐着的人一般面朝桌子（东侧的人面朝西）；坐主位的人面朝全场；站着的人面朝他开场时在看、在说话的那个人或方向。
6. **群演**：剧本没写还有别人，就是没有别人，其余座位空着（`extras: 0`）——不要为了「热闹」加人，视频模型会把多出来的位置画成一个个有脸的人。剧本写了满座宾客、旁观的人群，才给群演人数和他们在哪。
7. **只使用认出来的那些东西站位**——认图结果里没有的家具不要发明，剧本里提到、图上没有的也不要使用。同一侧的几个人沿这一侧排开（`along` 至少拉开 0.12），不叠在同一个点上。只有 `on: true` 的东西才能写 `on`。围着桌子坐的人落在桌子那一件的哪一侧（「坐在长餐桌东侧」），不要落在「椅子」上。
8. **前后几场连着在同一个地点**（一路坐船、一顿饭分几场）：没有剧情让人换位置，就照上一场的位置排，只改朝向和坐站。观众记得谁坐在哪。
9. **写一句 `why`**：为什么这么排（谁开场不在、谁坐主位、为什么站着）。报告里显示给人看，人改的时候知道原来的考虑。

## 按一句话调整

有人说「把胡二爷挪到船头」「萧老太太改成站着」时，是在**现在的站位上按要求改**，不是重新排：要求说到的人和东西才动，其余每个人的 `item`、`side`、`along`、`posture`、`facing` 和群演一律照抄现在的。要求是人定的，跟剧本或上面几条冲突时按要求来；要求里说的东西认图结果里没有，就落在最接近的那件上，并在 `why` 里说一句。改完照样跑 `validate`。

更快的做法是直接在报告页面上拖：见 SKILL.md 的 Step 5。

## 写法

```json
{
  "ep": 1, "scene": 2, "sceneId": "S01",
  "cast": [{"id":"C01","name":"沈知微"}, {"id":"C04","name":"胡二爷"}],
  "places": [
    {"id":"C01","name":"沈知微","present":false,"item":null,"side":null,"along":null,"posture":null,"facing":null},
    {"id":"C04","name":"胡二爷","present":true,"item":"第三排坐板","side":"on","along":0.5,"posture":"sit","facing":"north"}
  ],
  "extras": 0,
  "extrasWhere": null,
  "why": "沈知微随后进舱，开场不在；胡二爷带着货担坐第三排。"
}
```

`cast` 是 `seed` 搬来的，不改；`places` 里每个出场人物正好一条。字段的完整说明见 `schema.md`。


## 上游参考文件：references/test-fixtures/upstream/README.md

# 上游产物夹具

这几份 JSON 是上游 skill 样例的**拷贝**，只给 `scripts/selftest.mjs` 和自带样例当输入使用，让本 skill 单独拷走也能跑自测。

- `渡口-script.json` ← `novel-script/examples/渡口-script.json`
- `渡口-art.json` ← `novel-art/examples/渡口-art.json`
- `渡口-outline.json` ← `novel-outline/examples/渡口-outline.json`

- 它们不是本 skill 的样例，不要在文档里当样例引用；本 skill 的样例是 `examples/渡口-staging.json`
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
