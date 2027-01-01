# 器件预配置与验证范围

2027 年 1 月 2 日的离线目录包含 16 家厂商的 5,855 个器件及封装名称，归入 1,958 组配置，另有 15,702 种受限别名。不同封装可能使用相同配置。名称数、成功构建的工程数和经过实板测试的型号数分别统计。

逐项检查器件名称和别名时，5,153 个目录名称可给出 Flash 与 RAM 默认主区，700 个需要核对专用分区。另有两项需由工程指定 RAM。GD32F190R6 的器件包列出 6 KiB RAM，未标记为默认区。STM32F334K4 的器件包仅给出 Flash 配置。这些数字只统计器件配置匹配。

## 查询与转换

1. 在桌面版打开“芯片库”，输入型号、已收录的封装名或厂商名。导入工程后也可点击识别出的型号，再用“返回工程”回到原来的目标。
2. 选中器件查看内核、浮点单元、各内存区、器件宏、头文件、调试脚本候选及资料版本。多核按钮只切换资料视图。STM32H743 的 Flash 分为两个区，nRF52840 还有外接 QSPI 映射和 RAM 别名。主区容量只表示一个区域。
3. 生成后打开 `conversion-report.json`。匹配器件时，`device_preset` 中的 `model`、`source`、`version` 和 `match` 记录资料来源。`applied` 记录自动补充的字段，`review` 说明需检查的分区或型号。对照 `effective_defines`、`cpu_options`、`target_memory` 和 `assets` 核对实际选择的参数及链接脚本。最终地址以 ELF、MAP 和板级配置为准。

![nRF52840 的片内存储与外部映射](images/keilforge-devices-dark.png)

## 厂商和系列

