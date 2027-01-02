# Keil2CMake 桌面版发布

[Desktop packages](../.github/workflows/desktop.yml) 负责构建四种原生安装包组合。日常 PR 和手动构建只产生保留 14 天的 Actions 测试包。推送与应用版本一致的 Git 标签才会启动发行签名和 GitHub Release 发布。

| 入口 | 发行证书 | 输出 |
| --- | --- | --- |
| 相关 PR、手动运行 | 无，macOS 采用临时签名 | Actions 测试包 |
| `vX.Y.Z-beta.N`、`vX.Y.Z-rc.N` | Windows 和 macOS 均需通过验证 | GitHub Pre-release |
| `vX.Y.Z` | 与预发行版相同 | GitHub Release |

## 准备签名身份

在仓库的 **Settings → Secrets and variables → Actions** 中分别管理 [Secrets](https://github.com/Eitan-Su/keil_translate_cmake/settings/secrets/actions) 和 [Variables](https://github.com/Eitan-Su/keil_translate_cmake/settings/variables/actions)。仅在相应平台的签名步骤传入凭据。请将证书、私钥和口令保留在凭据管理系统，避免提交到仓库或发送到聊天。建议用 GitHub Rulesets 限制 `v*` 标签的创建、更新和删除权限。

### Windows

支持两种方式。配置了 `AZURE_SIGNING_ENDPOINT` 时使用 [Microsoft Artifact Signing](https://learn.microsoft.com/azure/artifact-signing/)。需要完成发布方身份验证、创建受信任证书配置，并给签名服务主体授予该配置的签名权限。

| 类型 | 名称 | 内容 |
| --- | --- | --- |
| Variable | `AZURE_SIGNING_ENDPOINT` | 对应区域的服务地址，格式为 `https://<region>.codesigning.azure.net/` |
| Variable | `AZURE_SIGNING_ACCOUNT`、`AZURE_SIGNING_PROFILE` | 签名账号、证书配置名称 |
| Variable | `AZURE_SIGNING_PUBLISHER` | 证书发布者名称 |
| Variable | `AZURE_TENANT_ID`、`AZURE_CLIENT_ID` | Microsoft Entra 租户和应用标识 |
| Secret | `AZURE_CLIENT_SECRET` | 签名应用凭据 |

如果证书提供方允许使用已有的可导出 PFX，留空 `AZURE_SIGNING_ENDPOINT`，将受信任代码签名证书的 Base64 内容保存为 Secret `WIN_CSC_LINK`，将证书口令保存为 Secret `WIN_CSC_KEY_PASSWORD`。要求硬件密钥的证书应使用签名服务。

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
3. 检查版本、主分支 CI、签名、公证和桌面转换测试的运行结果。任一平台失败都会阻止发布。更正缺失的外部配置后可重新运行失败的任务。
4. 发布任务逐项核对四个平台共八个安装包，合并并复查 `SHA256SUMS.txt`，使用 GitHub 生成更新说明。只有此任务获得 `contents: write`。预发行版保留原有正式版的 Latest 标记。

安装后在 **偏好设置 → 版本更新** 手动检查。测试版接收较新的测试版和正式版，正式版只提示较新的正式版。点击 **查看新版** 在浏览器中打开对应标签的 GitHub 发布页，安装由用户控制。
