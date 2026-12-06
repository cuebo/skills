---
name: asc-cli-usage
title: App Store Connect CLI
version: 1.0.0
description: 在 Cuebo Agent 已关联的运行环境中使用 asc CLI 查询和管理 App Store Connect。适用于查询 App、构建、TestFlight、审核、评价或报表，以及查找正确命令和认证排障；运行前需在该环境安装 asc 并配置 Apple API 凭据。
---

# App Store Connect CLI

此 Skill 指导 Agent 使用开源 `asc` CLI。安装 Skill 只会添加说明，**不会安装 CLI、连接 Apple 账号或授予运行环境权限**。按用户任务选择查询或操作；命令细节以当前环境中安装版本的 `--help` 为准。上游命令惯例与进阶主题见 [上游指南](references/upstream-guide.md)，来源和许可证见 [UPSTREAM](references/UPSTREAM.md)。

## 在 Cuebo 中运行

1. 使用当前 Agent 已关联且由用户选择的运行环境（本机 Linux、SSH 或云沙箱），并确认已启用该环境的命令能力。不要因为另一台设备安装了 `asc` 就切换环境。若没有可用环境，说明需要关联一个可以运行 `asc` 的环境；不要假称 Skill 能直接向 Apple 发请求。
2. 先在该环境运行 `command -v asc` 和 `asc --version`。若 CLI 不存在，说明缺少依赖；若用户要求安装，先确认该环境的操作系统和架构，再按 [asc 官方安装说明](https://github.com/rorkai/App-Store-Connect-CLI)选择对应方法并核对版本。不要在不受支持的环境直接套用 macOS 安装命令。
3. 认证凭据属于执行 `asc` 的环境。先检查 `asc auth status`；需要新建认证时按该版本的 `asc auth login --help` 操作。Apple 的 `.p8` 私钥、JWT、密码和验证码不得写入 Skill、对话、命令输出或仓库。私钥应留在运行环境的受保护存储中；不要把它从其他环境复制过来作为默认做法。Apple Account 网页会话与 ASC API Key 是不同的认证方式。
4. 不需要同步 Skill 文件就能执行本文中的 `asc` 命令。只有要在环境中使用 Skill 自带的文件时才调用 `skill_sync`；同步只复制文件，不会执行脚本。

## 选择命令

- 从任务和目标 App 开始。先用 `asc --help`、对应命令组的 `--help` 和叶子命令的 `--help` 核对参数；不知道命令路径时用 `asc search "任务"`。不要照搬上游示例中的旧参数。
- 优先使用 CLI 的专用命令；确实没有对应命令时，先用 `asc schema` 检查路径和请求字段，再考虑 `asc api`。不要自己拼接含密钥的 `curl` 命令。
- 查询时尽量明确 App ID、版本、构建、平台和分页范围。需要全部结果才使用该命令支持的 `--paginate`；需要程序处理时用 `--output json`，并检查退出码。关系数据可按叶子命令帮助使用 `--include`。
- API Key 的角色与资源权限由 Apple 决定。遇到 401、403 或空结果时，分别核对认证状态、账号角色、目标 App 和筛选条件；不要将“没有返回记录”直接解释为资源不存在。Apple Ads 和 App Store Server API 使用各自独立的认证方式，不能默认复用 ASC API Key。

## 执行与核验

- 查询结果只按实际返回说明，区分已上传、处理中、可供测试、审核中、已批准和公开可用；不要以一个状态推断另一个状态。
- 写操作先确定具体 App、目标资源和期望变更。运行命令前查看该版本的 `--help`，按实际要求传 `--confirm`；执行后重新读取资源，验证持久状态。批量或超时操作可能部分成功，先核对已完成项和资源 ID，再决定是否重试。
- 下载报表时按 Apple 的生成时间、分段和完整性信息核对；未下载完整或尚未生成时明确说明。需要后台长期运行的任务还要考虑运行环境是否持续在线。
- 日常回答用用户能理解的 App、构建和测试状态；用户要求排障时再给出必要命令与脱敏错误。不要把完整 JSON、私钥、JWT、报告下载链接或账号个人信息直接贴进回答。

## 上游主题索引

按需阅读 [上游指南](references/upstream-guide.md)：命令发现、`asc api`、参数和输出、API Key/网页会话认证、Apple Ads、超时设置。该文件保留上游内容供参考；Cuebo 的运行环境、权限与凭据规则以本入口为准。
