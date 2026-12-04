# 在 Cuebo 选定的运行环境安装 fnos-cli

Cuebo 将本 Skill 的说明保存在 App 内；SSH、iSH 等 Shell 无法直接运行 App 沙箱里的 `scripts/fnos-cli`。使用时，先在用户选定的 Shell 检查实际命令路径与版本：

```sh
command -v fnos-cli || true
fnos-cli --version
```

版本不是 0.7.0、命令不存在，或显示旧版 `trim-cli` 时，在**同一运行环境**安装[官方 v0.7.0 Skill 发行包](https://github.com/fnnas-labs/fnos-cli-skill/releases/tag/v0.7.0)。不要把旧 CLI 的 profile、token 或配置复制过去。安装官方包是显式操作；当前用户只授权查找/封装 Skill 时，不需要在其设备上安装或登录。

## macOS / Linux 安装固定版本

先确认目标主机是官方支持的 macOS/Linux arm64 或 x86_64，且有 `curl`、`unzip`、`gzip`、SHA-256 工具和常用 Shell 工具。把官方包下载到该主机，核对发行包摘要，再解压到当前用户的版本化目录：

```sh
tmp_dir=$(mktemp -d)
curl -fL --proto '=https' 'https://github.com/fnnas-labs/fnos-cli-skill/releases/download/v0.7.0/fnos-skill.zip' -o "$tmp_dir/fnos-skill.zip"
printf '%s  %s\n' '92250b8c361479b37f0a99b4cab63d88a813674b0e3c10ac371fd45e5f3df10f' "$tmp_dir/fnos-skill.zip" | shasum -a 256 -c -
mkdir -p "$HOME/.local/share/cuebo/fnos-cli/0.7.0"
unzip -q "$tmp_dir/fnos-skill.zip" -d "$HOME/.local/share/cuebo/fnos-cli/0.7.0"
"$HOME/.local/share/cuebo/fnos-cli/0.7.0/fnos/scripts/fnos-cli" --version
```

Linux 也可把 `shasum -a 256 -c -` 改成 `sha256sum -c -`。安装完成后，用上面显示 0.7.0 的绝对路径执行后续命令；不要改用 PATH 中的旧版。临时下载目录可在校验和解压成功后删除。

启动器首次运行会按官方 `runtime-manifest.json` 为当前平台下载并校验对应 CLI，缓存于当前用户目录；详见包内的 [首次运行说明](../runtime-setup.md)。若失败，检查实际错误、网络和工具依赖，不执行未校验的二进制文件。官方当前包只提供 macOS、Linux、Windows 的 arm64/x86_64 入口；iSH 的 32 位 x86 环境不在支持列表中，改用用户已选或愿意选择的受支持 SSH 主机。

### 运行主机无法访问下载站

在可联网的机器上下载**相同版本、对应平台**的官方 CLI 资产，按 `runtime-manifest.json` 核对压缩包 SHA-256，再传到目标主机；不要用未经校验的镜像替代。以 Linux x86_64 为例，官方资产是 `fnos-cli-0.7.0-linux-x64.gz`，压缩包 SHA-256 为 `cc5cc62e49a4218ae4a13a07c988fdfa19aedafc3203af310cbaace8982b1902`，解压后的 SHA-256 为 `6d4d110cf3aedc0e5d5c6df305de1c0e9b4342547a8f2294fce4e63e135aea38`。其他平台必须改用清单里的相应资产与哈希。

在目标主机核对传入的压缩包和解压文件，把已验证的二进制文件放到启动器对应的**当前用户缓存** `~/.cache/fnos-cli/0.7.0/linux-x64/fnos-cli`（若设置了 `XDG_CACHE_HOME`，则在该目录下的 `fnos-cli/0.7.0/linux-x64/fnos-cli`）。再调用官方 `scripts/fnos-cli --version`；启动器会再次核对缓存文件大小和 SHA-256，并维持这个 Skill 的命令边界。不要绕过启动器直接调用底层二进制，也不要把它放到旧 `trim-cli` 的路径。macOS 的缓存基址是 `~/Library/Caches`。

## 授权与验证

授权按 [主 Skill](../SKILL.md#授权与连接) 和 [官方 OAuth 指南](../reference/oauth.md)执行。`login --authorize-only` 产生链接，由用户在浏览器登录并返回一次性 code；再在同一主机、系统用户、profile 和连接参数下执行 `login --code`。用只读的 `system info` 验证。旧版 `trim-cli` 登录不会自动迁移到 0.7.0。

不要在公开 Skill、日志或聊天回复中放 NAS 地址、令牌、私钥、profile 文件内容或一次性 code。写操作按官方对应模块说明确认目标和 `--yes`，超时后先查实际状态，避免重复写入。

## 来源

本 Skill 基于飞牛官方 [fnos-cli-skill](https://github.com/fnnas-labs/fnos-cli-skill) v0.7.0 发行包，固定上游提交 `998e0dfd0c93515e36b0ff0d8647b9c51fd67ba7`。Cuebo 仅修改 `SKILL.md` 的元数据和运行环境说明，并新增本文；其余上游文件保持原样。上游许可证见 [LICENSE](../LICENSE)。后续升级需重新对照官方发行包、CLI 帮助、哈希和 Cuebo 的运行环境说明。
