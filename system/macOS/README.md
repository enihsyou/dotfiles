
set Chrome cache directory

    defaults write com.google.Chrome DiskCacheDir /Volumes/RAM/Cache/Chrome

## aria2 服务

先申请证书。需要 `step`；若未安装，脚本会通过 Homebrew 安装。证书有效期为一年，
由 `enihsyou@gmail.com` JWK provisioner 签发，申请时 step 会提示输入密码：

```sh
python3 system/macOS/request-aria2-certificate.py
```

签发使用 `step ca certificate`，SAN 包含 `hostname` 输出、`scutil --get LocalHostName`
返回的原值及其 `.local` 名称、`localhost`，以及本机 `ifconfig` 取得的 IPv4 和 IPv6
地址（IPv6 地址不含 zone id）。可通过 `--provisioner-password-file /path/to/private-file`
从文件读取 provisioner 密码。

证书和私钥保存在 `~/.local/share/aria2/aria2.crt.pem` 与
`~/.local/share/aria2/aria2.key.pem`。CA 根证书已由用户导入系统信任。

证书已有后，安装并启动用户级 aria2 LaunchAgent：

```sh
python3 system/macOS/install-aria2-service.py
```

若缺少 `aria2`，安装脚本会通过 Homebrew 安装。服务在用户登录后启动，标签为
`com.enihsyou.aria2`。证书已存在时，`./install macos` 也会重新应用该服务。

共享的 `cli-app/aria2/aria2.conf` 不作修改；证书、私钥、RPC secret、下载目录和会话路径
由命令行参数传入，下载目录为 `~/Downloads`。aria2 会先校验共享配置中的相对证书路径，
因此 `~/.local/share/aria2/aria2.pfx` 链接到 PEM 证书；实际证书和私钥仍由命令行指定。

状态文件和 RPC secret 位于 `~/.local/share/aria2/`，secret 文件名为 `rpc-secret`。
LaunchAgent plist 含 RPC secret，权限为 600。日志位于
`~/.local/share/aria2/com.enihsyou.aria2.log`。
此服务保留共享配置的局域网 RPC 监听，客户端使用 HTTPS 和本机 RPC secret 连接。
