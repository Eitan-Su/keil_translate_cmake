# Keil2CMake 桌面版发布

[Desktop packages](../.github/workflows/desktop.yml) 可以在没有发行证书的情况下构建和发布全部八个安装包。日常 PR 和手动构建只产生保留 14 天的 Actions 测试包。推送与应用版本一致的 Git 标签才会启动 GitHub Release 发布。

| 入口 | 发行证书 | 输出 |
| --- | --- | --- |
| 相关 PR、手动运行 | 无，macOS 采用临时签名 | Actions 测试包 |
| `vX.Y.Z-beta.N`、`vX.Y.Z-rc.N` | 按平台选配 | GitHub Pre-release |
| `vX.Y.Z` | 按平台选配 | GitHub Release |

## 默认发布方式

Windows 和 macOS 分别读取各自的签名设置。Windows 的设置全部留空时，安装包和 ZIP 内的应用均无发行签名。macOS 的设置全部留空时，应用采用临时签名，不提交 Apple 公证。Linux 的构建方式保持原样。没有证书时可以跳到[发布步骤](#发布步骤)。

PR 和手动构建结束后，**Check release files without publishing** 任务会以只读权限汇总八个安装包，校验 SHA-256，并在 Actions 运行摘要中预览签名说明。

| 平台 | 首次运行 |
| --- | --- |
| Windows | 系统可能显示未知发布者或 [SmartScreen 警告](https://learn.microsoft.com/windows/apps/package-and-deploy/smartscreen-reputation)。即使签名有效，新文件仍可能触发信誉检查。 |
| macOS | 临时签名用于校验代码完整性。Gatekeeper 可能拦截未经公证的应用。仅在确认来源可信且系统允许时，参照 [Apple 的说明](https://support.apple.com/zh-cn/guide/mac-help/mh40616/mac)在系统设置中为该应用选择“仍要打开”。 |

从本仓库的发布页下载并核对 `SHA256SUMS.txt`。校验值无法证明发布者身份。设备管理策略可能禁止运行未经认可的应用，请保留系统安全防护。

## 可选的发行签名

为某个平台填写任何一项签名设置后，必须提供该方案的全部配置。配置缺项、签名失败、验签失败或公证失败都会停止发布。要恢复默认方式，需要清空该平台的全部签名设置。

在仓库的 **Settings → Secrets and variables → Actions** 中分别管理 [Secrets](https://github.com/Eitan-Su/keil_translate_cmake/settings/secrets/actions) 和 [Variables](https://github.com/Eitan-Su/keil_translate_cmake/settings/variables/actions)。仅在相应平台的签名步骤传入凭据。请将证书、私钥和口令保留在凭据管理系统，避免提交到仓库或发送到聊天。建议用 GitHub Rulesets 限制 `v*` 标签的创建、更新和删除权限。

### Windows

两种签名方式只能选用一种。使用 [Microsoft Artifact Signing](https://learn.microsoft.com/azure/artifact-signing/) 时，需要完成发布方身份验证、创建受信任证书配置，并给签名服务主体授予该配置的签名权限。

| 类型 | 名称 | 内容 |
| --- | --- | --- |
| Variable | `AZURE_SIGNING_ENDPOINT` | 对应区域的服务地址，格式为 `https://<region>.codesigning.azure.net/` |
| Variable | `AZURE_SIGNING_ACCOUNT`、`AZURE_SIGNING_PROFILE` | 签名账号、证书配置名称 |
| Variable | `AZURE_SIGNING_PUBLISHER` | 证书发布者名称 |
| Variable | `AZURE_TENANT_ID`、`AZURE_CLIENT_ID` | Microsoft Entra 租户和应用标识 |
| Secret | `AZURE_CLIENT_SECRET` | 签名应用凭据 |

如果证书提供方允许使用已有的可导出 PFX，留空上表的全部设置，将受信任代码签名证书的 Base64 内容保存为 Secret `WIN_CSC_LINK`，将证书口令保存为 Secret `WIN_CSC_KEY_PASSWORD`。要求硬件密钥的证书应使用签名服务。

安装程序、解压后的应用和 ZIP 内的程序会通过 Authenticode 验签，检查范围包含 Go 核心与打包的生成器。验签要求有效的信任链和时间戳。SmartScreen 还会参考文件及发布者信誉。

### macOS

使用 [Apple Developer ID Application](https://developer.apple.com/developer-id/) 和 [Apple 公证服务](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution)。以下五项均使用 Secrets。

| 名称 | 内容 |
| --- | --- |
| `MAC_CSC_LINK` | 含私钥的 Developer ID Application 证书，以加密 P12 的 Base64 内容保存 |
| `MAC_CSC_KEY_PASSWORD` | P12 口令 |
| `APPLE_ID` | 用于提交公证的 Apple 账号 |
| `APPLE_APP_SPECIFIC_PASSWORD` | Apple 生成的应用专用密码 |
| `APPLE_TEAM_ID` | 证书所属的十位团队标识 |

Apple Silicon 和 Intel 分别构建。发行模式启用 Hardened Runtime，使用 Developer ID 签名并公证应用，装订票据后再生成 ZIP 和 DMG。磁盘映像另行签名、公证和装订。使用 `codesign`、`xcrun stapler validate` 和 `spctl` 验证应用、ZIP 中的应用及 DMG。

## 发布步骤

1. 同步修改 [package.json](../desktop/package.json) 和 [package-lock.json](../desktop/package-lock.json) 中的版本。合并 PR，等待该提交在 `main` 上的 CI 成功。
2. 在同一提交推送版本标签。应用版本为 `2.0.0-beta.1` 时，标签为 `v2.0.0-beta.1`。请在准备公开发行时执行这一步。
3. 检查版本、主分支 CI、签名状态和桌面转换测试的运行结果。Windows 和两种 macOS 构建在原生系统上验证后分别生成 `SIGNING.txt`。任一平台失败都会阻止发布。
4. 发布任务检查签名记录，确认两种 Mac 的签名状态相同，逐项核对八个安装包，合并并复查 `SHA256SUMS.txt`。发布页在 GitHub 生成的更新说明前列出各平台的签名状态。只有发布任务获得 `contents: write`。预发行版保留原有正式版的 Latest 标记。

安装后在 **偏好设置 → 版本更新** 手动检查。测试版接收较新的测试版和正式版，正式版只提示较新的正式版。点击 **查看新版** 在浏览器中打开对应标签的 GitHub 发布页，安装由用户控制。
