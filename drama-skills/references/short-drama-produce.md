# short-drama-produce 阶段指南
上游：`zenstory-ai/drama-skills` 的 `skills/short-drama-produce`，固定版本 `9d5406fe11249a76aa4039c819e1b9f8d6ee245c`。
本文件收录该阶段原 `SKILL.md` 和所有 `references/` 内容。同步到运行环境后，`<STAGE_DIR>` 或 `{baseDir}` 指 Skill 根目录下的 `scripts/short-drama-produce`；脚本位于其 `scripts/` 子目录。原文中的 `references/` 链接请在本文件下方对应路径标题查阅。

## 上游 SKILL.md

---
name: short-drama-produce
description: 在创作者明确确认后，单条或按批调用已配置接口执行图片、视频、配音或配乐生成并保存产物与运行记录。用于“生成图/视频/配音/音乐”“开始跑图/跑视频”“把定稿提示词送去生成”；不写提示词、不改台词，不把预览或定稿当扣费确认。
license: MIT
---

# 确认后生产

本技能负责在创作者明确确认后，把定稿提示词与生成参数发往运行环境配置好的生成接口（adapter），并将产物与运行记录落入 `剧集/<EP>/制作成果/`。图片提示词归 `short-drama-image-prompts` 技能，视频提示词归 `short-drama-video-prompts` 技能，台词归 `short-drama-write` 技能，角色音色设定归 `short-drama-assets` 技能。

## 快速开始

只有在用户明确要求调用接口生成后，才建立临时生成任务单（任务单本身不作为第六份创作文档留存）：

