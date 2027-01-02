# Keil2CMake 桌面版

## 开发和本机启动

在 `desktop` 目录使用 Node.js 24、Go 1.25 和 Python 3.12。安装包已包含生成器，源码模式默认在 Windows 使用 `python`，在 Linux、macOS 使用 `python3`。可用 `KEILFORGE_PYTHON` 指定解释器的绝对位置。

```sh
npm ci
npm run dev
```

`npm run build` 完成 TypeScript 检查、Go 编译和前端构建。构建完成后可用 `npm start` 重启窗口。UI 只加载本机静态页面。需要打包时，在对应操作系统上执行以下命令。

```sh
python -m pip install -r requirements-build.txt
npm run package
```

安装包和 `SHA256SUMS.txt` 位于 `desktop/release`。使用主机原生的 Go 与 Python 构建，确保二进制与 Electron 架构相同。Linux 下运行安装包需要图形桌面和 Electron 系统依赖。测试包未做 Windows 发行签名和 macOS 公证，macOS 使用临时签名。[版本发布](../docs/desktop_release.md)可为两个平台分别配置发行签名，发布说明列出各平台的验签结果。

## 版本、名称与图标

推送到 `main` 后，CI 通过时自动发布。仓库内的 `package.json` 和 `package-lock.json` 记录起始版本。日常发布在打包环境中自动递增补丁号。要从 Git 标签重新打包指定版本，可以先在对应提交的 `desktop` 目录运行 `npm version <版本号> --no-git-tag-version --allow-same-version --ignore-scripts`，再运行 `npm run package`。

应用显示名为 Keil2CMake。为便于升级，保留原应用标识、已有的 KeilForge 配置目录、工程标记和 `KEILFORGE_*` 环境变量。首次使用时配置保存在 Keil2CMake 目录。

侧栏版本号通往 **偏好设置 → 版本更新**。打包版默认在启动时查询本仓库最近 100 条公开发行记录，同一应用版本在 24 小时内复用上次结果。关闭自动检查后仍可手动查询。源码启动及使用 `--disable-background-networking` 启动时只手动查询。检查仅获取版本信息，点击 **查看新版** 后才会打开系统浏览器。

![偏好设置中的版本更新](../docs/images/keil2cmake-updates.png)

[图标源文件](../assets/keil2cmake.svg)供桌面界面、芯片插图和旧版 Qt 共用。只在更新图标时安装 CairoSVG 和 Pillow，在仓库根目录运行 `python desktop/scripts/render_icons.py` 生成 Windows ICO、macOS ICNS 和 Linux PNG。常规打包使用已提交的图标。

Linux x64 测试包在 Ubuntu 22.04 上构建。PyInstaller 会打包构建机的部分动态库，使用较新系统构建的生成器可能要求更高版本的 glibc。GitHub Actions 还会从 `.tar.gz` 归档取出 Go 核心、生成器和 Pulse 示例，在 Debian 12 容器内验证转换。桌面启动和 Arm GCC 编译在 Ubuntu 上验证。

## 操作

选择或拖入可信的 `.uvprojx` 或 `.uvproj` 工程，选择构建目标，点击“开始转换”。默认选择本机、GNU Arm GCC、Ninja、VS Code 配置和编译验证。快捷键为 Ctrl + O 和 Ctrl + Enter，macOS 使用 Command 键。

输出目录默认为工程文件旁的 `CMake-工程名`。空目录首次使用时生成 `.keilforge-project` 标记。对同一工程再次转换会刷新生成文件。需要并存不同目标或生成器时，请各选独立目录。编译使用本机已安装的工具链。跨系统导出时只生成工程。内置 Pulse 示例仅供编译和结构检查，请勿烧录。

转换结果区分生成完成和编译验证通过。可查看运行日志、CMakeLists.txt、转换和构建报告。遇到问题时，先检查首条错误、工具版本和器件配置，修复后点击“重试”。

## 芯片库

三平台测试包均内置同一份器件目录。macOS 使用 GitHub 的 `macos-15` 和 `macos-15-intel` 标准运行器分别打包和启动。Apple Silicon 选择 `Keil2CMake-macOS-ARM64`，Intel Mac 选择 `Keil2CMake-macOS-X64`。

左侧“芯片库”可按中英文厂商名、型号或已收录的封装别名筛选。已识别型号的工程可点击器件名查看预设，选择“返回工程”继续转换。多核芯片的内核按钮用于查阅各核配置，实际目标以工程为准。内存表分列独立区域和映射，主区容量仅指单个区域。

实际生效的器件宏、编译参数、内存和配置来源见转换报告中的 `device_preset`。配套器件包的安装目录可由 `CMSIS_PACK_ROOT` 指定，详见[器件预配置说明](../docs/device_presets.md)。

## 本地 Agent 与隐私

点击“请求 Agent 帮助”才会查找本机命令行工具，支持 Codex、Claude Code、Antigravity、Gemini CLI 和 OpenCode。程序按 PATH 和常见安装位置检测，列表显示实际位置。Windows 支持原生程序，以及有可识别入口和 Node 的常见 npm 安装。工具须自行完成登录，版本和授权可能影响可用性。

提示词包含工程文件名、目标、器件、生成选项和截取的错误日志。程序尝试过滤常见凭据、密钥块和个人目录，发送或保存前仍需人工审阅。操作方式如下。

1. 选择工具并确认发送。由本机 CLI 在工程目录分析，提示词通过标准输入传递。Agent 可能按其配置读取工程文件、连接外部模型或产生费用。可中止等待并查看返回内容。
2. 选择“提示词文件”，编辑后保存为 Markdown，在系统文件管理器中定位。也可复制提示词。该方式无需安装 Agent。

提示词要求先说明原因、修复建议及验证步骤，修改文件前先征得同意，提交 Issue 或 PR 前再次单独确认。应用没有自动上传或提交反馈的功能。原始生成报告和日志可能包含完整目录或源码片段，请勿作为公开附件。偏好设置允许关闭本机历史记录，清空记录只移除列表。

## 组件边界

| 位置 | 功能 |
| --- | --- |
| `src` | React 页面、构建设置、进度、结果和提示词编辑 |
| `electron` | 限定窗口来源的 IPC、系统文件对话框、进程生命周期与本地文件预览 |
| `../cmd/keilforge` | Go 工程识别、工具检测、配置编译、产物检查、提示词生成与 Agent 调用 |
| `../tools/desktop_engine.py` | 桥接现有 Python 转换规则，仅在指定目录生成工程与编辑器配置 |

Go 命令每次接收一行 JSON 并输出逐行事件。支持 `inspect`、`devices`、`doctor`、`convert`、`agents`、`prompt` 和 `assist`。`devices` 返回内嵌目录，`inspect` 在识别到器件时附带规范名称。Electron 使用异步标准管道，取消任务会停止派生的构建进程。渲染进程启用沙箱与上下文隔离，文件内容仅作为文本显示。
