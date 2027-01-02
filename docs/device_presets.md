# 器件预配置与验证范围

2027 年 1 月 2 日的离线目录包含 **16 家厂商的 8,461 个器件及封装名称**，归入 3,913 组配置，另有 18,130 个别名。不同封装可能使用相同配置。别名仅用于搜索与匹配，未计入名称数。

| 确认主区所需的信息 | 名称数 | 固件测试目标数 |
| --- | ---: | ---: |
| 仅需器件名称 | 7,314 | 7,314 |
| STM32H7 的名称和所选处理器 | 29 | 58 |
| 原工程或开发板的分区 | 1,118 | 1,323 |
| 合计 | 8,461 | 8,695 |

每个目标生成一份最小固件。测试分区专用于自动检查。实际工程需核对启动、内存和保留区，尤其是 TrustZone、多核共享存储和外接设备。98 个原始 Keil 工程的 104 个应用目标另行验证，详见[验证清单](verified_keil_projects.md#2027-01-02-扩展工程验证)。

## 查询与转换

1. 在桌面版打开“芯片库”，输入型号、已收录的封装名或厂商名。导入工程后也可点击识别出的型号，再用“返回工程”回到原来的目标。
2. 查看内核、浮点单元、各内存区、器件宏、头文件、调试脚本候选及资料版本。可搜索 `STM32H745ZIT6:CM4` 或 `nRF5340:Application`，也可在资料中切换内核。实际编译使用工程选定的处理器。STM32H743 的 Flash 分为两个区，nRF52840 还有外接 QSPI 映射和 RAM 别名。主区容量只表示一个区域。
3. 生成后打开 `conversion-report.json`。匹配器件时，`device_preset` 中的 `model`、`source`、`version` 和 `match` 记录资料来源。`applied` 记录自动补充的字段，`review` 说明需检查的分区或型号。对照 `effective_defines`、`cpu_options`、`target_memory` 和 `assets` 核对实际选择的参数及链接脚本。最终地址以 ELF、MAP 和板级配置为准。

![nRF52840 的片内存储与外部映射](images/keil2cmake-devices-dark.png)

## 厂商和系列

下表按厂商统计本轮从原始 Keil 文件完成编译和链接的工程。不同 SDK 版本分别计数，同一个文件的多个目标共计一个工程。具体器件和工程位置见[原始工程验证清单](verified_keil_projects.md#2027-01-02-扩展工程验证)。

| 厂商 | 代表系列 | 离线名称 | 原始工程 | 构建目标 |
| --- | --- | ---: | ---: | ---: |
| 意法半导体 STMicroelectronics | STM32 C0、F、G、H5、H7、H7RS、L、U0、U3、U5、WB、WBA、WL | 3,102 | 12 | 13 |
| 兆易创新 GigaDevice | GD32 E、F、H7、L23x、W51x | 391 | 27 | 31 |
| Nordic Semiconductor | nRF51、nRF52、nRF5340、nRF9160 | 19 | 11 | 11 |
| 雅特力 ArteryTek | AT32 A、F、L021、M、WB415 | 378 | 27 | 27 |
| 国民技术 Nations Technologies | N32 A、G、H、L、WB | 155 | 1 | 1 |
| 小华半导体 HDSC | HC32 F、L、M | 131 | 1 | 1 |
| 灵动微 MindMotion | MM32 F、L、P、SPIN、W | 154 | 2 | 2 |
| 普冉 Puya | PY32 E、F、L、M、T | 87 | 1 | 1 |
| 极海 Geehy | APM32 E、F、M、S 和 G32 | 179 | 2 | 2 |
| 新唐 Nuvoton | NuMicro M0、M23、M33、M4、M55、M7、MA35 的 M4 核 | 1,049 | 7 | 7 |
| 沁恒 WCH | CH32F103、CH32F20x 的 Arm 器件 | 15 | 1 | 1 |
| 合泰 Holtek | HT32，包括 F49 和 F67 部分系列 | 535 | 1 | 1 |
| 恩智浦 NXP | LPC8、11、17、54、55、MCX、Kinetis 和部分 i.MX RT | 460 | 2 | 2 |
| 德州仪器 Texas Instruments | MSP432、MSPM0、MSPM33、TM4C | 133 | 1 | 2 |
| 微芯 Microchip | SAM C、D、E、G、HA、L、R、S、V | 281 | 1 | 1 |
| 英飞凌 Infineon | XMC、PSoC 6、CAT1A、CAT2、IMC、IMM、TLE | 1,392 | 1 | 1 |
| 合计 | 16 家 | 8,461 | 98 | 104 |

## 配置优先级

1. 读取选定的 Keil Target。内存依次采用有效的 `OCR_RVCT4`、`OCR_RVCT9` 覆盖值，对应的 `IROM`、`IRAM` 节点及 `Cpu` 描述。保留工程宏和取消定义。硬件缺少浮点单元时，GCC 会忽略遗留的硬浮点选项并提示。
2. 按 `PackID` 查询 Keil 的 `RTEPATH` 或环境变量 `CMSIS_PACK_ROOT`，目录结构为 `厂商/包名/版本`。只解析选定版本的器件描述。RTE 优先使用工程自己的实例文件。旧组件版本缺失时，仅在厂商与包名一致、工程明确选定了另一个已安装版本时采用该版本并记录提示。
3. 离线目录按名称或唯一别名匹配，忽略大小写和工程中的前导连字符。工程没有提供相应信息时，尝试补全内核、浮点选项、宏及单个默认内存区。器件资料、厂商库、启动文件和板级链接脚本各有用途。离线库仅包含配置资料，使用外部文件的工程仍需原 SDK 和对应组件。

### 自动选择 GNU 链接脚本

当 SDK 同时包含多个开发板的 `.ld` 文件时，转换器会比较候选脚本中可识别的 FLASH 和 RAM 起点与长度，比较范围包含从器件资料补齐的值。对于特殊分区、带保留区的固件以及两个主区均由型号补齐的目标，自动选择要求两个区都能核对且一致。

如果脚本只定义了一个区、通过表达式计算容量或采用自定义区名，转换器可能无法核对两个区。此时会跳过该候选文件并记录提示。主区信息完整时可按目标配置生成脚本。缺少必要分区时，请在所选 Keil 目标中提供 IROM 和 IRAM，或明确指定配套的 GNU 脚本。显式指定的 `.ld` 和经过专项核对的厂商文件仍按原规则使用。

### 需要核对的情况

1. `nRF52832` 有 AA 和 AB 两种容量。完整型号或明确的 `NRF52832_XXAA`、`NRF52832_XXAB` 宏可以确定容量。SoftDevice、MBR、引导程序及自定义分区使用工程信息。nRF5 SDK 的 `flash_mbr` 等目标仅烧录预编译 HEX，转换时请选择应用目标。
2. 多核器件按 `Device` 后缀、`Pname`、唯一内核类型或明确的内核宏识别。nRF5340 可用 `NRF_NETWORK` 和 `NRF_APPLICATION` 区分两个 Cortex-M33。STM32H7 仅在器件包为 CM7、CM4 指定互相独立的 Flash 和 RAM 时提供双核默认主区。自定义任一区时需同时提供两个区。TrustZone、i.MX RT 外接存储、SAM 的 TCM 配置以及 GD32H7xx 示例布局均需工程分区。多个内存区的容量不会自动相加。
3. GD32 的 SDK 启动文件和 GNU 链接脚本需要配套。HT32F52342、HT32F52352 仅处理已识别的启动选择器。XMC1100 检查工程启动文件和分区与器件包的一致性。SAME70 Xplained 只验证了内部 Flash 目标，启用 TCM 或使用 SDRAM 时需专用布局。
4. 调试脚本随 OpenOCD 发行版而异。烧录前还需核对中断表、时钟、启动模式和保留区。当前工具链面向 Arm Cortex-M，沁恒 CH32V 等 RISC-V 器件在本次范围之外。
5. GD32F190R6 采用厂商列出的唯一片内 RAM，容量为 6 KiB。STM32F334K4 采用各封装一致的 12 KiB SRAM。器件库与转换报告记录主区依据。RAM 容量在 2 KiB 以内时，缺省堆栈按剩余容量估算，使用中断嵌套或动态内存的工程需复核实际余量。
6. 新唐 M2351 仅在两套启动文件的中断顺序及 BSP 主区经核对后生成 GCC 副本，保留原有堆栈大小。M55M1 的补充内存区限于经过核对的 BSP 脚本组合，修改分区、启用安全扩展或自定义堆栈时需提供配套 GNU 脚本。

## 资料与复测

[输入清单](../tools/device_sources.json)记录 300 份输入的版本、下载地址与 SHA-256。大部分来自厂商或 Keil 的 PDSC。雅特力同时使用 DFP、厂商 CMSIS 头文件和 GNU 链接脚本。GD32H7xx 使用厂商示例。CH32F103 与 N32WB031 的器件包来自公开 SDK 镜像。NSING.N32G45x_DFP 1.0.7 在 N32G457 子系列中沿用了 N32G455 宏，解析时过滤该冲突项，保留系列宏。资料生成和新增器件步骤见[贡献说明](../CONTRIBUTING.md#器件资料变更)。

日常 CI 用 [60 个独立设定预期值的最小工程](regression_baseline.md)检查器件参数。Device catalog 分组编译整个目录。SDK regression 用 [59 个原始目标](../tools/sdk_catalog.json)检查批量转换和桌面核心。扩展的 45 个目标记录于[本地样本清单](../tools/device_projects.json)。复测单项时准备相应 SDK 与 CMSIS-Pack，指定环境变量或使用 `--local-sdk`。以下命令从 LPC1768 示例库根目录读取两个原始工程。

```sh
export CMSIS_PACK_ROOT=/opt/cmsis-pack
python -B tools/run_regression.py run --catalog tools/device_projects.json \
  --sdk lpc1768 --local-sdk lpc1768=/opt/LPC1768-KeilCodes --out .cache/extended
node desktop/tests/sdk.cjs .cache/extended
```

准备全部扩展样本后，按清单设置各项 `root_env`，省略 `--sdk` 和 `--local-sdk` 即可复测全部目标。更换外部器件包后使用 `--force` 重新编译。桌面入口需要先执行 `node desktop/scripts/build-core.cjs`。验证所用软件包、公开仓库版本和各工程目录见[验证清单](verified_keil_projects.md)。
