# SDK 批量转换验证

`tools/run_regression.py` 将 SDK 获取、工程扫描、转换、构建和错误汇总组织为同一套命令。
新增 SDK 通常只需增加 JSON 登记项；转换器的兼容规则仍需根据实际失败原因补充。
每项修复可以用整个样本集合重新验证，以检查是否影响原有工程。

## 环境与首次执行

使用 Python 3.11 或更新版本、CMake、GNU Arm Embedded GCC，以及 Ninja 或 Make。
Python 模块全部使用标准库，无新增必装依赖。7z 文件需要单独安装 7-Zip，或者通过
`--seven-zip` 指定现有的 `7z`、`7za`、`7zr` 程序。ZIP 和 tar 使用 Python 内置解包器。
原始 SDK 构建记录覆盖 Windows 和 Linux。第三方应用批次使用 Linux。

所有相对输出目录均相对于本仓库根目录。输出目录和缓存目录应为空目录，或由本工具
创建并持有 `.sdk-batch.json` 标记；现有的无关文件目录会被拒绝。
默认输出为 `.cache/sdk-regression`，缓存为 `.cache/sdk-cache`，两者分别保存。
原始 SDK 可以位于仓库外，作为只读输入；输出与 SDK 根目录须相互独立。

```powershell
python -B tools/run_regression.py discover --sdk gd32e23x --seven-zip C:\Tools\7zr.exe
python -B tools/run_regression.py run --sdk gd32e23x --seven-zip C:\Tools\7zr.exe
python -B tools/run_regression.py report
```

第一次执行会下载清单指定的版本。后续执行复用经过校验的下载文件和解包目录。
在空缓存中，归档先解包到临时目录，校验通过后移入该版本下的固定目录 `source`。
同一工作目录中重新准备相同归档时，断言中的 `__FILE__` 因此具有相同的源码位置。
原有缓存仍按 `ready.json` 校验。如果固定目录中留有未登记的文件，批量工具保留原文件，
单独登记本次解包结果。本地 SDK 的位置保持原值。
`fetch` 完成 SDK 获取及工程扫描；`discover` 同样获取缺失 SDK，并输出目标清单。
两者均不会执行编译。省略子命令时执行 `run`。

本地 SDK 可以覆盖清单中的下载源：

```powershell
python -B tools/run_regression.py run --sdk at32f415 `
  --local-sdk "at32f415=D:\SDK\AT32F415_Firmware_Library_V2.1.8" `
  --generator "MinGW Makefiles" --make-program D:\Tools\mingw\bin\make.exe
```

清单中的 AT32F415 还支持环境变量 `AT32F415_SDK`。省略 `--sdk` 会选择清单中的全部
SDK，因此需要同时提供 AT32 本地输入。版本字段是来源登记信息；本地覆盖时应提供对应
版本，工具通过内容 SHA-256 识别变化，无法仅凭目录内容推断官方版本。

## 第三方应用工程

在 Linux 上使用 Python 3.11 以上版本、Go 1.25、Node.js 24、CMake、Ninja、GNU Arm GCC 与 newlib。
N32G452 和 AT32F413 工程还需要匹配的 Arm C++ 标准库，Ubuntu 24.04 包名为 `libstdc++-arm-none-eabi-newlib`。
在仓库根目录按需选择以下批次。点击[公开工程及目标索引](application_targets.md)可查阅各工程的固定提交。

| 检查组 | 清单 | 工程 | 目标 |
| --- | --- | ---: | ---: |
| `applications` | [第三方应用与配套固件](../tools/application_projects.json) | 31 | 35 |
| `middleware` | [厂商中间件](../tools/middleware_projects.json) | 22 | 30 |
| `artery` | [雅特力 USB、存储与 IAP](../tools/artery_projects.json) | 93 | 110 |
| `boards` | [沁恒与新唐板级工程](../tools/board_projects.json) | 69 | 70 |

```sh
python -B tools/check_applications.py
python -B tools/check_applications.py --suite middleware --out .cache/middleware
python -B tools/check_applications.py --suite artery --out .cache/artery
python -B tools/check_applications.py --suite boards --out .cache/boards
python -B tools/check_applications.py --sdk nxp-task --sdk hc196 --sdk at413-gui --out .cache/keil-builds
python -B tools/check_applications.py --sdk nrf-ble --sdk gd-modbus --out .cache/wireless-modbus
python -B tools/check_applications.py --sdk transfer --sdk gd-storage --sdk ntp --out .cache/external-memory
```

