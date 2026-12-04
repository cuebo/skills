# AI 分身

先读 [使用流程](#使用流程)，明确当前任务需要哪些步骤，再查 [命令导航](#命令导航) 中的参数与结果判断并执行。创建前置请求的排查信息见 [联调附录](#附录联调与接口来源)。

## 使用流程

### 开始前

用 `auth status` 检查当前账号及授权；已有有效授权直接复用，缺少任务权限时按 [认证与账号](auth.md) 补充。用目标子命令的 `--help` 核对当前版本参数。

所有操作针对当前授权账号，用户身份由平台注入，不向用户索取 UID。写入前核实目标和内容，已有明确授权时沿用，不重复询问；执行时加 `--yes`。用户只要求查询时执行读命令，不追加创建、开通或发布。

### 创建和人设

已有分身直接复用，需要新建时按以下顺序操作：

1. 确认当前账号和创建意图。实际参数见 [avatar create](#avatar-create)。
2. 确认人设。用户可自填；省略时按其已发布的视频异步生成。自填时同时设置 `--async-generate-profile=false`。未提供人设时，在实际调用前提示“创建分身需要几分钟，请稍等”。
3. 执行 [avatar create](#avatar-create)。CLI 先创建 Passport 对话 bot，前置成功后再创建分身，一次 `--yes` 覆盖两步。
4. 若返回 `AGREEMENT_REQUIRED`，展示服务端法律协议链接，取得用户明确同意后执行 [avatar agreement confirm](#avatar-agreement-confirm)。确认成功后，在原授权范围内沿用原参数重新创建。创建的 `--yes` 不代表同意法律协议；用户未同意时停止。
5. 按需用 [avatar profile get](#avatar-profile-get) 查询在线人设，或用 [avatar profile update](#avatar-profile-update) 修改。创建提交后需核对人设状态，不能把异步生成已触发当作人设已完成。

创建时无需选择场景服务。需要开通或切换场景时，再按 [场景流程](#场景) 选择抖音内部服务或自建场景 Agent 服务；已有分身可直接使用，切换服务无需重新创建。

### 自建场景 Agent 使用流程

使用抖音内部服务时无需开发或部署。需要自建场景 Agent 服务时，完整流程如下；已有本地 ZIP 从上传开始，已有可用代码包 URL 从发布开始。只查询、只上传等任务完成所需步骤后结束。

| 步骤 | 操作 | 继续条件 |
| --- | --- | --- |
| 1. 查询代码来源 | [get](#high-code-avatar-get)，按开发目标选择模板 `TemplateCodeURL` 或已发布代码包 `CodeArtifactURL` | 获得所需来源的真实下载链接 |
| 2. 开发与构建 | 下载到指定目录，修改、验证并构建新 ZIP | 本次开发产物已准备好 |
| 3. 上传 | [code upload](#high-code-avatar-code-upload)，保存本次 `CodeArtifactURL` | 明确上传成功，URL 非空 |
| 4. 发布 | [publish start](#high-code-avatar-publish-start)，传本次 URL，保存受理结果中的 Version 或 ReleaseID | 发布已受理 |
| 5. 查询部署 | [publish status](#high-code-avatar-publish-status)，匹配本次版本或发布标识 | 本次发布的 `Publish.Status=DEPLOYED` |
| 6. 调整场景 | 用户要求时按 [场景流程](#场景) 开通或切换到自建场景 Agent 服务 | 场景及服务方式已查询核对 |

下载、修改、验证和构建由 Agent 在本地完成，CLI 负责查询、上传和发布；入口和构建方式以包内说明为准。链接过期后重新查询，缺少链接时不编造。代码已修改时必须上传新 ZIP，不能拿原模板或旧代码包 URL 代替本次产物。

部署状态及记录匹配规则见 [publish status](#high-code-avatar-publish-status)。继续等待时只查询，不重复上传或发布；部署完成不表示场景已开通，场景修改仍按用户授权范围执行。

### 场景

场景有两个独立设置：开关决定是否启用功能，服务方式决定由谁处理。面向用户使用中文名称，命令传英文 `BizId`：

| BizId | 用户名称 |
| --- | --- |
| `comment` | 评论 |
| `format` | AI 聊天 |
| `im_doppe_single_chat` | 私聊 |

“私信”“私信单聊”按私聊处理，“Format 聊天”“Format 对话”按 AI 聊天处理。开通或切换服务时使用以下选择：

| 服务方式 | IsDouyinCLIExternalBizId | 前置条件 |
| --- | --- | --- |
| 抖音内部服务 | false | 无需部署 |
| 用户自建场景 Agent 服务 | true | `publish status` 确认 `Publish.Status=DEPLOYED` |

1. 用 [avatar biz list](#avatar-biz-list) 查看开通状态和服务方式。
2. 确认目标与操作。开通或切换时让用户选择上表服务方式，已有明确选择时沿用；关闭只需确认目标场景。自建服务尚未部署完成、状态缺失或查询失败时先处理部署问题。部署检查由 Agent 执行，CLI 开通命令本身不检查。
3. 新开通使用 [avatar biz activate](#avatar-biz-activate)；切换已有场景使用 [avatar biz runtime update](#avatar-biz-runtime-update)，保留开通状态及其他配置；关闭使用 [avatar biz close](#avatar-biz-close)。
4. 按 [场景列表的确认规则](#avatar-biz-list) 核对开关与服务方式。

### 分身音色

按“获取文案 → 录音 → 提交 → 查询生成结果 → 试听”操作：

1. 用 [voice config](#avatar-voice-config) 获取 `record_text`，让用户按该文案录音，并保存本次文本。
2. 确认账号与实际录音，用 [voice create](#avatar-voice-create) 上传，可通过 `--audio-text` 提交本次朗读文本。此操作可能替换已有音色。
3. `accepted=true` 仅表示异步受理，保存返回的 `tos_object_key`，告知用户“音色已提交，正在生成”。
4. 用 [voice query](#avatar-voice-query) 按完成条件核对本次录音的生成结果，避免误用旧音色。
5. 直接用 [voice preview](#avatar-voice-preview) 按默认文案试听，向用户提供可播放的音频链接。

音色 ID（`voice_id`、`voice_ids` 及映射中的具体 ID）只供内部核对，回复上游使用方或最终用户时省略。试听提供可播放的音频，不转述含音色 ID 的原始响应。

## 工具使用约定

### 权限与通用参数

| 命令 | 所需 scope | 操作 |
| --- | --- | --- |
| `avatar create`、`avatar agreement confirm`、`avatar biz runtime update` | `aweme_ai.avatar.openapi_create_avatar` | 写入 |
| `avatar biz list` | `aweme_ai.avatar.openapi_biz` | 查询 |
| `avatar biz activate`、`avatar biz close` | `aweme_ai.avatar.openapi_biz_write` | 写入 |
| `avatar profile get` | `aweme_ai.avatar.openapi_profile` | 查询 |
| `avatar profile update` | `aweme_ai.avatar.openapi_profile_write` | 写入 |
| `avatar voice config`、`avatar voice query`、`avatar voice preview` | `aweme_ai.avatar.openapi_voice` | 查询、试听 |
| `avatar voice create` | `aweme_ai.avatar.openapi_voice_write` | 写入 |
| `high-code-avatar get`、`high-code-avatar publish status` | `aweme_ai.avatar.manage` | 查询 |
| `high-code-avatar code upload`、`high-code-avatar publish start` | `aweme_ai.avatar.manage` | 写入 |

`avatar` 接口均使用 POST。自建场景 Agent 四个接口使用 `https://open.douyin.com/dy_open_api/high_code_avatar/openapi/`，复用登录态和设备签名，具体方法见各命令。

- 输出默认 JSON，可用 `--output json`；写命令需 `--yes`，预览用 `--dry-run`。
- `--dry-run` 是可选的本地预览，不是必经步骤，不证明服务端接受参数。不要用真实写操作做例行验证。
- 所有命令支持 `--data JSON|@FILE|-`，与字段参数互斥。使用真实请求字段名；原始 JSON 不补字段参数的默认值。创建时 CLI 自动补充固定的 `Source="douyin_cli"`；`--biz-extra` 是 Passport 参数，可与 `--data` 同用。
- 平台注入 `Uid`、`uid`、`avatar_uid` 或 `DouyinUserID`；不要传入身份字段或内部 `Base`。
- 重复键、无效 UTF-8、超限 JSON 会被拒绝。默认上限 1 MiB，音色创建 12 MiB，代码上传 32 MiB。
- `avatar` 可按需使用 `--debug`；`high-code-avatar` 不支持 `--debug`、`--debug-unsafe`。禁止使用 `--debug-unsafe`。预览和调试可能包含人设、评论、录音文本、音频 Base64、完整代码包或签名 URL，不公开转发含用户数据的参数与输出。

### 响应与恢复

CLI 的 `data` 保留服务端响应。直接业务对象位于 `data`；网关使用 `{"err_no":0,"data":{...}}` 包装时，业务字段位于 CLI 输出的 `data.data`。按实际结构读取，HTTP 200 或 CLI 的 `ok` 不能单独证明业务完成。

创建、场景开关和人设更新以有效的 `BaseResp.StatusCode=0` 确认成功；缺少可解析状态时，场景开关和人设更新可查询确认，创建保留 `WRITE_OUTCOME_UNKNOWN`。其他命令检查各自业务字段，具体规则见对应命令。`avatar` 命令的响应另含 `BaseResp` 时也检查其中的状态；自建场景 Agent 按其 `Error` 和业务字段判断。

写入失败、超时或结果无法确认时，保留响应并先核对实际状态，不因 `retryable` 或 `WRITE_OUTCOME_UNKNOWN` 自动重发。创建前置失败或未知时停止；前置成功而创建失败时保留两步响应，不自动重试整个流程。法律协议确认后的创建重试按 [创建流程](#创建和人设) 执行。

日常回复用中文功能名称、可确认的结果和必要的下一步，例如“私聊已开通”“AI 聊天已切换为抖音内部服务”。无法确认时说“暂时无法确认是否已开通，请稍后再查一下”，有明确原因时说明原因。省略内部标识、状态码、JSON 等工程表达，技术排查时再补必要细节。本地预览或测试通过不代表接口已完成线上验证。

## 命令导航

| 任务 | 命令说明 |
| --- | --- |
| 创建与人设 | [create](#avatar-create) · [agreement confirm](#avatar-agreement-confirm) · [profile get](#avatar-profile-get) · [profile update](#avatar-profile-update) |
| 场景管理 | [biz list](#avatar-biz-list) · [biz activate](#avatar-biz-activate) · [biz runtime update](#avatar-biz-runtime-update) · [biz close](#avatar-biz-close) |
| 音色 | [voice config](#avatar-voice-config) · [voice create](#avatar-voice-create) · [voice query](#avatar-voice-query) · [voice preview](#avatar-voice-preview) |
| 自建场景 Agent | [get](#high-code-avatar-get) · [code upload](#high-code-avatar-code-upload) · [publish start](#high-code-avatar-publish-start) · [publish status](#high-code-avatar-publish-status) |

以下命令按表中顺序排列。写入示例以账号、目标、内容及前置条件已确认或满足为前提；如需预览，将 `--yes` 改为 `--dry-run`。

## avatar create

创建来源固定为 `Source="douyin_cli"`，由 CLI 自动填写，无需用户选择或配置。

```bash
douyin-open-cli avatar create --yes
douyin-open-cli avatar create \
  --async-generate-profile=false --profile '用户确认的人设' --yes
```

| CLI 参数 | 分身请求字段 | 要求 |
| --- | --- | --- |
| `--profile` | `Profile`: string | 可选，默认空字符串 |
| `--async-generate-profile` | `AsyncGenerateProfile`: bool | 默认 true；false 时人设不得为空 |
| `--ignore-auth-check` | `IgnoreAuthCheck`: bool | 默认 true，可显式设为 false |
| `--biz-extra` | 不进入分身请求 | Passport 的 JSON 对象，接受 JSON 或 `@FILE` |

省略人设时，字段参数模式发送：

```json
{"Source":"douyin_cli","Profile":"","AsyncGenerateProfile":true,"IgnoreAuthCheck":true}
```

使用 `--data` 时由 Agent 填入布尔值 `AsyncGenerateProfile`；需要携带 `IgnoreAuthCheck` 时也须自行提供。CLI 自动补充固定的 `Source:"douyin_cli"`，其他字段不补默认值；显式传入 `Source` 时只能为 `"douyin_cli"`。`Uid` 由平台注入。

CLI 自动先调用 `/passport/open/ai_agent/create/`，再调用 `/dy_open_api/avatar/openapi/create_avatar_openapi/`。两步在发送前校验；`--dry-run` 展示两步而不发送，也不调用设备 SDK。Passport 固定 `aid=1090048`、`agent_id=46`、`need_query=true`、`permissions=im_single_chat,im_group_chat`，没有对应命令行参数。`biz_extra` 默认 `{"source":"douyin_cli"}`；自定义时保留其他字段，source 仍统一设为 `douyin_cli`。设备、认证及联调限制见 [Passport 创建前置说明](#passport-创建前置说明)。

## avatar agreement confirm

保存当前账号对创建法律协议的同意状态，不创建分身。必须先展示服务端协议并取得明确同意；同意应对应同一账号和协议，当前会话已有同意时不重复询问。

```bash
douyin-open-cli avatar agreement confirm --agreed --yes
douyin-open-cli avatar agreement confirm --data '{"agreed":true}' --yes
```

`--agreed` 映射到布尔字段 `agreed`，必须显式为 true；省略、false、null 或其他类型被拒绝。`--yes` 只确认保存操作，不能替代法律协议同意。

`POST /dy_open_api/avatar/openapi/update_avatar_agreement_openapi/`，请求 `{"agreed":true}`，`uid` 由网关注入。重复确认保留首次确认时间，无需公开查询命令。

仅有效成功响应中的 `agreed=true` 才确认保存成功，无需 `BaseResp`。false、缺失或类型错误时停止后续创建，说明无法确认协议是否保存；网关及服务端错误保留原文。成功后在原创建授权范围内重新执行创建。

## avatar profile get

查询在线人设，无业务参数，请求 `{}`，返回 `OnlineConfigKey` 和 `OnlineProfile`。

```bash
douyin-open-cli avatar profile get
```

## avatar profile update

`--profile` 必填，须为非空白人设，对应请求 `{"Profile":"新介绍"}`。

```bash
douyin-open-cli avatar profile update --profile '用户确认的新介绍' --yes
```

审核拒绝时，CLI 返回非零 `BaseResp.StatusCode`，保留 `StatusMessage` 中的原因，由用户修改后再提交。

响应缺少可解析成功状态时，CLI 查询在线人设，仅 `OnlineProfile` 与提交内容完全一致才确认成功。该确认需要 `aweme_ai.avatar.openapi_profile` 权限；查询失败、无效或内容不一致时保留 `WRITE_OUTCOME_UNKNOWN`。明确的网关 `API_ERROR` 不被查询结果覆盖，不自动重试更新。

## avatar biz list

```bash
douyin-open-cli avatar biz list
```

无需填写业务参数，默认请求 `{"Source":3}`。场景查询、开通和关闭统一使用 CLI 默认的整数 `Source=3`，无需传 `--source` 或让用户配置。使用 `--data` 时由 Agent 在原始 JSON 中填入 `Source:3`，CLI 不补默认值。

返回去重、排序后的公开场景列表：

- `BizIdList`：内部与外部已开通场景的并集。
- `ExternalBizIdList`：使用自建场景 Agent 服务的已开通场景，是前者的子集，默认空列表；仅 `Source=3` 返回外部场景数据。

两份列表使用同一配置映射和过滤，未配置场景不返回。例如评论使用抖音内部服务、AI 聊天使用自建场景 Agent 服务，返回 `BizIdList=["comment","format"]`、`ExternalBizIdList=["format"]`。

| 目标状态 | 列表确认规则 |
| --- | --- |
| 已开通，使用内部服务 | 场景在 `BizIdList` 中，不在 `ExternalBizIdList` 中 |
| 已开通，使用自建场景 Agent 服务 | 场景在两份列表中 |
| 已关闭 | 场景不在 `BizIdList` 中；返回外部列表时也须不在其中 |

## avatar biz activate

开通场景并选择服务方式。执行前按 [场景流程](#场景) 确认服务选择及自建场景 Agent 部署。

```bash
# 抖音内部服务：
douyin-open-cli avatar biz activate --biz-id format --yes
# 已部署的自建场景 Agent 服务：
douyin-open-cli avatar biz activate --biz-id format \
  --is-douyin-cli-external-biz-id=true --yes
```

| CLI 参数 | 请求字段 | 要求 |
| --- | --- | --- |
| `--biz-id` | `BizId`: string | 必填，公开场景标识 |
| `--source` | `Source`: int | 使用默认值 3，无需传参 |
| `--is-douyin-cli-external-biz-id` | `IsDouyinCLIExternalBizId`: bool | 默认 false；true 使用自建场景 Agent 服务 |
| `--disable-avatar-entry` | `DisableAvatarEntry`: bool | 可选，仅部分场景生效，当前页面注明 Format 场景 |

内部服务开通请求为 `{"BizId":"format","Source":3,"IsDouyinCLIExternalBizId":false}`，字段参数模式自动使用 `Source=3`。`--data` 则由 Agent 填入 `Source:3` 和本次服务选择的布尔值 `IsDouyinCLIExternalBizId`，不接受字符串或 null。未开放的场景标识由服务端拒绝。群聊再次开通的含义见 [场景流程](#场景)。

响应缺少可解析成功状态时，CLI 查询场景列表：目标须在 `BizIdList` 中，且 `ExternalBizIdList` 与本次服务选择一致，缺少外部列表则无法确认。确认后返回 `{"BizId":"format","Active":true}`，外部开通还含 `IsDouyinCLIExternalBizId:true`。该确认需要场景查询权限，失败时保留 `WRITE_OUTCOME_UNKNOWN`。指定 `DisableAvatarEntry=true` 时，列表不能确认入口状态，缺少成功状态仍返回 `WRITE_OUTCOME_UNKNOWN`。

## avatar biz runtime update

切换已有场景的服务方式，保留开通状态、其他配置及分身可见性，不改变分身创建来源，也不自动开通场景。

```bash
douyin-open-cli avatar biz runtime update --biz-id format \
  --is-douyin-cli-external-biz-id=false --yes
douyin-open-cli avatar biz runtime update --biz-id format \
  --is-douyin-cli-external-biz-id=true --yes
```

| CLI 参数 | 请求字段 | 要求 |
| --- | --- | --- |
| `--biz-id` | `BizId`: string | 必填，已有场景标识 |
| `--is-douyin-cli-external-biz-id` | `IsDouyinCLIExternalBizId`: bool | 必须显式传 true 或 false |

`POST /dy_open_api/avatar/openapi/update_avatar_biz_runtime_openapi/`。请求仅含这两个业务字段；`--data` 也不能传 `Source`、身份字段、`Base` 或整份配置。

成功返回 `BizId`、`IsDouyinCLIExternalBizId`、`Changed`；`Changed=false` 表示已经是目标服务方式，仍为成功。可用 `biz list` 核对已开通场景。配置不存在、切换失败或响应无法确认时按服务返回处理，先核对实际状态，不自动重发或追加关闭、开通。

## avatar biz close

```bash
douyin-open-cli avatar biz close --biz-id format --yes
```

`--biz-id` 必填，操作来源使用默认的 `Source=3`，无需传 `--source`，请求为 `{"BizId":"format","Source":3}`。使用 `--data` 时由 Agent 填入 `Source:3`。

响应缺少可解析成功状态时，CLI 用场景查询权限核对目标不在 `BizIdList` 中；返回外部列表时也须不在其中。确认后返回 `{"BizId":"format","Active":false}`，否则保留 `WRITE_OUTCOME_UNKNOWN`，不自动重试。

## avatar voice config

```bash
douyin-open-cli avatar voice config
```

无业务参数，请求 `{}`。返回非空字符串 `record_text`（录音文案）和 `preview_text`（默认试听文案）。

## avatar voice create

上传录音并异步创建、保存音色；替换已有音色也使用此命令。

```bash
douyin-open-cli avatar voice create --audio-data @voice.m4a \
  --audio-format m4a --audio-text '本次实际朗读的文本' --yes
```

| CLI 参数 | 请求字段 | 要求 |
| --- | --- | --- |
| `--audio-data` | `audio_data`: Base64 string | 必填，参数接受标准 Base64 或 `@FILE`，文件由 CLI 编码；对应后端 binary |
| `--audio-format` | `audio_format`: string | 默认 m4a，支持 m4a/mp3/wav；参数去空白、转小写，须与实际格式一致 |
| `--audio-text` | `audio_text`: string | 可选，本次录音实际朗读或转录文本 |

原音频须非空且不超过 8 MiB，Base64 不带 `data:audio/...;base64,` 前缀。文件后缀不会自动改变格式，mp3/wav 须显式指定。`--dry-run` 会展示编码后的请求。

`--data` 中 `audio_data` 必须已经是 Base64，不能为路径或 `@FILE`。最小请求 `{"audio_data":"<音频Base64>"}`，不补 `audio_format`；省略或空字符串由服务端默认 m4a。原始 JSON 上限 12 MiB。

仅 `accepted=true` 且 `tos_object_key` 非空才确认异步受理，无需 `BaseResp`。false 为业务错误；受理标记或对象 Key 无效时保留 `WRITE_OUTCOME_UNKNOWN`，先查询，避免重复创建。受理不代表生成完成，按 [音色流程](#分身音色) 核对本次结果。

## avatar voice query

```bash
douyin-open-cli avatar voice query
```

无业务参数，请求 `{}`。有效响应必须包含 `generate_status`（Int32）和 `has_avatar_voice`（bool）；可选返回 `resource_path`（string）、`voice_ids`（字符串映射）。

| generate_status | 含义 |
| --- | --- |
| 0 | 未知或未创建 |
| 1 | 生成中 |
| 2 | 完成 |
| 3 | 失败 |
| 4 | 视频提取 |

查询成功只表示状态已读取，命令不自动轮询。确认本次新音色完成时，必须同时核对 `generate_status=2`、`has_avatar_voice=true`，以及 `resource_path` 与本次创建返回的 `tos_object_key` 一致；返回音色 ID 时可用于内部核对。缺少本次资源或资源不匹配时，不能把已有音色当作本次结果。

按实际状态说明正在生成、已生成或失败，回复时省略音色 ID。

## avatar voice preview

```bash
douyin-open-cli avatar voice preview
```

无需参数，使用服务端默认试听文案，请求为 `{}`。

有效响应包含 `audio_url`、`voice_id`、`voice_type`（Int32，当前 1–7），`audio_uri` 可选。音色和试听文案由服务端选择；没有可试听的已保存音色时按业务错误处理。向用户提供 `audio_url`，链接文字可为“试听音频”，省略音色 ID 和类型编码。

## 用户自建场景 Agent 服务

`high-code-avatar` 提供查询、上传和发布。完整衔接见 [自建场景 Agent 使用流程](#自建-agent-使用流程)。四个接口均使用 `aweme_ai.avatar.manage`，两个 GET 无业务参数，`DouyinUserID` 由网关注入，显式传入会被本地拒绝。

### 自建场景 Agent 错误处理

四个接口可返回 `Error`；非空对象要求字符串 `code`、`message`，可选 bool `retryable`、Int64 `retry_after_ms`。成功码尚未定义，不擅自把 `"0"` 等字符串当成功。业务错误或格式异常保留服务端内容；`Publish.Status=FAILED` 是有效查询结果，应说明部署失败及 Message。

## high-code-avatar get

查询分身存在性、模板、已发布代码包和最近一次发布。

```bash
douyin-open-cli high-code-avatar get
```

<!-- BEGIN GENERATED PARAMETERS high-code-avatar.get -->

### 命令参数

| 参数 | 类型 | 要求 | 说明 |
| --- | --- | --- | --- |
| `--data` | JSON / @FILE / - | 可选 | 完整请求 |

### 完整公开请求字段

`GET /dy_open_api/high_code_avatar/openapi/query/`；scope：`aweme_ai.avatar.manage`。

| Body 字段 | 类型 | 要求 | 说明 |
| --- | --- | --- | --- |
| `DouyinUserID` | Int64 | 网关注入，不传 | 由当前授权账号确定 |

<!-- END GENERATED PARAMETERS high-code-avatar.get -->

`Exists` 存在时为 bool，false 是合法结果；不能单凭它重复创建分身，确需新建时按 [创建流程](#创建和人设) 处理。可选返回 `TemplateCodeURL`、`TemplateCodeURLExpiresAt`、`CodeArtifactURL`、`CodeArtifactSHA256`、`CodeArtifactURLExpiresAt`、`TeamCode`、`AvatarCreateSourceMeta`、`Publish`。来源元数据可含字符串 `AiPlatformAgentID`、`AiPlatformAgentVersion`。

模板链接与是否开通分身无关；已发布代码包可供二次开发，部署进度仍看 `Publish` 或状态查询。链接每次查询重新签名，过期时间为 Unix 秒。

## high-code-avatar code upload

上传 ZIP 原始内容，CLI 编码为标准 Base64 后发送 JSON，不使用 multipart，不执行包内代码。

```bash
douyin-open-cli high-code-avatar code upload --file /absolute/path/code.zip --yes
douyin-open-cli high-code-avatar code upload --data @/absolute/path/upload.json --yes
```

`upload.json` 顶层只需 `Code`，值为 ZIP 原始字节的标准 Base64，不能填路径。通常使用 `--file`，无需手工编码。

<!-- BEGIN GENERATED PARAMETERS high-code-avatar.code.upload -->

### 命令参数

| 参数 | 类型 | 要求 | 说明 |
| --- | --- | --- | --- |
| `--file` | 路径 | 文件模式必填 | 可读取的普通 ZIP 文件 |
| `--data` | JSON / @FILE / - | 可选 | 仅需 Code 的完整请求，与 --file 互斥 |

### 完整公开请求字段

`POST /dy_open_api/high_code_avatar/openapi/code/upload/`；scope：`aweme_ai.avatar.manage`。

| Body 字段 | 类型 | 要求 | 说明 |
| --- | --- | --- | --- |
| `DouyinUserID` | Int64 | 网关注入，不传 | 由当前授权账号确定 |
| `Code` | Binary | 必填 | HTTP JSON 中为标准 Base64 字符串 |

<!-- END GENERATED PARAMETERS high-code-avatar.code.upload -->

ZIP 最大 20 MiB（20,971,520 字节），Base64 最大 27,962,028 字节，`--data` 上限 32 MiB；网关整体请求体限制仍待确认。CLI 校验 ZIP 结构，不假设构建文件名、入口或包内目录。

成功须返回非空 `CodeArtifactURL`，可选 `CodeArtifactSHA256`、`CodeArtifactURLExpiresAt`。签名链接可直接 GET，登记默认有效期七天；上传成功不表示已发布。

## high-code-avatar publish start

用上传或查询返回的真实代码包 URL 发起异步发布。

```bash
douyin-open-cli high-code-avatar publish start \
  --code-artifact-url '<上传或查询返回的签名URL>' --yes
```

<!-- BEGIN GENERATED PARAMETERS high-code-avatar.publish.start -->

### 命令参数

| 参数 | 类型 | 要求 | 说明 |
| --- | --- | --- | --- |
| `--code-artifact-url` | String | 必填 | 上传或查询返回的非空 URL |
| `--data` | JSON / @FILE / - | 可选 | 完整请求 |

### 完整公开请求字段

`POST /dy_open_api/high_code_avatar/openapi/publish/`；scope：`aweme_ai.avatar.manage`。

| Body 字段 | 类型 | 要求 | 说明 |
| --- | --- | --- | --- |
| `DouyinUserID` | Int64 | 网关注入，不传 | 由当前授权账号确定 |
| `CodeArtifactURL` | String | 必填 | 上传或查询返回的代码包 URL |

<!-- END GENERATED PARAMETERS high-code-avatar.publish.start -->

响应可含 `Version`、`Publish`，表示受理与进度，不能直接描述为部署成功。构建及启动配置随 ZIP 携带，没有独立的 Runtime、Scenes、ConfigJson 参数；CLI 不自动轮询或重试。

## high-code-avatar publish status

查询当前账号最近一次发布，不按指定版本或发布单查询。

```bash
douyin-open-cli high-code-avatar publish status
```

<!-- BEGIN GENERATED PARAMETERS high-code-avatar.publish.status -->

### 命令参数

| 参数 | 类型 | 要求 | 说明 |
| --- | --- | --- | --- |
| `--data` | JSON / @FILE / - | 可选 | 完整请求 |

### 完整公开请求字段

`GET /dy_open_api/high_code_avatar/openapi/publish/status/query/`；scope：`aweme_ai.avatar.manage`。

| Body 字段 | 类型 | 要求 | 说明 |
| --- | --- | --- | --- |
| `DouyinUserID` | Int64 | 网关注入，不传 | 由当前授权账号确定 |

<!-- END GENERATED PARAMETERS high-code-avatar.publish.status -->

可选 `Publish` 包含字符串 `Version`、`Status`、`Message`、`ReleaseID`，以及 Int64 Unix 秒 `UpdatedAt`、`StartedAt`、`FinishedAt`；进行中 FinishedAt 可为 0。

| Publish.Status | 结果说明 |
| --- | --- |
| `DEPLOYING` | 部署中，可继续查询 |
| `DEPLOYED` | 该发布记录已完成云部署 |
| `FAILED` | 部署失败，说明 Message 中的原因 |

确认本次发布完成时，匹配 `publish start` 受理结果的 Version 或 ReleaseID。标识缺失、不匹配或查询返回其他发布记录时，只说明读取到的最近状态，不能将它认定为本次发布完成。仅查询已有部署时按当前记录说明，无需重新发布。

从未发布时可能没有 Publish，空响应无法独立确认业务成功。服务端返回 `data={}` 时，当前 CLI 报 `INVALID_RESPONSE`；说明“响应为空，无法确认发布状态”，不能推断部署成功、没有分身或登录失效。

## 附录：联调与接口来源

### Passport 创建前置说明

此处用于排查创建前置请求；日常操作见 [avatar create](#avatar-create)。

**地址与认证。** 当前 CLI 使用 `https://api.amemv.com/passport/open/ai_agent/create/`，沿用登录服务域名；正式接口域名仍需接口方确认。表单为 `application/x-www-form-urlencoded`，使用 `Authorization: Bearer <access_token>` 和 SDK 自动生成的签名头，授权须覆盖创建 scope。后续分身 OpenAPI 使用 `Access-Token`，不携带 Passport 设备通参或专用 UA。

<details>
<summary>设备通参与 SDK 行为（排查时阅读）</summary>

| 位置 | 字段及来源 |
| --- | --- |
| 表单 | `device_id`（SDK 的 did）、`iid`、`os`；业务 `aid` 保留原名和位置 |
| query：版本 | `version_code` 取配置的 CLI 版本 |
| query：设备 | 新增设备字段仅保留 `package`（SDK 的 app_package）、`app_version`、`device_platform`、`os_version`、`app_language`、`device_model`、`sdk_version`、`device_type`、`channel`；保留空值及 `"0"` |
| query：环境 | `agent_sandbox`、`save_type`、`app_channel` |

`app_language=CN`；`device_model`、`device_type` 均取 SDK 的 device_model，例如 `Mac16,8`；os_version 使用 SDK 原值。channel 与 app_channel 每次共用一次安装渠道读取，缺失或非法时均为 cli，不沿用设备快照旧值。agent_sandbox=0 只表示未识别已知沙箱标志，save_type 表示配置的凭据后端，不表示保存成功。

UA 为 `aweme_cli ${package} ${app_version} (${device_platform} ${os_version} ${app_language} ${device_model} ${sdk_version})`；token 续期复用本次设备采集结果、通参和 UA。

SDK 使用 `devicepc.ForceNetwork`，有缓存也采集并网络注册，可携带已有 DID/IID，最终身份由服务端决定；此策略绕过原生缓存快路，缓存缺字段问题仍存在。无法取得有效 DID/IID 时返回 `AUTH_DEVICE_UNAVAILABLE`，不发送续期、Passport 或创建请求。PC 设备 SDK 当前不支持 Linux arm64；预览不调用 SDK。

</details>

**前置结果及排查。** 当前地址已返回 Passport 错误，成功调用、签名兼容性及成功响应结构尚未验证。CLI 按既有协议识别 `message="success"`，拒绝顶层或 data 中非零、无效的 error_code；其他返回视为未确认，不继续创建，需用真实响应核对业务回调。

- `error_code=22`、“非法应用”：先核对固定 `aid=1090048` 及应用渠道支持，`agent_id=46` 不能代替应用 ID；不能据此判定登录失效。错误保留 description，完整响应和 LogID 在输出中。
- 日志 `user_id must not be 0`：核对新接口能否从认证信息解析用户，不补传 Uid、绕过鉴权或直接判定票据过期。
- 原调用示例注明“必须是抖音端内”；此限制是否适用于新 `/open/` 接口仍需联调确认，不能以本地测试证明 CLI 已获支持。

### 接口来源

平台生成的 Int32 示例可能超出类型范围，按本文状态说明和实际结果处理。音色授权、binary 解码和身份注入仍需在已发布网关环境验证；四个音色接口由网关将 `Meta.UserID` 注入 `avatar_uid`，不提供 `--avatar-uid` 或 `--user-id`。