- **来源提取与参考绑定**：指定 `source` 与 `source_entry`（`IMG-*`、`SHOT-*`、`MOTION-*`、`GROUP-*` 或可选 `MUSIC-*`）时，工具自动从该二级标题段落提取可复制提示词与已落盘 `REF-...` 绑定，并按条目段落计算摘要（修改后续镜头不会连坐作废前序确认码）；详细字段规则见 [生成接口协议规范](references/adapter-contract.md#任务单格式job-json)。

> 下文命令中 `<STAGE_DIR>` 指本 `SKILL.md` 所在目录，`<PYTHON>` 指 Python 3.9+ 解释器（Unix/macOS 用 `python3`，Windows 用 `py -3` 或 `python`）。

多条资产优先走**批次确认工作流**，先汇总预览整批清单，未确认前绝不发起任何外部扣费调用：

```bash
<PYTHON> "<STAGE_DIR>/scripts/production_tool.py" prepare-batch <project> --jobs <job-1.json> <job-2.json>
```

## 确认工作流（推荐批次确认，兼容单任务）

1. **建立任务单并预览**：
   - **批次模式（多镜/整集推荐）**：按小批或单集建立一组任务单，运行 `prepare-batch` 一次性汇总展示本批总条数、目标接口/模型、时长或尺寸参数与全部输出路径预览。
   - **单任务模式**：单张补图或单条重跑时运行 `prepare` 展示该条完整预览。
2. **创作者一次性确认本批（或单条）预览**：等创作者亲眼看到预览清单后明确回复确认，再运行 `confirm` 写入确认回执（笼统的“继续”“预算够用”、上游已定稿或旧确认码均不算本次确认，严禁代填）。对应条目段落、参考文件、参数或输出路径一旦改动，原确认码自动失效。
3. **执行生成**：运行 `run-batch` 顺序执行已确认批次（指定 `--batch-id` 断点续跑时自动跳过当前指纹下已成功且本地产物完好的条目，可选 `--continue-on-error` 遇错继续执行剩余项；单条运行 `run`）。工具在核销确认码前先完成本地配置与参数预检；若因缺少环境变量等本地预检拦截而未发出任何远端请求，确认码保持有效可直接修复环境后重试。已实际发起远端请求的任务无论成败均核销当次确认码。

## 命令

详细字段与接口协议见 [生成接口协议规范](references/adapter-contract.md)，命令行由 [production_tool.py](scripts/production_tool.py) 提供：

```text
<PYTHON> "<STAGE_DIR>/scripts/production_tool.py" prepare-batch <project> --jobs <job-1.json> <job-2.json> [--batch-id <batch_id>]
<PYTHON> "<STAGE_DIR>/scripts/production_tool.py" confirm <project> [--batch-id <batch_id>] --confirmation "CONFIRM BATCH <batch_id> <code>"
<PYTHON> "<STAGE_DIR>/scripts/production_tool.py" confirm-batch <project> [--batch-id <batch_id>] --confirmation "CONFIRM BATCH <batch_id> <code>"
<PYTHON> "<STAGE_DIR>/scripts/production_tool.py" run-batch <project> (--batch-id <batch_id> | --job-ids <id>...) --adapter-config <outside-project-config.json> [--continue-on-error]

<PYTHON> "<STAGE_DIR>/scripts/production_tool.py" prepare <project> --job <job.json>
<PYTHON> "<STAGE_DIR>/scripts/production_tool.py" confirm <project> --job-id <id> --confirmation "CONFIRM <id> <code>"
<PYTHON> "<STAGE_DIR>/scripts/production_tool.py" run <project> --job-id <id> --adapter-config <outside-project-config.json>
<PYTHON> "<STAGE_DIR>/scripts/production_tool.py" status <project> (--job-id <id> | --batch-id <batch_id>)
<PYTHON> "<STAGE_DIR>/scripts/production_tool.py" collect <project> --job-id <id> --adapter-config <outside-project-config.json>
<PYTHON> "<STAGE_DIR>/scripts/production_tool.py" audit <project>
```

同一任务单存在未结清的 `running` 记录时，禁止重新执行 `prepare`、`confirm` 或 `run`。

## 输入选择

- **图片（`image`）**：读取 `图片提示词.md` 的 `IMG-*`（角色/场景/道具设定图及状态图，含尾帧）或 `分镜.md` 的 `SHOT-*`（读取 `### 首帧提示词` 生成单镜首帧；支持多候选图的接口可单任务产出 1–16 张候选图）。图片落入 `剧集/<EP>/制作成果/images/` 后，`short-drama-storyboard` 技能可将其绑定为 `用途：起始帧` 的 `REF-...`。
- **视频（`video`）**：读取 `视频提示词.md` 的 `MOTION-*` 或多镜合生分组 `GROUP-*`（`GROUP-*` 组级 `输入参考图` 可选，写出时按同规则核验并拦截 `待补参考图`，同样支持可选 `参考音频`；多镜合生时直接指定 `GROUP-*`，勿拿单个成员 `MOTION-*` 代替整组）。内置文档解析器仅读取参考图片与角色参考音频，标着“待续接、不可提交”的 `MOTION-*` 按 `short-drama.json` 中 `continuation_route` 分流：
  - 尚未设置：请创作者在 `independent_starts`（每段从各自定稿起始帧独立生成）与 `relay_external`（后续段在支持参考视频的外部工具提交，本技能只跑第一段）之间二选一，交 `short-drama` 技能写入配置。
  - `independent_starts`：交 `short-drama-storyboard` 技能补齐切点起始帧 → 本技能生成该图（或截取上一段尾帧）并经创作者确认 → 交 `short-drama-video-prompts` 技能改写为可提交提示词 → 预览确认后生成。
  - `relay_external`：不为后续段建单，直接列出每段需上传的上一段成片与尾帧路径。
- **配音（`tts`）**：从 `剧本.md` 读取台词原句与情绪括注，不改台词正文。支持参考录音的语音接口可固定角色定稿参考音频；使用预设音色 ID 的接口按《视觉设定.md》登记的声线与情绪/语速参数合成。
- **音乐（`music`）**：读取 `视频提示词.md`（或独立配乐文档）已确认的成片配乐条目。推荐指定 `source_entry: "MUSIC-..."` 从对应二级标题下的 `### 可复制提示词` 自动提取提示词并启用条目级摘要（修改其他视频镜头不会作废配乐确认码）；省略 `source_entry` 时保持整文件摘要向后兼容。人声歌曲传定稿 `lyrics`，纯配乐不传歌词；音轨铺入时间线、循环与人声闪避交 `short-drama-edit` 技能处理。

批量生产建议按单集（或单集内的首帧、视频镜头）建立 `prepare-batch` 批次，避免把整季几十集塞进同一个确认包。额度有限时按集拆批，一集的镜头全部跑完再建下一集，避免按资产类别横铺多集导致额度中途用完时手里没有能剪的整集。

## 生成接口与凭据安全

- **配置与密钥隔离**：生成接口配置文件存放在项目目录之外，API 密钥只从环境变量或系统凭据库读取，项目文件夹与创作台界面绝不保存任何密钥。
- **能力显式声明**：在接口配置中优先显式声明 `reference_roles` 或 `audio_capable`（例如 `"audio_capable": true`），不依赖适配器脚本文件名即可接入自定义或外置接口。
- **外置适配器版本锁定（安全红线）**：使用外置适配器包（如规划中的 `drama-providers`）时，**必须锁定精确版本号**（如 `drama-providers==X.Y.Z`）或指向明确核验过的本地脚本路径；**严禁**在携带真实付费 API Key 的环境下直接运行未锁版本的浮动远端包（如裸 `uvx drama-providers` 或 `@latest`）。
- **硬门禁与软门禁**：扣费确认码、路径/符号链接隔离、凭据拦截、能力核验等 100% 确定性检查保持硬门禁；`prepare` / `prepare-batch` 返回的 `warnings`（如覆盖已有产物、配乐未用 `MUSIC-*` 条目级摘要、未设 `prompt_language` 等）为软门禁提醒，请 Agent 在请创作者确认前重点核查。
- **通用协议与内置接口**：任何符合标准输入输出协议的自定义脚本均可接入（见 [生成接口协议规范](references/adapter-contract.md)）；开箱即用的内置零依赖图片、视频、音乐与语音接口清单、环境变量及各供应商特有参数详见 [内置生成接口说明](references/builtin-providers.md)。

## 中断恢复与下游衔接

异步任务拿到供应商返回的任务 ID 后，会在开始轮询前先落盘写入 `handle_path`。中途断网或轮询中断时，先运行 `audit` 检查是否存在 `orphaned_provider_job`（`action: collect_before_retry`），再用 `collect` 直接取回原远端任务结果（不重复扣费，也不消耗新确认码）；仅当远端任务确已失败且无法取回时，才对 `retryable` 任务重新确认重跑。

运行完成后如实汇报产出路径、媒体类型与运行状态；若问题出在提示词或参考素材本身，退回对应上游技能修订。后续套剪成片转 `short-drama-edit` 技能，成片审片转 `short-drama-review` 技能。


## 上游参考文件：references/adapter-contract.md

# 生成接口协议规范

内置文档解析器从五份创作文档读取提示词、参考图片与角色参考音频，暂不直接解析参考视频；需续接上一段视频的镜头按 `SKILL.md` 中的 `continuation_route`（`independent_starts` 或 `relay_external`）分流处理。

## 任务单格式（Job JSON）

```json
{
  "schema_version": "1.0",
  "job_id": "EP001-MOTION001-video",
  "modality": "video",
  "adapter": "studio-video",
  "source": "剧集/EP001/视频提示词.md",
  "source_entry": "MOTION-EP001-001",
  "outputs": ["剧集/EP001/制作成果/video/SHOT-EP001-001.mp4"],
  "parameters": {"duration": 5, "ratio": "9:16", "prompt_language": "zh-CN"},
  "overwrite": false
}
```

- `modality`：必填，取值为 `image`、`video`、`tts`（单句角色配音）或 `music`（单段成片配乐或主题曲）。
- `source` 与 `source_entry`：指向 `剧集|episodes/<EP>/` 下的创作文档时，`图片提示词.md` 选 `IMG-*`（`image`），`视频提示词.md` 选 `MOTION-*` 或 `GROUP-*`（`video`；`GROUP-*` 的组级 `输入参考图` 可省略，一旦写出则与 `MOTION-*` 按同一规则校验并拦截 `待补参考图`），`分镜.md` 选 `SHOT-*`（`image`，读取 `### 首帧提示词`）。
  - **`music` 条目提取（可选 `MUSIC-*`）**：`music` 任务读取 `视频提示词.md` 或独立配乐 Markdown 文档时，可选指定 `source_entry: "MUSIC-..."`（对应 `## MUSIC-...` 二级标题下的 `### 可复制提示词`），自动提取配乐提示词并启用条目级摘要，使编辑视频镜头不再作废已确认配乐任务；省略 `source_entry` 时仍保持整文件摘要向后兼容（不可填 `MOTION-*` 或 `GROUP-*`）。
  - **自动提取与一致性核对**：指定有效 `source` + `source_entry` 时，若省略 `prompt` 或 `reference_bindings`，`prepare` / `prepare-batch` 会从目标二级标题段落自动提取可复制提示词及项目内已有的 `REF-...` 绑定（按文档 `用途` 自动转为 `first_frame` / `last_frame` / `reference_image` 及 `reference_audio`；`reference_video` 仅用于手动填写的任务单；`MUSIC-*` 条目无参考绑定）；手动填写时逐项核对与源条目完全一致。
  - **条目级摘要**：带 `source_entry` 的 Markdown 源文档按该二级标题段落计算字节摘要，修改同一文档中其他条目的内容不会令当前条目的确认码失效，也不会在 `audit` 中把其他已完成镜头标为 `job_inputs_changed`；无 `source_entry` 的源文档与所有媒体参考文件按整文件字节摘要核验。
- `reference_bindings`：0–16 条按序排列的参考素材绑定，每条包含 `slot_id`、从 1 连续递增的 `order`、项目相对路径 `path`、非空名称 `label`（支持中文、英文或字母数字标签，如 `女主定妆照`、`USB`、`Lead Hero`）、接口角色 `role`，以及互不重叠的非空列表 `may_control` 与 `must_not_control`。
  - 唯一性按 `(path, role)` 组合校验：允许循环镜头将同一静帧同时绑定为 `first_frame` 与 `last_frame`，禁止同一 `(path, role)` 重复绑定。
  - `MOTION-*` 与 `GROUP-*` 条目下的 `参考音频` 排在图片绑定之后写入，`role` 固定填 `"reference_audio"`，`character` 原字照抄文档里的 `角色` 名。
  - 从 `分镜.md` 生成 `SHOT-*` 首帧图时，允许跳过尚未生成文件的 `PLAN-...` 项，其余 `REF-...` 仍须从 1 连续编号。
- `references`：0–16 条项目相对文件路径；省略时按 `reference_bindings` 顺序逐槽位推导（循环镜同图不同用途保留对应槽位顺序），手动填写时须与 `reference_bindings` 槽位路径顺序（或按序去重结果）一致。
- `outputs`：1–16 条不重复的输出路径，落在项目根目录 `production/` 或 `剧集|episodes/<EP>/制作成果|production/` 下，扩展名与 `modality` 匹配。
- `parameters`：生成参数对象（凡疑似密钥、Token 的键名一律拦截）。图片与视频任务填入 `prompt_language`（该字段仅供请求拼装器使用，不转发给供应商接口）。
- `overwrite`：目标路径已有同名文件时，仅明确设为 `true` 才允许覆盖。

## 批次预览与确认

- `prepare-batch <project> --jobs <job1.json> <job2.json> ... [--batch-id <batch_id>]`：逐条校验任务单并生成批次清单（写入 `.short-drama/production/batches/<hash>.json`），返回本批条数、目标 `adapter` / 模型汇总、时长与画幅/尺寸摘要、全部 `outputs` 预览以及整批一次性确认口令 `"CONFIRM BATCH <batch_id> <code>"`。
- `confirm <project> [--batch-id <batch_id>] --confirmation "CONFIRM BATCH <batch_id> <code>"`（或 `confirm-batch <project> [--batch-id <batch_id>] --confirmation "CONFIRM BATCH <batch_id> <code>"`）：核验整批任务单与各自输入摘要未变动后，一次性为批内全部任务写入确认回执。
- `run-batch <project> (--batch-id <batch_id> | --job-ids <id>...) --adapter-config <config.json> [--continue-on-error]`：按顺序依次执行各条已确认任务并返回汇总状态；默认遇错即停，传 `--continue-on-error` 时继续执行剩余项；指定 `--batch-id` 中断重跑时，自动跳过当前任务指纹下已成功且本地产出完好的条目。
- `status <project> (--job-id <id> | --batch-id <batch_id>)`：查询单条任务或整批任务汇总状态。

## 生成接口配置

将接口配置文件存放在项目目录之外（将 `<ADAPTER_SCRIPT>` 替换为项目外的自定义适配器脚本路径或 `<SKILL_DIR>/scripts/provider_adapters.py`；Windows 下可将 `"python3"` 替换为 `"py", "-3"` 或 `"python"`）：

```json
{
  "adapters": {
    "studio-image": {
      "command": ["python3", "<ADAPTER_SCRIPT>"],
      "timeout_seconds": 600
    },
    "studio-video": {
      "command": ["python3", "<ADAPTER_SCRIPT>"],
      "timeout_seconds": 3600,
      "audio_capable": true,
      "reference_roles": [
        "first_frame",
        "last_frame",
        "reference_image",
        "reference_video",
        "reference_audio"
      ]
    }
  }
}
```

- `command`：参数数组（直接进程调用，严禁拼成 shell 字符串）；`timeout_seconds`：允许范围 `1–3600` 秒。API 密钥只从环境变量或系统凭据库读取，严禁写进配置文件。
- **能力声明优先（`reference_roles` 与 `audio_capable`）**：`production_tool.py` **优先**读取配置文件中的显式能力声明，不再要求自定义或外置适配器脚本命名为 `provider_adapters.py`：
  - `reference_roles`（可选字符串列表）：显式白名单，声明该配置接受的全部参考 `role`，未列出的 `role` 会在核销确认码前拦截。
  - `audio_capable`（可选布尔值）：显式声明该配置是否接受 `reference_audio`。未配置 `reference_roles` 时，设 `"audio_capable": true` 即可放行 `reference_audio`（不限制视觉自定义 `role`）；设 `"audio_capable": false` 则显式禁用 `reference_audio`（覆盖内置默认）。若同时写 `reference_roles` 与 `audio_capable: false` 且列表里含 `reference_audio`，会被视为配置冲突并在提交前拦截。
  - v1.x 向后兼容回退：仅当 `reference_roles` 与 `audio_capable` 均未显式声明时，内置 `provider_adapters.py` 的 `seedance` / `minimax-h3` 命令继续沿用默认视频能力集（详见 [内置生成接口说明](builtin-providers.md)）。
- **外置适配器安全规则（严禁未锁版本运行）**：接入独立外置适配器包（例如规划中的 `drama-providers`）时，**必须锁定精确版本**（如 `["uvx", "--from", "drama-providers==1.2.3", "drama-providers", "seedance"]` 或先安装锁定版本 `pip install drama-providers==1.2.3`）或直接指定经过核验的本地脚本路径。**严禁**在配置了真实付费 API 密钥的环境中使用未锁版本的浮动远端包（如裸 `uvx drama-providers` 或 `@latest`），防止上游漂移或供应链劫持直接接触生产密钥。

## 硬门禁与软门禁边界

- **硬门禁（阻断执行，提交前失败且不核销确认码）**：仅保留 100% 确定性的财务与安全约束——精确确认码与指纹校验、项目路径/符号链接/工作区边界、密钥键名拦截、输出扩展名与覆写保护、待补参考图拦截、以及 `reference_roles` / `audio_capable` 能力核验。
- **软门禁（`warnings` 数组提醒 Agent 核查，不阻断）**：启发式与提示性检查通过结构化 `warnings` 返回，提醒 Agent 重点确认后再推进，包括 `overwrite_existing_output`（`overwrite: true` 且目标文件已存在）、`music_whole_file_hash`（`music` 读取 `视频提示词.md` 但未指定 `MUSIC-*` 条目）、`missing_prompt_language`（含参考绑定但未传 `prompt_language`）以及 `unpinned_remote_adapter`（检测到 `uvx`/`pipx`/`npx` 未锁定精确版本号）。

## 标准输入协议（stdin）

生成接口进程从 `sys.stdin.buffer` 读取 UTF-8 JSON，除已确认任务单字段外还包含：

- `run_id`：单次运行请求的唯一标识（`collect` 时沿用原 `run_id`）。
- `project_root`：`run` 专属临时只读快照目录（含已确认的 `source` 与 `references` 副本，结束后自动清理）。
- `output_root`：当次运行的临时中转目录，产出文件须直接写成该目录下的普通文件。
- `handle_path`：异步接口拿到远端任务号后，必须在**开始轮询之前**先原子写入 `{"provider_job_id": "<id>"}`，以便断连后通过 `collect` 找回结果。
- `collect_provider_job_id`：仅在 `collect` 时传入；只查询下载该既有远端任务结果，严禁重新提交生成请求。

内置请求拼装器会在核验文件头签名与体积上限（单图 30MB、单视频 50MB、单音频 15MB、Base64 合计 64MB）后编码本地参考素材；当提示词正文尚未完整声明目标接口的原生参考槽位（或原生多段参考结构，各内置接口判定细则见 [内置生成接口说明](builtin-providers.md)）时，按 `parameters.prompt_language` 自动追加参考素材用途说明，已完整声明时不再重复追加。

## 标准输出协议（stdout）

生成成功时，向标准输出打印 UTF-8 JSON：

```json
{
  "outputs": [
    {
      "target": "剧集/EP001/制作成果/images/SHOT001.png",
      "source": "<OUTPUT_ROOT>/result.png"
    }
  ],
  "provider_job_id": "optional-public-id"
}
```

`outputs` 的 `target` 顺序须与确认任务单完全一致；`source` 须为 `output_root` 下直接生成的普通文件（禁止符号链接）。

生成失败时，只允许向标准输出打印白名单内的脱敏错误摘要（严禁包含密钥、请求头、长响应报文、提示词原文或本机绝对路径）：

```json
{
  "error": {
    "provider": "studio-video",
    "category": "invalid_request",
    "code": "invalid_job_parameter",
    "http_status": null,
    "request_id": null,
    "retryable": false,
    "submitted": false,
    "detail": "PROVIDER_MODEL is required"
  }
}
```

- `detail`（可选字符串）：仅限单行简短参数或配置错误说明（不超过 160 字符，且已剔除任何密钥/Token、Authorization 头、URL 与本机路径），帮助定位缺了哪个参数或环境变量。
- `submitted`（可选布尔值）：当接口在本地参数/环境变量预检阶段即报错返回 `submitted: false`（且未产生 `http_status` 与 `handle_path`）时，`run` 不会作废当次确认回执，修复本地配置后可直接重跑；一旦远端请求已发出，确认码立即核销。

## 运行记录核查（audit）

运行 `production_tool.py audit <project>` 会核查本地运行记录、任务输入摘要与产出文件字节，报告失败记录、未取回的远端任务 `orphaned_provider_job`（`action: collect_before_retry`）、运行中请求 `running_attempt`、重复内容 `repeated_content`、已被新结果替代的 `superseded`、输入已变更 `job_inputs_changed` 以及产出缺失或手工改动，并返回 `quality_verdict: not_assessed`。


## 上游参考文件：references/builtin-providers.md

# 内置生成接口说明

内置脚本 `<SKILL_DIR>/scripts/provider_adapters.py` 仅使用 Python 3.9+ 标准库与供应商公开 HTTP 接口通信，通用输入输出协议与参考素材体积限制见 [生成接口协议规范](adapter-contract.md)（离线模拟测试夹具仅保存在仓库测试目录中，不随技能包分发）。

> 跨平台说明：将下文示例中的 `<SKILL_DIR>` 替换为本技能实际安装目录；Windows 下可将 `"python3"` 替换为 `"py", "-3"` 或 `"python"`。

## OpenAI 图片（GPT Image）

```json
{"command": ["python3", "<SKILL_DIR>/scripts/provider_adapters.py", "openai-image"], "timeout_seconds": 600}
```

- **必填环境变量**：`OPENAI_API_KEY`；模型 ID 须由 `parameters.model` 或 `OPENAI_IMAGE_MODEL` 显式配置（如 `gpt-image-2.6`，代码不硬编码任何模型版本；旧子命令 `"gpt-image-2"` 仅作向后兼容别名保留）。
- **可选环境变量**：`OPENAI_BASE_URL`（HTTPS 地址覆盖，默认 `https://api.openai.com/v1`）。
- **任务与路由**：`modality` 为 `image`，单次支持产出 1–16 张同格式图片（`.png`、`.jpg`/`.jpeg` 或 `.webp`），自动按 `n = len(outputs)` 请求并逐张解码 `b64_json` 写入临时中转目录。无参考图时调用 `POST /images/generations`；带 1–16 张参考图时调用 `POST /images/edits`（`image[]` 表单上传）。模型解析优先级为 `parameters.model` > `OPENAI_IMAGE_MODEL`（均缺失时在请求前安全失败）。
- **支持参数**：`model`（必填，或在环境变量 `OPENAI_IMAGE_MODEL` 中配置）、`width` + `height`（自动拼成 `size`）或直接传 `size`，另支持 `quality`、`background`（`auto` / `opaque` / `transparent`，按实际所选模型能力透传）与 `moderation`。

官方文档：[图片生成接口](https://developers.openai.com/api/reference/resources/images/methods/generate)、[图片编辑接口](https://developers.openai.com/api/reference/resources/images/methods/edit)。

## Seedance

```json
{"command": ["python3", "<SKILL_DIR>/scripts/provider_adapters.py", "seedance"], "timeout_seconds": 3600}
```

- **必填环境变量**：`ARK_API_KEY`、`SEEDANCE_MODEL`（账号已开通的模型或接入点 Endpoint ID）。
- **可选环境变量**：`SEEDANCE_BASE_URL`（默认 `https://ark.cn-beijing.volces.com/api/v3`）、`SEEDANCE_POLL_INTERVAL`（默认 `5` 秒）、`SEEDANCE_TIMEOUT_SECONDS`（默认 `1800` 秒）；`SEEDANCE_ALLOWED_RATIOS`、`SEEDANCE_MIN_DURATION` 与 `SEEDANCE_MAX_DURATION` 用于按当前接入点收窄画幅与时长范围（须成对配置起止秒数；未配置时回退内置合法全集 `16:9,4:3,1:1,3:4,9:16,21:9,adaptive` 与 `1–30` 秒）。
- **任务与多模态参考**：`modality` 为 `video`，单次产出 1 个 `.mp4`。可选传 `duration`（`duration: -1` 用于自适应时长或 2.5 `edit` 沿用原视频时长）、`ratio`、`generate_audio` 与 `omni_reference_task_type`（`reference|edit|extend|auto`）。当接口配置未显式填写 `reference_roles` 时，内置默认放行 `first_frame`、`last_frame`（各最多 1 张）、`reference_image`、`reference_video` 与 `reference_audio`；当提示词尚未逐项声明 `@图片N` / `@视频N` / `@音频N` 槽位时自动追加参考范围说明，已完整声明时不再重复追加尾巴。提交后轮询 `GET /contents/generations/tasks/{id}` 并下载 `content.video_url`。

官方文档：[火山引擎视频生成 API](https://www.volcengine.com/docs/82379/1520757)。

## MiniMax H3 视频

```json
{"command": ["python3", "<SKILL_DIR>/scripts/provider_adapters.py", "minimax-h3"], "timeout_seconds": 3600}
```

- **必填环境变量**：`MINIMAX_API_KEY`、`MINIMAX_VIDEO_MODEL`（账号已开通的模型 ID）。
- **可选环境变量**：`MINIMAX_VIDEO_BASE_URL`（默认海外站 `https://api.minimax.io/v2`；国内站账号请将域名改为 `api.minimaxi.com` 并保留 `/v2` 路径）、`MINIMAX_VIDEO_POLL_INTERVAL`（默认 `5` 秒）、`MINIMAX_VIDEO_TIMEOUT_SECONDS`（默认 `1800` 秒）；`MINIMAX_VIDEO_ALLOWED_RESOLUTIONS`（兼容 `MINIMAX_VIDEO_RESOLUTIONS`）、`MINIMAX_VIDEO_ALLOWED_RATIOS`（兼容 `MINIMAX_VIDEO_RATIOS`）、`MINIMAX_VIDEO_MIN_DURATION` 与 `MINIMAX_VIDEO_MAX_DURATION` 用于按模型档位收窄校验（未配置时回退内置合法全集 `480P,768P,2K`、`adaptive,1:1,3:4,4:3,9:16,16:9,21:9` 与 `1–30` 秒）。
- **参数与多模态 `content`**：`modality` 为 `video`，单次产出 1 个 `.mp4`（支持音画同次生成）；`duration` 与 `resolution` 必填，纯文生视频必填非 `adaptive` 的 `ratio`。当接口配置未显式填写 `reference_roles` 时，内置默认放行 `first_frame` / `last_frame`（首尾帧模式）或 `reference_image` ≤ 9、`reference_video` ≤ 3、`reference_audio` ≤ 3（全参考模式，两模式互斥）。提示词正文上限 7000 字符；已包含 `retention_analysis:` 原生结构或已显式写出全部 `<Picture N>` 等槽位时不再追加参考尾巴。提交 `POST {base}/video_generation` 后轮询 `GET {base}/query/video_generation/{task_id}` 下载成片。

官方文档：[MiniMax 视频生成 API](https://platform.minimax.io/docs/api-reference/video-generation-v2-create)。

## MiniMax 音乐

```json
{"command": ["python3", "<SKILL_DIR>/scripts/provider_adapters.py", "minimax-music"], "timeout_seconds": 600}
```

- **环境变量**：`MINIMAX_API_KEY`（必填）；模型 ID 须由 `parameters.model` 或 `MINIMAX_MUSIC_MODEL` 显式配置（代码不硬编码模型版本）；`MINIMAX_BASE_URL`（可选 HTTPS 地址覆盖，默认海外站 `https://api.minimax.io/v1`；国内站账号请将域名改为 `api.minimaxi.com` 并保留 `/v1` 路径）。
- **任务与调用**：`modality` 为 `music`，单次产出 1 个与 `format` 一致的 `.mp3` 或 `.wav`。`prompt` 填曲风、配器与情绪描述；支持 `model`（必填，解析优先级：`parameters.model` > `MINIMAX_MUSIC_MODEL`，均缺失时在请求前安全失败）、`lyrics`、`is_instrumental`、`sample_rate`、`bitrate` 与 `format`（不启用 `lyrics_optimizer` 自动改词：人声歌曲传定稿 `lyrics`，纯配乐不传歌词）。以 `output_format: "hex"` 调用 `POST /music_generation` 并解码 `data.audio`。

官方文档：[MiniMax 音乐生成 API](https://platform.minimax.io/docs/api-reference/music-generation)。

## MiniMax 语音

```json
{"command": ["python3", "<SKILL_DIR>/scripts/provider_adapters.py", "minimax-speech"], "timeout_seconds": 600}
```

- **环境变量**：`MINIMAX_API_KEY`（必填）；`MINIMAX_BASE_URL`（可选 HTTPS 地址覆盖，默认海外站 `https://api.minimax.io/v1`；国内站账号请将域名改为 `api.minimaxi.com` 并保留 `/v1` 路径）。
- **任务与调用**：`modality` 为 `tts`，单次产出 1 个与 `format` 一致的 `.mp3` 或 `.wav`。`prompt` 只放纯台词原文；必填 `model` 与预设 `voice_id`（取自 `short-drama-assets` 技能在《视觉设定.md》登记的角色声线设定），可选 `emotion`（`happy`、`sad`、`angry`、`fearful`、`disgusted`、`surprised`、`neutral`）、`speed`、`vol`、`pitch`、`sample_rate`、`bitrate` 与 `format`。本内置接口使用预设 `voice_id` 调用 `POST /t2a_v2` 合成；需上传角色参考录音做音色绑定的场景请走支持 `reference_audio` 的视频生成接口或自定义语音接口。

官方文档：[MiniMax 语音合成 API](https://platform.minimax.io/docs/api-reference/speech-t2a-http)。

## MiniMax 国内站与海外站地址说明

内置默认值面向海外站（`.minimax.io`）：`MINIMAX_BASE_URL` 默认 `https://api.minimax.io/v1`（音乐/语音），`MINIMAX_VIDEO_BASE_URL` 默认 `https://api.minimax.io/v2`（视频）。
若使用 MiniMax **国内站**账号与 API Key，请在运行环境中将上述两个变量的主机名从 `api.minimax.io` 覆盖为 `api.minimaxi.com`（协议仍为 HTTPS，路径分别保持 `/v1` 与 `/v2`，且不要混用国内站与海外站 Key）：

- `MINIMAX_BASE_URL`：指向国内站主机 `api.minimaxi.com` 的 `/v1` 接口
- `MINIMAX_VIDEO_BASE_URL`：指向国内站主机 `api.minimaxi.com` 的 `/v2` 接口

## v2.0 适配器外置路线图（Externalization Roadmap）

- **v1.x（当前）**：`provider_adapters.py` 继续随技能内置，保持零第三方依赖与开箱即用；同时 `production_tool.py` 已优先读取配置文件中的 `reference_roles` / `audio_capable` 能力声明，不再把能力判断绑定在 `provider_adapters.py` 文件名上。
- **v2.0（规划）**：随供应商接口与模型版本快速迭代，各供应商具体 HTTP 适配器计划拆分为独立发行的外置工具包（`drama-providers`），本技能核心保留协议稳定的 `production_tool.py` 与确认/断点/审计机制。
- **外置包安全红线**：接入外置 `drama-providers` 时，**务必锁定精确版本**（如 `drama-providers==X.Y.Z`）或使用明确核验过的本地脚本路径；**严禁**在携带真实付费 API Key 时运行未锁版本的浮动远端包。
