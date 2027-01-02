# KeilForge · Keil 转 CMake

KeilForge 将 Keil µVision 的 `.uvprojx` 和 `.uvproj` 工程转换为 CMake，支持 GNU Arm Embedded GCC 和 Keil MDK ArmClang，可生成 VS Code 构建任务和调试配置。

![KeilForge 桌面版工程转换界面](docs/images/keilforge-desktop.png)

## 快速开始

1. 从 [Desktop packages](https://github.com/Eitan-Su/keil_translate_cmake/actions/workflows/desktop.yml) 最近一次成功运行的 Artifacts 选择对应系统，解压并核对 `SHA256SUMS.txt`。测试包保留 14 天，未使用发行证书。
2. 拖入可信的 Keil 工程，或用“体验示例”检查工具链。选择目标后点击“开始转换”。新文件默认写入工程旁的独立目录。
3. 编译验证需要本机的 CMake、对应的生成器和 Arm 编译器。关闭验证即可单独生成工程。跨系统导出时请在对应系统编译。测试包内含生成器，使用桌面版无需另装 Python 或 Qt。
4. 失败时可重试或请求 Agent 帮助。先审阅可编辑的诊断提示词，再选择本机 Agent，或保存 Markdown 并在文件管理器中定位。外部 Agent 可能连接云端，提交 Issue 和 PR 须另行确认。

| 构建环境 | 测试包 |
| --- | --- |
| Windows x64 | 安装程序和 ZIP |
| Linux x64 | AppImage 和 tar.gz |
| macOS Apple Silicon | DMG 和 ZIP |
| macOS Intel x64 | DMG 和 ZIP |

当前桌面版采用 Electron、React 和 TypeScript，Go 负责任务调度、构建验证和诊断，现有 Python 生成器保留器件适配规则。原有 Qt 界面和命令行入口继续保留。详见 [桌面版使用与开发](desktop/README.md)、[参与开发](CONTRIBUTING.md) 和 [已验证工程](docs/verified_keil_projects.md)。

## 主要能力

1. 解析 `uvprojx` 中的目标名称、输出文件名、设备型号、厂商信息与 CPU 描述。
2. 收集工程中的源文件、头文件目录、显式包含目录与预处理宏。
3. 识别 Keil 文件组和单个文件的 `IncludeInBuild=0` 设置，过滤被当前目标排除的源文件。
4. 读取 Keil RTE 信息，并从 PDSC 文件中补入相关源文件与目录；缺少 Keil MDK 时仍可转换非 RTE 工程。
5. 生成 `CMakeLists.txt`、工具链文件、构建脚本与 `.vscode` 配置。
6. 为 GCC 场景补充启动文件转换、链接脚本推断、产物导出与调试器配置。
7. 在 GCC 模式下将外部源文件暂存到输出目录的短 ASCII 路径，降低中文路径和长路径对 Ninja/GCC 构建的影响。
8. 支持 OpenOCD、J-Link、PyOCD、Keil MDK 等调试后端枚举。

## 离线芯片库

桌面版的“芯片库”支持按型号、封装名和厂商检索。导入工程后，点击识别出的型号即可查看内核、浮点单元、Flash、RAM、器件宏和资料版本。查看预设或切换内核只改变当前显示内容。

离线目录收录 **16 家厂商、8,461 个器件及封装名称**，包括 STM32、GD32、nRF51、nRF52、nRF53、nRF91、AT32 等 Cortex-M 系列。转换器优先读取工程和指定版本的本地器件包。7,314 个名称可以按型号补齐 Flash 和 RAM 主区，29 个 STM32H7 型号需先选定内核，另外 1,118 个名称需要工程分区。含引导程序、协议栈或自定义存储布局的工程以实际分区为准。使用 RTE 组件的工程仍需配套文件。

![芯片库中的 STM32H743 内存分区](docs/images/keilforge-devices.png)

2027 年 1 月 2 日的 Linux 验证中，多厂商批次覆盖 16 家厂商、98 个原始 Keil 工程、104 个目标和 47 种器件规格。另有 60 个按独立预期值检查的最小工程，以及 8,695 个按目录型号和内核生成的最小固件。

[累计验证记录](docs/verified_keil_projects.md#2027-01-02-器件包复测与未通过工程核对)覆盖 **314 个独立 Keil 工程，302 个通过，12 个未通过**。通过工程涉及 79 种器件规格。按同一版本的原始工程文件去重，至少一个选定目标通过即可计入。60 个应用与中间件工程中有 48 个通过，其中 HC32F460PETB 的 FreeRTOS 工程依赖本地器件包。

每次 PR 的[应用与中间件检查](docs/regression_baseline.md)包含 21 个公开仓库的 25 个第三方工程及 22 个厂商 SDK 工程，共 59 个目标。其中 36 个工程来自 9 家非 STM32 厂商。

样本包括 AGV 底盘、无线充电、NimBLE 蓝牙应用、溶氧仪，以及 FreeRTOS、RT-Thread、FatFs、lwIP、LVGL、Modbus 等组合。CI 从命令行和桌面核心分别构建，核对启用的源码、业务函数、中断向量、分区及两份 BIN 和 HEX。实板运行另行验证。

查阅[各厂商收录范围与配置规则](docs/device_presets.md)、[原始工程验证清单](docs/verified_keil_projects.md)及[最小工程测试](docs/regression_baseline.md)。

## 目录说明

| 文件 | 作用 |
| --- | --- |
| `desktop/` | Electron 与 React 桌面应用、测试与三平台打包 |
| `cmd/keilforge/` | Go 工程识别、编译验证、诊断与 Agent 调用 |
| `devices/` | Go 和 Python 共用的器件目录、PDSC 解析与厂商适配 |
| `tools/device_sources.json` | 器件资料来源、版本与校验值 |
| `tools/desktop_engine.py` | 桌面版生成适配层 |
| `tools/check_applications.py` | [第三方应用和厂商中间件验证](docs/batch_validation.md#第三方应用工程) |
| `main.py` | PySide6 图形界面入口 |
| `keil_to_cmake.py` | 工程解析与 CMake 生成核心 |
| `get_keil_mdk_info.py` | Keil MDK 安装目录与 `TOOLS.INI` 信息读取 |
| `config.ini` | 图形界面配置保存文件 |
| `keil_to_cmake_guide.html` | 当前仓库的详细介绍文档 |
| `AC7916.html` | 页面结构参考模版 |

## 运行方式

### Electron 桌面版

源码模式建议使用 Node.js 24、Go 1.25 和 Python 3.12，在仓库根目录执行以下命令。

```sh
npm ci --prefix desktop
npm run dev --prefix desktop
```

桌面安装包自带经过校验的 FreeRTOS GCC 移植层和 CMSIS 组件，转换时离线使用。源码版可在联网时执行以下命令准备相同的资料。

```sh
python -B tools/prepare_freertos.py
python -B tools/prepare_cmsis.py
```

转换器优先使用工程及配套的本地 Pack。仅当版本、内核和文件内容可核对时才补充缺件，当前包含 9 组 FreeRTOS GCC 移植层、指定版本的 CMSIS 内核头文件及一种 STM32F4 的 CMSIS-RTOS2 配置。业务源码、板级配置和自定义存储布局仍需工程提供。具体版本见[离线组件与批量检查](docs/batch_validation.md#第三方应用工程)。

### 原有 Qt 图形界面

安装界面依赖并执行：

```powershell
python -m pip install -r requirements.txt
python main.py
```

界面中可选择以下内容：

1. `uvprojx` 工程文件
2. Keil MDK 安装目录
3. 输出目录
4. 编译器
5. 宿主系统
6. CMake Generator
7. 硬件探针
8. 调试后端
9. 构建目录

界面默认启用 VS Code 配置与自动编译验证。硬件探针和调试后端选择 `All` 时，会同时生成 J-Link、ST-Link、OpenOCD 与 J-Link GDB Server 任务。

### 命令行

示例：

```powershell
python keil_to_cmake.py project.uvprojx `
  --compiler gcc `
  --host-os windows `
  --generator Ninja `
  --debug-probe all `
  --debug-backend all `
  --build-dir build-gcc `
  --target-name Target_1 `
  --validate-build `
  --export-vsc-settings `
  --destination D:\output\demo
```

常用参数：

| 参数 | 作用 |
| --- | --- |
| `--compiler` | 选择 `armclang` 或 `gcc` |
| `--host-os` | 选择 `windows`、`linux`、`macos` |
| `--generator` | 指定 CMake Generator |
| `--debug-probe` | 指定探针类型 |
| `--debug-backend` | 指定调试后端 |
| `--build-dir` | 指定构建目录名称 |
| `--target-name` | 多目标 `uvprojx` 中选择指定 `TargetName` |
| `--validate-build` | 生成后执行 CMake 配置与编译验证 |
| `--validation-timeout` | 设置单个验证命令的超时秒数 |
| `--export-vsc-settings` | 输出 `.vscode` 配置 |
| `--destination` | 指定输出目录 |
| `--uv4-path` | 指定 Keil MDK 安装目录 |

## 生成结果

典型输出目录结构如下：

```text
output/
├─ CMakeLists.txt
├─ conversion-report.json
├─ build-validation.json
├─ do_build.bat 或 do_build.sh
├─ cmake/
│  ├─ armclang.cmake
│  ├─ arm-none-eabi-toolchain.cmake
│  ├─ generated_linker.ld
│  ├─ startup_xxx_gcc.S
│  ├─ core_cm3_gcc.c
│  └─ sources/
│     └─ xxx_hash.c
└─ .vscode/
   ├─ settings.json
   ├─ tasks.json
   ├─ launch.json
   ├─ c_cpp_properties.json
   ├─ jlink_flash_elf.jlink
   ├─ jlink_flash_hex.jlink
   └─ jlink_flash_bin.jlink
```

`conversion-report.json` 始终生成，记录目标信息、警告以及 startup、链接脚本等资产的来源和支持等级。`build-validation.json` 仅在使用 `--validate-build` 时生成，包含 CMake 配置、编译命令、原始输出和分类诊断。

### 外部 SRAM、SDRAM 和映射式 Flash

保留原工程的分散加载文件及已有的 Keil 构建记录，选择目标后照常转换。GCC 生成器读取目标内存参数及静态 `.sct`、`.scf`，对指定输入段分别处理初值复制、清零和 `UNINIT`。只有源码声明、MAP 与 AXF 一致的固定地址未初始化对象才自动恢复。多个目标共用输出时还需同一目标的零错误日志。

在转换报告中查看 `memory_regions` 的运行地址与初始化方式，按 `binary_images` 中的地址使用各个 BIN。多 Flash 工程的主 BIN 只含主加载区，额外分区各有一份 `<输出名>.<分区名>.bin`，HEX 保留全部加载地址。VS Code 对这类工程省略只下载主 BIN 的任务。

外部控制器、地址重映射和下载算法由板级程序与烧录工具提供。多个区域争用同一批输入、覆盖区或复杂复位逻辑需要配套的 GNU 脚本和启动代码。实际案例及限制见[多区内存验证](docs/verified_keil_projects.md#2027-01-02-多区内存验证)。

GCC 模式下，任务配置中通常会包含以下项目：

1. `Configure GCC Debug`
2. `Build GCC Debug`
3. `Rebuild GCC Debug`
4. `Clean GCC Debug`
5. `Configure GCC Release`
6. `Build GCC Release`
7. `Rebuild GCC Release`
8. `Clean GCC Release`
9. `Flash ST-Link ELF`
10. `Flash ST-Link HEX`
11. `Flash ST-Link BIN`
12. `Start ST-Link OpenOCD GDB Server`
13. `Flash J-Link OpenOCD BIN`
14. `Flash J-Link BIN`
15. `Start J-Link GDB Server`

各探针的 ELF、HEX、BIN 烧录任务同时提供 Debug 与 Release 版本。未带
`Release` 后缀的任务烧录 `build-gcc` 目录中的 Debug 固件；带 `Release`
后缀的任务烧录 `build-gcc-release` 目录中的 Release 固件。

`Build GCC Debug` 和直接执行 `do_build.bat` 使用增量构建。`Rebuild GCC Debug`
和 `do_build.bat rebuild` 会先清理构建目标，再进行全量编译。普通 ASCII 源文件由
CMake 直接引用；非 ASCII 目录中的安全副本通过源文件依赖规则自动同步，因此保存源码后
再次构建会更新 ELF、HEX 和 BIN 固件。

Debug 构建使用 `-Og -g2 -pipe`，用于缩短日常编译时间并保留源级调试信息。Release
构建继续采用 Keil 工程映射得到的优化参数，输出目录为 `build-gcc-release`。执行
`do_build.bat release` 可增量构建 Release，执行 `do_build.bat release rebuild`
可重新构建 Release。系统存在 `sccache` 或 `ccache` 时，生成工程会自动启用编译缓存。

## GCC 迁移检查

GCC 模式会针对常见的 AC5/armclang 迁移差异执行检查和安全适配：

1. 按源码使用情况分别启用 newlib-nano 的 `_printf_float` 和 `_scanf_float`。
2. 工程使用动态内存且没有 `_sbrk` 时，链接脚本边界明确的项目自动生成 `_sbrk`。
3. C++ 工程检查启动文件是否调用 `__libc_init_array`，并检查链接脚本中的构造、析构和 unwind section。
4. 检查 `$Sub$$`、`$Super$$`、Arm C Library 私有入口、残留 ARMASM 函数语法和绝对地址放置属性。
5. 无法安全自动处理的项目写入 `conversion-report.json` 的 `warnings`，保留原始源码供人工处理。

自动生成 `_sbrk` 仅适用于链接脚本具有明确 heap 起点和终点，或者具有 RAM 顶部与保留栈大小符号的项目。边界信息不足时只生成诊断，避免推测内存布局。

## 详细文档

当前仓库已经补入 HTML 形式的详细介绍文档：

`keil_to_cmake_guide.html`

该文档包含以下内容：

1. 模块结构
2. 处理顺序
3. GUI 与 CLI 说明
4. VS Code 配置说明
5. `STM32F103` 与 `AT32F415` 的适配依据
6. 其他系列的主要修改位置
7. 关键函数索引

## 参考资料

当前项目参考了 `uvprojx2cmake` 的基础思路与工程方向：

[https://gitee.com/quincyzh/uvprojx2cmake](https://gitee.com/quincyzh/uvprojx2cmake)

参考关系主要体现在以下方面：

1. 目标一致，均围绕 Keil `uvprojx` 到 CMake 的工程转换。
2. 生成文件命名与整体思路存在明显关联，例如当前代码中的生成头注释仍保留了 `keil_uvprojx2cmake.py` 的历史命名痕迹。
3. 当前仓库在此基础上增加了图形界面、Keil MDK 自动发现、VS Code `tasks.json` 与 `launch.json` 输出、OpenOCD 与 J-Link 配置生成，以及面向 `STM32F103` 与 `AT32F415` 的 GCC 适配处理。

因此，`uvprojx2cmake` 更接近当前仓库的参考来源之一；当前仓库则面向本地使用场景加入了更多与 VS Code、调试器和芯片系列有关的扩展代码。

## 依赖环境

根据所选编译器与调试方式，需要具备以下工具中的部分或全部：

| 工具 | 用途 |
| --- | --- |
| Python 3 | 源码开发、原有界面和命令行入口 |
| PySide6 | 原有 Qt 界面及其测试 |
| CMake | 配置与编译验证 |
| Ninja 或其他 Generator 对应工具 | 构建后端 |
| Keil MDK | ArmClang 模式、RTE 组件信息、Keil 调试任务 |
| GNU Arm Embedded GCC | GCC 模式编译 |
| OpenOCD | ST-Link、DAPLink、Nu-Link、部分 J-Link 场景 |
| SEGGER J-Link Software | J-Link 烧录与调试 |
| VS Code 与 Cortex-Debug 扩展 | 调试配置使用 |

## 补充说明

当前仓库的主要目标，是把常见 Keil Cortex-M 工程转换为更便于在 VS Code 中维护和编译的 CMake 工程。对于新系列芯片，通常需要从以下函数开始补写规则：

1. `_inferred_device_defines()`
2. `_prepared_gcc_source_files()`
3. `_guess_gcc_linker_script()`
4. `_default_openocd_target_script()`
5. `_build_vscode_tasks()`
6. `_build_vscode_launch()`

相关细节已整理在 `keil_to_cmake_guide.html` 中。
