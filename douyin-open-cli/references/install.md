# 安装与环境准备

来源：[抖音开放 CLI 官方安装指南](https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/douyin-open-cli-installation-guide.md)。安装参数、平台支持或发行版本可能变化；实际安装前以该指南和安装脚本的当前内容为准。不要通过这个 Skill 仓库分发 CLI 二进制。

## 先确定运行位置

在当前 Agent 选定的环境执行 `command -v douyin-open-cli`（PowerShell 用 `Get-Command douyin-open-cli`）和 `douyin-open-cli --version`。只有确实缺少 CLI 时才安装。官方提供 macOS、Linux、Windows 的 Intel/AMD 和 ARM64 发行版；还须检查所选环境能否运行相应二进制。Cuebo App 内的 Skill 安装和环境内 CLI 安装是两个独立步骤。

安装脚本会同时安装官方 Skill。Cuebo 目录中的本 Skill 由 App 管理；保留两个位置各自的文件，不用安装脚本覆盖 Cuebo 已安装的 Skill。CLI 与认证、视频素材应位于同一个运行环境。

## macOS / Linux

先查看官方安装脚本，再在选定环境执行：

```sh
tmp_dir="$(mktemp -d)"
curl --fail --location --proto '=https' --proto-redir '=https' \
  'https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/install.sh' \
  --output "$tmp_dir/install.sh" &&
sh "$tmp_dir/install.sh"
```

默认 CLI 路径为 `~/.local/bin/douyin-open-cli`。如果 PATH 不含 `~/.local/bin`，在本次会话使用完整路径，或按用户环境设置 PATH。安装器默认还将官方 Skill 放在 `~/.agents/skills/douyin-open-cli/`；可用 `--bin-dir`、`--skills-dir` 指定其他目录。已有非安装器管理的同名目录时，不用 `--force` 覆盖。

## Windows PowerShell

遵守环境的脚本执行策略，先查看脚本再运行。官方默认 CLI 位于 `%LOCALAPPDATA%\douyin-open-cli\bin\douyin-open-cli.exe`，Skill 位于 `%USERPROFILE%\.agents\skills\douyin-open-cli\`。

```powershell
$installer = Join-Path $env:TEMP "douyin-open-cli-install.ps1"
Invoke-WebRequest -UseBasicParsing `
  "https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/install.ps1" `
  -OutFile $installer
powershell.exe -NoProfile -ExecutionPolicy Bypass -File $installer -AddToPath
```

`-AddToPath` 更新用户级 PATH，重新打开终端后生效；当前会话可用完整路径。脚本被组织策略阻止时，按官方指南的 ZIP 校验与手动安装流程处理，不修改组织策略。

## 验证与更新

安装后在同一环境执行 `douyin-open-cli --version` 和 `douyin-open-cli --help`，需要账号能力时再按 [认证说明](auth.md) 登录。普通命令在 macOS/Linux 上会检查更新；`self update --check` 只检查，`self update` 显式更新。Windows 重新运行官方 PowerShell 安装器并传 `-Force` 更新。不要把 Skill 的 `version` 当成 CLI 当前版本。
