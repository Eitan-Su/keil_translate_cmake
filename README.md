# <img src="assets/keil2cmake.svg" width="42" align="center" alt=""> Keil2CMake · Keil 转 CMake

**简体中文** ｜ [English](./README.en.md)

[![CI](https://github.com/Eitan-Su/keil_translate_cmake/actions/workflows/ci.yml/badge.svg)](https://github.com/Eitan-Su/keil_translate_cmake/actions/workflows/ci.yml)
[下载最新正式版](https://github.com/Eitan-Su/keil_translate_cmake/releases/latest) · [桌面测试包](https://github.com/Eitan-Su/keil_translate_cmake/actions/workflows/desktop.yml) · [验证清单](docs/verified_keil_projects.md) · [参与开发](CONTRIBUTING.md)

Keil2CMake 将 Keil µVision 的 `.uvprojx` 与 `.uvproj` 工程转换为 CMake 工程。选择构建目标后，可在本机使用 GNU Arm GCC 或 Keil MDK ArmClang 编译，并生成 VS Code 构建、烧录与调试配置。

![Keil2CMake 桌面版的工程、目标与构建设置](docs/images/keil2cmake-desktop.png)

## 从桌面版开始

1. 在 [Releases](https://github.com/Eitan-Su/keil_translate_cmake/releases) 的下载表格选择对应系统和架构的安装包，使用同页的 `SHA256SUMS.txt` 核对文件。下载公开发行版无需登录 GitHub。
2. 拖入可信的 Keil 工程，选定目标和编译器，点击 **开始转换**。也可用 **体验示例** 检查工具链。内置 Pulse 示例仅用于编译检查，请勿烧录。
3. 查看转换和编译结果。默认输出在工程旁的 `CMake-工程名` 目录。再次转换会刷新生成文件。需要同时保留多个目标时，为各目标选择独立目录。

| 系统 | Actions 测试包 | 发行包格式 |
| --- | --- | --- |
| Windows x64 | `Keil2CMake-Windows-X64` | 安装程序、ZIP |
| Linux x64 | `Keil2CMake-Linux-X64` | AppImage、tar.gz |
| macOS Apple Silicon | `Keil2CMake-macOS-ARM64` | DMG、ZIP |
| macOS Intel | `Keil2CMake-macOS-X64` | DMG、ZIP |

推送到 `main` 的代码通过 CI、四个平台的打包与启动测试后，GitHub Actions 会[自动发布新版本](docs/desktop_release.md)。PR 和手动构建的测试包可登录 GitHub，在 [Desktop packages](https://github.com/Eitan-Su/keil_translate_cmake/actions/workflows/desktop.yml) 的 **Artifacts** 中下载，保留 14 天。

**检查更新**。点击侧栏底部的版本号，或进入 **偏好设置 → 版本更新**。安装版启动时默认每 24 小时最多检查一次，可以关闭或随时手动检查。正式版只提示正式更新，测试版也会提示 Beta 和 RC 版本。检查只查询本仓库的公开 GitHub Releases，工程、日志和工具信息保留在本机。发现新版后点击 **查看新版**，在浏览器中下载，当前应用会继续运行。

**首次打开前**，请查看发布页中各平台的签名状态。Windows 未签名的安装包可能触发 [SmartScreen 提示](https://learn.microsoft.com/windows/apps/package-and-deploy/smartscreen-reputation)。macOS 仅有临时签名、未经 Apple 公证的应用可能被拦截。确认来源可信后，可参考 [Apple 的说明](https://support.apple.com/guide/mac-help/mh40616/mac)，在 **系统设置 → 隐私与安全性** 中为该应用选择 **仍要打开**。SHA-256 用于核对文件内容，无法证明发布者身份。

桌面包内置转换引擎，使用时无需另外安装 Python 或 Qt。**编译验证在本机执行**，需要 CMake 3.20 或更新版本、Ninja 或对应构建工具，以及所选编译器。跨系统导出时先生成工程，再到目标系统编译。GitHub Actions 只构建仓库登记的样本和桌面包。

## 在命令行试用

从仓库根目录运行以下示例。Linux 使用 Python 3.11 或更新版本、CMake、Ninja、`arm-none-eabi-gcc`、Binutils 和 newlib。C++ 工程还需要匹配的嵌入式标准库，Debian 和 Ubuntu 对应 `libstdc++-arm-none-eabi-newlib`。

```sh
python -B keil_to_cmake.py tests/samples/pulse/Pulse.uvprojx \
  --target-name Pulse --compiler gcc --host-os linux --generator Ninja \
  --destination .cache/pulse-demo --build-dir build-gcc \
  --validate-build --export-vsc-settings
```

替换工程文件、目标名和输出目录即可用于实际工程。省略 `--target-name` 时选择首个目标。运行 `python keil_to_cmake.py --help` 查看完整参数。

| 参数 | 用途 |
| --- | --- |
| `--compiler`、`--host-os` | 编译器可选 `gcc` 或 `armclang`，宿主系统可选 `windows`、`linux` 或 `macos` |
| `--generator`、`--build-dir` | 选择 CMake 生成器和构建目录 |
| `--destination` | 指定独立输出目录，建议保留原始工程目录 |
| `--validate-build`、`--validation-timeout` | 生成后配置和编译，可设置每条命令的超时秒数 |
| `--export-vsc-settings`、`--debug-probe`、`--debug-backend` | 生成编辑器任务，按探针选择 OpenOCD、J-Link、pyOCD 或 Keil 等后端 |
| `--uv4-path` | 指定 Keil MDK 安装位置 |

## 检查生成结果

转换器读取目标、文件组和单个文件的开关、宏定义及头文件目录，保留 `IncludeInBuild=0` 的排除设置。生成工程通常继续引用原始源码。需要适配编译器语法时，转换器在输出目录创建兼容副本。

| 文件 | 内容 |
| --- | --- |
| `CMakeLists.txt`、`cmake/` | 编译单元、工具链、启动代码、链接脚本和兼容文件 |
| `conversion-report.json` | 目标、预设、依赖来源、自动调整、内存分区与待核对项 |
| `build-validation.json` | 启用编译验证后记录命令、日志与分类诊断 |
| `do_build.bat` 或 `do_build.sh` | 本机构建脚本 |
| `.vscode/` | 可选的配置、编译、烧录与 Cortex-Debug 调试任务 |

GCC 的 Debug 默认使用 `-Og -g2 -pipe`，Release 沿用由 Keil 选项映射的优化级别。默认目录为 `build-gcc` 和 `build-gcc-release`。在 Windows 下执行 `do_build.bat` 可增量编译，`do_build.bat release rebuild` 会重新构建 Release。支持 `sccache` 和 `ccache`。

### 芯片与依赖

离线芯片库收录 **16 家厂商、8,461 个器件及封装名称**，覆盖 STM32、GD32、nRF、AT32 等 Cortex-M 系列。7,314 个名称可补齐主 Flash 和 RAM，29 个 STM32H7 型号需先明确内核，1,118 个名称需由工程提供分区。型号检索结果与实际编译验证范围分别统计。

![芯片库中的 STM32H743 内存区域](docs/images/keil2cmake-devices.png)

原始目标和指定版本的本地器件包优先。可设置 `CMSIS_PACK_ROOT` 指向 Pack 根目录。桌面包附带校验过的 FreeRTOS GCC 移植层、指定版本的 CMSIS 组件和 LPC175x、LPC176x 设备头文件。源码模式可联网准备相同资源，后续转换离线执行。

```sh
python -B tools/prepare_freertos.py
python -B tools/prepare_cmsis.py
```

转换器会核对移植层和头文件、RTE 选择、同一 Keil 目标的链接记录及受支持的本地组件清单。对匹配的 SquareLine 工程，还会检查 LVGL 配置与界面所引用的字体和图片。缺少业务源码、专有库或板级配置时，请先查阅报告。GCC 迁移检查涵盖 Arm 汇编、绝对地址、C++ 构造函数、浮点格式化和 newlib 堆边界。

### 外部 SRAM、SDRAM 和映射式 Flash

保留原始 `.sct`、`.scf` 及现有的 MAP、AXF 和构建日志。转换器按支持的静态分区规则处理初值复制、清零与 `UNINIT`。恢复固定地址对象需要源码声明、MAP 与 AXF 相互印证。多个目标共用输出时，还需要对应目标的零错误日志。

核对报告中的 `memory_regions` 和 `binary_images`。多 Flash 工程的主 BIN 只包含主加载区，每个附加区都有独立的 `<输出名>.<分区名>.bin`，HEX 保留全部加载地址。烧录时使用完整 HEX 或按地址分别下载各 BIN。VS Code 会省略只写入主 BIN 的任务。

外设初始化、总线时序、重映射及下载算法仍由板级程序和烧录工具提供。复杂覆盖区、冲突的分区或特殊复位流程需要配套的 GNU 脚本和启动代码。参见[多区内存验证](docs/verified_keil_projects.md#2027-01-02-多区内存验证)。

## 转换或编译失败时

先查看首条错误和依赖来源。点击 **请求 Agent 帮助** 后，可编辑诊断提示词并选择处理方式。

1. 从检测到的本机 Codex、Claude Code、Antigravity、Gemini CLI 或 OpenCode 中选择一个，确认后发送。
2. 保存为 Markdown，在系统文件管理器中定位文件，或复制提示词。

本机 Agent 可能读取工程、连接外部模型并产生费用。发送前请检查提示词中的目录、日志和敏感内容。提示词要求修改文件前先确认，向本仓库提交 Issue 或 PR 前再单独确认。桌面程序不会自动上传工程或提交反馈。

## 验证范围

截至 2027-01-02，[累计记录](docs/verified_keil_projects.md)涵盖 **474 个独立 Keil 工程，470 个通过，4 个未通过**，通过项涉及 85 种器件规格。相同版本的同一工程文件只计一次。至少一个目标完成转换、CMake 配置、Arm GCC 编译、链接并生成 ELF，方可计入通过清单。

| 样本 | 验证范围 |
| --- | --- |
| 应用、中间件与配套固件 | 220 个工程中 216 个通过，206 个来自 STM32 以外的系列 |
| 每次 PR 的[应用检查](docs/application_targets.md) | 215 个公开工程、245 个目标，分别经命令行和桌面核心构建，比较 BIN 与 HEX |
| 16 家厂商的基础批次 | 98 个原始工程、104 个目标、47 种器件规格 |
| 合成固件 | 60 个独立预期值样本及 8,695 个按型号和内核生成的最小固件，单独统计 |

样本包含第三方应用、SDK 示例、引导程序及配套固件，各组存在重叠。样本中的构建通过率仅适用于所列输入和工具链。编译、链接和 ELF 检查无法替代实板验证。详情见[验证基线](docs/regression_baseline.md)与[批量测试](docs/batch_validation.md)。

## 开发与参考

桌面版使用 Electron、React 和 TypeScript。[Go 核心](cmd/keilforge)负责工程识别、任务执行、验证和诊断，[Python 生成器](keil_to_cmake.py)负责转换规则与构建文件。[器件库](devices)供两端共用。建议使用 Node.js 24、Go 1.25 和 Python 3.12。

```sh
npm ci --prefix desktop
npm run dev --prefix desktop
```

原有 Qt 界面可通过 `python -m pip install -r requirements.txt` 安装依赖，再运行 `python main.py`。

[桌面版开发说明](desktop/README.md) · [器件配置](docs/device_presets.md) · [转换器指南](keil_to_cmake_guide.html) · [许可证](LICENSE)

工程转换思路和部分历史文件命名参考 [uvprojx2cmake](https://gitee.com/quincyzh/uvprojx2cmake)。