下表列出代表系列、离线名称数和本次原始工程的代表器件。全部项目见[原始工程验证清单](verified_keil_projects.md#2027-01-02-十六家厂商原始工程验证)。

| 厂商 | 代表系列 | 名称数 | 本轮构建样本 |
| --- | --- | ---: | --- |
| 意法半导体 STMicroelectronics | STM32 C0、F0 至 F4、F7、G0、G4、H5、H7、L0、L1、L4、U5、WB、WL | 2,714 | STM32F103RB |
| 兆易创新 GigaDevice | GD32 E10x、E23x、E50x、F10x、F1x0、F20x、F30x、F3x0、F4xx、部分 H7xx | 375 | GD32F303RE、GD32E230C8 |
| Nordic Semiconductor | nRF51、nRF52 | 17 | nRF52832_xxAA、nRF52840_xxAA |
| 雅特力 ArteryTek | AT32F403A、407、413、415、421、425、435、437 | 113 | AT32F415RCT7 |
| 国民技术 Nations Technologies | N32G003、G031、G43x、G45x、L40x、WB031 | 82 | N32G457QEL7 |
| 小华半导体 HDSC | HC32F003、F005、F030、F460、F4A0、L130、L136 | 34 | HC32F460PETB |
| 灵动微 MindMotion | MM32F003、F031、F103、F3270、L0xx、SPIN | 92 | MM32F103RBT、MM32F031C8T |
| 普冉 Puya | PY32F0xx、F4xx、Mxxx | 74 | PY32F030x8 |
| 极海 Geehy | APM32F0xx、F1xx、F4xx | 113 | APM32F030R8、APM32F407IG |
| 新唐 Nuvoton | NuMicro M 系列、NUC 等 | 819 | M032SE3AE |
| 沁恒 WCH | CH32F103、CH32F20x 的 Arm 器件 | 15 | CH32F203C8 |
| 合泰 Holtek | HT32 系列 | 512 | HT32F52352 |
| 恩智浦 NXP | LPC11xx、17xx、55S、Kinetis K22、K64、K66、部分 i.MX RT | 215 | LPC1768 |
| 德州仪器 Texas Instruments | MSP432P4xx、MSPM0 G 和 L、TM4C | 101 | TM4C1294NCPDT |
| 微芯 Microchip | SAM C、D、E、V 系列 | 180 | ATSAME70Q21 |
| 英飞凌 Infineon | XMC1000、4000、部分 PSoC 6 及 CAT1A | 399 | XMC1100-Q024x0064 |

## 配置优先级

1. 读取选定的 Keil Target。内存依次采用有效的 `OCR_RVCT4`、`OCR_RVCT9` 覆盖值，对应的 `IROM`、`IRAM` 节点及 `Cpu` 描述。保留工程宏和取消定义。硬件缺少浮点单元时，GCC 会忽略遗留的硬浮点选项并提示。
2. 按 `PackID` 查询 Keil 的 `RTEPATH` 或环境变量 `CMSIS_PACK_ROOT`，目录结构为 `厂商/包名/版本`。只解析选定版本的器件描述。RTE 优先使用工程自己的实例文件。旧组件版本缺失时，仅在厂商与包名一致、工程明确选定了另一个已安装版本时采用该版本并记录提示。
3. 离线目录按名称或唯一别名匹配，忽略大小写和工程中的前导连字符。工程没有提供相应信息时，尝试补全内核、浮点选项、宏及单个默认内存区。器件资料、厂商库、启动文件和板级链接脚本各有用途。离线库仅包含配置资料，使用外部文件的工程仍需原 SDK 和对应组件。

### 需要核对的情况

1. `nRF52832` 有 AA 和 AB 两种容量。完整型号或明确的 `NRF52832_XXAA`、`NRF52832_XXAB` 宏可以确定容量。SoftDevice、引导程序及自定义分区优先使用工程信息。
2. 多核器件需给出处理器和对应分区。TrustZone、i.MX RT 外接存储、SAM E70 和 V70、V71 的 TCM 配置以及 GD32H7xx 示例布局均需工程分区。多个内存区的容量不会自动相加。
3. GD32 的 SDK 启动文件和 GNU 链接脚本需要配套。HT32F52342、HT32F52352 仅处理已识别的启动选择器。XMC1100 检查工程启动文件和分区与器件包的一致性。SAME70 Xplained 只验证了内部 Flash 目标，启用 TCM 或使用 SDRAM 时需专用布局。
4. 调试脚本随 OpenOCD 发行版而异。烧录前还需核对中断表、时钟、启动模式和保留区。当前工具链面向 Arm Cortex-M，沁恒 CH32V 等 RISC-V 器件在本次范围之外。

## 资料与复测

[输入清单](../tools/device_sources.json)记录版本、下载地址与 SHA-256。大部分来自厂商或 Keil 的 PDSC。雅特力使用厂商 CMSIS 头文件和 GNU 链接脚本。GD32H7xx 使用厂商示例。CH32F103 与 N32WB031 的器件包来自公开 SDK 镜像。NSING.N32G45x_DFP 1.0.7 在 N32G457 子系列中沿用了 N32G455 宏，解析时过滤该冲突项，保留系列宏。资料生成和新增器件步骤见[贡献说明](../CONTRIBUTING.md#器件资料变更)。

日常 CI 以 [50 个最小工程](regression_baseline.md)检查器件参数，另用 [36 个原始目标](../tools/sdk_catalog.json)检查批量转换和桌面核心。扩展的 19 个目标记录于[本地样本清单](../tools/device_projects.json)。复测单项时准备相应 SDK 与 CMSIS-Pack，指定环境变量或使用 `--local-sdk`。以下命令从 LPC1768 示例库根目录读取两个原始工程。

```sh
export CMSIS_PACK_ROOT=/opt/cmsis-pack
python -B tools/run_regression.py run --catalog tools/device_projects.json \
  --sdk lpc1768 --local-sdk lpc1768=/opt/LPC1768-KeilCodes --out .cache/extended
node desktop/tests/sdk.cjs .cache/extended
```

准备全部扩展样本后，按清单设置各项 `root_env`，省略 `--sdk` 和 `--local-sdk` 即可复测全部目标。更换外部器件包后使用 `--force` 重新编译。桌面入口需要先执行 `node desktop/scripts/build-core.cjs`。验证所用软件包、公开仓库版本和各工程目录见[验证清单](verified_keil_projects.md)。
