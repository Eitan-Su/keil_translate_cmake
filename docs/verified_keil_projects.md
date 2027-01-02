# Keil 工程转换验证清单

本文档记录经过实际转换和 GCC 构建验证的 Keil 工程。统计日期为 2027 年 1 月 2 日。
按现存清单和失败记录去重，共核对 **474 个独立工程，470 个通过，4 个未通过**。通过项涉及 85 种器件规格。
[应用与配套固件扩展验证](#2027-01-02-应用与配套固件扩展验证)复测原有 12 个未通过工程，9 个转为通过。
另外新增 160 个工程，159 个通过。应用、中间件及配套固件共 220 个工程，216 个通过。
[公开工程及目标索引](application_targets.md)列出其中可在 GitHub Actions 构建的 215 个工程。
[当前未通过的四个工程](#当前未通过的四个工程)另列。后文各历史章节保留当批结果。

[多区内存验证](#2027-01-02-多区内存验证)新增 1 个 STM32F103ZE 工程及已登记 GD32F470 工程的另外 3 个目标。
[器件包复测](#2027-01-02-器件包复测与未通过工程核对)新增 1 个本地通过项。
[多厂商应用与中间件批次](#2027-01-02-多厂商应用与中间件)
新增 38 个工程、47 个目标，其中 36 个工程来自 9 家非 STM32 厂商。器件规格按工程中的名称统计。
此前的[第三方应用批次](#2027-01-02-第三方应用工程)包含 8 个 STM32 工程。
此前的[多厂商批次](#2027-01-02-扩展工程验证)覆盖 16 家厂商的 98 个原始工程、
104 个目标，共 47 种器件规格。最小固件与实板验证分别统计。

## 历史批次

AT32F415 V2.1.8 SDK 首次全量测试通过 130 个工程、131 个目标。
随后补充 FreeRTOS GCC 移植层选择和 SYMDEFS 输入解析，重新验证全部 132 个工程、134 个目标，
转换、配置、编译、链接和产物检查全部通过。独立工程总数增加至 156 项，器件规格仍为 21 项。
同日进一步修复 SLIB 配套布局，L0、L1 的 Debug 和 Release 构建及 ARM 指令模拟调用均通过，
工程总数保持原值。物理开发板及芯片保护寄存器尚未测试。
同日从兆易创新官方网站下载 GD32F30x V3.0.3 和 GD32E23x V2.5.0，
测试 27 个原始 Keil 工程、31 个目标，全部在最终链接阶段失败，详情见文末。
11 月 9 日完成 GD32 启动与链接文件配套修复，全部 27 个工程、31 个目标通过重新构建，
通过清单增加至 183 个独立工程、27 种器件规格，详情见文末修复记录。
同日使用新增 SDK 批量工具重新验证其中 31 个工程、36 个目标，全部完成构建和
ELF 结构检查。重复构建按原工程去重，独立工程及器件总数保持 183 项、27 项。

## 验证标准

工程只有同时满足以下条件才计入清单：

1. 原始 `.uvprojx` 或 `.uvproj` 文件由 `keil_to_cmake.py` 读取。
2. 原始 Keil 工程和生成后的工程源码均未经过手工修改。
3. 生成 CMake 工程后完成 CMake 配置。
4. 使用 `arm-none-eabi-gcc` 完成源文件编译和最终链接。
5. 输出目录中存在对应的 ELF 固件。

多数工程还生成 BIN、HEX、MAP 和构建诊断报告。早期验证使用 Windows、CMake 4.3.1、Ninja 1.13.2、MinGW Makefiles 和 GNU Arm Embedded Toolchain 13.3.1。各 Linux 批次的环境记录见相应章节。

本清单证明所列工程在当前样本和工具链环境下通过构建。相同芯片的其他 SDK 版本、启动文件、链接脚本和中间件组合仍需单独验证。

## 汇总

| 项目 | 数量 |
| --- | ---: |
| 通过验证的独立 Keil 工程 | 470 |
| 通过验证的器件规格 | 85 |
| AT32F415 官方 examples，含 2.1.9 的 3 个 GPIO、2 个 FatFs、15 个 USB 和 2 个 SDIO 工程 | 140 |
| GD32 官方例程和模板 | 27 |
| AT32F402、F405、F423、L021、WB415 的 GPIO 工程与模板 | 23 |
| 多厂商批次新增的 STM32Cube、NuMicro BSP 与 nRF5 SDK 工程 | 25 |
| 第三方应用及配套固件，来自 28 个公开仓库 | 32 |
| 新增 SDK 中间件工程，另有 2 个 AT32F415 FatFs 工程计入首项 examples | 20 |
| 扩展批次其余 SDK 工程，含 74 个雅特力、41 个沁恒、28 个新唐工程 | 143 |
| 其余代表工程、utility 工程和模板，含新增的 2 个 AT32F415 IAP 工程 | 60 |

## 器件规格

| 厂商 | 器件规格 | 通过工程数 | 验证范围 |
| --- | --- | ---: | --- |
| ArteryTek | `AT32F402RCT7` | 27 | GPIO、模板、FreeRTOS、USB、FatFs、QSPI、IAP |
| ArteryTek | `AT32F405RCT7` | 27 | GPIO、模板、FreeRTOS、USB、FatFs、QSPI、IAP |
| ArteryTek | `AT32F403ACGU7` | 1 | LVGL 界面与显示驱动 |
| ArteryTek | `AT32F413RCT7` | 1 | FreeRTOS、C++ 驱动与 LVGL 显示 |
| ArteryTek | `AT32F423VCT7` | 27 | GPIO、模板、FreeRTOS、USB、FatFs、XMC、IAP |
| ArteryTek | `AT32L021C8T7` | 6 | GPIO、模板、FreeRTOS、IAP |
| ArteryTek | `AT32WB415CCU7-7` | 21 | GPIO、模板、FreeRTOS、USB、FatFs、IAP |
| ArteryTek | `AT32F415RCT7` | 158 | 官方 examples 140 项、utility 15 项、模板 3 项 |
| ArteryTek | `AT32F415CBT7` | 2 | EEPROM 与 FOC ESC、FreeRTOS 任务 |
| ArteryTek | `AT32F415CCT7` | 1 | FreeRTOS 任务 |
| ArteryTek | `AT32F456RCT7` | 1 | AGV 底盘控制与里程计 |
| ArteryTek | `AT32F421K8T7` | 1 | FOC 代表工程 |
| ArteryTek | `AT32F435RGT7` | 2 | SDIO 与 E-Track 代表工程 |
| GigaDevice | `GD32F303RE` | 2 | MDK4、MDK5 模板的 HD 目标 |
| GigaDevice | `GD32F303RK` | 2 | MDK4、MDK5 模板的 XD 目标 |
| GigaDevice | `GD32F303ZE` | 11 | USBD 官方例程 |
| GigaDevice | `GD32F307VC` | 14 | USBFS Device 10 项、USBFS Host 2 项、MDK4 与 MDK5 模板 |
| GigaDevice | `GD32F307VG` | 1 | ENET Telnet 官方例程 |
| GigaDevice | `GD32E230C8` | 1 | 官方 MDK5 模板 |
| GigaDevice | `GD32H759IM` | 1 | FreeRTOS、libmodbus RTU 与串口 DMA |
| GigaDevice | `GD32F470IK` | 1 | 片内 Flash、片内 RAM 执行、SDRAM 重映射和引导分区，4 个目标 |
| GigaDevice | `GD32F407VE` | 1 | SquareLine 导出界面与 LVGL |
| Texas Instruments | `MSP432P401R` | 1 | GPIO LED 代表工程 |
| Texas Instruments | `TM4C1294NCPDT` | 1 | EK-TM4C1294XL Blinky，含两个目标 |
| Nationstech | `N32WB031` | 3 | HID、RF Test、WWDG |
| Nationstech | `N32WB031KEQ6-2` | 1 | Beacon/TOTP 工程 |
| Nationstech | `N32G457QEL7` | 1 | GPIO LedBlink |
| Nationstech | `N32G452VEL7` | 1 | FreeRTOS 与 C++ 任务 |
| Nordic Semiconductor | `nRF52810_xxAA` | 3 | ESB PTX、PCA10040E 的 blank 与 MBR 应用 |
| Nordic Semiconductor | `nRF52811_xxAA` | 3 | ESB PTX、PCA10056E 的 blank 与 MBR 应用 |
| Nordic Semiconductor | `nRF52820_xxAA` | 2 | ESB PTX、PCA10100E 的 blank 应用 |
| Nordic Semiconductor | `nRF52832_xxAA` | 7 | Gazell 动态配对、PCA10040 三种应用、NimBLE 三个工程 |
| Nordic Semiconductor | `nRF52833_xxAA` | 1 | ESB PTX |
| Nordic Semiconductor | `nRF52840_xxAA` | 4 | Gazell 动态配对、PCA10056 的 blank、MBR 与 PCA10059 的 MBR 应用 |
| Puya | `PY32F002Bx5` | 1 | USART Idle 中断 |
| Puya | `PY32F030x8` | 1 | STK GPIO Toggle |
| Puya | `PY32MD320x8` | 2 | LL 模板和六步 BLDC |
| STMicroelectronics | `STM32F303RE` | 1 | STM32F303RE-Nucleo · GPIO_IOToggle |
| STMicroelectronics | `STM32F334C8` | 1 | STM32F3348-Discovery · GPIO_IOToggle |
| STMicroelectronics | `STM32F334R8` | 1 | STM32F334R8-Nucleo · GPIO_IOToggle |
| STMicroelectronics | `STM32H503RBTx` | 1 | NUCLEO-H503RB · GPIO_IOToggle |
| STMicroelectronics | `STM32H563ZITx` | 1 | NUCLEO-H563ZI · GPIO_IOToggle |
| STMicroelectronics | `STM32H743IITx` | 1 | FreeRTOS、FatFs、lwIP 与 SDMMC |
| STMicroelectronics | `STM32H743ZITx` | 1 | NUCLEO-H743ZI · GPIO_Demo |
| STMicroelectronics | `STM32H745XIHx:CM4` | 1 | NUCLEO-H745ZI-Q · GPIO_Demo · CM4 |
| STMicroelectronics | `STM32H745ZITx:CM7` | 1 | NUCLEO-H745ZI-Q · GPIO_Demo · CM7 |
| STMicroelectronics | `STM32U031R8Tx` | 1 | NUCLEO-U031R8 · GPIO_IOToggle |
| STMicroelectronics | `STM32U083RCTx` | 1 | NUCLEO-U083RC · GPIO_IOToggle |
| STMicroelectronics | `STM32U545RETx` | 1 | NUCLEO-U545RE-Q · GPIO_IOToggle |
| STMicroelectronics | `STM32U575ZITx` | 1 | NUCLEO-U575ZI-Q · GPIO_IOToggle |
| STMicroelectronics | `STM32F100ZE` | 1 | 标准外设库模板 |
| STMicroelectronics | `STM32F103C8` | 2 | PWM LED 工程、分拣机执行端 |
| STMicroelectronics | `STM32F103CB` | 2 | 工业记录仪引导程序及主应用 |
| STMicroelectronics | `STM32F103RB` | 1 | Nucleo GPIO IOToggle |
| STMicroelectronics | `STM32F103ZE` | 3 | USART 工程、示波器、以太网文件传输与外部 SRAM |
| STMicroelectronics | `STM32F401VCTx` | 1 | SPI Receiver |
| STMicroelectronics | `STM32F401VE` | 1 | RTE 环境检测工程 |
| STMicroelectronics | `STM32F407VETx` | 1 | Modbus RTU 与 TCP 网关 |
| STMicroelectronics | `STM32F407VGTx` | 1 | SPI Transmitter |
| STMicroelectronics | `STM32F407ZETx` | 1 | 分拣机网关 |
| STMicroelectronics | `STM32F407ZGTx` | 2 | Photon 网络与电机控制、溶氧仪 |
| STMicroelectronics | `STM32F407ZG` | 1 | NTP 服务与外部 SRAM |
| STMicroelectronics | `STM32L475VETx` | 1 | FreeRTOS 采集、显示与 WICED 组件编译 |
| WCH | `CH32F203C8` | 11 | GPIO、USB、SDIO、CAN、IAP、SPI |
| WCH | `CH32F203RC` | 15 | USB、FSMC、DVP、IAP |
| WCH | `CH32F207VC` | 18 | FreeRTOS、RT-Thread、FinSH、USB |
| HDSC | `HC32L136K8TA` | 1 | FreeRTOS 9.0.0、系统时钟 |
| HDSC | `HC32L196PCTA` | 1 | FreeRTOS 11.1.0、中断转发与 OLED |
| HDSC | `HC32F460PETB` | 2 | EmptyMain、FreeRTOS LED 任务 |
| HDSC | `HC32F460JEUA` | 1 | FreeRTOS、LCD 与命令表 |
| HDSC | `HC32F072KATA` | 1 | FreeRTOS 与 LED 任务 |
| MindMotion | `MM32F103RBT` | 1 | GPIO LED |
| MindMotion | `MM32F103RCT` | 1 | FreeRTOS、串口与 LED 任务 |
| MindMotion | `MM32F031C8T` | 2 | IOToggle、定制 FreeRTOS 时基 |
| Holtek | `HT32F52352` | 1 | ESK32-30501 LED Blinky |
| Geehy | `APM32F030R8` | 1 | F030 MINI Blinky |
| Geehy | `APM32F407IG` | 1 | F407 MINI Blinky |
| Geehy | `APM32F103CB` | 1 | Qi 无线充电与解调 |
| Nuvoton | `M2351KIAAE` | 1 | GPIO_INT |
| Nuvoton | `M471R1E6AE` | 2 | GPIO_INT、模板 |
| Nuvoton | `M55M1H2LJAE` | 39 | GPIO_INT、模板、FreeRTOS、lwIP、FatFs、音视频、USB、EBI、SPIM |
| Nuvoton | `M032SE3AE` | 2 | Template、GPIO_INT |
| Infineon | `XMC1100-Q024x0064` | 1 | XMC 2Go Blinky |
| NXP | `LPC1768` | 3 | TestProject、BlinkLED、FreeRTOS 7.2.0 任务切换 |
| Microchip | `ATSAME70Q21` | 1 | getting-started 的 flash 目标 |

同一版本的原始 Keil 工程文件只计一次。GD32F30x 的两个模板各含三种器件，STM32H745 双核工程、
AT32F415 双型号工程及 AT32F402 与 F405 共用的 1 个 FreeRTOS 和 2 个 IAP 工程各含两种器件，
因此器件表共 479 项，对应 470 个独立工程。
同一器件的多个目标在器件行内去重。器件名省略前导连字符，`GD32F47 0IK` 去除空格。
`STM32F407ZG` 与 `STM32F407ZGTx` 保留原始命名差异，规格数不能用于推算物理芯片种类。

## AT32F415 官方例程

验证根目录：

```text
AT32F415_Firmware_Library_V2.1.8/project/at_start_f415/examples
```

该目录下全部 118 个 `mdk_v5/*.uvprojx` 工程完成转换、编译和链接。
2026-11-08 重复验证覆盖其中全部 119 个目标，USART IRDA 工程包含两个目标。
分类统计按独立工程文件计算：

| 分类 | 工程数 | 分类 | 工程数 |
| --- | ---: | --- | ---: |
| ADC | 6 | CAN | 3 |
| CMP | 3 | Cortex-M4 | 3 |
| CRC | 1 | CRM | 3 |
| Debug | 1 | DMA | 2 |
| ERTC | 6 | EXINT | 2 |
| Flash | 2 | GPIO | 3 |
| I2C | 5 | I2S | 3 |
| PWC | 7 | SDIO | 3 |
| SPI | 8 | TMR | 25 |
| USART | 13 | USB Device | 13 |
| USB Host | 3 | WDT | 2 |
| WWDT | 1 | 合计 | 118 |

同一 SDK 另有 12 个 utility 工程和 2 个模板通过完整构建，来源及首次失败和修复记录见文末。

## 其他通过工程

以下路径省略本机盘符和 SDK 上级目录，仅保留用于定位样本的关键部分。

| 器件 | 工程路径 |
| --- | --- |
| `AT32F421K8T7` | `AT32/at32_foc/project/MDK_V5/project_file.uvprojx` |
| `AT32F415CBT7` | `AT32_ESC/mdk_v5/eeprom.uvprojx` |
| `AT32F435RGT7` | `AT32F435RGT7_SDIO/MDK-ARM_F435/proj.uvprojx` |
| `AT32F435RGT7` | `E-Track/MDK-ARM_F435/proj.uvprojx` |
| `MSP432P401R` | `MSP432_Quick_entry-master/02_RNA_LED/keil/empty.uvprojx` |
| `N32WB031` | `N32WB_HID/MDK-ARM/touch_screen.uvprojx` |
| `N32WB031` | `N32WB03x_SDK_V2.0.0/projects/n32wb03x_EVAL/prod_test/RF_Test/MDK-ARM/RF_Test.uvprojx` |
| `N32WB031` | `N32WB03x_SDK_V2.0.0/projects/n32wb03x_EVAL/peripheral/WWDG/WWDG_Reset/MDK-ARM/WWDG_Reset.uvprojx` |
| `N32WB031KEQ6-2` | `N32_TOTP/MDK-ARM/beacon.uvprojx` |
| `nRF52810_xxAA` | `nRF5_SDK_17.1.0/examples/proprietary_rf/esb_ptx/pca10040e/blank/arm5_no_packs/esb_ptx_pca10040e.uvprojx` |
| `nRF52811_xxAA` | `nRF5_SDK_17.1.0/examples/proprietary_rf/esb_ptx/pca10056e/blank/arm5_no_packs/esb_ptx_pca10056e.uvprojx` |
| `nRF52820_xxAA` | `nRF5_SDK_17.1.0/examples/proprietary_rf/esb_ptx/pca10100e/blank/arm5_no_packs/esb_ptx_pca10100e.uvprojx` |
| `nRF52832_xxAA` | `nRF5_SDK_17.1.0/examples/proprietary_rf/gzll/gzp_dynamic_pairing/host/pca10040/blank/arm5_no_packs/gzll_dynamic_pairig_host_pca10040.uvprojx` |
| `nRF52833_xxAA` | `nRF5_SDK_17.1.0/examples/proprietary_rf/esb_ptx/pca10100/blank/arm5_no_packs/esb_ptx_pca10100.uvprojx` |
| `nRF52840_xxAA` | `nRF5_SDK_17.1.0/examples/proprietary_rf/gzll/gzp_dynamic_pairing/host/pca10056/blank/arm5_no_packs/gzll_dynamic_pairig_host_pca10056.uvprojx` |
| `PY32F002Bx5` | `ebf_py32f002b/2-配套程序/USART/USART_IDLE_IT/MDK-Project/Project.uvprojx` |
| `PY32MD320x8` | `PY32MD320_Firmware_V0.0.5/Templates/PY32MD320xx_Templates_LL/MDK-ARM/Project.uvprojx` |
| `PY32MD320x8` | `PY32MD320_MC_BLC_SDK_V1.0/MDK-ARM/SixStepBLDC.uvprojx` |
| `STM32F100ZE` | `STM32F10x_StdPeriph_Lib_V3.6.0/Project/STM32F10x_StdPeriph_Template/MDK-ARM/Project.uvproj` |
| `STM32F103C8` | `STM32Project/6-3 PWM驱动LED呼吸灯/Project.uvprojx` |
| `STM32F103ZE` | `13-USART串口通信实验/Template.uvprojx` |
| `STM32F401VCTx` | `SPI_test_stm32f407/spi_receiver/MDK-ARM/spi_receiver.uvprojx` |
| `STM32F401VE` | `Home_Environment_Detection/工程/Keil工程/project.uvprojx` |
| `STM32F407VGTx` | `SPI_test_stm32f407/spi_transmitter/MDK-ARM/spi_transmitter.uvprojx` |

## 2026-11-08 算法优化后的重复验证

以下两个既有工程使用优化后的 `keil_to_cmake.py` 从原始 Keil 工程重新生成 CMake，
完成配置、全部源文件编译、最终链接以及 ELF、HEX、BIN 导出。
原始工程与生成后的工程源码均未经过手工修改。

验证环境：Windows、Python 3.13.12、CMake 4.3.1、MinGW Makefiles、
GNU Arm Embedded Toolchain 13.3.1。

| 器件 | 工程来源 | TargetName | ELF 文件 |
| --- | --- | --- | --- |
| `N32WB031` | `N32WB_HID/MDK-ARM/touch_screen.uvprojx` | `N32WB03x` | `beacon.elf` |
| `AT32F435RGT7` | `AT32F435RGT7_SDIO/MDK-ARM_F435/proj.uvprojx` | `X-Track` | `X-Track.elf` |

该轮重复验证计入原有记录，当时独立工程为 143 项，器件规格为 21 项，
AT32F415 官方 examples 仍为 118 项，其他代表工程和 utility 工程仍为 25 项。
器件表中的工程数量和例程分类统计保持原值。

本机证据保存在 `.cache/perf-20261108/`。两个工程分别使用
`n32-optimized/output/build-mingw` 和 `f435-optimized/output/build-mingw`。
AT32F435 首次完整构建生成全部产物，但验证器记录了超时；随后再次构建返回 0，
并通过 `arm-none-eabi-size` 检查。首次日志与再次检查日志均保留。

同日第二轮源码摘要与文件解析缓存优化后，两个工程再次从原始 Keil 输入生成 CMake，
并使用全新目录完成全部编译、链接和 ELF、HEX、BIN 导出，配置及构建命令均返回 0。
第二轮目录分别为 `n32-round2-1/output/build-mingw` 和
`f435-round2-1/output/build-mingw`，详细结果为 `round2-builds.json`。
构建前后的 82 个和 386 个输入及生成文件 SHA-256 校验值分别保持一致。
本轮仍属于上述两个工程的重复验证，工程总数、器件总数及分类数量保持原值。

转换耗时和生成内容一致性结果见 [转换性能记录](conversion_performance.md)。

## 2026-11-08 AT32F415 SDK 首次全量测试

SDK 为官方 `AT32F415_Firmware_Library_V2.1.8`，发布说明日期为 2025-11-24。
本机输入目录为 `D:\singlechip\AT32\f415\AT32F415_Firmware_Library_V2.1.8`。
全部工程的器件字段为 `-AT32F415RCT7`，统计时规范化为 `AT32F415RCT7`。

验证环境：Windows、Python 3.13.12、CMake 4.3.1、MinGW Makefiles、GNU Make 4.4.1、
Arm GNU Toolchain 13.3.Rel1，GCC 版本为 13.3.1 20240614。
生成工程引用本机 CMSIS 5.6.0，部分目标同时引用 ArteryTek AT32F415 DFP 2.1.8。
每个目标从原始 Keil 文件生成 CMake，并在全新目录执行 Debug 配置和完整构建。
测试关闭编译缓存，同时运行两个工程，每个工程使用两个编译进程。

| 分类 | 工程数 | 通过工程数 | 目标数 | 通过目标数 | 失败目标数 |
| --- | ---: | ---: | ---: | ---: | ---: |
| examples | 118 | 118 | 119 | 119 | 0 |
| templates | 2 | 2 | 2 | 2 | 0 |
| utilities | 12 | 10 | 13 | 10 | 3 |
| 合计 | 132 | 130 | 134 | 131 | 3 |

全部 134 个目标完成转换和 CMake 配置。131 个通过目标均完成全部源文件编译、最终链接，
生成非空 ELF、HEX、BIN；ELF 的 ARM 类型检查和 `arm-none-eabi-size` 检查均通过。
本次 SDK 通过工程由原有 119 项增加至 130 项，新增 11 项；重复构建和同一工程中的多个目标分别去重。
全清单由 143 项增加至 154 项，器件规格保持 21 项，examples 分类统计保持 118 项。

通过的模板和 utility 工程如下，文件名均相对于本节 SDK 输入目录：

| 分类 | 工程文件 |
| --- | --- |
| MDK4 模板 | `project/at_start_f415/templates/mdk_v4/template.uvproj` |
| MDK5 模板 | `project/at_start_f415/templates/mdk_v5/template.uvprojx` |
| Boot Memory 读写 | `utilities/at32f415_boot_memory_ap_demo/read_write_boot_memory/mdk_v5/read_write_boot_memory.uvprojx` |
| Boot Memory 执行 | `utilities/at32f415_boot_memory_ap_demo/run_in_boot_memory/mdk_v5/run_in_boot_memory.uvprojx` |
| 随机数 | `utilities/at32f415_gen_random_number_demo/mdk_v5/gen_ramdom_number.uvprojx` |
| SLIB L0 | `utilities/at32f415_slib_demo/project_l0/mdk_v5/project_l0.uvprojx` |
| USART IAP LED3 | `utilities/at32f415_usart_iap_demo/source_code/app_led3_toggle/mdk_v5/app_led3_toggle.uvprojx` |
| USART IAP LED4 | `utilities/at32f415_usart_iap_demo/source_code/app_led4_toggle/mdk_v5/app_led4_toggle.uvprojx` |
| USART IAP Bootloader | `utilities/at32f415_usart_iap_demo/source_code/bootloader/mdk_v5/bootloader.uvprojx` |
| USB IAP LED3 | `utilities/at32f415_usb_iap_demo/source_code/app_led3_toggle/mdk_v5/app_led3_toggle.uvprojx` |
| USB IAP LED4 | `utilities/at32f415_usb_iap_demo/source_code/app_led4_toggle/mdk_v5/app_led4_toggle.uvprojx` |
| USB IAP Bootloader | `utilities/at32f415_usb_iap_demo/source_code/bootloader/mdk_v5/bootloader.uvprojx` |

### 本次未通过的工程

以下两个工程在首次测试时未计入通过清单，失败日志和构建目录保留在 `.cache/f415-20261108/`。
随后完成转换器修复并通过重新构建，结果见下一节；本节保留首次测试的诊断记录。

| 工程文件 | 失败目标 | 阶段 | 原因 | 构建日志 |
| --- | --- | --- | --- | --- |
| `utilities/at32f415_freertos_demo/mdk_v5/freertos_demo.uvprojx` | `freertos_demo_ac5`、`freertos_demo_ac6` | 编译 | RVDS 专用汇编进入 GCC 编译 | `p123/build.log`、`p124/build.log` |
| `utilities/at32f415_slib_demo/project_l1/mdk_v5/project_l1.uvprojx` | `project_l1` | 链接 | `FIR_lowpass_filter` 未定义 | `p127/build.log` |

FreeRTOS 的 `src/include_port.c` 通过 `__ARMCC_VERSION > 6000000` 选择 GCC 版 `port.c`，
其余情况选择 RVDS 版。GCC 编译时进入 RVDS 分支，触发 `__asm void` 等语法错误；
AC5 目标的头文件目录还包含 RVDS 版 `portmacro.h`。AC6 目标虽选择 GCC 版头文件目录，
仍受 `include_port.c` 中条件判断影响。两个目标均需要转换器处理编译器相关的移植层选择。

SLIB L1 的原始 Keil 工程通过 `FileType=3` 引用 `mdk_v5/fir_filter_symbol.txt`。
该文件采用 ARM Linker SYMDEFS 格式，包含 `0x0803e001 T FIR_lowpass_filter`。
生成后的 GCC 链接命令未包含该符号定义，因而在最终链接时失败。
这一工程依赖 SLIB L0 固件提供的函数地址，后续适配还需核对两个固件的地址关系。

### 耗时和完整性

全批次耗时 1474.511 秒，约 24 分 35 秒，包括转换、配置、完整编译链接、产物检查和完整性校验。
134 个目标的 CMake 生成耗时中位数为 1.989 秒，范围为 0.948 至 4.344 秒。
生成耗时在两个工程同时执行的条件下测得，仅作为本次测试记录。

测试前后 SDK 的 2,804 个文件 SHA-256 校验值保持一致，转换器文件校验值保持一致。
全部 134 个目标生成的 2,417 个输入文件逐项复核通过，校验值保持一致。
原始工程和生成后的工程源码均未经过手工修改。
构建过程中 CMake 在生成目录增加 `compile_commands.json`，该文件作为预期构建产物记录。
早期完整性检查曾把这项新增产物判为失败，调整检查规则后对既有构建结果重新校验，
原始检查记录保存在对应目录的 `initial-integrity-check.json`，转换器和工程源码保持原值。

部分构建日志含 SDK 的宏重复定义、格式化参数类型警告以及 newlib 系统调用占位提示。
本次验证覆盖转换与构建，开发板上的外设行为、FreeRTOS 调度、IAP 和 SLIB 功能仍需硬件测试。

完整目标清单见 `.cache/f415-20261108/manifest.json`，逐目标结果和汇总见 `summary.json`，
SDK 完整性结果见 `sdk-integrity.json`。每个 `pNNN` 目录保存转换、配置、构建、产物检查日志，
以及生成文件校验清单和 `result.json`。全部测试输出位于本项目 `.cache/f415-20261108/`。

## 2026-11-08 FreeRTOS 与 SYMDEFS 修复后全量验证

同一 AT32F415 V2.1.8 SDK 使用修复后的转换器，在全新输出目录重新生成和构建全部目标。
原始 SDK 和生成后的工程源码均未经手工修改。工具链、Debug 配置和并发设置与首次测试相同，
编译缓存保持关闭。

| 分类 | 独立工程数 | 构建目标数 | 通过目标数 | 失败目标数 |
| --- | ---: | ---: | ---: | ---: |
| examples | 118 | 119 | 119 | 0 |
| templates | 2 | 2 | 2 | 0 |
| utilities | 12 | 13 | 13 | 0 |
| 合计 | 132 | 134 | 134 | 0 |

全部目标通过转换、CMake 配置、全部源文件编译和最终链接，生成非空 ELF、HEX、BIN。
ELF 的 ARM 类型检查及 `arm-none-eabi-size` 检查均通过。批次耗时 1469.846 秒，约 24 分 30 秒。
相较首次测试新增两个通过工程，全清单从 154 项增加至 156 项，器件规格仍为 21 项。
AT32F415RCT7 工程数从 130 项增加至 132 项，examples 分类数量保持 118 项。

| 新增通过工程 | 目标 | ELF 文件 |
| --- | --- | --- |
| `utilities/at32f415_freertos_demo/mdk_v5/freertos_demo.uvprojx` | `freertos_demo_ac5`、`freertos_demo_ac6` | `freertos_demo_ac5.elf`、`freertos_demo_ac6.elf` |
| `utilities/at32f415_slib_demo/project_l1/mdk_v5/project_l1.uvprojx` | `project_l1` | `project_l1.elf` |

FreeRTOS 转换采用同一 SDK 内配套的 GCC `port.c` 和 `portmacro.h`，同时处理全局及文件级包含目录。
通过 `#include` 包装移植层源码的文件仅在生成副本中替换引用，保留包装文件中的原有代码。
两个 FreeRTOS ELF 均包含 SVC、PendSV、SysTick 和 `xPortStartScheduler` 的实际实现。

SYMDEFS 修复补充 Keil `FileType=3` 文本输入识别，复用已有的 GNU 链接符号片段生成功能。
`FIR_lowpass_filter` 在 L1 ELF 中解析为原符号表指定的 `0x0803e001`，Thumb 地址位保持原值。
ArmClang 输出继续保留原始符号文件作为链接输入。

本次新增 5 项单元测试，全部 143 项测试通过，覆盖移植层成套选择、包装源文件、
文件级编译设置、缺失配套文件、注释处理和双编译器 SYMDEFS 输出。
本机 Python 3.13 的临时目录权限导致首次标准测试启动失败，随后使用项目内测试启动脚本，
使临时目录继承项目权限，完成全部测试；两次日志均保留。

### 当时发现的 SLIB 配套问题

本次修复解决 SLIB L1 的符号导入与链接失败，符号地址遵循原始输入文件。
SDK 的说明要求符号表来自实际烧录的 L0 固件，同时匹配两个工程的工具链及内存布局。
本次 GCC L0 映射表中的 `FIR_lowpass_filter` 位于 `0x08001a4c`，与 L1 导入的
`0x0803e001` 指向的位置尚未匹配。L0、L1 的 SCT 分区、保留 RAM 和配套符号导出仍需适配。
因此，本次统计表示两个工程各自通过构建，不能将当前两个 GCC 固件视为通过联合运行验证的组合。
转换报告中增加固定地址符号需与配套固件地址及 ABI 一致的提示。
上述地址及分区问题在后续配套修复中解决，结果见下一节，首次记录保留用于比较。

### 验证证据

测试前后 SDK 的 2,804 个文件和本轮转换器内容保持一致。
全部目标的 2,420 个生成输入文件经 SHA-256 复核保持一致，构建新增文件仅为各目标的编译数据库。
首次测试通过的 131 个目标，其 BIN 固件与本轮输出逐项比较完全一致。
全部输出位于当前项目内，构建目录中未发现 reparse point，编译临时目录为空。

本机完整记录保存在 `.cache/f415-fix-20261108/`，其中 `manifest.json` 记录目标和工具链，
`summary.json` 记录全部构建结果，`sdk-integrity.json` 记录 SDK 完整性，`audit.json` 记录最终复核。
`p123`、`p124`、`p127` 分别保存此前三个失败目标的本轮完整日志和产物。
单元测试成功日志为 `unit-tests-inherited-acl.log`。
修复前的全部测试证据继续保存在 `.cache/f415-20261108/`。

## 2026-11-08 SLIB 配套布局与调用验证

验证输入仍为官方 AT32F415 V2.1.8 SDK 中的两个原始工程：

| 工程 | Keil 文件 | 构建配置 |
| --- | --- | --- |
| SLIB 算法提供方 L0 | `utilities/at32f415_slib_demo/project_l0/mdk_v5/project_l0.uvprojx` | Debug、Release |
| SLIB 调用方 L1 | `utilities/at32f415_slib_demo/project_l1/mdk_v5/project_l1.uvprojx` | Debug、Release |

本机输入根目录为 `D:\singlechip\AT32\f415\AT32F415_Firmware_Library_V2.1.8`。
验证环境为 Windows、Python 3.13.12、CMake 4.3.1、MinGW Makefiles、GNU Make 4.4.1、
Arm GNU Toolchain 13.3.Rel1，GCC 版本 13.3.1 20240614。
四次构建分别从原始 Keil 输入生成工程，在全新目录完成配置、全部编译和链接，
均生成 ELF、HEX、BIN；原始 SDK 和生成后的工程源码均未经手工修改。

### 修复内容

转换器从原始 SCT 提取并验证以下分区，取代普通工程的整片 Flash 与 RAM 布局：

| 区域 | 起始地址 | 大小 | 使用方 |
| --- | --- | --- | --- |
| 应用 Flash | `0x08000000` | 240 KiB | L0 应用或 L1 应用 |
| SLIB 运行库 | `0x0803C000` | 8 KiB | L0 算法依赖的运行库，L1 保留 |
| SLIB 指令 | `0x0803E000` | 4 KiB | L0 算法指令，L1 保留 |
| SLIB 常量 | `0x0803F000` | 4 KiB | L0 滤波系数，L1 保留 |
| SLIB RAM | `0x20000000` | 4 KiB | 算法状态，由两个工程的启动代码初始化 |
| 应用 RAM | `0x20001000` | 28 KiB | 普通数据、堆和栈 |

L0 的 `FIR_lowpass_filter` 固定在 `0x0803E000`，Thumb 函数指针为 `0x0803E001`，
与 L1 的原始符号约定一致。GNU 链接断言检查函数位置，构建后从实际 ELF 导出
`slib_exports.symdefs` 和 `slib_exports.ld`，并再次校验入口。
生成的链接脚本和符号片段参与增量构建依赖。

受保护的三个 C 文件使用 `-mpure-code -fno-jump-tables -fno-lto`，
指令区带有 ELF pure-code 标记，运行库与滤波常量留在独立的保留分区。
L0 与 L1 的真实复位流程均通过 `.preinit_array` 清零算法专用 RAM。
保护区中的非零初始化数据、未知 SCT 结构、分区重叠、符号地址越界和区域溢出会触发报错。
本次支持范围为该官方例程使用的静态 SCT 结构，ArmClang 仍使用原始 SCT。

### 执行验证

使用项目内安装的 Unicorn 2.1.4 加载实际构建产物：保留 L0 的 SLIB Flash 区域，
加载 L1 的应用区域，将 RAM 预填为非零值，从 L1 的真实 `Reset_Handler` 执行至 `main`。
模拟时仅替代硬件时钟初始化 `SystemInit`，C 运行库初始化和 SLIB RAM 初始化均执行实际固件代码。
随后执行 L1 `main` 中真实的调用指令，进入 L0 的滤波算法。

| 验证项 | Debug | Release |
| --- | --- | --- |
| L0、L1 入口一致 | 通过 | 通过 |
| L1 加载内容保留 SLIB Flash | 通过 | 通过 |
| 实际启动流程清零 SLIB RAM | 通过 | 通过 |
| L1 调用 L0 处理 320 个采样 | 通过 | 通过 |
| 信噪比达到官方 140 dB 标准 | 142.585 dB | 142.585 dB |
| 算法执行时读取受保护指令区 | 0 次 | 0 次 |
| 算法调用会被 L1 覆盖的 L0 应用代码 | 0 次 | 0 次 |

本次修复解决此前的配套地址、分区、依赖和初始化问题。
执行证据为 ARM 指令模拟；物理芯片的 SLIB 保护寄存器、实际烧录和外设行为尚未验收。

### 回归与记录

全部 151 项单元测试通过，其中 8 项覆盖 SLIB 分区解析、符号约定、源码完整性、
ArmClang 隔离，以及真实链接器对初始化数据和区域溢出的拒绝行为。
普通 SYMDEFS 工程保持原有转换行为，调用方 SCT 需包含 SLIB 标识才启用专用分区。
扫描 SDK 全部 134 个目标，仅 L0、L1 启用 SLIB 转换。
ADC、SDIO FatFs 和 FreeRTOS 三个代表目标重新完成完整构建，BIN 与上轮结果逐项一致。
SDK 的 2,804 个文件在配套构建前后校验一致。

本次属于原有工程的重复验证：全清单仍为 156 个工程、21 种器件规格，
AT32F415RCT7 为 132 个工程，其中 examples 118 个、utility 12 个、模板 2 个。
例程分类统计和工程来源保持原值。

最终构建记录为 `.cache/slib-20261108/final-v3/summary.json`，四组产物及日志位于
`final-v3/Debug/p126`、`final-v3/Debug/p127`、`final-v3/Release/p126`、`final-v3/Release/p127`。
两个配置的调用验证分别记录在对应目录的 `emulation.json`。
单元测试日志为 `.cache/slib-20261108/unit-tests-final-v3.log`，普通工程回归记录为 `regression.json`。
模拟器和测试工具仅安装在本项目 `.cache/slib-20261108/`，转换器未新增必装依赖。

## 2026-11-08 GD32 官方 SDK 转换测试

### 来源与范围

SDK 下载自兆易创新官方网站，官方发布页面及压缩包地址如下：

| SDK | 官方发布日期 | 发布页面 | 下载文件 |
| --- | --- | --- | --- |
| GD32F30x V3.0.3 | 2026-04-15 | [GD32F30x Firmware Library](https://www.gd32mcu.com/en/download/7?kw=GD32F30) | [官方 7z 文件](https://www.gd32mcu.com/data/documents/toolSoftware/GD32F30x_Firmware_Library_V3.0.3.7z) |
| GD32E23x V2.5.0 | 2026-02-11 | [GD32E23x Firmware Library](https://www.gd32mcu.com/en/download/7?kw=GD32E23) | [官方 7z 文件](https://www.gd32mcu.com/data/documents/toolSoftware/GD32E23x_Firmware_Library_V2.5.0.7z) |

两个下载文件均包含内层压缩包及官方 `SHA256.txt`，解包前的校验全部一致。
发布页面、内外层压缩包校验值和解包日志保存在 `.cache/gd32-20261108/`。
本机 SDK 根目录分别为：

```text
.cache/gd32-20261108/sdk/f30/content/GD32F30x_Firmware_Library_V3.0.3
.cache/gd32-20261108/sdk/e23/content/GD32E23x_Firmware_Library_V2.5.0
```

F30x 包含 50 个 Keil 工程文件、54 个目标，其中 MDK4 和 MDK5 各 25 个工程。
E23x 包含一个 MDK5 模板工程。多数 GPIO、ADC、DMA、定时器及串口例程仅提供源码，
未附独立 Keil 工程。本轮采用全部原始 MDK5 工程和 F30x 的 MDK4 模板，
共 27 个工程、31 个目标；未把源码例程组装成新的测试工程。

| SDK | 内核 | 测试工程数 | 测试目标数 | 最终通过目标数 |
| --- | --- | ---: | ---: | ---: |
| GD32F30x V3.0.3 | Cortex-M4 | 26 | 30 | 0 |
| GD32E23x V2.5.0 | Cortex-M23 | 1 | 1 | 0 |
| 合计 | | 27 | 31 | 0 |

F30x 覆盖 `GD32F303ZE`、`GD32F303RE`、`GD32F303RK`、`GD32F307VC`、`GD32F307VG`；
E23x 覆盖 `GD32E230C8`。分类为 USBD 11 个目标、USBFS Device 10 个目标、
USBFS Host 2 个目标、ENET Telnet 1 个目标，以及模板 7 个目标。
两个 F30x 模板各含 CL、XD、HD 三个目标，独立工程统计分别计一次。

工程来源为 F30x 的 `Examples/USBD/*/MDK-ARM/*.uvprojx`、
`Examples/USBFS/USB_Device/*/MDK-ARM/*.uvprojx`、
`Examples/USBFS/USB_Host/*/MDK-ARM/*.uvprojx`、
`Examples/ENET/Telnet/MDK-ARM/Project.uvprojx`、
`Template/Keil4_project/Project.uvproj`、`Template/Keil5_project/Project.uvprojx`，
以及 E23x 的 `Template/Keil_project/Project.uvprojx`。
逐工程文件名、TargetName 和器件字段完整记录在本轮 `manifest.json`。

### 测试结果与原因

验证环境为 Windows、Python 3.13.12、CMake 4.3.1、MinGW Makefiles、GNU Make 4.4.1、
Arm GNU Toolchain 13.3.Rel1，GCC 版本为 13.3.1 20240614。
每个目标使用当前 `keil_to_cmake.py` 命令行从原始工程生成 CMake，在全新目录执行 Debug 构建，
关闭编译缓存，同时运行两个工程，每个工程使用两个编译进程。

全部 31 个目标通过转换和 CMake 配置，完成编译并执行最终链接，
均因 GNU 链接脚本引用未定义的 `__gVectors` 而失败，未生成有效 ELF 固件。
当前生成的启动文件使用 `.isr_vector` 段及 `__Vectors` 符号，
所选 GD32 链接脚本要求 `.vectors` 段及 `__gVectors` 符号，两者未成套匹配。

链接脚本选择还存在独立的兼容性问题：

| 目标 | 当前选中的脚本 | 问题 |
| --- | --- | --- |
| 全部 F30x 目标 | `Examples/USBD/msc_cdrom/src/gd32f303xE_flash.ld` | 引入光盘示例的 `0x08004000` 固定数据分区，并将多种器件套用为 512 KiB Flash、64 KiB RAM |
| E23x 模板 GD32E230C8 | `Firmware/CMSIS/GD/GD32E23x/Source/GCC/Ld/gd32e225x8_flash.ld` | 文件标识为 GD32E225，目标器件匹配依据不足；该脚本的 64 KiB Flash、8 KiB RAM 与当前目标容量相同 |

`_guess_gcc_linker_script()` 对目录内候选文件按名称评分选取，当前未确保芯片、
用途和启动符号同时匹配。单独补充 `__gVectors` 仍无法解决上述脚本选取问题，
后续修复应成套检查启动文件、链接脚本、内存规格和专用分区。
本轮仅执行当前转换器兼容性测试与原因分析，转换器代码保持测试前内容。

部分日志同时包含 SDK 宏重复定义、格式化参数及 `wchar_t` 宽度警告，
这些警告与本轮阻断链接的首个错误分别记录。
由于全部目标均未通过最终链接，现有通过清单保持 156 个工程、21 种器件规格，
本轮 GD32 器件和工程均未加入通过统计，物理开发板测试尚未执行。

### 文件完整性与证据

测试前后 F30x 的 3,460 个文件、E23x 的 626 个文件 SHA-256 校验一致。
转换器相关模块的校验值保持一致，31 个目标的生成输入文件保持原值，
构建新增的 `compile_commands.json` 作为预期产物记录。
原始 Keil 工程及生成后的工程源码均未经手工修改。

本轮全部下载、解包、构建、日志和临时文件均位于当前项目 `.cache/gd32-20261108/`。
解包工具来自 7-Zip 官方网站，保存在该目录的 `tools/`，仅用于本轮 SDK 解包。
最终检查未发现输出目录中的 reparse point，编译临时目录无残留文件。

`manifest.json` 记录工程与工具链，`summary.json` 记录 31 个目标的失败结果，
`audit.json` 记录文件完整性检查。`runs/p000` 至 `runs/p030` 保存各目标的
原始转换、配置和构建日志、生成文件及 `result.json`，供后续修复后比较。

## 2026-11-09 GD32 配套修复后验证

同一批原始工程使用修复后的转换器，在 `.cache/gd32-fix-20261108/final/` 的全新目录
完成 Debug 配置、全部编译、最终链接及 ELF、HEX、BIN 导出，31 个目标全部通过。
SDK 版本、下载来源、工程文件、工具链及并发参数与上一节一致，编译缓存继续关闭。

| 分类 | 独立工程数 | 构建目标数 | 通过目标数 |
| --- | ---: | ---: | ---: |
| GD32F30x USBD | 11 | 11 | 11 |
| GD32F30x USBFS Device | 10 | 10 | 10 |
| GD32F30x USBFS Host | 2 | 2 | 2 |
| GD32F30x ENET Telnet | 1 | 1 | 1 |
| GD32F30x MDK4、MDK5 模板 | 2 | 6 | 6 |
| GD32E23x MDK5 模板 | 1 | 1 | 1 |
| 合计 | 27 | 31 | 31 |

新增 `gd32_assets.py` 仅在 GD32 GCC 转换中加载。依据原始启动文件定位同一 SDK 的
GCC 启动文件，逐项核对中断向量；依据器件型号和容量标识选择同目录 `GCC/Ld` 中的
准确脚本文件，不再遍历相邻例程寻找最高评分文件。
原工程实际引用的源码目录含同型号专用脚本时优先采用该脚本。

生成副本保留 Keil 目标的 Flash、RAM、栈和堆设置；GD32F303RK 的 MDK4 模板为
192 KiB RAM，MDK5 模板为 96 KiB RAM，分别遵循原工程配置并记录差异。
USBD 光盘例程保留自身的专用脚本，USBFS 光盘例程依据同一变量的 Arm `at()` 与
GCC `section()` 声明生成固定分区，两个固件的 `Flash_Data` 均位于 `0x08004000`。
固定地址、向量表起点和栈边界由链接断言检查，堆分配沿用已有的有界 `_sbrk` 实现。
缺失配套文件、向量表差异、固定地址冲突、多内存区域和自定义 SCT 明确报错。
ArmClang 生成继续使用原有流程，本轮未修改 SDK 或手工修改生成后的源码。

### ELF 与启动检查

全部 31 个 ELF 的入口、中断向量数量、每项中断地址、初始栈指针、Flash 装载区域及
RAM 使用范围均通过检查；两个光盘例程的固定数据地址检查通过。
GNU `size` 与 `readelf` 检查均成功。

对 `p027` 的 GD32F307VC Cortex-M4 和 `p030` 的 GD32E230C8 Cortex-M23 使用已有的
项目内 Unicorn 模拟器，从真实 ELF 中的复位入口执行至 `main`。
RAM 预填非零值后，实际启动代码完成 `.data` 复制及 `.bss` 清零。
模拟仅替代硬件时钟配置 `SystemInit`，C 运行库初始化执行实际代码。
该结果验证启动代码的配套关系，物理开发板、USB、以太网及芯片外设仍需硬件验证。

### 证据

全部 159 项单元测试通过，新增 8 项覆盖 GD32 配套选择、内存与固定地址保留、
错误输入诊断、原始文件保护，以及 ArmClang 生成隔离。
AT32F415 ADC、FreeRTOS、SLIB L0、SLIB L1 及 N32WB_HID 共 5 个代表目标
重新完成完整构建，BIN 与此前通过的固件逐项一致，记录为 `regression/comparison.json`。

完整目标清单为 `.cache/gd32-fix-20261108/final/manifest.json`，构建汇总为
`final/summary.json`，逐目标日志和固件位于 `final/runs/p000` 至 `final/runs/p030`。
ELF 与启动模拟检查为 `firmware-checks.json`，单元测试日志为 `unit-tests.log`，
原始失败批次继续保留在
`.cache/gd32-20261108/`。
性能测量方法与数据见 [转换性能记录](conversion_performance.md)。

本次新增 27 个通过工程、6 种器件规格；全清单增加至 183 个独立工程、27 种器件规格。
AT32F415 原有工程数量、来源和分类统计保持原值。

## 2026-11-09 SDK 批量工具验证

新增 `tools/run_regression.py` 使用 JSON 清单集中管理 SDK 获取、目标发现、
转换、构建、失败分组和结果复用。操作方式见 [SDK 批量转换验证](batch_validation.md)，
完整工具验收见 [回归基线](regression_baseline.md)。

实际构建沿用 Windows、Python 3.13.12、CMake 4.3.1、MinGW Makefiles、GNU Make 4.4.1
及 GCC 13.3.1 20240614。全部采用 Debug，两个目标并发，每个目标两个编译进程，
关闭编译缓存。

| SDK | 版本 | 独立工程 | 目标 | 通过目标 |
| --- | --- | ---: | ---: | ---: |
| GD32F30x | 3.0.3 | 26 | 30 | 30 |
| GD32E23x | 2.5.0 | 1 | 1 | 1 |
| AT32F415 | 2.1.8 | 4 | 5 | 5 |
| 合计 | | 31 | 36 | 36 |

GD32 的工程及分类与前述配套修复验证相同：USBD 11 项、USBFS Device 10 项、
USBFS Host 2 项、ENET 1 项、模板 3 项，包含 MDK4 和 MDK5 两个 F30x 模板。
AT32 选中 ADC `current_vref_value_check` 一个工程、FreeRTOS 一个工程的 AC5 和 AC6
两个目标、SLIB L0 和 L1 两个工程。器件为 `AT32F415RCT7` 及既有六种 GD32 器件。
本轮没有新增独立工程或器件；本文件器件表及全量 SDK 分类统计保持原数量。

AT32 输入仍来自
`D:/singlechip/AT32/f415/AT32F415_Firmware_Library_V2.1.8`；F30x 输入仍为
`.cache/gd32-20261108/sdk/f30/content/GD32F30x_Firmware_Library_V3.0.3`。
E23x 由批量工具从清单中的同一官方地址下载，经过外层和内层 SHA-256 校验后解包到
`.cache/sdk-cache/sdks/`，准确输入目录记录于本轮 `plan.json`。
各工程相对位置和目标名称完整保存在结果清单。

全部工程由 `keil_to_cmake.py` 从原始 Keil 文件生成，原工程及生成后的源码均未经
手工修改。全部目标通过 CMake 配置、GCC 编译和最终链接，生成 ELF、HEX、BIN，
并通过 `size` 和 ELF 入口、向量、栈及内存范围检查。
AT32 的 2,804 个 SDK 文件、F30x 的 3,458 个 SDK 文件、E23x 的 624 个 SDK 文件
在构建前后保持一致；这里的 SDK 文件数不包含官方外层说明及内层压缩包文件。
外设和保护寄存器的硬件验证仍以之前各节注明的范围为准，本轮未新增开发板测试。

证据保存在 `.cache/batch-20261109/official/`，包括 `plan.json`、`context.json`、
`summary.json`、`integrity.json` 和各次构建目录。
首次尝试中的两个头文件查找失败来自 Windows GCC 展开较深输出目录后的长度限制，
原始失败产物保留；缩短批量缓存和构建目录名称后，36 个目标全部通过。

同一命令再次执行时全部 36 个结果复用，新增构建次数为零；完整构建耗时 712.532 秒，
复用运行耗时 38.547 秒。该比较覆盖输入扫描和文件校验，属于本机单次验收记录。
计时保存在 `.cache/batch-20261109/official-timing.json`，完整性审计为 `audit.json`。
随后补充中断目标自动重试处理，单元测试总数为 187 项，全部通过；
最终版本再次构建 GD32F30x MDK5 模板的三个目标、GD32E23x 模板及 AT32F415 ADC，
共五个目标全部通过，重复运行全部复用。记录在 `final-smoke/`、`smoke-timing.json`
及 `final-audit.json`，详细统计见回归基线。

## 2026-11-09 桌面交互与取消功能验证

通过桌面界面从原始 Keil 工程执行转换和完整构建，验证阶段显示、实时日志、
运行期间设置锁定、编译中取消和重新运行。

| 工程 | 器件 | 验证结果 |
| --- | --- | --- |
| AT32F415 V2.1.8 `project/at_start_f415/examples/gpio/led_toggle/mdk_v5/led_toggle.uvprojx` | AT32F415RCT7 | 编译中取消，重新运行后配置、编译、链接及 ELF 生成通过 |
| GD32E23x V2.5.0 `Template/Keil_project/Project.uvprojx` | GD32E230C8 | 配置、编译、链接及 ELF 生成通过 |

AT32 来源为 `D:\singlechip\AT32\f415\AT32F415_Firmware_Library_V2.1.8`，
GD32 来源为 `.cache/gd32-20261108/sdk/e23/content/GD32E23x_Firmware_Library_V2.5.0`。
原始 SDK 文件及构建期间生成源码的 SHA-256 校验通过，未手工修改工程或源码。
两项均为既有通过工程的重复验证，独立工程仍为 183 项，器件规格仍为 27 项；
器件表工程数量与批量例程分类统计保持原值。

验证环境为 Windows、CMake 4.3.1、MinGW Makefiles、GNU Make 4.4.1、
Arm GNU Toolchain 13.3.Rel1 的 GCC 13.3.1 20240614。
本轮将已有原生 `make.exe` 复制为项目内的 `mingw32-make.exe` 以供 CMake 自动发现。
取消后的 AT32 完整运行耗时 10.386 秒，GD32 完整运行耗时 21.540 秒；
时间包含 GUI 发起转换和构建，不代表单独的转换耗时。

首次 Ninja 运行在本机环境停滞，深层 GD32 SDK 缓存出现 Windows GCC 头文件
查找失败；相应测试产物保留，最终使用上述较短的既有 SDK 副本及 Make 完成验收。
证据位于 `.cache/ui-interaction-20261109/exercise.json`，成功构建分别位于
`at32f415-verified/` 和 `gd32e230-verified/`。未新增开发板硬件验证。

## 维护规则

新增记录必须来源于真实构建结果。仅完成 XML 解析、CMake 文件生成或单个源文件编译的工程不能加入本清单。新增芯片或工程时，应同步记录器件名称、工程路径、工具链版本和最终固件类型。

## 2027-01-01 Linux 重复验证

在 Debian 12 上，用 CMake 3.25.1、Ninja 1.11.1、GNU Arm GCC 12.2.1 重新验证
GD32E23x V2.5.0 的 `Template/Keil_project/Project.uvprojx`。原始输入经清单校验，
自动生成 CMake、编译、链接及 ELF、HEX、BIN 检查全部通过。
此项属于已有 GD32E230C8 工程。总数仍为 183 个独立工程、27 种器件规格，各分类和器件行计数保持原值。
合成样本 Pulse 不计入真实工程。未执行开发板验证。

## 2027-01-02 Linux 桌面核心重复验证

在 Debian 12 上使用 CMake 3.25.1、Ninja 1.11.1 和 GNU Arm GCC 12.2.1，
从 `tools/sdk_catalog.json` 中的 GD32F30x V3.0.3 与 GD32E23x V2.5.0 官方归档重新验证。
输入为前文列出的 GD32F30x `Examples`、`Template/Keil4_project`、
`Template/Keil5_project` 和 GD32E23x `Template/Keil_project`，共 27 个原始工程、31 个目标。

首次 Linux 批量构建中，23 个 USB 示例缺少 `core_cm4.h`。修复转换器对工程所引用
CMSIS 目录的识别后，批量工具与桌面 Go 程序调用独立打包的生成器分别从原始输入构建，
两轮各有 31 个目标完成配置、编译、链接和 ELF、HEX、BIN 检查。批量工具另执行 ELF
内存区域与向量表检查。原工程和生成源码均未手工修改，未验证实际开发板。

本轮覆盖 6 种已有器件。独立工程仍为 183 项，器件规格仍为 27 项，器件表和分类统计保持原值。
执行命令见 [参与开发](../CONTRIBUTING.md)，结果文件为 `summary.json` 与 `desktop-results.json`。

## 2027-01-02 十六家厂商原始工程验证

使用 Debian 12 x86-64、Python 3.11.2、CMake 3.25.1、Ninja 1.11.1 和 GNU Arm GCC 12.2.1。
从原始 Keil 文件分别通过批量工具与桌面 Go 核心调用生成器。无手工修改工程或生成源码。
两个入口均完成 55 个目标的生成、CMake 配置、全部编译、链接及 ELF、HEX、BIN 产物检查。
批量工具还逐项核对 ELF 入口、可加载段、内存范围、向量和栈，55 项均为 `verified`。

| 样本分类 | 工程 | 目标 | 新增工程 | 新增器件规格 |
| --- | ---: | ---: | ---: | ---: |
| GD32F30x 3.0.3、GD32E23x 2.5.0 复测 | 27 | 31 | 0 | 0 |
| AT32F415 2.1.9 的 3 个 GPIO 工程和 1 个模板 | 4 | 4 | 4 | 0 |
| CH32F20x GPIO Toggle | 1 | 1 | 1 | 1 |
| 8 个器件包的板级例程与模板 | 8 | 9 | 8 | 8 |
| 另外 7 个公开源码库的工程 | 10 | 10 | 10 | 6 |
| 合计 | 50 | 55 | 23 | 15 |

累计从 183 个独立工程、27 种器件规格增加至 206 个工程、42 种规格。
AT32F415 SDK 版本取自固件库版本宏，工程 PackID 仍标记为 2.1.8。按不同 SDK 版本分别计数。
TM4C 的 Flash 和 RAM 是同一文件的两个目标。两种入口的重复构建只计一次。
另有 50 个[最小工程](regression_baseline.md)用于测试缺省参数，单独统计。

### 工程与资料

GD32 的项目目录和目标与 2026 年 11 月 9 日的修复记录相同。下表列出其余工程的相对位置。
适用的文件和目标筛选见[固定 SDK 清单](../tools/sdk_catalog.json)及[本地扩展清单](../tools/device_projects.json)。

| 来源 | 器件 | 原始工程 | 通过目标 |
| --- | --- | --- | --- |
| [ArteryTek/AT32F415_Firmware_Library `169f2de8932d`](https://github.com/ArteryTek/AT32F415_Firmware_Library/tree/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1) | `AT32F415RCT7` | `project/at_start_f415/examples/gpio/io_toggle/mdk_v5/io_toggle.uvprojx` | `io_toggle` |
| [ArteryTek/AT32F415_Firmware_Library `169f2de8932d`](https://github.com/ArteryTek/AT32F415_Firmware_Library/tree/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1) | `AT32F415RCT7` | `project/at_start_f415/examples/gpio/led_toggle/mdk_v5/led_toggle.uvprojx` | `led_toggle` |
| [ArteryTek/AT32F415_Firmware_Library `169f2de8932d`](https://github.com/ArteryTek/AT32F415_Firmware_Library/tree/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1) | `AT32F415RCT7` | `project/at_start_f415/examples/gpio/swjtag_remap/mdk_v5/swjtag_remap.uvprojx` | `swjtag_remap` |
| [ArteryTek/AT32F415_Firmware_Library `169f2de8932d`](https://github.com/ArteryTek/AT32F415_Firmware_Library/tree/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1) | `AT32F415RCT7` | `project/at_start_f415/templates/mdk_v5/template.uvprojx` | `template` |
| [openwch/ch32f20x `d54bae0574c2`](https://github.com/openwch/ch32f20x/tree/d54bae0574c23504c31c40f036718d4320962950) | `CH32F203C8` | `EVT/EXAM/GPIO/GPIO_Toggle/CH32F20x.uvprojx` | `CH32F20x` |
| [HDSC.HC32F460.1.0.11](https://www.keil.com/pack/HDSC.HC32F460.1.0.11.pack) | `HC32F460PETB` | `Examples/EmptyMain/ARM/EmptyMain.uvprojx` | `Target 1` |
| [MindMotion.MM32F103x8xB_DFP.1.4.8](https://www.keil.com/pack/MindMotion.MM32F103x8xB_DFP.1.4.8.pack) | `MM32F103RBT` | `Boards/MBF103R_Boardreg/RegSample/GPIO_LED/KEILPRJ/BLINK.uvprojx` | `MM32Series` |
| [MindMotion.MM32F031_DFP.1.4.3](https://www.keil.com/pack/MindMotion.MM32F031_DFP.1.4.3.pack) | `MM32F031C8T` | `Boards/MBF031_Boardreg/RegSample/GPIO_LED/KEIL_PRJ/IOToggle.uvprojx` | `project` |
| [Holtek.HT32_DFP.1.0.82](https://www.keil.com/pack/Holtek.HT32_DFP.1.0.82.pack) | `HT32F52352` | `ARM/Boards/Holtek/ESK32-30501_HT32F52352/LED_Blinky/MDK_ARMv5/Project.uvprojx` | `HT32` |
| [Keil.TM4C_DFP.1.1.0](https://www.keil.com/pack/Keil.TM4C_DFP.1.1.0.pack) | `TM4C1294NCPDT` | `Boards/TI/EK-TM4C1294XL/Blinky/Blinky.uvprojx` | `TM4C129 Flash`、`TM4C129 RAM` |
| [Geehy.APM32F0xx_DFP.1.1.5](https://www.keil.com/pack/Geehy.APM32F0xx_DFP.1.1.5.pack) | `APM32F030R8` | `Boards/Geehy/APM32F030MINI/Blinky/APM32F030MINI-Blinky.uvprojx` | `APM32F030MINI` |
| [Geehy.APM32F4xx_DFP.1.0.12](https://www.keil.com/pack/Geehy.APM32F4xx_DFP.1.0.12.pack) | `APM32F407IG` | `Boards/Geehy/APM32F407MINI/Blinky/APM32F407MINI-Blinky.uvprojx` | `APM32F407MINI` |
| [OpenNuvoton/M031BSP `ccc1db445193`](https://github.com/OpenNuvoton/M031BSP/tree/ccc1db4451934a53a210043de1461e5fdaae91af) | `M032SE3AE` | `SampleCode/StdDriver/GPIO_INT/KEIL/GPIO_INT.uvprojx` | `GPIO_INT` |
| [OpenNuvoton/M031BSP `ccc1db445193`](https://github.com/OpenNuvoton/M031BSP/tree/ccc1db4451934a53a210043de1461e5fdaae91af) | `M032SE3AE` | `SampleCode/Template/Keil/Template.uvprojx` | `Template` |
| [OpenPuya/PY32F0xx_Firmware `ae83041d2ed8`](https://github.com/OpenPuya/PY32F0xx_Firmware/tree/ae83041d2ed88a0eace4fb4ab522a41c83882a92) | `PY32F030x8` | `Projects/PY32F030-STK/Example/GPIO/GPIO_Toggle/MDK-ARM/Project.uvprojx` | `Project` |
| [STMicroelectronics/STM32CubeF1 `00d2a981b489`](https://github.com/STMicroelectronics/STM32CubeF1/tree/00d2a981b48948ac03d3fc7cd4940eeb5414cc5a) | `STM32F103RB` | `Projects/STM32F103RB-Nucleo/Examples/GPIO/GPIO_IOToggle/MDK-ARM/Project.uvprojx` | `STM32F103RB_Nucleo` |
| [greenlsi/nrf5-sdk `bd4841e2e9b4`](https://github.com/greenlsi/nrf5-sdk/tree/bd4841e2e9b459b1ac45781807db5cedad2ce633) | `nRF52832_xxAA` | `examples/peripheral/blinky/pca10040/blank/arm5_no_packs/blinky_pca10040.uvprojx` | `nrf52832_xxaa` |
| [greenlsi/nrf5-sdk `bd4841e2e9b4`](https://github.com/greenlsi/nrf5-sdk/tree/bd4841e2e9b459b1ac45781807db5cedad2ce633) | `nRF52840_xxAA` | `examples/peripheral/blinky/pca10056/blank/arm5_no_packs/blinky_pca10056.uvprojx` | `nrf52840_xxaa` |
| [axfnull/N32G45x_CodeLib `69597af15f99`](https://github.com/axfnull/N32G45x_CodeLib/tree/69597af15f9970fcc0c4e4a1342c8632431391e4) | `N32G457QEL7` | `projects/n32g45x_EVAL/examples/GPIO/LedBlink/MDK-ARM/LedBlink.uvprojx` | `N32G45x` |
| [Infineon.XMC1000_DFP.2.12.0](https://www.keil.com/pack/Infineon.XMC1000_DFP.2.12.0.pack) | `XMC1100-Q024x0064` | `Boards/Infineon/XMC_2Go/Blinky/ARM/Blinky.uvprojx` | `KIT_XMC_2GO_XMC1100` |
| [mrk7711/LPC1768-KeilCodes `892976ecba89`](https://github.com/mrk7711/LPC1768-KeilCodes/tree/892976ecba898fd23f8a2056de2913362865afd0) | `LPC1768` | `1.TestProject/prj/arm/TestProject.uvprojx` | `Target 1` |
| [mrk7711/LPC1768-KeilCodes `892976ecba89`](https://github.com/mrk7711/LPC1768-KeilCodes/tree/892976ecba898fd23f8a2056de2913362865afd0) | `LPC1768` | `2.BlinkLED/prj/arm/FirstGPIO_Blink.uvprojx` | `Target 1` |
| [qiupq/keil-E70_201710 `9a1bef9d2c4a`](https://github.com/qiupq/keil-E70_201710/tree/9a1bef9d2c4a3cc667bdbc9857aeb71c1bc229d7) | `ATSAME70Q21` | `examples/getting-started/build/mdk/getting-started.uvprojx` | `flash` |

STM32CubeF1 的三个依赖使用相同提交指定的子模块版本。

* `Drivers/BSP/STM32F1xx_Nucleo` 使用 [STMicroelectronics/stm32f1xx-nucleo-bsp `7cf1eeded2cf`](https://github.com/STMicroelectronics/stm32f1xx-nucleo-bsp/tree/7cf1eeded2cf3c8c441b685bb60f696544ba285a)。
* `Drivers/CMSIS/Device/ST/STM32F1xx` 使用 [STMicroelectronics/cmsis-device-f1 `c8e9a4a4f16b`](https://github.com/STMicroelectronics/cmsis-device-f1/tree/c8e9a4a4f16b6d2cb2a2083cbe5161025280fb22)。
* `Drivers/STM32F1xx_HAL_Driver` 使用 [STMicroelectronics/stm32f1xx-hal-driver `a56ee24aeeff`](https://github.com/STMicroelectronics/stm32f1xx-hal-driver/tree/a56ee24aeeff053494f33c4e8fc9598cf569f0d0)。

Nordic 和国民技术例程取自公开 SDK 镜像。LPC1768 和 SAME70 使用公开第三方工程。表中器件包版本表示例程来源，工程引用的组件版本可能更早。
本次设置 `CMSIS_PACK_ROOT`，使用 ARM.CMSIS 3.20.4、4.3.0、4.5.0、5.3.0、5.6.0、5.7.0、5.8.0 等版本。
HT32 和 APM32 工程另用 Holtek.HT32_DFP 1.0.18、Geehy.APM32F0xx_DFP 1.1.0、Geehy.APM32F4xx_DFP 1.0.8。
TM4C 另用 Keil.TM4C_DFP 1.0.0，LPC1768 使用 Keil.LPC1700_DFP 2.4.0，XMC1100 的 Board_LED 接口使用 Keil.MDK-Middleware 7.11.1。

### 验证边界

1. 原始 SDK、器件包及构建产物只保留在本机。验证记录在 `.cache/presets/all` 和 `.cache/presets/extended` 各自的 `plan.json`、`summary.json`、`desktop-results.json` 与 `runs` 目录。
2. SAME70 只验证内部 Flash 目标。SRAM、QSPI、TCM 和外部 SDRAM 初始化另需检查。nRF52 样本使用 blank 目标，未验证 SoftDevice。TM4C 目标名称沿用工程，尚未验证从 RAM 启动。
3. XMC1100 检查专用中断跳转代码和 `.no_init` 中的 4 字节系统时钟变量。LPC1768 例程存在宽字符 ABI 链接警告，其中 TestProject 的 SDK 代码还有循环越界警告。启动校验字和开发板运行需另行验证。
4. 本轮只验证构建与固件结构。烧录、上电启动、中断响应、外设、调试探针和 ArmClang 未在本轮测试。

## 2027-01-02 扩展工程验证

在 Debian 12 x86-64 上使用 Python 3.11.2、CMake 3.25.1、Ninja 1.11.1、
GNU Arm GCC 12.2.1、Go 1.25.14 和 Node.js 24.24.0。
本轮覆盖 16 家厂商、47 种器件规格。使用批量命令行、桌面 Go 核心和 Linux
独立打包的生成器分别读取原始 Keil 工程。每轮 104 个目标均完成 CMake 配置、源文件编译、
链接和 ELF、HEX、BIN 产物检查。命令行及独立打包的生成器产物另经 ELF
入口、向量、初始栈、装载段与内存边界检查，均为 `verified`。全程未手工修改原始工程或生成源码。

| 分类 | 原始工程 | 构建目标 | 新增工程 | 新增器件规格 |
| --- | ---: | ---: | ---: | ---: |
| 前次十六家厂商样本复测 | 50 | 55 | 0 | 0 |
| 雅特力 F402、F405、F423、L021、WB415，18 个 GPIO 工程及 5 个模板 | 23 | 23 | 23 | 5 |
| STM32Cube 的 F3、H5、H7、U0、U5，GPIO 示例 | 11 | 12 | 11 | 12 |
| 新唐 M2351、M471、M55M1，3 个 GPIO 中断例程及 2 个模板 | 5 | 5 | 5 | 3 |
| Nordic Blinky 新增 3 个 blank、5 个 MBR、1 个 S132 应用 | 9 | 9 | 9 | 0 |
| 合计 | 98 | 104 | 48 | 20 |

独立工程累计由 206 个增加至 254 个，器件规格由 42 种增加至 62 种。
`NUCLEO-H745ZI-Q` 的 CM4 和 CM7 使用同一工程文件，工程内填写的 Device 有别，按原始字段记录。
nRF5 SDK 的 6 个 `flash_*` 目标只烧录预编译 HEX，未作为应用固件计数。

### 新增原始工程与构建目标

之前的 50 个工程见[同日首轮清单](#2027-01-02-十六家厂商原始工程验证)。
下表中的标识对应[固定版本目录](../tools/sdk_catalog.json)或[本地扩展目录](../tools/device_projects.json)。
新增工程按原始文件的相对位置列出，双核目标分别列出。

| 标识 | 工程中的器件 | 原始文件 | 构建目标 |
| --- | --- | --- | --- |
| `at32f402-405` | `AT32F402RCT7` | `project/at_start_f402/examples/gpio/io_toggle/mdk_v5/io_toggle.uvprojx` | `io_toggle` |
| `at32f402-405` | `AT32F402RCT7` | `project/at_start_f402/examples/gpio/led_toggle/mdk_v5/led_toggle.uvprojx` | `led_toggle` |
| `at32f402-405` | `AT32F402RCT7` | `project/at_start_f402/examples/gpio/operate_pc13/mdk_v5/operate_pc13.uvprojx` | `operate_pc13` |
| `at32f402-405` | `AT32F402RCT7` | `project/at_start_f402/examples/gpio/swjtag_mux/mdk_v5/swjtag_mux.uvprojx` | `swjtag_remap` |
| `at32f402-405` | `AT32F402RCT7` | `project/at_start_f402/templates/mdk_v5/template.uvprojx` | `template` |
| `at32f402-405` | `AT32F405RCT7` | `project/at_start_f405/examples/gpio/io_toggle/mdk_v5/io_toggle.uvprojx` | `io_toggle` |
| `at32f402-405` | `AT32F405RCT7` | `project/at_start_f405/examples/gpio/led_toggle/mdk_v5/led_toggle.uvprojx` | `led_toggle` |
| `at32f402-405` | `AT32F405RCT7` | `project/at_start_f405/examples/gpio/operate_pc13/mdk_v5/operate_pc13.uvprojx` | `operate_pc13` |
| `at32f402-405` | `AT32F405RCT7` | `project/at_start_f405/examples/gpio/swjtag_mux/mdk_v5/swjtag_mux.uvprojx` | `swjtag_remap` |
| `at32f402-405` | `AT32F405RCT7` | `project/at_start_f405/templates/mdk_v5/template.uvprojx` | `template` |
| `at32f423` | `-AT32F423VCT7` | `project/at_start_f423/examples/gpio/io_toggle/mdk_v5/io_toggle.uvprojx` | `io_toggle` |
| `at32f423` | `-AT32F423VCT7` | `project/at_start_f423/examples/gpio/led_toggle/mdk_v5/led_toggle.uvprojx` | `led_toggle` |
| `at32f423` | `-AT32F423VCT7` | `project/at_start_f423/examples/gpio/operate_pc13/mdk_v5/operate_pc13.uvprojx` | `operate_pc13` |
| `at32f423` | `-AT32F423VCT7` | `project/at_start_f423/examples/gpio/swjtag_mux/mdk_v5/swjtag_mux.uvprojx` | `swjtag_remap` |
| `at32f423` | `-AT32F423VCT7` | `project/at_start_f423/templates/mdk_v5/template.uvprojx` | `template` |
| `at32l021` | `AT32L021C8T7` | `project/at_start_l021/examples/gpio/io_toggle/mdk_v5/io_toggle.uvprojx` | `io_toggle` |
| `at32l021` | `AT32L021C8T7` | `project/at_start_l021/examples/gpio/led_toggle/mdk_v5/led_toggle.uvprojx` | `led_toggle` |
| `at32l021` | `AT32L021C8T7` | `project/at_start_l021/examples/gpio/swd_mux/mdk_v5/swd_mux.uvprojx` | `swd_mux` |
| `at32l021` | `AT32L021C8T7` | `project/at_start_l021/templates/mdk_v5/template.uvprojx` | `template` |
| `at32wb415` | `-AT32WB415CCU7-7` | `project/at_start_wb415/examples/gpio/io_toggle/mdk_v5/io_toggle.uvprojx` | `io_toggle` |
| `at32wb415` | `-AT32WB415CCU7-7` | `project/at_start_wb415/examples/gpio/led_toggle/mdk_v5/led_toggle.uvprojx` | `led_toggle` |
| `at32wb415` | `-AT32WB415CCU7-7` | `project/at_start_wb415/examples/gpio/swjtag_remap/mdk_v5/swjtag_remap.uvprojx` | `swjtag_remap` |
| `at32wb415` | `-AT32WB415CCU7-7` | `project/at_start_wb415/templates/mdk_v5/template.uvprojx` | `template` |
| `m2351bsp` | `M2351KIAAE` | `SampleCode/StdDriver/GPIO_INT/Keil/GPIO_INT.uvprojx` | `GPIO_INT` |
| `m471m-r1-s-bsp` | `M471R1E6AE` | `SampleCode/StdDriver/GPIO_INT/KEIL/GPIO_INT.uvprojx` | `GPIO_INT` |
| `m471m-r1-s-bsp` | `M471R1E6AE` | `SampleCode/Template/Keil/Template.uvprojx` | `Template` |
| `m55m1bsp` | `M55M1H2LJAE` | `SampleCode/StdDriver/GPIO_INT/Keil/GPIO_INT.uvprojx` | `GPIO_INT` |
| `m55m1bsp` | `M55M1H2LJAE` | `SampleCode/Template/Project/Keil/Project.uvprojx` | `Project` |
| `nrf5` | `nRF52832_xxAA` | `examples/peripheral/blinky/pca10040/mbr/arm5_no_packs/blinky_pca10040_mbr.uvprojx` | `nrf52832_xxaa` |
| `nrf5` | `nRF52832_xxAA` | `examples/peripheral/blinky/pca10040/s132/arm5_no_packs/blinky_pca10040_s132.uvprojx` | `nrf52832_xxaa` |
| `nrf5` | `nRF52810_xxAA` | `examples/peripheral/blinky/pca10040e/blank/arm5_no_packs/blinky_pca10040e.uvprojx` | `nrf52810_xxaa` |
| `nrf5` | `nRF52810_xxAA` | `examples/peripheral/blinky/pca10040e/mbr/arm5_no_packs/blinky_pca10040e_mbr.uvprojx` | `nrf52810_xxaa` |
| `nrf5` | `nRF52840_xxAA` | `examples/peripheral/blinky/pca10056/mbr/arm5_no_packs/blinky_pca10056_mbr.uvprojx` | `nrf52840_xxaa` |
| `nrf5` | `nRF52811_xxAA` | `examples/peripheral/blinky/pca10056e/blank/arm5_no_packs/blinky_pca10056e.uvprojx` | `nrf52811_xxaa` |
| `nrf5` | `nRF52811_xxAA` | `examples/peripheral/blinky/pca10056e/mbr/arm5_no_packs/blinky_pca10056e_mbr.uvprojx` | `nrf52811_xxaa` |
| `nrf5` | `nRF52840_xxAA` | `examples/peripheral/blinky/pca10059/mbr/arm5_no_packs/blinky_pca10059_mbr.uvprojx` | `nrf52840_xxaa` |
| `nrf5` | `nRF52820_xxAA` | `examples/peripheral/blinky/pca10100e/blank/arm5_no_packs/blinky_pca10100e.uvprojx` | `nrf52820_xxaa` |
| `stm32cubef3` | `STM32F303RE` | `Projects/STM32F303RE-Nucleo/Examples/GPIO/GPIO_IOToggle/MDK-ARM/Project.uvprojx` | `STM32F303RE-Nucleo` |
| `stm32cubef3` | `STM32F334C8` | `Projects/STM32F3348-Discovery/Examples/GPIO/GPIO_IOToggle/MDK-ARM/Project.uvprojx` | `STM32F3348-Discovery` |
| `stm32cubef3` | `STM32F334R8` | `Projects/STM32F334R8-Nucleo/Examples/GPIO/GPIO_IOToggle/MDK-ARM/Project.uvprojx` | `STM32F334R8-Nucleo` |
| `stm32cubeh5` | `STM32H503RBTx` | `Projects/NUCLEO-H503RB/Examples/GPIO/GPIO_IOToggle/MDK-ARM/GPIO_IOToggle.uvprojx` | `GPIO_IOToggle` |
| `stm32cubeh5` | `STM32H563ZITx` | `Projects/NUCLEO-H563ZI/Examples/GPIO/GPIO_IOToggle/MDK-ARM/GPIO_IOToggle.uvprojx` | `GPIO_IOToggle` |
| `stm32cubeh7` | `STM32H743ZITx` | `Projects/NUCLEO-H743ZI/Examples/GPIO/GPIO_Demo/MDK-ARM/Project.uvprojx` | `STM32H743ZI_Nucleo` |
| `stm32cubeh7` | `STM32H745XIHx:CM4` | `Projects/NUCLEO-H745ZI-Q/Examples/GPIO/GPIO_Demo/MDK-ARM/Project.uvprojx` | `STM32H745ZI_Nucleo_CM4` |
| `stm32cubeh7` | `STM32H745ZITx:CM7` | `Projects/NUCLEO-H745ZI-Q/Examples/GPIO/GPIO_Demo/MDK-ARM/Project.uvprojx` | `STM32H745ZI_Nucleo_CM7` |
| `stm32cubeu0` | `STM32U031R8Tx` | `Projects/NUCLEO-U031R8/Examples/GPIO/GPIO_IOToggle/MDK-ARM/GPIO_IOToggle.uvprojx` | `GPIO_IOToggle` |
| `stm32cubeu0` | `STM32U083RCTx` | `Projects/NUCLEO-U083RC/Examples/GPIO/GPIO_IOToggle/MDK-ARM/GPIO_IOToggle.uvprojx` | `GPIO_IOToggle` |
| `stm32cubeu5` | `STM32U545RETx` | `Projects/NUCLEO-U545RE-Q/Examples/GPIO/GPIO_IOToggle/MDK-ARM/GPIO_IOToggle.uvprojx` | `GPIO_IOToggle` |
| `stm32cubeu5` | `STM32U575ZITx` | `Projects/NUCLEO-U575ZI-Q/Examples/GPIO/GPIO_IOToggle/MDK-ARM/GPIO_IOToggle.uvprojx` | `GPIO_IOToggle` |

### 本轮新增工程所用版本

| 标识 | 仓库及提交 |
| --- | --- |
| `at32f402-405` | [ArteryTek/AT32F402_405_Firmware_Library `b7892df432e2`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/tree/b7892df432e2fded996626a4c9363a7ffba62171) |
| `at32f423` | [ArteryTek/AT32F423_Firmware_Library `a18f83a5e69f`](https://github.com/ArteryTek/AT32F423_Firmware_Library/tree/a18f83a5e69f8c140ac75e694359c08e2973de85) |
| `at32l021` | [ArteryTek/AT32L021_Firmware_Library `14bcd992ee2d`](https://github.com/ArteryTek/AT32L021_Firmware_Library/tree/14bcd992ee2dde1a2218e5e33f132a45a0c6abaf) |
| `at32wb415` | [ArteryTek/AT32WB415_Firmware_Library `491fe6b757a8`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/tree/491fe6b757a8af7b3a646c897361580487d8b96d) |
| `m2351bsp` | [OpenNuvoton/M2351BSP `5aa8ff415c48`](https://github.com/OpenNuvoton/M2351BSP/tree/5aa8ff415c48954369b4275659e94553fcdcce1d) |
| `m471m-r1-s-bsp` | [OpenNuvoton/M471M_R1_S_BSP `9689d425e998`](https://github.com/OpenNuvoton/M471M_R1_S_BSP/tree/9689d425e998b65fd6048d3ca530d63db633da23) |
| `m55m1bsp` | [OpenNuvoton/M55M1BSP `066a66f97d5e`](https://github.com/OpenNuvoton/M55M1BSP/tree/066a66f97d5e7e20b8b4e4faf650db631dd02615) |
| `nrf5` | [greenlsi/nrf5-sdk `bd4841e2e9b4`](https://github.com/greenlsi/nrf5-sdk/tree/bd4841e2e9b459b1ac45781807db5cedad2ce633) |
| `stm32cubef3` | [STMicroelectronics/STM32CubeF3 `928cd199ed63`](https://github.com/STMicroelectronics/STM32CubeF3/tree/928cd199ed63e79a26130fc5fb4c4bfc69bac9ba) |
| `stm32cubeh5` | [STMicroelectronics/STM32CubeH5 `395a1e8865bc`](https://github.com/STMicroelectronics/STM32CubeH5/tree/395a1e8865bcb6af27cab9d33832a39c23942316) |
| `stm32cubeh7` | [STMicroelectronics/STM32CubeH7 `0d7d86cca26e`](https://github.com/STMicroelectronics/STM32CubeH7/tree/0d7d86cca26eac6c4f575d070d6030359f66fadc) |
| `stm32cubeu0` | [STMicroelectronics/STM32CubeU0 `c87491e6bd00`](https://github.com/STMicroelectronics/STM32CubeU0/tree/c87491e6bd00f64fbaca68471ec5cf4563c870d8) |
| `stm32cubeu5` | [STMicroelectronics/STM32CubeU5 `91d576d48e92`](https://github.com/STMicroelectronics/STM32CubeU5/tree/91d576d48e92e7b02c9c30bf98f4788301b31e71) |

STM32Cube 依赖所选版本记录的子模块。下表仅列出验证工程需要的子模块。

| SDK | 目录 | 子模块版本 |
| --- | --- | --- |
| STM32CubeF3 | `Drivers/BSP/STM32F3348-Discovery` | [STMicroelectronics/32f3348discovery-bsp `c0dce7604b23`](https://github.com/STMicroelectronics/32f3348discovery-bsp/tree/c0dce7604b23b0cfac8065da07df388d97b8c8e2) |
| STM32CubeF3 | `Drivers/BSP/STM32F3xx-Nucleo` | [STMicroelectronics/stm32f3xx-nucleo-bsp `ef96efd2b057`](https://github.com/STMicroelectronics/stm32f3xx-nucleo-bsp/tree/ef96efd2b0579881bdcdb3172310e0b2b57c94f9) |
| STM32CubeF3 | `Drivers/CMSIS/Device/ST/STM32F3xx` | [STMicroelectronics/cmsis_device_f3 `402c039a0a6d`](https://github.com/STMicroelectronics/cmsis_device_f3/tree/402c039a0a6d73c31303a05e6a1d6b8b59474fa1) |
| STM32CubeF3 | `Drivers/STM32F3xx_HAL_Driver` | [STMicroelectronics/stm32f3xx_hal_driver `664a3bd898dc`](https://github.com/STMicroelectronics/stm32f3xx_hal_driver/tree/664a3bd898dc001d253a47c3e058d4f053cc4da5) |
| STM32CubeH5 | `Drivers/BSP/STM32H5xx_Nucleo` | [STMicroelectronics/stm32h5xx-nucleo-bsp `7122a2c59e3d`](https://github.com/STMicroelectronics/stm32h5xx-nucleo-bsp/tree/7122a2c59e3da6fafc7c7c50b492dca26794d275) |
| STM32CubeH5 | `Drivers/CMSIS/Device/ST/STM32H5xx` | [STMicroelectronics/cmsis_device_h5 `884b8dc78e41`](https://github.com/STMicroelectronics/cmsis_device_h5/tree/884b8dc78e41cbfca008363342b17f4a9e8641f7) |
| STM32CubeH5 | `Drivers/STM32H5xx_HAL_Driver` | [STMicroelectronics/stm32h5xx_hal_driver `0970b7c20097`](https://github.com/STMicroelectronics/stm32h5xx_hal_driver/tree/0970b7c200974f52948b2e8b84f219726a748fef) |
| STM32CubeH7 | `Drivers/BSP/STM32H7xx_Nucleo` | [STMicroelectronics/stm32h7xx-nucleo-bsp `5186a1cd73ef`](https://github.com/STMicroelectronics/stm32h7xx-nucleo-bsp/tree/5186a1cd73efcf92f78b098961ff098fb87e5eef) |
| STM32CubeH7 | `Drivers/CMSIS/Device/ST/STM32H7xx` | [STMicroelectronics/cmsis_device_h7 `693f8f0a37e7`](https://github.com/STMicroelectronics/cmsis_device_h7/tree/693f8f0a37e7396b234e177f7570b818de0f45bd) |
| STM32CubeH7 | `Drivers/STM32H7xx_HAL_Driver` | [STMicroelectronics/stm32h7xx_hal_driver `0e1c15ad881c`](https://github.com/STMicroelectronics/stm32h7xx_hal_driver/tree/0e1c15ad881cb6515c4553f74c7a80f55d3b1624) |
| STM32CubeU0 | `Drivers/BSP/STM32U0xx_Nucleo` | [STMicroelectronics/stm32u0xx-nucleo-bsp `ce127316cf97`](https://github.com/STMicroelectronics/stm32u0xx-nucleo-bsp/tree/ce127316cf97af57e53de85f9d4e956c893da884) |
| STM32CubeU0 | `Drivers/CMSIS/Device/ST/STM32U0xx` | [STMicroelectronics/cmsis_device_u0 `e3a627c6a5bc`](https://github.com/STMicroelectronics/cmsis_device_u0/tree/e3a627c6a5bc4eb2388e1885a95cc155e1672253) |
| STM32CubeU0 | `Drivers/STM32U0xx_HAL_Driver` | [STMicroelectronics/stm32u0xx_hal_driver `ebaa194ccaaf`](https://github.com/STMicroelectronics/stm32u0xx_hal_driver/tree/ebaa194ccaaf3668e1f95294affc62fcc1563ef2) |
| STM32CubeU5 | `Drivers/BSP/STM32U5xx_Nucleo` | [STMicroelectronics/stm32u5xx-nucleo-bsp `ed50f1d2d494`](https://github.com/STMicroelectronics/stm32u5xx-nucleo-bsp/tree/ed50f1d2d4940e4efe23104027b8008ce79037f5) |
| STM32CubeU5 | `Drivers/CMSIS/Device/ST/STM32U5xx` | [STMicroelectronics/cmsis_device_u5 `624374fa1e21`](https://github.com/STMicroelectronics/cmsis_device_u5/tree/624374fa1e21ca195d6f2102ac0caaa50d0ea4c8) |
| STM32CubeU5 | `Drivers/STM32U5xx_HAL_Driver` | [STMicroelectronics/stm32u5xx_hal_driver `e2007e33cad1`](https://github.com/STMicroelectronics/stm32u5xx_hal_driver/tree/e2007e33cad187ed599a483d63c9b0299e944b73) |

### 检查内容与限制

1. 雅特力部分 SDK 将栈顶设在 RAM 结束前 4 字节处。仅对匹配目标容量及分区的厂商脚本副本向下调整到 8 字节边界。STM32H745 按内核过滤 Keil 排除的文件组，STM32U575 在匹配 GNU 脚本时核对 Flash 和 RAM 两个主区。
2. 新唐 M2351 核对配套启动文件的 118 项向量，保留工程的 256 KiB Flash、32 KiB RAM、4 KiB 栈和 10 KiB 堆。M55M1 核对配套的 SCF 和 GNU 脚本后检查 ITCM、DTCM 和低功耗 SRAM，初始栈指针为 `0x20020000`。
3. nRF52 的 blank、MBR 和 S132 应用向量表分别位于 `0x00000000`、`0x00001000` 和 `0x00026000`。验证范围仅包括应用的编译、链接及保留区边界。无线协议、引导程序和芯片实际运行尚待实板检查。
4. 本机记录存于 `.cache/coverage/public59` 与 `.cache/coverage/local45`，各目录包含 `plan.json`、`summary.json`、`integrity.json`、`desktop-results.json` 及分目标日志。打包引擎的测试记录为 `.cache/coverage/packaged-104.json` 与 `.cache/coverage/frozen-elf.json`。首次失败的构建和日志保留在本机。批量工具检查了输入完整性，重复构建和最小工程均单独统计。

## 2027-01-02 第三方应用工程

6 个公开 GitHub 仓库共 8 个原始 Keil 工程，各有 1 个目标。涵盖 7 种 STM32 器件规格，
其中 STM32F103C8 与 STM32F103ZE 原有验证记录，新增 5 种。独立工程累计由 254 个增至 262 个，
器件规格由 62 种增至 67 种。该批次与此前 98 个工程分别统计。

本机环境为 Debian 12 x86-64、Python 3.11.2、CMake 3.25.1、Ninja 1.11.1、GNU Arm GCC 12.2.1、
Go 1.25.14、Node.js 24.24.0 和 PyInstaller 6.22.3。分别通过命令行和桌面 Go 核心调用生成器，
桌面核心同时测试了源码版和独立打包版。每个目标都完成配置、编译、链接和 ELF、BIN、HEX 检查。
原始工程和生成的源码均未经过手工修改。下表链接指向固定提交，归档校验值及预期函数见[应用清单](../tools/application_projects.json)。

| 仓库与提交 | 器件 | 原始工程 | 构建目标 | 编译单元 |
| --- | --- | --- | --- | ---: |
| [lei0714-create/stm32-oscilloscope `11275170d0c3`](https://github.com/lei0714-create/stm32-oscilloscope/blob/11275170d0c32bd35794ba8f8f327982452839d9/MDK-ARM/scope.uvprojx) | `STM32F103ZE` | `MDK-ARM/scope.uvprojx` | `scope` | 221 |
| [acnkx706/stm32-industrial-data-logger `13b6dc4c9ce9`](https://github.com/acnkx706/stm32-industrial-data-logger/blob/13b6dc4c9ce9a1563549b1ce4b8eef8cb82c82d1/Boot/Project.uvprojx) | `STM32F103CB` | `Boot/Project.uvprojx` | `Target 1` | 20 |
| [acnkx706/stm32-industrial-data-logger `13b6dc4c9ce9`](https://github.com/acnkx706/stm32-industrial-data-logger/blob/13b6dc4c9ce9a1563549b1ce4b8eef8cb82c82d1/Project.uvprojx) | `STM32F103CB` | `Project.uvprojx` | `Target 1` | 66 |
| [1430038895/STM32F407-Modbus-RTU-TCP-gateway-FreeRTOS-LwIP- `c26e4448d669`](https://github.com/1430038895/STM32F407-Modbus-RTU-TCP-gateway-FreeRTOS-LwIP-/blob/c26e4448d6690c104d420728aca4eff96f2a1041/MDK-ARM/modbus.uvprojx) | `STM32F407VETx` | `MDK-ARM/modbus.uvprojx` | `modbus` | 133 |
| [hosainshoja/STM32H743I_LWIP_FatFS_RTOS `bb8a3017b1c2`](https://github.com/hosainshoja/STM32H743I_LWIP_FatFS_RTOS/blob/bb8a3017b1c2e3ac66d01e4a973dd0ea1451f44e/MDK-ARM/H743I_LWIP_FatFS_RTOS.uvprojx) | `STM32H743IITx` | `MDK-ARM/H743I_LWIP_FatFS_RTOS.uvprojx` | `H743I_LWIP_FatFS_RTOS` | 137 |
| [Beric2025/photon-stm32f407 `6de361df9f90`](https://github.com/Beric2025/photon-stm32f407/blob/6de361df9f903ab5c98a78726db862ecda5ba593/keil/Photon.uvprojx) | `STM32F407ZGTx` | `keil/Photon.uvprojx` | `Photon` | 223 |
| [Xuxiupa/dual-mcu-sorter `0b0c06b4c2e8`](https://github.com/Xuxiupa/dual-mcu-sorter/blob/0b0c06b4c2e83376f36b5f1250d45d6d98dc2aa7/f103_executor/MDK-ARM/stm32f103_motor_servo_adc.uvprojx) | `STM32F103C8` | `f103_executor/MDK-ARM/stm32f103_motor_servo_adc.uvprojx` | `stm32f103_motor_servo_adc` | 38 |
| [Xuxiupa/dual-mcu-sorter `0b0c06b4c2e8`](https://github.com/Xuxiupa/dual-mcu-sorter/blob/0b0c06b4c2e83376f36b5f1250d45d6d98dc2aa7/f407_gateway/MDK-ARM/stm32f407_modbus_gateway.uvprojx) | `STM32F407ZETx` | `f407_gateway/MDK-ARM/stm32f407_modbus_gateway.uvprojx` | `stm32f407_modbus_gateway` | 52 |

6 个 FreeRTOS 目标共 832 个原始编译单元，另有记录仪引导程序 20 个和分拣机执行端 38 个。
每次构建均包含 890 个原始编译单元与 8 个生成的运行时兼容文件。3 个目标使用 FatFs，
3 个使用 lwIP，1 个使用 LVGL。H743 工程同时包含 FreeRTOS、FatFs 和 lwIP。中间件计数存在交集。

### 首次失败和复测

1. 记录仪主应用、Modbus 网关、H743 工程和分拣机网关仅携带 RVDS 移植层，内联汇编无法由 GCC 编译。
   核对内核与移植层文件内容后，Modbus 网关、H743 和分拣机网关采用 [10.3.1 ARM_CM4F](https://github.com/FreeRTOS/FreeRTOS-Kernel/tree/88e32327e975ddde97c390bc5b6c1f8e7d9d239e/portable/GCC/ARM_CM4F)，
   记录仪采用 [11.1.0 ARM_CM3](https://github.com/FreeRTOS/FreeRTOS-Kernel/tree/dbf70559b27d39c1fdb68dfb9a32140b6a6777a0/portable/GCC/ARM_CM3)。
   示波器和 Photon 使用各自工程内的 GCC 文件。
2. Photon 包含目录的大小写有差异，首次构建缺少 `battery_dev.h`。仅修正逐级唯一匹配的目录。
   工程列出了 M7 r0p1 的源文件，内核和头文件均指向 M4F，采用同一 FreeRTOS 目录中的 GCC M4F 文件并提示核对。
3. Modbus 网关的 UTF-16 字模头文件在输出目录生成 UTF-8 副本。原先只使用首块 112 KiB RAM，
   链接溢出 6,240 字节。两块启用的连续 RAM 共 128 KiB，与器件资料相符，合并后链接通过。
4. H743 在初次链接成功时，以太网 DMA 符号落入 DTCM。根据原始 `ethernetif.c` 中的绝对地址、
   GNU 段和 D2 SRAM 容量生成 NOLOAD 区。复测中接收描述符、发送描述符和接收池分别位于
   `0x30040000`、`0x30040100`、`0x30040200`。记录仪引导程序和主应用的向量分别位于
   `0x08000000` 和 `0x08004000`，主应用止于 `0x0801F000` 之前。
5. 两个入口首次生成的 Photon 和记录仪镜像分别包含编译时刻和移植层绝对目录。固定回归构建时间，
   将补充移植层的 `__FILE__` 前缀设为相对位置后，8 个工程的 BIN 和 HEX 在两次构建中逐项一致。
   完整构建、初次失败和复测的本机报告保存在 `.cache/application-validation-20270102/`。
6. [GitHub Actions 首轮应用检查](https://github.com/Eitan-Su/keil_translate_cmake/actions/runs/53242771842/job/164881869630)
   使用 Ubuntu 24.04、GNU Arm GCC 13.2.1、CMake 3.31.6、Ninja 1.13.2，8 个目标全部通过。
   另在本机通过 Electron 窗口改变 H743 的输出目录，发现补充的 GCC 移植层按生成位置排序，
   影响了函数地址。改用原始 RVDS 文件的位置决定顺序后，在源码目录前后分别生成、编译，
   8 对 BIN、HEX 逐项一致。重复测试未增加工程数量。

### 未纳入的候选工程和运行边界

首轮共检查 14 个候选工程，以下 6 个当时未纳入。NTP 服务器和溶氧仪在[后续批次](#2027-01-02-多厂商应用与中间件)通过复测，以太网文件传输在[多区内存验证](#2027-01-02-多区内存验证)通过复测，原始失败记录保留。

| 公开仓库及版本 | 主要原因 |
| --- | --- |
| [cmx0968/stm32-industrial-data-logger](https://github.com/cmx0968/stm32-industrial-data-logger/tree/17f3a6b772dfb3b88beeac4457e35378b56b1d59) | 工程列出的 `stack_monitor.c` 缺失 |
| [AirMaxSys/stm32l475_freertos_iot](https://github.com/AirMaxSys/stm32l475_freertos_iot/tree/3e700097b11e48f52b6b1ef59596db7245a6f3f0) | 缺少 RTE 头文件，试验构建未保留所需文件系统和网络入口 |
| [R6bandito/DissolvedOxygen_Meter_STM32F4](https://github.com/R6bandito/DissolvedOxygen_Meter_STM32F4/tree/b26965e88879ad67ab55a9fe6e6e448db9b6ed60) | 缺少 CMSIS-FreeRTOS 配套组件与 `RTE_Components.h` |
| [Dan12elion/Embedded-NTP-Server](https://github.com/Dan12elion/Embedded-NTP-Server/tree/fce03462a56e1d6345c1b7570896d9c0fc6bdfbd) | 缺少 `cmsis_gcc.h` |
| [lzzZzZZZzzL/STM32-MP3-Project](https://github.com/lzzZzZZZzzL/STM32-MP3-Project/tree/e8b0a39a189ef178614d555957b8c44fa6489767) | 宏拼接和 Helix 专用汇编仍需适配 |
| [xaowang96/Transfer-files-by-Ethernet](https://github.com/xaowang96/Transfer-files-by-Ethernet/tree/41bb9dad4fc68583cce3adaf95c3a42a397ac9d0) | RVDS 移植层与旧版 lwIP 的 `timeval` 定义冲突仍需处理 |

通过工程仍有上游警告。两个 F407 网关存在隐式函数声明，H743 的 `sd_diskio.c` 用空指针常量传递
整数优先级，部分工程有宽字符 ABI 链接警告。GCC 14 及更新版本可能将前两类警告视作错误。
实板上电、调度与中断时序、SD 卡读写、以太网通信、缓存一致性、电机及显示功能尚待验证。

## 2027-01-02 多厂商应用与中间件

本批新增 **38 个独立工程、47 个构建目标、12 种器件规格**。其中 36 个工程来自雅特力、兆易创新、
Nordic、极海、国民技术、华大、灵动、沁恒和新唐，另有 2 个 STM32 工程在首轮遇到缺件。
本批共涉及 23 种器件规格。累计通过数从 262 个工程、67 种规格增加至 300 个工程、79 种规格。

| 新增分类 | 工程 | 目标 | 按目标累计的 Keil 文件组编译单元 |
| --- | ---: | ---: | ---: |
| 第三方非 STM32 应用、模板与配套固件 | 14 | 15 | 1,025 |
| 第三方 STM32 复测，NTP 服务器与溶氧仪 | 2 | 2 | 276 |
| 雅特力 SDK 的 FreeRTOS 与 FatFs | 11 | 19 | 595 |
| 沁恒 CH32F207VC 的 RT-Thread 与 FreeRTOS | 2 | 2 | 100 |
| 新唐 M55M1 的 FreeRTOS 与 lwIP | 9 | 9 | 663 |
| 合计 | 38 | 47 | 2,659 |

本机为 Debian 12 x86-64，采用 Python 3.11.2、GNU Arm GCC 12.2.1、CMake 3.25.1、Ninja 1.11.1、
Go 1.25.14、Node.js 24.24.0 和 PyInstaller 6.22.3。N32 的 C++ 工程另用同版 Debian GNU Arm
`libstdc++_nano.a` 等库。命令行与桌面 Go 核心分别从原始工程生成，桌面核心调用独立打包的生成器。
两次均完成 CMake 配置、编译、链接及 ELF 检查。每轮另有 11 个 RTE 组件源和 30 个运行时兼容文件，
共 2,700 个编译单元。每对 BIN 和 HEX 的 SHA-256 均相同。原始工程和生成后的源码均未手工修改。
本机报告和首次失败产物保存在 `.cache/multivendor-validation-20270102/`。

### 第三方工程来源

| 仓库与提交 | 器件名 | 原始 Keil 工程 | 构建目标 | 每目标编译单元 |
| --- | --- | --- | --- | ---: |
| [lst92991-eng/agv-chassis-at32f456 `2921801008e5`](https://github.com/lst92991-eng/agv-chassis-at32f456/blob/2921801008e55ea61716abf3a6453e9ffbdef7be/mdk_v5/agv_motor.uvprojx) | `AT32F456RCT7` | `mdk_v5/agv_motor.uvprojx` | `agv_motor` | 38 |
| [juggcn/at32f4xx_FreeRTOS `43a941ae29fb`](https://github.com/juggcn/at32f4xx_FreeRTOS/blob/43a941ae29fbbc18403fdfb89b5f72793d0c49c3/Project/AT_START_F415/MDK_v5/at32f4xx.uvprojx) | `AT32F415CBT7`、`AT32F415CCT7` | `Project/AT_START_F415/MDK_v5/at32f4xx.uvprojx` | `at32f415cbt7`、`at32f415cct7` | 42 |
| [tao0804/at32f403a_lvgl_plant `d7248ce7be78`](https://github.com/tao0804/at32f403a_lvgl_plant/blob/d7248ce7be78d877dc4e5accdfaecfcc41ee3bc2/user/at32f403a_template.uvprojx) | `-AT32F403ACGU7` | `user/at32f403a_template.uvprojx` | `Target` | 202 |
| [Amosico-Li/libmodbus-FreeRTOS-GD32H759IM `2c80330c0017`](https://github.com/Amosico-Li/libmodbus-FreeRTOS-GD32H759IM/blob/2c80330c0017a28093fbf08d59769acdec9f06e1/MDK_ARM/GD32_FreeRTOS_libmodbus.uvprojx) | `GD32H759IM` | `MDK_ARM/GD32_FreeRTOS_libmodbus.uvprojx` | `GD_FreeRTOS_libmodbus` | 72 |
| [NJ-SunJiawei/gd32f4xx-freertos `0076d528ab90`](https://github.com/NJ-SunJiawei/gd32f4xx-freertos/blob/0076d528ab904a49bb5f5340f137cf89ac44f724/Project/rtosTT.uvprojx) | `GD32F47 0IK` | `Project/rtosTT.uvprojx` | `00_TT_chip_flash(code)+chip_ram(data)` | 54 |
| [mark0402/hc32f460-freertos-gui `1a5ae3a7ed12`](https://github.com/mark0402/hc32f460-freertos-gui/blob/1a5ae3a7ed12892ba3da2b465c27de770c66eefc/project/MDK/HC32F460Template.uvprojx) | `HC32F460JEUA` | `project/MDK/HC32F460Template.uvprojx` | `HC32F460Template` | 39 |
| [zzzdaxia/HC32F072-FreeRTOS `9bc57df32e1f`](https://github.com/zzzdaxia/HC32F072-FreeRTOS/blob/9bc57df32e1f25cbc3bcee2a1ba720232a9ea71e/HC32F072.uvprojx) | `HC32F072KATA` | `HC32F072.uvprojx` | `DemoProject` | 48 |
| [hotsauce1861/MM32_FreeRTOS `2ce6114f4e78`](https://github.com/hotsauce1861/MM32_FreeRTOS/blob/2ce6114f4e78cee19816dd0dea0780dd7d6c2a84/keil_prj/IOToggle.uvprojx) | `MM32F031C8T` | `keil_prj/IOToggle.uvprojx` | `project` | 32 |
| [JerryZheng89/FreeRTOS_Demo_MM32 `7fb829f08dbe`](https://github.com/JerryZheng89/FreeRTOS_Demo_MM32/blob/7fb829f08dbef9a0ea043dd25b410404912896a6/KEIL_PRJ/FreeRTOS_Demo.uvprojx) | `MM32F103RCT` | `KEIL_PRJ/FreeRTOS_Demo.uvprojx` | `MM32` | 32 |
| [Monchell/N32G452_template `b8d14e18cbb2`](https://github.com/Monchell/N32G452_template/blob/b8d14e18cbb20d973a995c8cd1b1d972935b2e55/Project/N32G452_template.uvprojx) | `N32G452VEL7` | `Project/N32G452_template.uvprojx` | `N32G452_template` | 42 |
| [Arain-yu/nimble_freerots `c54ad6115fa1`](https://github.com/Arain-yu/nimble_freerots/blob/c54ad6115fa141d66e0100bfea65d8ff61fe7073/projects/bas_wss_dis/project.uvprojx) | `nRF52832_xxAA` | `projects/bas_wss_dis/project.uvprojx` | `test` | 110 |
| [Arain-yu/nimble_freerots `c54ad6115fa1`](https://github.com/Arain-yu/nimble_freerots/blob/c54ad6115fa141d66e0100bfea65d8ff61fe7073/projects/hr_sensor/project.uvprojx) | `nRF52832_xxAA` | `projects/hr_sensor/project.uvprojx` | `test` | 108 |
| [Arain-yu/nimble_freerots `c54ad6115fa1`](https://github.com/Arain-yu/nimble_freerots/blob/c54ad6115fa141d66e0100bfea65d8ff61fe7073/projects/iBeacon/project.uvprojx) | `nRF52832_xxAA` | `projects/iBeacon/project.uvprojx` | `test` | 106 |
| [Dan12elion/Embedded-NTP-Server `fce03462a56e`](https://github.com/Dan12elion/Embedded-NTP-Server/blob/fce03462a56e1d6345c1b7570896d9c0fc6bdfbd/Projects/MDK-ARM/atk_f407.uvprojx) | `STM32F407ZG` | `Projects/MDK-ARM/atk_f407.uvprojx` | `lwIP` | 96 |
| [R6bandito/DissolvedOxygen_Meter_STM32F4 `b26965e88879`](https://github.com/R6bandito/DissolvedOxygen_Meter_STM32F4/blob/b26965e88879ad67ab55a9fe6e6e448db9b6ed60/Project.uvprojx) | `STM32F407ZGTx` | `Project.uvprojx` | `Target 1` | 180 |
| [gsiliconk/apm32_wlc_code `7796fd420ad5`](https://github.com/gsiliconk/apm32_wlc_code/blob/7796fd420ad5a273197d353a57e74722b85c5911/MDK-ARM/wlc_code.uvprojx) | `APM32F103CB` | `MDK-ARM/wlc_code.uvprojx` | `wlc_code` | 58 |

第三方工程有 15 个目标使用 FreeRTOS，其中 3 个同时使用 NimBLE，2 个同时使用 lwIP。
检查 AGV 底盘控制、里程计、Qi 无线充电、串口 DMA、Modbus、LVGL、C++ 任务、蓝牙广播与服务入口。
GD32F470 仅计片内 Flash 目标及其 `bootloader_run`，该目标未计入 RTOS 或存储验证。
溶氧仪的 FatFs 覆盖挂载、打开、写入和同步，最终 ELF 中没有 `f_read`。各模块计数存在交集。
详细函数、版本、归档摘要和分区见[应用清单](../tools/application_projects.json)。

### 厂商 SDK 工程来源

| 仓库与提交 | 器件名 | 原始 Keil 工程 | 构建目标 | 每目标编译单元 |
| --- | --- | --- | --- | ---: |
| [ArteryTek/AT32F402_405_Firmware_Library `b7892df432e2`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f402/examples/usb_host/msc_only_fat32/mdk_v5/msc_only_fat32.uvprojx) | `AT32F402RCT7` | `project/at_start_f402/examples/usb_host/msc_only_fat32/mdk_v5/msc_only_fat32.uvprojx` | `msc_only_fat32` | 24 |
| [ArteryTek/AT32F402_405_Firmware_Library `b7892df432e2`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_host/msc_only_fat32/mdk_v5/msc_only_fat32.uvprojx) | `AT32F405RCT7` | `project/at_start_f405/examples/usb_host/msc_only_fat32/mdk_v5/msc_only_fat32.uvprojx` | `msc_only_fat32_fs`、`msc_only_fat32_hs` | 24 |
| [ArteryTek/AT32F402_405_Firmware_Library `b7892df432e2`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/utilities/at32f402_405_freertos_demo/mdk_v5/freertos_demo.uvprojx) | `AT32F402RCT7`、`AT32F405RCT7` | `utilities/at32f402_405_freertos_demo/mdk_v5/freertos_demo.uvprojx` | `402_freertos_demo_ac5`、`402_freertos_demo_ac6`、`405_freertos_demo_ac5`、`405_freertos_demo_ac6` | 37 |
| [ArteryTek/AT32F415_Firmware_Library `169f2de8932d`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/sdio/sdio_fatfs/mdk_v5/sdio_fatfs.uvprojx) | `-AT32F415RCT7` | `project/at_start_f415/examples/sdio/sdio_fatfs/mdk_v5/sdio_fatfs.uvprojx` | `sdio_fatfs` | 17 |
| [ArteryTek/AT32F415_Firmware_Library `169f2de8932d`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/usb_host/msc_only_fat32/mdk_v5/msc_only_fat32.uvprojx) | `-AT32F415RCT7` | `project/at_start_f415/examples/usb_host/msc_only_fat32/mdk_v5/msc_only_fat32.uvprojx` | `msc_only_fat32` | 23 |
| [ArteryTek/AT32F415_Firmware_Library `169f2de8932d`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/utilities/at32f415_freertos_demo/mdk_v5/freertos_demo.uvprojx) | `-AT32F415RCT7` | `utilities/at32f415_freertos_demo/mdk_v5/freertos_demo.uvprojx` | `freertos_demo_ac5`、`freertos_demo_ac6` | 36 |
| [ArteryTek/AT32F423_Firmware_Library `a18f83a5e69f`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/usb_host/msc_only_fat32/mdk_v5/msc_only_fat32.uvprojx) | `-AT32F423VCT7` | `project/at_start_f423/examples/usb_host/msc_only_fat32/mdk_v5/msc_only_fat32.uvprojx` | `msc_only_fat32` | 24 |
| [ArteryTek/AT32F423_Firmware_Library `a18f83a5e69f`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/utilities/at32f423_freertos_demo/mdk_v5/freertos_demo.uvprojx) | `-AT32F423VCT7` | `utilities/at32f423_freertos_demo/mdk_v5/freertos_demo.uvprojx` | `freertos_demo_ac5`、`freertos_demo_ac6` | 38 |
| [ArteryTek/AT32L021_Firmware_Library `14bcd992ee2d`](https://github.com/ArteryTek/AT32L021_Firmware_Library/blob/14bcd992ee2dde1a2218e5e33f132a45a0c6abaf/utilities/at32l021_freertos_demo/mdk_v5/freertos_demo.uvprojx) | `AT32L021C8T7` | `utilities/at32l021_freertos_demo/mdk_v5/freertos_demo.uvprojx` | `freertos_demo_ac5`、`freertos_demo_ac6` | 35 |
| [ArteryTek/AT32WB415_Firmware_Library `491fe6b757a8`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/project/at_start_wb415/examples/usb_host/msc_only_fat32/mdk_v5/msc_only_fat32.uvprojx) | `-AT32WB415CCU7-7` | `project/at_start_wb415/examples/usb_host/msc_only_fat32/mdk_v5/msc_only_fat32.uvprojx` | `msc_only_fat32` | 23 |
| [ArteryTek/AT32WB415_Firmware_Library `491fe6b757a8`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/utilities/at32wb415_freertos_demo/mdk_v5/freertos_demo.uvprojx) | `-AT32WB415CCU7-7` | `utilities/at32wb415_freertos_demo/mdk_v5/freertos_demo.uvprojx` | `freertos_demo_ac5`、`freertos_demo_ac6` | 35 |
| [openwch/ch32f20x `d54bae0574c2`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/FreeRTOS/FreeRTOS_Core/FreeRTOS_Core.uvprojx) | `CH32F207VC` | `EVT/EXAM/FreeRTOS/FreeRTOS_Core/FreeRTOS_Core.uvprojx` | `CH32F20x` | 37 |
| [openwch/ch32f20x `d54bae0574c2`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/RT_Thread/RT_Thread_Core/RT_Thread_Core.uvprojx) | `CH32F207VC` | `EVT/EXAM/RT_Thread/RT_Thread_Core/RT_Thread_Core.uvprojx` | `CH32F20x` | 63 |
| [OpenNuvoton/M55M1BSP `066a66f97d5e`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_MQTT/Keil/LwIP_MQTT.uvprojx) | `M55M1H2LJAE` | `SampleCode/NuMaker-M55M1/LwIP_MQTT/Keil/LwIP_MQTT.uvprojx` | `LwIP_MQTT` | 165 |
| [OpenNuvoton/M55M1BSP `066a66f97d5e`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_TCP_EchoClient/Keil/LwIP_TCP_EchoClient.uvprojx) | `M55M1H2LJAE` | `SampleCode/NuMaker-M55M1/LwIP_TCP_EchoClient/Keil/LwIP_TCP_EchoClient.uvprojx` | `LwIP_TCP_EchoClient` | 62 |
| [OpenNuvoton/M55M1BSP `066a66f97d5e`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_TCP_EchoServer/Keil/LwIP_TCP_EchoServer.uvprojx) | `M55M1H2LJAE` | `SampleCode/NuMaker-M55M1/LwIP_TCP_EchoServer/Keil/LwIP_TCP_EchoServer.uvprojx` | `LwIP_TCP_EchoServer` | 62 |
| [OpenNuvoton/M55M1BSP `066a66f97d5e`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_UDP_EchoClient/Keil/LwIP_UDP_EchoClient.uvprojx) | `M55M1H2LJAE` | `SampleCode/NuMaker-M55M1/LwIP_UDP_EchoClient/Keil/LwIP_UDP_EchoClient.uvprojx` | `LwIP_UDP_EchoClient` | 62 |
| [OpenNuvoton/M55M1BSP `066a66f97d5e`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_UDP_EchoServer/Keil/LwIP_UDP_EchoServer.uvprojx) | `M55M1H2LJAE` | `SampleCode/NuMaker-M55M1/LwIP_UDP_EchoServer/Keil/LwIP_UDP_EchoServer.uvprojx` | `LwIP_UDP_EchoServer` | 62 |
| [OpenNuvoton/M55M1BSP `066a66f97d5e`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_httpd_netconn/Keil/LwIP_httpd_netconn.uvprojx) | `M55M1H2LJAE` | `SampleCode/NuMaker-M55M1/LwIP_httpd_netconn/Keil/LwIP_httpd_netconn.uvprojx` | `LwIP_httpd_netconn` | 63 |
| [OpenNuvoton/M55M1BSP `066a66f97d5e`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_httpd_socket/Keil/LwIP_httpd_socket.uvprojx) | `M55M1H2LJAE` | `SampleCode/NuMaker-M55M1/LwIP_httpd_socket/Keil/LwIP_httpd_socket.uvprojx` | `LwIP_httpd_socket` | 63 |
| [OpenNuvoton/M55M1BSP `066a66f97d5e`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_tftp_client/Keil/LwIP_tftp_client.uvprojx) | `M55M1H2LJAE` | `SampleCode/NuMaker-M55M1/LwIP_tftp_client/Keil/LwIP_tftp_client.uvprojx` | `LwIP_tftp_client` | 62 |
| [OpenNuvoton/M55M1BSP `066a66f97d5e`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_tftp_server/Keil/LwIP_tftp_server.uvprojx) | `M55M1H2LJAE` | `SampleCode/NuMaker-M55M1/LwIP_tftp_server/Keil/LwIP_tftp_server.uvprojx` | `LwIP_tftp_server` | 62 |

雅特力的 12 个 FreeRTOS 目标覆盖 AC5 和 AC6 配置，7 个 FatFs 目标包括 SDIO 1 个和 USB 主机
MSC 6 个。AT32F415 的 3 个工程使用 V2.1.9，与早期 V2.1.8 分开统计。沁恒的两个工程分别
验证 RT-Thread 调度、FinSH 和 FreeRTOS 任务。新唐的 9 个工程覆盖 MQTT、TCP 与 UDP 收发、
HTTP 的 socket 和 netconn 接口、TFTP 客户端与服务端。各目标均校验网卡收发函数及中断。
版本、归档摘要和预期函数见[中间件清单](../tools/middleware_projects.json)。

### 缺件与转换修复

1. Keil 的 RTE 节点记录组件选择。溶氧仪声明 ARM.CMSIS 6.2.0、ARM.CMSIS-FreeRTOS 11.2.0、
   SysTick、Cortex-M 与 Heap_4。对照 PDSC 生成组件宏，保留工程的 `FreeRTOSConfig.h` 和设备头文件，
   校验 11 个组件源，分别验证 CMSIS 与内核的 SysTick 入口。使用已安装 Pack 和离线组件各构建一次，
   192 个编译单元均通过，两次的 BIN 和 HEX 分别一致。
2. NTP 服务器缺少 `cmsis_gcc.h`，工程内 6 个 CMSIS 头文件的内容与已核对的 5.4.0 版本匹配。
   保留 AC5 HardFault 的栈选择，按板级 SRAM 初始化和原始绝对地址放置 CCM 及 FSMC NE3 两组内存池。
   检查池与分配表的 4 个符号地址、实际长度及装载段，外部 SRAM 未并入普通 RAM。
3. Nordic 工程核对配套的启动文件、复位指令和向量，选择同一 SDK 的 GCC 移植层并检查 RTC1 和 RADIO。
   MM32F031 保留定制时基，MM32F103 区分注释与有效向量。CH32 保留调度异常映射与 RT-Thread 初始化表。
   M55M1 除 Flash 复位表外，还核验 DTCM 运行中断表与复制条目。
4. GD32F4 和 H7 缺少两份配套 GNU 文件时，仅接受已核对的静态片内主区和标准复位序列。
   H759 保留 32 KiB 初始化，F470 保留原始启动未调用 `SystemInit` 的行为。HC32F460 保留 SRAM 等待配置、
   地址 `0x400` 的 32 字节 ICG 和命令表。AT32 厂商脚本中的初始栈地址按 8 字节边界调整。
5. 部分旧工程与 newlib 的时间类型重复，或同时依赖浮点输入与输出。在生成目录提供特定头文件的兼容副本，
   分别传递 `_printf_float` 和 `_scanf_float` 链接选项。工程源码保持原值。

### 持续构建和兼容性复测

[GitHub Actions 应用检查](https://github.com/Eitan-Su/keil_translate_cmake/actions/runs/53254508710)
在 Ubuntu 24.04 上使用 GNU Arm GCC 13.2.1、CMake 3.31.6、Ninja 1.13.2。第三方组 24 个工程、
25 个目标和厂商中间件组 22 个工程、30 个目标均通过两种构建及镜像比较。

[原有 SDK 检查](https://github.com/Eitan-Su/keil_translate_cmake/actions/runs/53254508675)
首次发现 GD32F30x Telnet 和 MDK5 模板的 4 个目标转换失败。RTE 引用 ARM.CMSIS 5.8.0，
SDK 已在旧版内核头及其配套文件中提供 GCC 实现。识别完整的旧版实现后，分别在空缓存和有离线组件
的环境重新构建 4 个目标。两次均通过 ELF 检查，BIN 和 HEX 逐对一致。以上复测保持原工程计数。

### 筛选范围与未通过项目

新选的非 STM32 第三方样本共 21 个工程、25 个目标，纳入 14 个工程、15 个目标。
另有 GD32F470 的 `10_TT_chip_ram(code+data)`、`20_TT_ext_sdram(code+data)` 和
`21_TT_bootloader` 当时缺少各自的复位流程和分区依据，后续[多区内存验证](#2027-01-02-多区内存验证)通过。下列 7 个工程当时均未纳入，HC32F460PETB 在后续器件包复测中通过。

| 仓库与提交 | 主要原因 |
| --- | --- |
| [Elichikaa/GD32F407VET6-FreeRTOS-LVGL-SPI-DMA `912b128dda6b`](https://github.com/Elichikaa/GD32F407VET6-FreeRTOS-LVGL-SPI-DMA/blob/912b128dda6bb590cd96f4f2b141c5c1e77b7fbb/project/MDK/project.uvprojx) | 自定义 SCT 描述的空间超出器件主区，试编译生成的 ELF 超出器件主 RAM 4,880 字节 |
| [fkrnmb/AT32-LVGL `b4c99292b05b`](https://github.com/fkrnmb/AT32-LVGL/blob/b4c99292b05b16488c5c02e3a7603de78e9d2eb6/AT32.uvprojx) | LCD 驱动的 C++ 引用类型与 GCC 的 `uint32_t` 类型有差异 |
| [ChJhonas/FreeRTOS-in-HC32L13X `e0cfbf3b3372`](https://github.com/ChJhonas/FreeRTOS-in-HC32L13X/blob/e0cfbf3b3372a39dd24fa33dca245ca6b970e107/MDK/HC32_FreeRTOS.uvprojx) | FreeRTOS 9 的移植层和 `SystemCoreClock` 声明需要核对 |
| [canyoukissmehaha-jpg/HC32F460PETB_freeRTOS `71ee1ddd1dfb`](https://github.com/canyoukissmehaha-jpg/HC32F460PETB_freeRTOS/blob/71ee1ddd1dfb67187852cbe672c9cc767335d428/MDK-ARM/HC32F460PETB_freeRTOS.uvprojx) | 缺少配套 DFP 中的 `hc32f460.h` |
| [MyLoveJayChou/HC32L19x_BASE_PROJECT_BY_FREERTOS `039aa6cd6cfc`](https://github.com/MyLoveJayChou/HC32L19x_BASE_PROJECT_BY_FREERTOS/blob/039aa6cd6cfcde84aaa4feac8597a3b8e2cf5d98/MDK-ARM/HC32L19X.uvprojx) | FreeRTOS 11.1.0 的 CM0 移植层涉及独立汇编、MPU 选项和 SysTick 命名 |
| [ExploreEmbedded/LPC1768-FreeRTOS `2162e6ffac4d`](https://github.com/ExploreEmbedded/LPC1768-FreeRTOS/blob/2162e6ffac4d25cb1e3b920a4bd4d0dec934313a/RTOS_TaskSwitching/RTOS_01.uvproj) | 缺少 `lpc17xx.h`，还需核对 FreeRTOS 7.2.0 的移植层 |
| [no744/GD32F407_Template `824a1eed5766`](https://github.com/no744/GD32F407_Template/blob/824a1eed576665658157babde8f793dddfd5f442/Project/GD32F407.uvprojx) | `ui.h` 位于 `third_party/squareline`，工程未列入该头文件目录和对应的界面实现文件 |

另检查 25 个厂商 SDK 工程。新唐同版 BSP 中的 `FreeRTOS/Blinky`、`FreeRTOS/TicklessIdle` 和
`StdDriver/SDH_FATFS` 均未通过分区和脚本配套检查，具体差异见后续复测。
首轮 STM32 的[六项失败记录](#未纳入的候选工程和运行边界)中当时仍有四项待处理。工程清单能够记录
`stack_monitor.c` 的位置，无法恢复缺失的业务实现。IoT 工程还缺少有效的存储和网络入口，
MP3 工程涉及 Helix 专用汇编，以太网文件传输工程仍需适配旧版 RVDS 和 lwIP 的时间类型。

上述工程为按依赖和公开资料筛选的验证样本。确认范围为转换、完整构建、静态固件检查与镜像一致性。
实板启动、外部内存、电机与充电控制、射频、网络收发、文件读写和实时调度尚待验证。

## 2027-01-02 器件包复测与未通过工程核对

在 Debian 12 上使用转换器 `42c459f`、Python 3.11.2、CMake 3.25.1、Ninja 1.11.1 和 GNU Arm GCC 12.2.1，
按原版本重新检查此前未通过的 14 个工程。另复测 NTP 服务器、溶氧仪、新唐 TCP 回显服务端以及 GD32F470 的 4 个目标。
核对原始归档的 SHA-256，未手工修改工程或生成源码。器件包复测后共有 301 个工程通过，13 个未通过。
下表包含随后完成的[多区内存验证](#2027-01-02-多区内存验证)，重复构建只保留同一版本原始工程文件的最新验证结果。

| 样本 | 工程数 | 至少一个目标通过 | 未通过 |
| --- | ---: | ---: | ---: |
| 早期代表工程和 AT32F415 V2.1.8 | 156 | 156 | 0 |
| 十六家厂商批次，含 GD32 复测的 27 个工程 | 98 | 98 | 0 |
| STM32 第三方工程 | 14 | 11 | 3 |
| 非 STM32 第三方工程 | 21 | 15 | 6 |
| 厂商 SDK 中间件 | 25 | 22 | 3 |
| 合计 | 314 | 302 | 12 |

应用与中间件去重后有 60 个工程，48 个通过。GD32F470 的 `rtosTT.uvprojx` 4 个目标均通过。
首轮 STM32 的 6 个未通过项中，NTP 服务器、溶氧仪和以太网文件传输复测成功。
以上数字限于现有记录，包含经筛选的 SDK 样本，排除合成最小工程，不能推算任意工程的兼容率。

### HC32F460PETB 复测

[HC32F460PETB_freeRTOS.uvprojx](https://github.com/canyoukissmehaha-jpg/HC32F460PETB_freeRTOS/blob/71ee1ddd1dfb67187852cbe672c9cc767335d428/MDK-ARM/HC32F460PETB_freeRTOS.uvprojx)
的同名目标在缺少器件包时找不到 `hc32f460.h`。将 `CMSIS_PACK_ROOT` 指向已安装
[HDSC.HC32F460 1.0.11](https://www.keil.com/pack/HDSC.HC32F460.1.0.11.pack) 的目录后，命令行与桌面核心使用同一版生成器分别完成构建。
工程组有 27 个编译单元，另核对 RTE 启用的启动汇编和系统源文件，再加 1 个运行时兼容文件，共 30 个。
两份 ELF 的 FreeRTOS 调度入口、SVC、PendSV、SysTick 和 `APP_LED_Task` 均通过检查。
向量表地址为 `0x00000000`，初始栈指针为 `0x20027000`，BIN 大小为 10,380 字节。两次生成的 BIN、HEX 分别相同。
构建有未使用参数和宽字符 ABI 警告。该项依赖本地器件包，未计入 GitHub Actions 的 47 个应用与中间件工程，尚未验证实板。

### 其余 12 项与原版 Keil 证据

7 个工程在 GCC 编译时失败，1 个在 CMake 配置时缺少业务源码，1 个因 GD32 自定义内存布局在转换时停止。
另有 3 个新唐工程在工程发现阶段停止。Blinky 和 TicklessIdle 使用各自的 `Keil/M55M1.scf`，
主区起点和长度与 BSP 一致，但所用脚本与当前支持的配套文件不同。SDH_FATFS 在工程内另设
Flash 和 RAM 起点 `0x10000000` 和 `0x30000000`，与已验证的 BSP 主区不同。

3 个工程在固定提交中保留了相应目标的 Keil 零错误日志和 AXF。核对了日志中的目标、输出名和 MAP 与 AXF 的入口地址。

| 工程 | 原版历史日志 | 工具 | 警告 |
| --- | --- | --- | ---: |
| AT32F413 LVGL | [完整重建](https://github.com/fkrnmb/AT32-LVGL/blob/b4c99292b05b16488c5c02e3a7603de78e9d2eb6/Objects/AT32.build_log.htm) | ArmClang 6.22 | 10 |
| LPC1768 任务切换 | [完整重建](https://github.com/ExploreEmbedded/LPC1768-FreeRTOS/blob/2162e6ffac4d25cb1e3b920a4bd4d0dec934313a/RTOS_TaskSwitching/RTOS_01.build_log.htm) | ArmCC 5.06 update 1 | 0 |
| HC32L196 FreeRTOS | [增量构建](https://github.com/MyLoveJayChou/HC32L19x_BASE_PROJECT_BY_FREERTOS/blob/039aa6cd6cfcde84aaa4feac8597a3b8e2cf5d98/MDK-ARM/output/release/HC32L19X.build_log.htm) | ArmCC 5.06 update 7 | 0 |

其余 9 个工程缺少同等证据。其中工业记录仪的 `stack_monitor.c` 在快照中缺失，GD32F407 模板缺少 SquareLine 引用配置。
本次环境没有 µVision、ArmCC 或 ArmClang，12 个原版工程均未在 Keil 中重新编译。历史日志无法证明当前提交能在全新环境中重建。

## 2027-01-02 多区内存验证

新增通过 1 个工程、4 个目标。累计 302 个独立工程，79 种器件规格。专项回归包含
3 个原始工程的 6 个目标。归档 SHA-256、原始工程名、目标及检查项见[应用清单](../tools/application_projects.json)。
本机 Debian 12 x86-64，Python 3.11.2、GNU Arm GCC 12.2.1、GNU Binutils 2.40、CMake 3.25.1、
Ninja 1.11.1、Go 1.25.14、Node.js 24.24.0、PyInstaller 6.22.3。未手工修改原始工程或生成后的源码。

| 原始仓库与固定提交 | 工程 | 目标 | 结果 |
| --- | --- | --- | --- |
| [xaowang96/Transfer-files-by-Ethernet](https://github.com/xaowang96/Transfer-files-by-Ethernet/blob/41bb9dad4fc68583cce3adaf95c3a42a397ac9d0/FreeRTOSTCPServer/USER/FreeRTOS.uvprojx) | `FreeRTOSTCPServer/USER/FreeRTOS.uvprojx` | `Template` | STM32F103ZE 新增通过 |
| [NJ-SunJiawei/gd32f4xx-freertos](https://github.com/NJ-SunJiawei/gd32f4xx-freertos/blob/0076d528ab904a49bb5f5340f137cf89ac44f724/Project/rtosTT.uvprojx) | `Project/rtosTT.uvprojx` | 见下表 | GD32F470IK 新增 3 个目标，复测 1 个目标 |
| [Dan12elion/Embedded-NTP-Server](https://github.com/Dan12elion/Embedded-NTP-Server/blob/fce03462a56e1d6345c1b7570896d9c0fc6bdfbd/Projects/MDK-ARM/atk_f407.uvprojx) | `Projects/MDK-ARM/atk_f407.uvprojx` | `lwIP` | STM32F407ZG 原 CCM 与外部 SRAM 分配通过复测 |

命令行与调用独立打包生成器的桌面核心分别从相同输入生成工程，完成 CMake 配置、全部编译、
最终链接、向量表与 ELF 装载段检查，逐对核对 BIN 与 HEX 内容。每轮按目标累计 387 个文件组编译单元，
另有 12 个由 Keil 链接记录补充的本地源文件。原始输入前后哈希一致。另在本机从
[十六家厂商样本](#2027-01-02-扩展工程验证)重新构建 98 个独立工程的 104 个目标，全部通过。
本机复测摘要保存在 `.cache/memory-layout-20270102/`。

[PR #9 首轮应用与固件检查](https://github.com/Eitan-Su/keil_translate_cmake/actions/runs/53267372606)
使用 GNU Arm GCC 13.2.1 完成 25 个第三方工程与 22 个厂商中间件工程的双端构建和镜像比较。
另有[公开 SDK 的 59 个目标](https://github.com/Eitan-Su/keil_translate_cmake/actions/runs/53267372617)、
[器件目录的 8,695 个合成固件](https://github.com/Eitan-Su/keil_translate_cmake/actions/runs/53267372596)
及[四种桌面包](https://github.com/Eitan-Su/keil_translate_cmake/actions/runs/53267372635)通过检查。
补测发现主区中的对象过滤及特殊排序不能由通用段规则保留，已增加转换前检查和对应测试。

### STM32F103ZE 以太网文件传输

[Keil 增量构建日志](https://github.com/xaowang96/Transfer-files-by-Ethernet/blob/41bb9dad4fc68583cce3adaf95c3a42a397ac9d0/FreeRTOSTCPServer/OBJ/Template.build_log.htm)
记录 ArmCC 5.05 update 1 零错误、零警告。原始 XML 启用 75 个编译单元，链接命令使用 87 个目标文件。
通过 MAP 的源文件记录与每份 `.d` 核对 12 个本地源文件，涉及 FatFs、SDIO、SPI、W25QXX、任务初始化等。
旧版 RVDS 移植层匹配上游 FreeRTOS 10.0.0 的 Cortex-M3 版本，旧 lwIP 使用 newlib 的 `timeval`。

原 `Template.sct` 只声明片内主区。将内存池放入普通 BSS 时，主 RAM 超出 1,036,456 字节。
源文件 `MALLOC/malloc.c`、MAP 与 AXF 对应的未初始化段给出以下位置。
初始栈顶仍在片内 `0x20010000`，外部两个装载段的文件长度均为零。
转换器保留板级 `FSMC_SRAM_Init` 和 `my_mem_init`，复位时跳过这两段。
Debug、Release 均完成构建和固件检查，验证调度、网络、存储、中断及业务入口。

| 对象 | 运行起点 | 字节数 |
| --- | --- | ---: |
| `mem2base` | `0x68000000` | 983,040 |
| `mem2mapbase` | `0x680F0000` | 61,440 |

### GD32F470IK 目标分区

| 目标 | 向量表 | 代码区容量 | GNU 初始栈顶 |
| --- | --- | --- | --- |
| `00_TT_chip_flash(code)+chip_ram(data)` | `0x08000000` | `0x300000` | `0x20030000` |
| `10_TT_chip_ram(code+data)` | `0x20000000` | `0x20000` | `0x20030000` |
| `20_TT_ext_sdram(code+data)` | `0x08004000` | `0x2FC000` | `0x000A0000` |
| `21_TT_bootloader` | `0x08000000` | `0x4000` | `0x20030000` |

4 个目标共用输出名，原始构建日志仅对应目标 20。该目标的 SCT 和 MAP 确认第一数据区用量为零，
第二数据区为 `0x00040000` 至 `0x000A0000`，上界为区尾后一字节。AXF 初始栈顶为 `0x000441F8`，
GNU 脚本使用同一分区的顶端。代码保留在 Flash。首次访问栈之前要求引导程序完成 SDRAM 初始化及
从 `0xC0000000` 到零地址的重映射。目标 10 则需要调试器或引导程序装载至片内 RAM。

原 `App/main.c` 固定定义 `bootloader_flag`，4 个目标都保留了 `bootloader_run`。
目标 20 自身位于引导程序读取的 `0x08004000`，存在重复跳转的可能。复位代码原本未调用
`SystemInit`。转换器保留原行为，检查了引导、重映射和 SDRAM 初始化函数，未据此认定 FreeRTOS 任务运行。

### 分区固件与仿真

[专项测试](../tests/test_memory_layout.py)使用不同 RAM 和 Flash 起点，覆盖次级 Flash 位于主区之前或之后、
仅有 SCT 给出容量、未初始化段、复制段、清零段及过期证据。核对主 BIN 大小、独立 BIN 内容和
Intel HEX 加载地址。QEMU 7.2.22 在 `lm3s6965evb` 的片内空间划分多个区域，验证复位后且在主函数之前
构造函数读到正确数据。合成样本独立统计。外部 Flash 下载算法、总线时序、真实重映射、实板启动、
文件读写和网络传输均待硬件验证。

## 2027-01-02 应用与配套固件扩展验证

在 Debian 12 x86-64 上使用 Python 3.11.2、CMake 3.25.1、Ninja 1.11.1、GNU Arm GCC 12.2.1、
Binutils 2.40 和 newlib。AT32F413 的 C++ 目标还使用对应的 Arm `libstdc++_nano`。
原始工程、工程启用的源文件和生成后的源码均未经过手工修改。按版本和工程文件去重，
同一工程有多个目标时，至少一个目标完成转换、配置、全部编译、链接和 ELF 生成才能计入通过项。

| 来源 | 工程 | 通过 | 未通过 |
| --- | ---: | ---: | ---: |
| 早期代表工程及 AT32F415 V2.1.8 | 156 | 156 | 0 |
| 十六家厂商基础批次 | 98 | 98 | 0 |
| STM32 第三方应用与配套固件 | 14 | 12 | 2 |
| 非 STM32 第三方应用与配套固件 | 21 | 20 | 1 |
| 厂商 SDK 中间件及扩展例程 | 185 | 184 | 1 |
| 合计 | 474 | 470 | 4 |

原 314 个工程中的 12 个未通过项复测后有 9 个通过。新增 160 个工程，其中 159 个通过。
本轮通过清单包含 168 个工程的 186 个目标，13 份输入在构建前后均通过内容校验。
逐目标核对实际编译文件、业务函数、ELF 装载段、向量表、初始栈和固件。原始文件组中共有 5,476 个编译单元，
另有 14 个本地组件编译单元。保留了未使用参数、可能未初始化、格式符类型、宽字符 ABI 等警告。
本轮仅重新构建所列批次，表中的早期批次沿用历史记录。

应用、中间件与配套固件包含 220 个工程，216 个通过，比例为 98.18%。其中 206 个工程使用非 STM32 器件，
占 93.64%。第三方仓库占 35 个工程，32 个通过。新增样本主要来自厂商 SDK，包含 USB、存储、
引导程序等单项示例，同一 SDK 的多个工程可能共用驱动。这些比例仅适用于所列样本。
[公开索引](application_targets.md)包含 215 个通过工程，另有 1 个
[HC32F460PETB 工程](#hc32f460petb-复测)使用本地器件包。

### 复测通过的九个工程

| 工程与固定版本 | 原因及修复 | 实际检查项 |
| --- | --- | --- |
| [AT32F413RCT7](https://github.com/fkrnmb/AT32-LVGL/blob/b4c99292b05b16488c5c02e3a7603de78e9d2eb6/AT32.uvprojx) | C++ 寄存器类型在 GCC 下不同，补充同宽的 volatile 引用重载 | 208 个原始编译单元、任务入口、硬件初始化、LVGL 显示 |
| [LPC1768](https://github.com/ExploreEmbedded/LPC1768-FreeRTOS/blob/2162e6ffac4d25cb1e3b920a4bd4d0dec934313a/RTOS_TaskSwitching/RTOS_01.uvproj) | 补齐 LPC17xx 与 CMSIS 头文件，转换 FreeRTOS 7.2.0 移植层的五个 ARMCC 汇编入口 | 初始栈 `0x10008000`、任务切换、SVC、PendSV、SysTick、UART |
| [HC32L196PCTA](https://github.com/MyLoveJayChou/HC32L19x_BASE_PROJECT_BY_FREERTOS/blob/039aa6cd6cfcde84aaa4feac8597a3b8e2cf5d98/MDK-ARM/HC32L19X.uvprojx) | 识别分设 Inc 和 Src 的 FreeRTOS 11.1.0 移植层，保留工程中断转发 | 三个异常入口、移植层处理函数、OLED 显示 |
| [HC32L136K8TA](https://github.com/ChJhonas/FreeRTOS-in-HC32L13X/blob/e0cfbf3b3372a39dd24fa33dca245ca6b970e107/MDK/HC32_FreeRTOS.uvprojx) | 转换 FreeRTOS 9.0.0 CM0 汇编，从工程内唯一匹配的系统头文件取得时钟声明 | 调度入口、LED 与 UART 任务 |
| [GD32F407VE](https://github.com/no744/GD32F407_Template/blob/824a1eed576665658157babde8f793dddfd5f442/Project/GD32F407.uvprojx) | 核对两份 SquareLine 清单、LVGL 配置及图片与字体引用，恢复 14 个本地文件 | 185 个原始编译单元、界面、显示、输入、GIF 和主题初始化 |
| [STM32L475VETx](https://github.com/AirMaxSys/stm32l475_freertos_iot/blob/3e700097b11e48f52b6b1ef59596db7245a6f3f0/MDK-ARM/stm32l475_freertos_iot.uvprojx) | 为独立 SysTick 补充器件头文件选择，核对 WICED CRC 引用 | 245 个原始编译单元、采样、温度、红外、蜂鸣器和显示任务 |
| [M55M1 Blinky](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/FreeRTOS/Blinky/Keil/Blinky.uvprojx) | 核对工程自身配套的 SCF 与 GNU 脚本 | Flash 向量、FreeRTOS、8 KiB 栈、16 KiB 堆 |
| [M55M1 TicklessIdle](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/FreeRTOS/TicklessIdle/Keil/TicklessIdle.uvprojx) | 核对低功耗目标专用脚本及向量宏 | Flash 向量、FreeRTOS、8 KiB 栈、16 KiB 堆 |
| [M55M1 SDH_FATFS](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/SDH_FATFS/Keil/SDH_FATFS.uvprojx) | 目标选用 BSP 的 SCF，核对器件主区后忽略未启用的编辑器地址 | DTCM 运行向量、栈和堆、FatFs 读写 |

前三个工程保留了[历史 Keil 成功日志和 AXF](#其余-12-项与原版-keil-证据)。其中两个记录完整重建，
一个记录增量构建。本机没有 Keil，原工程未在 µVision 中重新编译。

SquareLine 样本的清单列出 `ui_events.c`，导出目录仅有已核对的无事件模板头文件。
转换报告列出差异，未创建替代函数。IoT 工程按最终 ELF 中的任务计算覆盖范围，
被链接器移除的网络功能没有计入通信验证。

### SDK 扩展批次

| 来源与完整清单 | 通过工程 | 通过目标 | 分类与数量 |
| --- | ---: | ---: | --- |
| [AT32F402 和 F405](application_targets.md#artery) | 38 | 55 | USB 设备 27、USB 主机 5、QSPI 4、IAP 2 |
| [AT32F415 V2.1.9](application_targets.md#artery) | 19 | 19 | USB 设备 13、USB 主机 2、SDIO 2、IAP 2 |
| [AT32F423](application_targets.md#artery) | 20 | 20 | USB 设备 13、USB 主机 2、XMC 3、IAP 2 |
| [AT32L021](application_targets.md#artery) | 1 | 1 | IAP 1 |
| [AT32WB415](application_targets.md#artery) | 15 | 15 | USB 设备 11、USB 主机 2、IAP 2 |
| [CH32F20x](application_targets.md#boards) | 41 | 41 | USB 31、FSMC 3、IAP 2、SDIO 2、CAN、DVP 和 SPI 各 1 |
| [M55M1](application_targets.md#boards) | 28 | 29 | FreeRTOS 2、NuMaker 7、StdDriver 19 |
| 合计 | 162 | 180 | 含 M55M1 的 3 个复测通过工程 |

原始工程目录、归档 SHA-256、目标和检查项见[雅特力清单](../tools/artery_projects.json)、
[沁恒与新唐清单](../tools/board_projects.json)和[应用清单](../tools/application_projects.json)。
M55M1 另测了一个未通过的升级工程，详见下一节。

CH32F20x 的 18 个目标选用的启动文件与工程器件的默认系列不同。转换器在工程未指定系列宏、
启动文件唯一且 SDK 头文件具有对应条件开关时，按启动文件选择 D6、D8、D8C 或 D8W，保留工程器件与容量。
报告提示核对实际板卡。M55M1 的专用 SCF 如果只有堆栈常数变化，恢复常数后还要核验模板及配套 GNU 脚本。
例如 JPEG 显示保留 16 KiB 栈和 72 KiB 堆，两个 lwIP SSL 目标均保留 64 KiB 栈和 64 KiB 堆。
硬件启动、USB 枚举、低功耗、中断时序、外部存储时序、任务调度与网络通信均待实板验证。

### 当前未通过的四个工程

| 固定版本的原始工程 | 停止阶段 | 依据与待核对内容 |
| --- | --- | --- |
| [工业记录仪](https://github.com/cmx0968/stm32-industrial-data-logger/blob/17f3a6b772dfb3b88beeac4457e35378b56b1d59/MDK-ARM/Industrial_Logger.uvprojx) | CMake 配置 | 目标启用了 `BSP/APP/stack_monitor.c`，快照中缺少同名文件，需要原业务实现 |
| [GD32F407VE LVGL](https://github.com/Elichikaa/GD32F407VET6-FreeRTOS-LVGL-SPI-DMA/blob/912b128dda6bb590cd96f4f2b141c5c1e77b7fbb/project/MDK/project.uvprojx) | 转换 | `project.sct` 指定 1 MiB Flash 和 448 KiB 连续 RAM，工程声明 512 KiB Flash、128 KiB 主 RAM 和地址不连续的 64 KiB 第二 RAM，需要板级分区依据 |
| [STM32F103RC MP3](https://github.com/lzzZzZZZzzL/STM32-MP3-Project/blob/e8b0a39a189ef178614d555957b8c44fa6489767/MDK-ARM/STM32MP3.uvprojx) | GCC 链接 | 宏、结构体、Helix 汇编与菜单根节点适配后，全部源码编译完成。Debug 的 Flash 超出 15,428 字节，RAM 超出 112 字节 |
| [M55M1 USB 主机升级](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/HSUSBH_USBH_FirmwareUpdate/Keil/HSUSBH_USBH_FirmwareUpdate.uvprojx) | 工程发现及单独转换 | SCF 和 GNU 脚本的升级区起点均为 `0x00120000`，长度分别为 `0x20000` 和 `0x50000`，LDROM 向量及对象放置规则需要另行核对 |

前三项来自原有失败清单。最后一项为本次新增失败。MP3 的 Release 构建仍超出 Flash 5,144 字节和 RAM 88 字节。
另行启用 Release LTO 后，Flash 使用 250,900 字节，RAM 仍超出 80 字节。保留原 43 KiB FreeRTOS 堆、
256 字节中断栈和 FatFs 中文编码表。以上工程均未通过，现有材料也无法确认这四个快照可以在 Keil 中从头构建。