四组共 215 个公开工程、245 个目标，另一个已通过的 HC32F460PETB 工程需要本地 Pack。
可重复指定 `--sdk` 选择来源。首次执行下载固定提交的 ZIP 并校验 SHA-256，
命令行和桌面核心分别从原始 Keil 工程生成、编译、链接。
每次执行均重新构建，存放在独立目录。可用 `--cache` 和 `--out` 指定缓存与输出目录。
默认报告位于 `.cache/applications/applications.json`，以 `status: passed` 表示整批通过。
保留输入及构建目录时，在原命令末尾加上 `--verify-only` 可重新核对已有固件。使用与构建时相同的
`--suite`、`--sdk` 和 `--out`。调整清单后执行 `python -B tools/application_index.py` 更新索引。

脚本自动执行 `python -B tools/prepare_freertos.py`，准备 9 组移植层。
包含 10.0.0 CM3，10.3.1 CM4F，10.4.3 CM0 和 CM4F，10.4.6 CM3 和 CM4F，10.5.1 CM4F，
11.1.0 CM3 和 CM7 r0p1。源码版也可单独执行该命令。
缓存文件为 `.cache/freertos-ports.json`。下载来自 [FreeRTOS-Kernel](https://github.com/FreeRTOS/FreeRTOS-Kernel)，
固定提交及文件校验值见 [freertos_ports.py](../freertos_ports.py)。生成器优先使用工程自带的 GCC 文件。
工程只有 RVDS 移植层时，核对 CPU、内核头文件、任务实现和 RVDS 的源文件与头文件，
匹配后才把带有上游 MIT 许可的 GCC 文件写入输出目录。转换期间使用本地资料。
另有 7.2.0 CM3、9.0.0 CM0 和 11.1.0 CM0 的工程自带移植文件。
这些组合按 `port.c` 和 `portmacro.h` 的内容摘要及内核选择，只转换生成副本中的汇编。

脚本还会执行 `python -B tools/prepare_cmsis.py`，按[来源与版本](../tools/prepare_cmsis.py)准备
`.cache/cmsis-core.zip`，保留上游许可。支持 ARM.CMSIS 5.7.0、5.8.0、5.9.0、6.1.0、6.2.0
中与目标 RTE 一致的内核头文件。5.4.0 仅为已核对的 Cortex-M4 旧版头文件组补充 `cmsis_gcc.h`。
STM32F4 的特定 M4F 工程还可按 RTE 所选的 ARM.CMSIS 6.2.0、ARM.CMSIS-FreeRTOS 11.2.0、
SysTick 和 Heap_4 生成配套组件。原有设备头文件和 `FreeRTOSConfig.h` 必须存在。
对于缺少 LPC17xx 设备与内核头文件、系统源明确包含 LPC17xx.h 的 LPC175x 和 LPC176x 旧工程，
额外准备 Keil.LPC1700_DFP 2.7.2 的设备及系统头文件，与 ARM.CMSIS 5.9.0 配套使用。
指定了其他 Pack 版本或已有本地头文件时优先保留工程配置。
SquareLine 只读取清单数据，核对导出的文件列表、源文件引用、LVGL 设置及目标排除项，
逐个登记补充的本地源文件。工程自带的 CMake 脚本不会作为清单执行。
本机已安装 Pack 时可设置 `CMSIS_PACK_ROOT`。下载和转换分别执行，桌面版打包时准备同一份离线资料。

桌面核心默认使用源码版生成器。与 CI 相同的 Linux 独立打包测试可用以下命令。

```sh
python -m pip install -r desktop/requirements-build.txt
node desktop/scripts/freeze.cjs
export KEILFORGE_ENGINE="$PWD/desktop/bin/keilforge-engine/keilforge-engine"
python -B tools/check_applications.py --desktop-out .cache/ui-applications
python -B tools/check_applications.py --suite middleware --out .cache/middleware --desktop-out .cache/ui-middleware
python -B tools/check_applications.py --suite artery --out .cache/artery --desktop-out .cache/ui-artery
python -B tools/check_applications.py --suite boards --out .cache/boards --desktop-out .cache/ui-boards
```

`--desktop-out` 指定独立桌面构建目录，省略时使用批量输出目录的子目录。
上述命令将两个输出目录按名称分别安排在 `sdk-cache` 前后，以检查输出目录变化是否影响固件链接顺序。
Linux 打包任务还会解压实际的 tar.gz 归档，通过 Electron 窗口选择 H743 原始工程并编译，
比较桌面版与命令行版的 BIN 和 HEX。

每个目标均核对原始 XML 的编译开关和编译数据库，RTE 源文件与项目组分开计数。
最终 ELF 需保留清单指定的全局强函数、分区与固定地址。RTOS 工程检查调度中断，
包括 Nordic RTC1 和新唐 DTCM 中的运行中断表。两次构建使用同一工具链及固定的 `SOURCE_DATE_EPOCH`，
按 SHA-256 比较 BIN 和 HEX。ELF 可以保留各自的调试目录。测试时间设置仅传给回归子进程。
GitHub Actions 使用 Ubuntu 24.04，分别上传 `applications-checks`、`middleware-checks`、
`artery-checks` 和 `boards-checks` 报告，保留 14 天。
各工程的编译器警告和实板验证范围见[工程记录](verified_keil_projects.md#2027-01-02-应用与配套固件扩展验证)。

## 多区内存检查

`python -B -m unittest discover -s tests -p 'test_memory_layout.py'` 检查不同基址、重叠、
越界、过期输出和编译开关。安装 GNU Arm GCC、CMake、Ninja 后会真实编译多加载区工程。
Go 用于验证桌面核心返回的分区镜像，QEMU 用于在 Cortex-M3 仿真板上检查复位初始化顺序。

工程保留 Keil 输出时，转换报告的 `keil_build` 记录核对过的文件名、原始栈顶和执行域。
只有在固定对象、同目标成功日志、缺少的本地头文件和完整的编译清单均可核对时，
才从 `.lnp`、`.d` 和 MAP 补充工程目录树内已有的 C 源文件。XML 已禁用的文件和分组保持排除。
应用清单用 `recovered_sources` 逐项指定预期源文件，用 `fixed` 指定符号地址和长度。
固件检查核对加载段、运行地址、符号和启动边界。每份分区 BIN 都参与内容比较和批量缓存校验。

## 登记 SDK

默认清单为 `tools/sdk_catalog.json`，可用 `--catalog` 指定另一份 JSON 文件。
归档来源必须包含 HTTPS 下载地址、明确版本、SHA-256 和归档格式：

```json
{
  "schema_version": 1,
  "sdks": [{
    "id": "vendor-series",
    "version": "1.0.0",
    "source": {
      "type": "archive",
      "url": "https://example.invalid/SDK-1.0.0.zip",
      "sha256": "填写从官方发布资料核对的64位SHA256",
      "format": "zip",
      "root": "SDK-1.0.0"
    },
    "include": ["**/*.uvprojx", "**/*.uvproj"],
    "exclude": ["**/unsupported-example/**"],
    "targets": ["*"]
  }]
}
```

这份示例需要替换 URL 和校验值后使用。工具支持 `zip`、`tar`、`7z`。
外层压缩包包含内层压缩包时，在 `source.layers` 中按解包顺序登记
`member`、`sha256`、`format`，具体格式见仓库 GD32 清单。
每层 `member` 相对于上一层解包目录，`source.root` 相对于最后一层解包目录。

本地来源使用 `{"type":"local","root":"SDK目录"}` 或
`{"type":"local","root_env":"环境变量名"}`。清单中的相对本地目录相对于清单文件。
目录下的原始 `.uvprojx` 和 `.uvproj` 均会扫描，每个 `TargetName` 独立构建。
省略过滤字段表示全部工程和目标；筛选模式区分大小写，统一使用 `/`，
`*` 可以匹配目录分隔符，`**/` 也允许匹配根目录中的文件。

默认 GD32F30x 清单选择全部 MDK5 工程和一个 MDK4 模板，与既有验证集合一致，
共 26 个工程、30 个目标。完整 SDK 含 50 个工程、54 个目标；需要扩大范围时调整
`include`。GD32E23x 包含一个 Keil 模板；AT32F415 全量扫描得到 132 个工程、134 个目标。

## 批次选择与恢复

| 参数 | 用途 |
| --- | --- |
| `--sdk ID` | 限定 SDK，允许重复 |
| `--project GLOB` | 按 SDK 内工程文件名筛选，多个模式取并集 |
| `--limit N` | 仅运行排序后的前 N 个目标，用于初步检查 |
| `--jobs N` | 同时构建的目标数，默认 2 |
| `--build-jobs N` | 每个目标的编译并发数，默认 2 |
| `--timeout N` | 每条转换、配置、构建及 size 命令的超时秒数，默认 300 |
| `--configuration Debug` | 构建配置，可选择 Release |
| `--retry-failed` | 重试失败及待人工核查的目标，复用有效成功结果 |
| `--force` | 在新目录中重新构建全部所选目标 |
| `--out DIRECTORY` | 独立批次目录，必须位于仓库内 |
| `--cache DIRECTORY` | SDK 下载及解包缓存，必须位于仓库内 |

通常编译进程上限接近 `jobs × build-jobs`。默认值控制内存占用；较大的工程集合宜先
调整目标并发数，依据内存和磁盘负载再增加编译并发数。

重复运行相同命令会检查 SDK 内容、转换器模块、工具程序、GCC 运行库及头文件、
构建选项、相关环境变量、Python 版本和外部依赖；输入一致且日志、生成文件和固件
校验通过时，复用结果。SDK 内任一文件改变会使该 SDK 的全部所选目标重新构建，
这是为了覆盖共享头文件和间接依赖。校验本身仍会读取输入文件，因此恢复运行具有扫描成本。

已完成的普通构建失败也可以复用；转换失败导致外部依赖无法完整收集、超时、输入完整性
失败和未完成目标会自动重试。`--retry-failed` 适合修复环境后再次检查。
`Ctrl+C` 终止正在运行的构建进程树，保留各次尝试和日志，随后使用同一命令恢复。
下载中断保留 `.part` 证据文件，下次重新下载该文件；当前没有 HTTP 分段续传。

缓存内容损坏会明确报错并保留现场。选择新的 `--cache` 目录可重新获取 SDK。
自动清理和覆盖损坏缓存未提供，以保护现有诊断材料。

## 输出与状态

`plan.json` 记录本次选中的 SDK、工程、目标、器件与内存信息；`context.json` 记录
工具版本及文件校验值。`inputs/` 保存 SDK 内容清单。每个目标在
`runs/<尝试标识>/` 下保存生成工程、构建目录、各阶段日志及 `result.json`。
`results/` 保存该目标最近一次结果，旧尝试继续保留。
缓存和构建使用短目录名称，以减少 Windows GCC 的文件名长度问题；完整 SHA-256
和目标标识保存在 JSON 中。仓库根目录或自定义输出目录过长时，仍应优先选用仓库内
较短的 `--out` 和 `--cache` 目录。

`summary.json` 和 `summary.md` 汇总成功率、已完成数、复用数、完整通过及部分通过
的工程数，并按错误类别和规范化诊断分组。常见分组包括缺少头文件、缺少符号、汇编
语法、ABI 差异、重复定义、内存溢出和不支持的布局。同组错误提供代表日志和目标标识，
用于优先分析出现频率较高的兼容问题；分组相同仍需结合原始日志判断实际原因。

| 状态 | 含义 |
| --- | --- |
| `success` | 转换、配置、全部编译、最终链接、ELF、HEX、BIN 和结构检查均通过 |
| `review_required` | 构建和产物生成完成，但缺少向量或完整内存信息，无法完成结构判定 |
| `failed` | 某个执行阶段或完整性检查失败，日志及已有产物保留 |

结构检查限定为 Cortex-M ELF32 小端固件，检查装载区域、Thumb 入口、向量表复位入口、
初始栈对齐及范围。自定义启动地址和多镜像工程可能需要人工核查与后续规则扩展。
构建通过及结构检查通过均不能替代开发板上的启动和外设测试。

`integrity.json` 记录构建前后 SDK、外部依赖和转换器内容是否一致。生成输入也逐目标
检查，CMake 导出的 `compile_commands.json` 作为允许新增的文件。
退出码 `0` 表示所有所选目标通过且 SDK 准备无错误，`2` 表示失败、待核查或未完成，
`130` 表示中断。`fetch` 与 `discover` 的 `0` 只代表获取及扫描成功。

`report` 重新汇总保存的当前批次，忽略属于其他输入版本的结果；该命令展示历史构建
记录。使用 `run` 才会重新检查当前输入、工具环境和固件，并决定是否复用结果。

## 使用范围

批量工具减少 SDK 获取、重复构建和逐份日志分析的操作量。厂商专用编译语法、启动流程、
链接布局和预编译库的适配仍属于转换器功能。新增 SDK 应先少量选择代表工程，修复共同
原因后运行全量集合，并把真实通过的工程同步登记到验证清单。
完整验收记录见 [回归基线](regression_baseline.md)。
