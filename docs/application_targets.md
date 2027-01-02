# 公开应用、SDK 与配套固件的构建目标

按原始工程文件去重，每个构建目标单列。点击工程文件名可查看对应版本的 Keil 工程。编译单元数按该目标启用的 Keil 文件计算。RTE、链接记录和组件补充项另列在[验证基线](regression_baseline.md)。[批量验证说明](batch_validation.md#第三方应用工程)包含运行命令，[累计记录](verified_keil_projects.md)另含本地 Pack 工程和未通过项。

| 检查组 | 工程 | 目标 | 编译单元 |
| --- | ---: | ---: | ---: |
| [applications](#applications) | 31 | 35 | 3,184 |
| [middleware](#middleware) | 22 | 30 | 1,358 |
| [artery](#artery) | 93 | 110 | 2,320 |
| [boards](#boards) | 69 | 70 | 2,400 |
| 合计 | 215 | 245 | 9,262 |

索引由 `python -B tools/application_index.py` 生成。各组 JSON 记录归档 SHA-256、完整目录、业务函数、向量与分区预期。以下表格只显示部分检查项。

## applications

[application_projects.json](../tools/application_projects.json)

### oscilloscope · [lei0714-create/stm32-oscilloscope `11275170d0c3`](https://github.com/lei0714-create/stm32-oscilloscope/tree/11275170d0c32bd35794ba8f8f327982452839d9)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`scope.uvprojx`](https://github.com/lei0714-create/stm32-oscilloscope/blob/11275170d0c32bd35794ba8f8f327982452839d9/MDK-ARM/scope.uvprojx) | `scope` | `STM32F103ZE` | 221 | `FreeRTOS`、`FatFs`、`LVGL`、`scope_analyse`、`scope_trigger_align` |

### data-logger · [acnkx706/stm32-industrial-data-logger `13b6dc4c9ce9`](https://github.com/acnkx706/stm32-industrial-data-logger/tree/13b6dc4c9ce9a1563549b1ce4b8eef8cb82c82d1)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`Project.uvprojx`](https://github.com/acnkx706/stm32-industrial-data-logger/blob/13b6dc4c9ce9a1563549b1ce4b8eef8cb82c82d1/Boot/Project.uvprojx) | `Target 1` | `STM32F103CB` | 20 | `Boot_JumpToApp`、`BootUpgrade_Run` |
| [`Project.uvprojx`](https://github.com/acnkx706/stm32-industrial-data-logger/blob/13b6dc4c9ce9a1563549b1ce4b8eef8cb82c82d1/Project.uvprojx) | `Target 1` | `STM32F103CB` | 66 | `FreeRTOS`、`FatFs`、`task_ACQ`、`task_SD` |

### modbus-gateway · [1430038895/STM32F407-Modbus-RTU-TCP-gateway-FreeRTOS-LwIP- `c26e4448d669`](https://github.com/1430038895/STM32F407-Modbus-RTU-TCP-gateway-FreeRTOS-LwIP-/tree/c26e4448d6690c104d420728aca4eff96f2a1041)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`modbus.uvprojx`](https://github.com/1430038895/STM32F407-Modbus-RTU-TCP-gateway-FreeRTOS-LwIP-/blob/c26e4448d6690c104d420728aca4eff96f2a1041/MDK-ARM/modbus.uvprojx) | `modbus` | `STM32F407VETx` | 133 | `FreeRTOS`、`lwIP`、`mbtcp_task`、`mbrtu_read` |

### ethernet-sd · [hosainshoja/STM32H743I_LWIP_FatFS_RTOS `bb8a3017b1c2`](https://github.com/hosainshoja/STM32H743I_LWIP_FatFS_RTOS/tree/bb8a3017b1c2e3ac66d01e4a973dd0ea1451f44e)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`H743I_LWIP_FatFS_RTOS.uvprojx`](https://github.com/hosainshoja/STM32H743I_LWIP_FatFS_RTOS/blob/bb8a3017b1c2e3ac66d01e4a973dd0ea1451f44e/MDK-ARM/H743I_LWIP_FatFS_RTOS.uvprojx) | `H743I_LWIP_FatFS_RTOS` | `STM32H743IITx` | 137 | `FreeRTOS`、`FatFs`、`lwIP`、`lwiperf_start_tcp_server_default`、`HAL_SD_ReadBlocks_DMA` |

### photon · [Beric2025/photon-stm32f407 `6de361df9f90`](https://github.com/Beric2025/photon-stm32f407/tree/6de361df9f903ab5c98a78726db862ecda5ba593)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`Photon.uvprojx`](https://github.com/Beric2025/photon-stm32f407/blob/6de361df9f903ab5c98a78726db862ecda5ba593/keil/Photon.uvprojx) | `Photon` | `STM32F407ZGTx` | 223 | `FreeRTOS`、`lwIP`、`application_init`、`app_network_init` |

### sorter · [Xuxiupa/dual-mcu-sorter `0b0c06b4c2e8`](https://github.com/Xuxiupa/dual-mcu-sorter/tree/0b0c06b4c2e83376f36b5f1250d45d6d98dc2aa7)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`stm32f103_motor_servo_adc.uvprojx`](https://github.com/Xuxiupa/dual-mcu-sorter/blob/0b0c06b4c2e83376f36b5f1250d45d6d98dc2aa7/f103_executor/MDK-ARM/stm32f103_motor_servo_adc.uvprojx) | `stm32f103_motor_servo_adc` | `STM32F103C8` | 38 | `MODBUS_SLAVE_Poll`、`APP_MOTOR_CTRL_Init` |
| [`stm32f407_modbus_gateway.uvprojx`](https://github.com/Xuxiupa/dual-mcu-sorter/blob/0b0c06b4c2e83376f36b5f1250d45d6d98dc2aa7/f407_gateway/MDK-ARM/stm32f407_modbus_gateway.uvprojx) | `stm32f407_modbus_gateway` | `STM32F407ZETx` | 52 | `FreeRTOS`、`GW_Task`、`GW_Poll` |

### agv · [lst92991-eng/agv-chassis-at32f456 `2921801008e5`](https://github.com/lst92991-eng/agv-chassis-at32f456/tree/2921801008e55ea61716abf3a6453e9ffbdef7be)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`agv_motor.uvprojx`](https://github.com/lst92991-eng/agv-chassis-at32f456/blob/2921801008e55ea61716abf3a6453e9ffbdef7be/mdk_v5/agv_motor.uvprojx) | `agv_motor` | `AT32F456RCT7` | 38 | `FreeRTOS`、`chassis_app_step`、`chassis_protocol_poll` |

### at-task · [juggcn/at32f4xx_FreeRTOS `43a941ae29fb`](https://github.com/juggcn/at32f4xx_FreeRTOS/tree/43a941ae29fbbc18403fdfb89b5f72793d0c49c3)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`at32f4xx.uvprojx`](https://github.com/juggcn/at32f4xx_FreeRTOS/blob/43a941ae29fbbc18403fdfb89b5f72793d0c49c3/Project/AT_START_F415/MDK_v5/at32f4xx.uvprojx) | `at32f415cbt7` | `AT32F415CBT7` | 42 | `FreeRTOS`、`xTaskCreate`、`vTaskDelay` |
| [`at32f4xx.uvprojx`](https://github.com/juggcn/at32f4xx_FreeRTOS/blob/43a941ae29fbbc18403fdfb89b5f72793d0c49c3/Project/AT_START_F415/MDK_v5/at32f4xx.uvprojx) | `at32f415cct7` | `AT32F415CCT7` | 42 | `FreeRTOS`、`xTaskCreate`、`vTaskDelay` |

### at403-gui · [tao0804/at32f403a_lvgl_plant `d7248ce7be78`](https://github.com/tao0804/at32f403a_lvgl_plant/tree/d7248ce7be78d877dc4e5accdfaecfcc41ee3bc2)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`at32f403a_template.uvprojx`](https://github.com/tao0804/at32f403a_lvgl_plant/blob/d7248ce7be78d877dc4e5accdfaecfcc41ee3bc2/user/at32f403a_template.uvprojx) | `Target` | `-AT32F403ACGU7` | 202 | `LVGL`、`lv_port_disp_init`、`my_gui_init` |

### gd-modbus · [Amosico-Li/libmodbus-FreeRTOS-GD32H759IM `2c80330c0017`](https://github.com/Amosico-Li/libmodbus-FreeRTOS-GD32H759IM/tree/2c80330c0017a28093fbf08d59769acdec9f06e1)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`GD32_FreeRTOS_libmodbus.uvprojx`](https://github.com/Amosico-Li/libmodbus-FreeRTOS-GD32H759IM/blob/2c80330c0017a28093fbf08d59769acdec9f06e1/MDK_ARM/GD32_FreeRTOS_libmodbus.uvprojx) | `GD_FreeRTOS_libmodbus` | `GD32H759IM` | 72 | `FreeRTOS`、`libmodbus`、`modbus_usart_dma_transmit`、`FreeRTOS_Task_Create_And_Start` |

### gd-storage · [NJ-SunJiawei/gd32f4xx-freertos `0076d528ab90`](https://github.com/NJ-SunJiawei/gd32f4xx-freertos/tree/0076d528ab904a49bb5f5340f137cf89ac44f724)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`rtosTT.uvprojx`](https://github.com/NJ-SunJiawei/gd32f4xx-freertos/blob/0076d528ab904a49bb5f5340f137cf89ac44f724/Project/rtosTT.uvprojx) | `00_TT_chip_flash(code)+chip_ram(data)` | `GD32F47 0IK` | 54 | `bootloader_run`、`syscfg_bootmode_config` |
| [`rtosTT.uvprojx`](https://github.com/NJ-SunJiawei/gd32f4xx-freertos/blob/0076d528ab904a49bb5f5340f137cf89ac44f724/Project/rtosTT.uvprojx) | `10_TT_chip_ram(code+data)` | `GD32F47 0IK` | 54 | `bootloader_run`、`syscfg_bootmode_config` |
| [`rtosTT.uvprojx`](https://github.com/NJ-SunJiawei/gd32f4xx-freertos/blob/0076d528ab904a49bb5f5340f137cf89ac44f724/Project/rtosTT.uvprojx) | `20_TT_ext_sdram(code+data)` | `GD32F47 0IK` | 54 | `bootloader_run`、`syscfg_bootmode_config` |
| [`rtosTT.uvprojx`](https://github.com/NJ-SunJiawei/gd32f4xx-freertos/blob/0076d528ab904a49bb5f5340f137cf89ac44f724/Project/rtosTT.uvprojx) | `21_TT_bootloader` | `GD32F47 0IK` | 54 | `bootloader_run`、`syscfg_bootmode_config` |

### transfer · [xaowang96/Transfer-files-by-Ethernet `41bb9dad4fc6`](https://github.com/xaowang96/Transfer-files-by-Ethernet/tree/41bb9dad4fc68583cce3adaf95c3a42a397ac9d0)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`FreeRTOS.uvprojx`](https://github.com/xaowang96/Transfer-files-by-Ethernet/blob/41bb9dad4fc68583cce3adaf95c3a42a397ac9d0/FreeRTOSTCPServer/USER/FreeRTOS.uvprojx) | `Template` | `STM32F103ZE` | 75 | `FreeRTOS`、`FatFs`、`FatFs-write`、`lwIP`、`FSMC_SRAM_Init`、`my_mem_init` |

### hc-gui · [mark0402/hc32f460-freertos-gui `1a5ae3a7ed12`](https://github.com/mark0402/hc32f460-freertos-gui/tree/1a5ae3a7ed12892ba3da2b465c27de770c66eefc)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`HC32F460Template.uvprojx`](https://github.com/mark0402/hc32f460-freertos-gui/blob/1a5ae3a7ed12892ba3da2b465c27de770c66eefc/project/MDK/HC32F460Template.uvprojx) | `HC32F460Template` | `HC32F460JEUA` | 39 | `FreeRTOS`、`Gui_Start`、`LCD_Init` |

### hc072 · [zzzdaxia/HC32F072-FreeRTOS `9bc57df32e1f`](https://github.com/zzzdaxia/HC32F072-FreeRTOS/tree/9bc57df32e1f25cbc3bcee2a1ba720232a9ea71e)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`HC32F072.uvprojx`](https://github.com/zzzdaxia/HC32F072-FreeRTOS/blob/9bc57df32e1f25cbc3bcee2a1ba720232a9ea71e/HC32F072.uvprojx) | `DemoProject` | `HC32F072KATA` | 48 | `FreeRTOS`、`Led_Task`、`FreeRTOS_TaskCreate` |

### mm031 · [hotsauce1861/MM32_FreeRTOS `2ce6114f4e78`](https://github.com/hotsauce1861/MM32_FreeRTOS/tree/2ce6114f4e78cee19816dd0dea0780dd7d6c2a84)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`IOToggle.uvprojx`](https://github.com/hotsauce1861/MM32_FreeRTOS/blob/2ce6114f4e78cee19816dd0dea0780dd7d6c2a84/keil_prj/IOToggle.uvprojx) | `project` | `MM32F031C8T` | 32 | `FreeRTOS`、`vCreateFlashTasks`、`vTaskCodeLEDOFF` |

### mm103 · [JerryZheng89/FreeRTOS_Demo_MM32 `7fb829f08dbe`](https://github.com/JerryZheng89/FreeRTOS_Demo_MM32/tree/7fb829f08dbef9a0ea043dd25b410404912896a6)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`FreeRTOS_Demo.uvprojx`](https://github.com/JerryZheng89/FreeRTOS_Demo_MM32/blob/7fb829f08dbef9a0ea043dd25b410404912896a6/KEIL_PRJ/FreeRTOS_Demo.uvprojx) | `MM32` | `MM32F103RCT` | 32 | `FreeRTOS`、`vLED_1_Task`、`vLED_2_Task` |

### n32 · [Monchell/N32G452_template `b8d14e18cbb2`](https://github.com/Monchell/N32G452_template/tree/b8d14e18cbb20d973a995c8cd1b1d972935b2e55)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`N32G452_template.uvprojx`](https://github.com/Monchell/N32G452_template/blob/b8d14e18cbb20d973a995c8cd1b1d972935b2e55/Project/N32G452_template.uvprojx) | `N32G452_template` | `N32G452VEL7` | 42 | `FreeRTOS`、`example_task`、`NZ_Delay_init` |

### nrf-ble · [Arain-yu/nimble_freerots `c54ad6115fa1`](https://github.com/Arain-yu/nimble_freerots/tree/c54ad6115fa141d66e0100bfea65d8ff61fe7073)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`project.uvprojx`](https://github.com/Arain-yu/nimble_freerots/blob/c54ad6115fa141d66e0100bfea65d8ff61fe7073/projects/bas_wss_dis/project.uvprojx) | `test` | `nRF52832_xxAA` | 110 | `FreeRTOS`、`NimBLE`、`user_advertise_init`、`user_ble_host_entry` |
| [`project.uvprojx`](https://github.com/Arain-yu/nimble_freerots/blob/c54ad6115fa141d66e0100bfea65d8ff61fe7073/projects/hr_sensor/project.uvprojx) | `test` | `nRF52832_xxAA` | 108 | `FreeRTOS`、`NimBLE`、`user_advertise_init`、`user_ble_host_entry` |
| [`project.uvprojx`](https://github.com/Arain-yu/nimble_freerots/blob/c54ad6115fa141d66e0100bfea65d8ff61fe7073/projects/iBeacon/project.uvprojx) | `test` | `nRF52832_xxAA` | 106 | `FreeRTOS`、`NimBLE`、`user_advertise_init`、`user_ble_host_entry` |

### ntp · [Dan12elion/Embedded-NTP-Server `fce03462a56e`](https://github.com/Dan12elion/Embedded-NTP-Server/tree/fce03462a56e1d6345c1b7570896d9c0fc6bdfbd)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`atk_f407.uvprojx`](https://github.com/Dan12elion/Embedded-NTP-Server/blob/fce03462a56e1d6345c1b7570896d9c0fc6bdfbd/Projects/MDK-ARM/atk_f407.uvprojx) | `lwIP` | `STM32F407ZG` | 96 | `FreeRTOS`、`lwIP`、`ntp_server_run`、`ntp_build_reply` |

### oxygen · [R6bandito/DissolvedOxygen_Meter_STM32F4 `b26965e88879`](https://github.com/R6bandito/DissolvedOxygen_Meter_STM32F4/tree/b26965e88879ad67ab55a9fe6e6e448db9b6ed60)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`Project.uvprojx`](https://github.com/R6bandito/DissolvedOxygen_Meter_STM32F4/blob/b26965e88879ad67ab55a9fe6e6e448db9b6ed60/Project.uvprojx) | `Target 1` | `STM32F407ZGTx` | 180 | `FreeRTOS`、`lwIP`、`FatFs-write`、`FreeModbus`、`cTask_ADC`、`cTask_ETH` |

### qi · [gsiliconk/apm32_wlc_code `7796fd420ad5`](https://github.com/gsiliconk/apm32_wlc_code/tree/7796fd420ad5a273197d353a57e74722b85c5911)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`wlc_code.uvprojx`](https://github.com/gsiliconk/apm32_wlc_code/blob/7796fd420ad5a273197d353a57e74722b85c5911/MDK-ARM/wlc_code.uvprojx) | `wlc_code` | `APM32F103CB` | 58 | `FreeRTOS`、`qi_ping_process`、`qi_power_set_level` |

### at413-gui · [fkrnmb/AT32-LVGL `b4c99292b05b`](https://github.com/fkrnmb/AT32-LVGL/tree/b4c99292b05b16488c5c02e3a7603de78e9d2eb6)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`AT32.uvprojx`](https://github.com/fkrnmb/AT32-LVGL/blob/b4c99292b05b16488c5c02e3a7603de78e9d2eb6/AT32.uvprojx) | `Target_1` | `-AT32F413RCT7` | 208 | `FreeRTOS`、`LVGL`、`_Z14AT32StartStartPv`、`_Z17lv_port_disp_initv` |

### gd407 · [no744/GD32F407_Template `824a1eed5766`](https://github.com/no744/GD32F407_Template/tree/824a1eed576665658157babde8f793dddfd5f442)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`GD32F407.uvprojx`](https://github.com/no744/GD32F407_Template/blob/824a1eed576665658157babde8f793dddfd5f442/Project/GD32F407.uvprojx) | `Target 1` | `GD32F407VE` | 185 | `LVGL`、`example_lvgl_test`、`ui_init` |

### hc136 · [ChJhonas/FreeRTOS-in-HC32L13X `e0cfbf3b3372`](https://github.com/ChJhonas/FreeRTOS-in-HC32L13X/tree/e0cfbf3b3372a39dd24fa33dca245ca6b970e107)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`HC32_FreeRTOS.uvprojx`](https://github.com/ChJhonas/FreeRTOS-in-HC32L13X/blob/e0cfbf3b3372a39dd24fa33dca245ca6b970e107/MDK/HC32_FreeRTOS.uvprojx) | `FreeRTOS` | `HC32L136K8TA` | 45 | `FreeRTOS`、`Led0_task`、`Led1_task` |

### hc196 · [MyLoveJayChou/HC32L19x_BASE_PROJECT_BY_FREERTOS `039aa6cd6cfc`](https://github.com/MyLoveJayChou/HC32L19x_BASE_PROJECT_BY_FREERTOS/tree/039aa6cd6cfcde84aaa4feac8597a3b8e2cf5d98)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`HC32L19X.uvprojx`](https://github.com/MyLoveJayChou/HC32L19x_BASE_PROJECT_BY_FREERTOS/blob/039aa6cd6cfcde84aaa4feac8597a3b8e2cf5d98/MDK-ARM/HC32L19X.uvprojx) | `HC32L19X_BASE` | `HC32L196PCTA` | 63 | `FreeRTOS`、`bsp_display_port_init`、`bsp_oled_text_draw_utf8` |

### iot · [AirMaxSys/stm32l475_freertos_iot `3e700097b11e`](https://github.com/AirMaxSys/stm32l475_freertos_iot/tree/3e700097b11e48f52b6b1ef59596db7245a6f3f0)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`stm32l475_freertos_iot.uvprojx`](https://github.com/AirMaxSys/stm32l475_freertos_iot/blob/3e700097b11e48f52b6b1ef59596db7245a6f3f0/MDK-ARM/stm32l475_freertos_iot.uvprojx) | `stm32l475_freertos_iot` | `STM32L475VETx` | 245 | `FreeRTOS`、`adc_task`、`beep_task` |

### nxp-task · [ExploreEmbedded/LPC1768-FreeRTOS `2162e6ffac4d`](https://github.com/ExploreEmbedded/LPC1768-FreeRTOS/tree/2162e6ffac4d25cb1e3b920a4bd4d0dec934313a)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`RTOS_01.uvproj`](https://github.com/ExploreEmbedded/LPC1768-FreeRTOS/blob/2162e6ffac4d25cb1e3b920a4bd4d0dec934313a/RTOS_TaskSwitching/RTOS_01.uvproj) | `Target 1` | `LPC1768` | 10 | `FreeRTOS`、`UART_Init`、`vPortStartFirstTask` |

## middleware

[middleware_projects.json](../tools/middleware_projects.json)

### at32f402-405 · [ArteryTek/AT32F402_405_Firmware_Library `b7892df432e2`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/tree/b7892df432e2fded996626a4c9363a7ffba62171)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`msc_only_fat32.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f402/examples/usb_host/msc_only_fat32/mdk_v5/msc_only_fat32.uvprojx) | `msc_only_fat32` | `AT32F402RCT7` | 24 | `FatFs`、`usbh_msc_read`、`usbh_msc_write` |
| [`msc_only_fat32.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_host/msc_only_fat32/mdk_v5/msc_only_fat32.uvprojx) | `msc_only_fat32_fs` | `AT32F405RCT7` | 24 | `FatFs`、`usbh_msc_read`、`usbh_msc_write` |
| [`msc_only_fat32.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_host/msc_only_fat32/mdk_v5/msc_only_fat32.uvprojx) | `msc_only_fat32_hs` | `AT32F405RCT7` | 24 | `FatFs`、`usbh_msc_read`、`usbh_msc_write` |
| [`freertos_demo.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/utilities/at32f402_405_freertos_demo/mdk_v5/freertos_demo.uvprojx) | `402_freertos_demo_ac5` | `AT32F402RCT7` | 37 | `FreeRTOS`、`led2_task_function`、`led3_task_function` |
| [`freertos_demo.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/utilities/at32f402_405_freertos_demo/mdk_v5/freertos_demo.uvprojx) | `402_freertos_demo_ac6` | `AT32F402RCT7` | 37 | `FreeRTOS`、`led2_task_function`、`led3_task_function` |
| [`freertos_demo.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/utilities/at32f402_405_freertos_demo/mdk_v5/freertos_demo.uvprojx) | `405_freertos_demo_ac5` | `AT32F405RCT7` | 37 | `FreeRTOS`、`led2_task_function`、`led3_task_function` |
| [`freertos_demo.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/utilities/at32f402_405_freertos_demo/mdk_v5/freertos_demo.uvprojx) | `405_freertos_demo_ac6` | `AT32F405RCT7` | 37 | `FreeRTOS`、`led2_task_function`、`led3_task_function` |

### at32f415-gpio · [ArteryTek/AT32F415_Firmware_Library `169f2de8932d`](https://github.com/ArteryTek/AT32F415_Firmware_Library/tree/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`sdio_fatfs.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/sdio/sdio_fatfs/mdk_v5/sdio_fatfs.uvprojx) | `sdio_fatfs` | `-AT32F415RCT7` | 17 | `FatFs`、`sd_init`、`sd_read_disk` |
| [`msc_only_fat32.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/usb_host/msc_only_fat32/mdk_v5/msc_only_fat32.uvprojx) | `msc_only_fat32` | `-AT32F415RCT7` | 23 | `FatFs`、`usbh_msc_read`、`usbh_msc_write` |
| [`freertos_demo.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/utilities/at32f415_freertos_demo/mdk_v5/freertos_demo.uvprojx) | `freertos_demo_ac5` | `-AT32F415RCT7` | 36 | `FreeRTOS`、`led2_task_function`、`led3_task_function` |
| [`freertos_demo.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/utilities/at32f415_freertos_demo/mdk_v5/freertos_demo.uvprojx) | `freertos_demo_ac6` | `-AT32F415RCT7` | 36 | `FreeRTOS`、`led2_task_function`、`led3_task_function` |

### at32f423 · [ArteryTek/AT32F423_Firmware_Library `a18f83a5e69f`](https://github.com/ArteryTek/AT32F423_Firmware_Library/tree/a18f83a5e69f8c140ac75e694359c08e2973de85)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`msc_only_fat32.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/usb_host/msc_only_fat32/mdk_v5/msc_only_fat32.uvprojx) | `msc_only_fat32` | `-AT32F423VCT7` | 24 | `FatFs`、`usbh_msc_read`、`usbh_msc_write` |
| [`freertos_demo.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/utilities/at32f423_freertos_demo/mdk_v5/freertos_demo.uvprojx) | `freertos_demo_ac5` | `-AT32F423VCT7` | 38 | `FreeRTOS`、`led2_task_function`、`led3_task_function` |
| [`freertos_demo.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/utilities/at32f423_freertos_demo/mdk_v5/freertos_demo.uvprojx) | `freertos_demo_ac6` | `-AT32F423VCT7` | 38 | `FreeRTOS`、`led2_task_function`、`led3_task_function` |

### at32l021 · [ArteryTek/AT32L021_Firmware_Library `14bcd992ee2d`](https://github.com/ArteryTek/AT32L021_Firmware_Library/tree/14bcd992ee2dde1a2218e5e33f132a45a0c6abaf)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`freertos_demo.uvprojx`](https://github.com/ArteryTek/AT32L021_Firmware_Library/blob/14bcd992ee2dde1a2218e5e33f132a45a0c6abaf/utilities/at32l021_freertos_demo/mdk_v5/freertos_demo.uvprojx) | `freertos_demo_ac5` | `AT32L021C8T7` | 35 | `FreeRTOS`、`led2_task_function`、`led3_task_function` |
| [`freertos_demo.uvprojx`](https://github.com/ArteryTek/AT32L021_Firmware_Library/blob/14bcd992ee2dde1a2218e5e33f132a45a0c6abaf/utilities/at32l021_freertos_demo/mdk_v5/freertos_demo.uvprojx) | `freertos_demo_ac6` | `AT32L021C8T7` | 35 | `FreeRTOS`、`led2_task_function`、`led3_task_function` |

### at32wb415 · [ArteryTek/AT32WB415_Firmware_Library `491fe6b757a8`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/tree/491fe6b757a8af7b3a646c897361580487d8b96d)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`msc_only_fat32.uvprojx`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/project/at_start_wb415/examples/usb_host/msc_only_fat32/mdk_v5/msc_only_fat32.uvprojx) | `msc_only_fat32` | `-AT32WB415CCU7-7` | 23 | `FatFs`、`usbh_msc_read`、`usbh_msc_write` |
| [`freertos_demo.uvprojx`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/utilities/at32wb415_freertos_demo/mdk_v5/freertos_demo.uvprojx) | `freertos_demo_ac5` | `-AT32WB415CCU7-7` | 35 | `FreeRTOS`、`led2_task_function`、`led3_task_function` |
| [`freertos_demo.uvprojx`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/utilities/at32wb415_freertos_demo/mdk_v5/freertos_demo.uvprojx) | `freertos_demo_ac6` | `-AT32WB415CCU7-7` | 35 | `FreeRTOS`、`led2_task_function`、`led3_task_function` |

### ch32f20x · [openwch/ch32f20x `d54bae0574c2`](https://github.com/openwch/ch32f20x/tree/d54bae0574c23504c31c40f036718d4320962950)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`FreeRTOS_Core.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/FreeRTOS/FreeRTOS_Core/FreeRTOS_Core.uvprojx) | `CH32F20x` | `CH32F207VC` | 37 | `FreeRTOS`、`task1_task`、`task2_task` |
| [`RT_Thread_Core.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/RT_Thread/RT_Thread_Core/RT_Thread_Core.uvprojx) | `CH32F20x` | `CH32F207VC` | 63 | `RT-Thread`、`keilforge_rt_entry`、`finsh_system_init` |

### m55 · [OpenNuvoton/M55M1BSP `066a66f97d5e`](https://github.com/OpenNuvoton/M55M1BSP/tree/066a66f97d5e7e20b8b4e4faf650db631dd02615)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`LwIP_MQTT.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_MQTT/Keil/LwIP_MQTT.uvprojx) | `LwIP_MQTT` | `M55M1H2LJAE` | 165 | `FreeRTOS`、`lwIP`、`mqtt_client_publish`、`mqtt_client_subscribe` |
| [`LwIP_TCP_EchoClient.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_TCP_EchoClient/Keil/LwIP_TCP_EchoClient.uvprojx) | `LwIP_TCP_EchoClient` | `M55M1H2LJAE` | 62 | `FreeRTOS`、`lwIP`、`tcp_echoclient_netconn_init`、`EMAC_Open` |
| [`LwIP_TCP_EchoServer.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_TCP_EchoServer/Keil/LwIP_TCP_EchoServer.uvprojx) | `LwIP_TCP_EchoServer` | `M55M1H2LJAE` | 62 | `FreeRTOS`、`lwIP`、`tcp_echoserver_netconn_init`、`EMAC_Open` |
| [`LwIP_UDP_EchoClient.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_UDP_EchoClient/Keil/LwIP_UDP_EchoClient.uvprojx) | `LwIP_UDP_EchoClient` | `M55M1H2LJAE` | 62 | `FreeRTOS`、`lwIP`、`udp_echoclient_netconn_init`、`EMAC_Open` |
| [`LwIP_UDP_EchoServer.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_UDP_EchoServer/Keil/LwIP_UDP_EchoServer.uvprojx) | `LwIP_UDP_EchoServer` | `M55M1H2LJAE` | 62 | `FreeRTOS`、`lwIP`、`udp_echoserver_netconn_init`、`EMAC_Open` |
| [`LwIP_httpd_netconn.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_httpd_netconn/Keil/LwIP_httpd_netconn.uvprojx) | `LwIP_httpd_netconn` | `M55M1H2LJAE` | 63 | `FreeRTOS`、`lwIP`、`http_server_netconn_init`、`EMAC_Open` |
| [`LwIP_httpd_socket.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_httpd_socket/Keil/LwIP_httpd_socket.uvprojx) | `LwIP_httpd_socket` | `M55M1H2LJAE` | 63 | `FreeRTOS`、`lwIP`、`http_server_socket_init`、`EMAC_Open` |
| [`LwIP_tftp_client.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_tftp_client/Keil/LwIP_tftp_client.uvprojx) | `LwIP_tftp_client` | `M55M1H2LJAE` | 62 | `FreeRTOS`、`lwIP`、`tftp_client_init`、`EMAC_Open` |
| [`LwIP_tftp_server.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_tftp_server/Keil/LwIP_tftp_server.uvprojx) | `LwIP_tftp_server` | `M55M1H2LJAE` | 62 | `FreeRTOS`、`lwIP`、`tftp_server_init`、`EMAC_Open` |

## artery

[artery_projects.json](../tools/artery_projects.json)

### at32f402-405 · [ArteryTek/AT32F402_405_Firmware_Library `b7892df432e2`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/tree/b7892df432e2fded996626a4c9363a7ffba62171)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`xip_port_read_flash.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f402/examples/qspi/xip_port_read_flash/mdk_v5/xip_port_read_flash.uvprojx) | `xip_port_read_flash` | `AT32F402RCT7` | 12 | `qspi_xip_init`、`qspi_xip_enable` |
| [`xip_port_read_write_sram.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f402/examples/qspi/xip_port_read_write_sram/mdk_v5/xip_port_read_write_sram.uvprojx) | `xip_port_read_write_sram` | `AT32F402RCT7` | 12 | `qspi_xip_init`、`qspi_xip_enable` |
| [`audio.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f402/examples/usb_device/audio/mdk_v5/audio.uvprojx) | `audio` | `AT32F402RCT7` | 27 | `usbd_init`、`audio_codec_init` |
| [`composite_audio_hid.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f402/examples/usb_device/composite_audio_hid/mdk_v5/composite_audio_hid.uvprojx) | `composite_audio_hid` | `AT32F402RCT7` | 24 | `usbd_init`、`audio_codec_init` |
| [`composite_vcp_keyboard.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f402/examples/usb_device/composite_vcp_keyboard/mdk_v5/composite_vcp_keyboard.uvprojx) | `composite_vcp_keyboard` | `AT32F402RCT7` | 22 | `usbd_init`、`keyboard_send_string` |
| [`composite_vcp_msc.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f402/examples/usb_device/composite_vcp_msc/mdk_v5/composite_vcp_msc.uvprojx) | `composite_vcp_msc` | `AT32F402RCT7` | 28 | `usbd_init`、`msc_disk_read` |
| [`custom_hid.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f402/examples/usb_device/custom_hid/mdk_v5/custom_hid.uvprojx) | `custom_hid` | `AT32F402RCT7` | 21 | `usbd_init`、`custom_hid_class_send_report` |
| [`keyboard.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f402/examples/usb_device/keyboard/mdk_v5/keyboard.uvprojx) | `keyboard` | `AT32F402RCT7` | 21 | `usbd_init`、`keyboard_send_string` |
| [`mouse.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f402/examples/usb_device/mouse/mdk_v5/mouse.uvprojx) | `mouse` | `AT32F402RCT7` | 21 | `usbd_init`、`usb_hid_mouse_send` |
| [`msc.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f402/examples/usb_device/msc/mdk_v5/msc.uvprojx) | `msc` | `AT32F402RCT7` | 24 | `usbd_init`、`msc_disk_read` |
| [`printer.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f402/examples/usb_device/printer/mdk_v5/printer.uvprojx) | `printer` | `AT32F402RCT7` | 21 | `usbd_init`、`usb_printer_get_rxdata` |
| [`vcp_loopback.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f402/examples/usb_device/vcp_loopback/mdk_v5/vcp_loopback.uvprojx) | `vcp_loopback` | `AT32F402RCT7` | 22 | `usbd_init`、`usb_vcp_get_rxdata` |
| [`virtual_comport.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f402/examples/usb_device/virtual_comport/mdk_v5/virtual_comport.uvprojx) | `virtual_comport` | `AT32F402RCT7` | 21 | `usbd_init`、`usb_vcp_get_rxdata` |
| [`virtual_msc_iap.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f402/examples/usb_device/virtual_msc_iap/mdk_v5/virtual_msc_iap.uvprojx) | `msc` | `AT32F402RCT7` | 26 | `usbd_init`、`msc_disk_read` |
| [`winusb.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f402/examples/usb_device/winusb/mdk_v5/winusb.uvprojx) | `winusb` | `AT32F402RCT7` | 22 | `usbd_init`、`usb_winusb_get_rxdata` |
| [`cdc.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f402/examples/usb_host/cdc_demo/mdk_v5/cdc.uvprojx) | `cdc` | `AT32F402RCT7` | 21 | `usbh_init`、`cdc_transmit_complete` |
| [`hid_demo.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f402/examples/usb_host/hid_demo/mdk_v5/hid_demo.uvprojx) | `hid_demo` | `AT32F402RCT7` | 23 | `usbh_init`、`usbh_hid_keyboard_decode` |
| [`xip_port_read_flash.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/qspi/xip_port_read_flash/mdk_v5/xip_port_read_flash.uvprojx) | `xip_port_read_flash` | `AT32F405RCT7` | 12 | `qspi_xip_init`、`qspi_xip_enable` |
| [`xip_port_read_write_sram.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/qspi/xip_port_read_write_sram/mdk_v5/xip_port_read_write_sram.uvprojx) | `xip_port_read_write_sram` | `AT32F405RCT7` | 12 | `qspi_xip_init`、`qspi_xip_enable` |
| [`audio.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/audio/mdk_v5/audio.uvprojx) | `audio_fs` | `AT32F405RCT7` | 27 | `usbd_init`、`audio_codec_init` |
| [`audio.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/audio/mdk_v5/audio.uvprojx) | `audio_hs` | `AT32F405RCT7` | 27 | `usbd_init`、`audio_codec_init` |
| [`composite_audio_hid.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/composite_audio_hid/mdk_v5/composite_audio_hid.uvprojx) | `composite_audio_hid_fs` | `AT32F405RCT7` | 24 | `usbd_init`、`audio_codec_init` |
| [`composite_audio_hid.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/composite_audio_hid/mdk_v5/composite_audio_hid.uvprojx) | `composite_audio_hid_hs` | `AT32F405RCT7` | 24 | `usbd_init`、`audio_codec_init` |
| [`composite_vcp_keyboard.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/composite_vcp_keyboard/mdk_v5/composite_vcp_keyboard.uvprojx) | `composite_vcp_keyboard_fs` | `AT32F405RCT7` | 22 | `usbd_init`、`keyboard_send_string` |
| [`composite_vcp_keyboard.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/composite_vcp_keyboard/mdk_v5/composite_vcp_keyboard.uvprojx) | `composite_vcp_keyboard_hs` | `AT32F405RCT7` | 22 | `usbd_init`、`keyboard_send_string` |
| [`composite_vcp_msc.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/composite_vcp_msc/mdk_v5/composite_vcp_msc.uvprojx) | `composite_vcp_msc_fs` | `AT32F405RCT7` | 28 | `usbd_init`、`msc_disk_read` |
| [`composite_vcp_msc.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/composite_vcp_msc/mdk_v5/composite_vcp_msc.uvprojx) | `composite_vcp_msc_hs` | `AT32F405RCT7` | 28 | `usbd_init`、`msc_disk_read` |
| [`custom_hid.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/custom_hid/mdk_v5/custom_hid.uvprojx) | `custom_hid_fs` | `AT32F405RCT7` | 21 | `usbd_init`、`custom_hid_class_send_report` |
| [`custom_hid.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/custom_hid/mdk_v5/custom_hid.uvprojx) | `custom_hid_hs` | `AT32F405RCT7` | 21 | `usbd_init`、`custom_hid_class_send_report` |
| [`keyboard.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/keyboard/mdk_v5/keyboard.uvprojx) | `keyboard_fs` | `AT32F405RCT7` | 21 | `usbd_init`、`keyboard_send_string` |
| [`keyboard.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/keyboard/mdk_v5/keyboard.uvprojx) | `keyboard_hs` | `AT32F405RCT7` | 21 | `usbd_init`、`keyboard_send_string` |
| [`mouse.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/mouse/mdk_v5/mouse.uvprojx) | `mouse_fs` | `AT32F405RCT7` | 21 | `usbd_init`、`usb_hid_mouse_send` |
| [`mouse.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/mouse/mdk_v5/mouse.uvprojx) | `mouse_hs` | `AT32F405RCT7` | 21 | `usbd_init`、`usb_hid_mouse_send` |
| [`msc.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/msc/mdk_v5/msc.uvprojx) | `msc_fs` | `AT32F405RCT7` | 24 | `usbd_init`、`msc_disk_read` |
| [`msc.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/msc/mdk_v5/msc.uvprojx) | `msc_hs` | `AT32F405RCT7` | 24 | `usbd_init`、`msc_disk_read` |
| [`printer.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/printer/mdk_v5/printer.uvprojx) | `printer_fs` | `AT32F405RCT7` | 21 | `usbd_init`、`usb_printer_get_rxdata` |
| [`printer.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/printer/mdk_v5/printer.uvprojx) | `printer_hs` | `AT32F405RCT7` | 21 | `usbd_init`、`usb_printer_get_rxdata` |
| [`two_otg_device_demo.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/two_otg_device_demo/mdk_v5/two_otg_device_demo.uvprojx) | `two_otg_device_demo` | `AT32F405RCT7` | 24 | `usbd_init`、`custom_hid_class_send_report` |
| [`vcp_loopback.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/vcp_loopback/mdk_v5/vcp_loopback.uvprojx) | `vcp_loopback_fs` | `AT32F405RCT7` | 22 | `usbd_init`、`usb_vcp_get_rxdata` |
| [`vcp_loopback.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/vcp_loopback/mdk_v5/vcp_loopback.uvprojx) | `vcp_loopback_hs` | `AT32F405RCT7` | 22 | `usbd_init`、`usb_vcp_get_rxdata` |
| [`virtual_comport.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/virtual_comport/mdk_v5/virtual_comport.uvprojx) | `virtual_comport_fs` | `AT32F405RCT7` | 21 | `usbd_init`、`usb_vcp_get_rxdata` |
| [`virtual_comport.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/virtual_comport/mdk_v5/virtual_comport.uvprojx) | `virtual_comport_hs` | `AT32F405RCT7` | 21 | `usbd_init`、`usb_vcp_get_rxdata` |
| [`virtual_msc_iap.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/virtual_msc_iap/mdk_v5/virtual_msc_iap.uvprojx) | `msc_iap_fs` | `AT32F405RCT7` | 26 | `usbd_init`、`msc_disk_read` |
| [`virtual_msc_iap.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/virtual_msc_iap/mdk_v5/virtual_msc_iap.uvprojx) | `msc_iap_hs` | `AT32F405RCT7` | 26 | `usbd_init`、`msc_disk_read` |
| [`winusb.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/winusb/mdk_v5/winusb.uvprojx) | `winusb_fs` | `AT32F405RCT7` | 22 | `usbd_init`、`usb_winusb_get_rxdata` |
| [`winusb.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_device/winusb/mdk_v5/winusb.uvprojx) | `winusb_hs` | `AT32F405RCT7` | 22 | `usbd_init`、`usb_winusb_get_rxdata` |
| [`cdc.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_host/cdc_demo/mdk_v5/cdc.uvprojx) | `cdc_fs` | `AT32F405RCT7` | 21 | `usbh_init`、`cdc_transmit_complete` |
| [`cdc.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_host/cdc_demo/mdk_v5/cdc.uvprojx) | `cdc_hs` | `AT32F405RCT7` | 21 | `usbh_init`、`cdc_transmit_complete` |
| [`hid_demo.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_host/hid_demo/mdk_v5/hid_demo.uvprojx) | `hid_demo_fs` | `AT32F405RCT7` | 23 | `usbh_init`、`usbh_hid_keyboard_decode` |
| [`hid_demo.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_host/hid_demo/mdk_v5/hid_demo.uvprojx) | `hid_demo_hs` | `AT32F405RCT7` | 23 | `usbh_init`、`usbh_hid_keyboard_decode` |
| [`two_otg_host_demo.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/project/at_start_f405/examples/usb_host/two_otg_host_demo/mdk_v5/two_otg_host_demo.uvprojx) | `two_otg_host_demo` | `AT32F402RCT7` | 27 | `usbh_init`、`msc_bot_scsi_init` |
| [`bootloader.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/utilities/at32f402_405_usart_iap_demo/source_code/bootloader/mdk_v5/bootloader.uvprojx) | `at_start_f402` | `AT32F402RCT7` | 16 | `iap_upgrade_app_handle` |
| [`bootloader.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/utilities/at32f402_405_usart_iap_demo/source_code/bootloader/mdk_v5/bootloader.uvprojx) | `at_start_f405` | `AT32F405RCT7` | 16 | `iap_upgrade_app_handle` |
| [`bootloader.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/utilities/at32f402_405_usb_iap_demo/source_code/bootloader/mdk_v5/bootloader.uvprojx) | `at_start_f402` | `AT32F402RCT7` | 21 | `iap_data_write` |
| [`bootloader.uvprojx`](https://github.com/ArteryTek/AT32F402_405_Firmware_Library/blob/b7892df432e2fded996626a4c9363a7ffba62171/utilities/at32f402_405_usb_iap_demo/source_code/bootloader/mdk_v5/bootloader.uvprojx) | `at_start_f405` | `AT32F405RCT7` | 21 | `iap_data_write` |

### at32f415-gpio · [ArteryTek/AT32F415_Firmware_Library `169f2de8932d`](https://github.com/ArteryTek/AT32F415_Firmware_Library/tree/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`emmc_card.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/sdio/emmc_card/mdk_v5/emmc_card.uvprojx) | `emmc_card` | `-AT32F415RCT7` | 13 | `sd_block_read`、`sd_block_write` |
| [`sd_mmc_card.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/sdio/sd_mmc_card/mdk_v5/sd_mmc_card.uvprojx) | `sd_mmc_card` | `-AT32F415RCT7` | 13 | `sd_block_read`、`sd_block_write` |
| [`audio.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/usb_device/audio/mdk_v5/audio.uvprojx) | `audio` | `-AT32F415RCT7` | 23 | `usbd_init`、`audio_codec_init` |
| [`composite_audio_hid.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/usb_device/composite_audio_hid/mdk_v5/composite_audio_hid.uvprojx) | `composite_audio_hid` | `-AT32F415RCT7` | 23 | `usbd_init`、`audio_codec_init` |
| [`composite_vcp_keyboard.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/usb_device/composite_vcp_keyboard/mdk_v5/composite_vcp_keyboard.uvprojx) | `composite_vcp_keyboard` | `-AT32F415RCT7` | 19 | `usbd_init`、`keyboard_send_string` |
| [`composite_vcp_msc.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/usb_device/composite_vcp_msc/mdk_v5/composite_vcp_msc.uvprojx) | `vcp_msc` | `-AT32F415RCT7` | 23 | `usbd_init`、`msc_disk_read` |
| [`custom_hid.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/usb_device/custom_hid/mdk_v5/custom_hid.uvprojx) | `custom_hid` | `-AT32F415RCT7` | 19 | `usbd_init`、`custom_hid_class_send_report` |
| [`keyboard.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/usb_device/keyboard/mdk_v5/keyboard.uvprojx) | `keyboard` | `-AT32F415RCT7` | 19 | `usbd_init`、`keyboard_send_string` |
| [`mouse.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/usb_device/mouse/mdk_v5/mouse.uvprojx) | `mouse` | `-AT32F415RCT7` | 20 | `usbd_init`、`usb_hid_mouse_send` |
| [`msc.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/usb_device/msc/mdk_v5/msc.uvprojx) | `msc` | `-AT32F415RCT7` | 22 | `usbd_init`、`msc_disk_read` |
| [`printer.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/usb_device/printer/mdk_v5/printer.uvprojx) | `printer` | `-AT32F415RCT7` | 19 | `usbd_init`、`usb_printer_get_rxdata` |
| [`vcp_loopback.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/usb_device/vcp_loopback/mdk_v5/vcp_loopback.uvprojx) | `vcp_loopback` | `-AT32F415RCT7` | 21 | `usbd_init`、`usb_vcp_get_rxdata` |
| [`virtual_comport.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/usb_device/virtual_comport/mdk_v5/virtual_comport.uvprojx) | `virtual_comport` | `-AT32F415RCT7` | 21 | `usbd_init`、`usb_vcp_get_rxdata` |
| [`virtual_msc_iap.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/usb_device/virtual_msc_iap/mdk_v5/virtual_msc_iap.uvprojx) | `msc` | `-AT32F415RCT7` | 24 | `usbd_init`、`msc_disk_read` |
| [`winusb.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/usb_device/winusb/mdk_v5/winusb.uvprojx) | `winusb` | `-AT32F415RCT7` | 21 | `usbd_init`、`usb_winusb_get_rxdata` |
| [`cdc.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/usb_host/cdc_demo/mdk_v5/cdc.uvprojx) | `cdc` | `-AT32F415RCT7` | 20 | `usbh_init`、`cdc_transmit_complete` |
| [`hid_demo.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/project/at_start_f415/examples/usb_host/hid_demo/mdk_v5/hid_demo.uvprojx) | `hid_demo` | `-AT32F415RCT7` | 21 | `usbh_init`、`usbh_hid_keyboard_decode` |
| [`bootloader.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/utilities/at32f415_usart_iap_demo/source_code/bootloader/mdk_v5/bootloader.uvprojx) | `bootloader` | `-AT32F415RCT7` | 16 | `iap_upgrade_app_handle` |
| [`bootloader.uvprojx`](https://github.com/ArteryTek/AT32F415_Firmware_Library/blob/169f2de8932dcb0d96e42bc7f58e53bb3fcdeef1/utilities/at32f415_usb_iap_demo/source_code/bootloader/mdk_v5/bootloader.uvprojx) | `bootloader` | `-AT32F415RCT7` | 20 | `iap_data_write` |

### at32f423 · [ArteryTek/AT32F423_Firmware_Library `a18f83a5e69f`](https://github.com/ArteryTek/AT32F423_Firmware_Library/tree/a18f83a5e69f8c140ac75e694359c08e2973de85)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`audio.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/usb_device/audio/mdk_v5/audio.uvprojx) | `audio` | `-AT32F423VCT7` | 27 | `usbd_init`、`audio_codec_init` |
| [`composite_audio_hid.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/usb_device/composite_audio_hid/mdk_v5/composite_audio_hid.uvprojx) | `composite_audio_hid` | `-AT32F423VCT7` | 24 | `usbd_init`、`audio_codec_init` |
| [`composite_vcp_keyboard.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/usb_device/composite_vcp_keyboard/mdk_v5/composite_vcp_keyboard.uvprojx) | `composite_vcp_keyboard` | `-AT32F423VCT7` | 22 | `usbd_init`、`keyboard_send_string` |
| [`composite_vcp_msc.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/usb_device/composite_vcp_msc/mdk_v5/composite_vcp_msc.uvprojx) | `composite_vcp_msc` | `-AT32F423VCT7` | 28 | `usbd_init`、`msc_disk_read` |
| [`custom_hid.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/usb_device/custom_hid/mdk_v5/custom_hid.uvprojx) | `custom_hid` | `-AT32F423VCT7` | 21 | `usbd_init`、`custom_hid_class_send_report` |
| [`keyboard.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/usb_device/keyboard/mdk_v5/keyboard.uvprojx) | `keyboard` | `-AT32F423VCT7` | 21 | `usbd_init`、`keyboard_send_string` |
| [`mouse.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/usb_device/mouse/mdk_v5/mouse.uvprojx) | `mouse` | `-AT32F423VCT7` | 21 | `usbd_init`、`usb_hid_mouse_send` |
| [`msc.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/usb_device/msc/mdk_v5/msc.uvprojx) | `msc` | `-AT32F423VCT7` | 24 | `usbd_init`、`msc_disk_read` |
| [`printer.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/usb_device/printer/mdk_v5/printer.uvprojx) | `printer` | `-AT32F423VCT7` | 21 | `usbd_init`、`usb_printer_get_rxdata` |
| [`vcp_loopback.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/usb_device/vcp_loopback/mdk_v5/vcp_loopback.uvprojx) | `vcp_loopback` | `-AT32F423VCT7` | 22 | `usbd_init`、`usb_vcp_get_rxdata` |
| [`virtual_comport.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/usb_device/virtual_comport/mdk_v5/virtual_comport.uvprojx) | `virtual_comport` | `-AT32F423VCT7` | 21 | `usbd_init`、`usb_vcp_get_rxdata` |
| [`virtual_msc_iap.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/usb_device/virtual_msc_iap/mdk_v5/virtual_msc_iap.uvprojx) | `msc` | `-AT32F423VCT7` | 26 | `usbd_init`、`msc_disk_read` |
| [`winusb.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/usb_device/winusb/mdk_v5/winusb.uvprojx) | `winusb` | `-AT32F423VCT7` | 22 | `usbd_init`、`usb_winusb_get_rxdata` |
| [`cdc.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/usb_host/cdc_demo/mdk_v5/cdc.uvprojx) | `cdc` | `-AT32F423VCT7` | 21 | `usbh_init`、`cdc_transmit_complete` |
| [`hid_demo.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/usb_host/hid_demo/mdk_v5/hid_demo.uvprojx) | `hid_demo` | `-AT32F423VCT7` | 23 | `usbh_init`、`usbh_hid_keyboard_decode` |
| [`lcd_8bit.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/xmc/lcd_8bit/mdk_v5/lcd_8bit.uvprojx) | `lcd_8bit` | `-AT32F423VCT7` | 12 | `xmc_nor_sram_init`、`lcd_init` |
| [`lcd_touch_16bit.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/xmc/lcd_touch_16bit/mdk_v5/lcd_touch_16bit.uvprojx) | `lcd_touch_16bit` | `-AT32F423VCT7` | 14 | `xmc_nor_sram_init`、`lcd_init` |
| [`psram.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/project/at_start_f423/examples/xmc/psram/mdk_v5/psram.uvprojx) | `psram` | `-AT32F423VCT7` | 12 | `xmc_nor_sram_init`、`psram_readbuffer` |
| [`bootloader.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/utilities/at32f423_usart_iap_demo/source_code/bootloader/mdk_v5/bootloader.uvprojx) | `bootloader` | `-AT32F423VCT7` | 16 | `iap_upgrade_app_handle` |
| [`bootloader.uvprojx`](https://github.com/ArteryTek/AT32F423_Firmware_Library/blob/a18f83a5e69f8c140ac75e694359c08e2973de85/utilities/at32f423_usb_iap_demo/source_code/bootloader/mdk_v5/bootloader.uvprojx) | `bootloader` | `-AT32F423VCT7` | 21 | `iap_data_write` |

### at32l021 · [ArteryTek/AT32L021_Firmware_Library `14bcd992ee2d`](https://github.com/ArteryTek/AT32L021_Firmware_Library/tree/14bcd992ee2dde1a2218e5e33f132a45a0c6abaf)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`bootloader.uvprojx`](https://github.com/ArteryTek/AT32L021_Firmware_Library/blob/14bcd992ee2dde1a2218e5e33f132a45a0c6abaf/utilities/at32l021_usart_iap_demo/source_code/bootloader/mdk_v5/bootloader.uvprojx) | `bootloader` | `AT32L021C8T7` | 16 | `iap_upgrade_app_handle` |

### at32wb415 · [ArteryTek/AT32WB415_Firmware_Library `491fe6b757a8`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/tree/491fe6b757a8af7b3a646c897361580487d8b96d)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`composite_vcp_keyboard.uvprojx`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/project/at_start_wb415/examples/usb_device/composite_vcp_keyboard/mdk_v5/composite_vcp_keyboard.uvprojx) | `composite_vcp_keyboard` | `-AT32WB415CCU7-7` | 19 | `usbd_init`、`keyboard_send_string` |
| [`composite_vcp_msc.uvprojx`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/project/at_start_wb415/examples/usb_device/composite_vcp_msc/mdk_v5/composite_vcp_msc.uvprojx) | `composite_vcp_msc` | `-AT32WB415CCU7-7` | 22 | `usbd_init`、`msc_disk_read` |
| [`custom_hid.uvprojx`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/project/at_start_wb415/examples/usb_device/custom_hid/mdk_v5/custom_hid.uvprojx) | `custom_hid` | `-AT32WB415CCU7-7` | 19 | `usbd_init`、`custom_hid_class_send_report` |
| [`keyboard.uvprojx`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/project/at_start_wb415/examples/usb_device/keyboard/mdk_v5/keyboard.uvprojx) | `keyboard` | `-AT32WB415CCU7-7` | 19 | `usbd_init`、`keyboard_send_string` |
| [`mouse.uvprojx`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/project/at_start_wb415/examples/usb_device/mouse/mdk_v5/mouse.uvprojx) | `mouse` | `-AT32WB415CCU7-7` | 20 | `usbd_init`、`usb_hid_mouse_send` |
| [`msc.uvprojx`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/project/at_start_wb415/examples/usb_device/msc/mdk_v5/msc.uvprojx) | `msc` | `-AT32WB415CCU7-7` | 22 | `usbd_init`、`msc_disk_read` |
| [`printer.uvprojx`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/project/at_start_wb415/examples/usb_device/printer/mdk_v5/printer.uvprojx) | `printer` | `-AT32WB415CCU7-7` | 19 | `usbd_init`、`usb_printer_get_rxdata` |
| [`vcp_loopback.uvprojx`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/project/at_start_wb415/examples/usb_device/vcp_loopback/mdk_v5/vcp_loopback.uvprojx) | `vcp_loopback` | `-AT32WB415CCU7-7` | 21 | `usbd_init`、`usb_vcp_get_rxdata` |
| [`virtual_comport.uvprojx`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/project/at_start_wb415/examples/usb_device/virtual_comport/mdk_v5/virtual_comport.uvprojx) | `virtual_comport` | `-AT32WB415CCU7-7` | 21 | `usbd_init`、`usb_vcp_get_rxdata` |
| [`virtual_msc_iap.uvprojx`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/project/at_start_wb415/examples/usb_device/virtual_msc_iap/mdk_v5/virtual_msc_iap.uvprojx) | `msc` | `-AT32WB415CCU7-7` | 24 | `usbd_init`、`msc_disk_read` |
| [`winusb.uvprojx`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/project/at_start_wb415/examples/usb_device/winusb/mdk_v5/winusb.uvprojx) | `winusb` | `-AT32WB415CCU7-7` | 21 | `usbd_init`、`usb_winusb_get_rxdata` |
| [`cdc.uvprojx`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/project/at_start_wb415/examples/usb_host/cdc_demo/mdk_v5/cdc.uvprojx) | `cdc` | `-AT32WB415CCU7-7` | 19 | `usbh_init`、`cdc_transmit_complete` |
| [`hid_demo.uvprojx`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/project/at_start_wb415/examples/usb_host/hid_demo/mdk_v5/hid_demo.uvprojx) | `hid_demo` | `-AT32WB415CCU7-7` | 21 | `usbh_init`、`usbh_hid_keyboard_decode` |
| [`bootloader.uvprojx`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/utilities/at32wb415_usart_iap_demo/source_code/bootloader/mdk_v5/bootloader.uvprojx) | `bootloader` | `-AT32WB415CCU7-7` | 16 | `iap_upgrade_app_handle` |
| [`bootloader.uvprojx`](https://github.com/ArteryTek/AT32WB415_Firmware_Library/blob/491fe6b757a8af7b3a646c897361580487d8b96d/utilities/at32wb415_usb_iap_demo/source_code/bootloader/mdk_v5/bootloader.uvprojx) | `bootloader` | `-AT32WB415CCU7-7` | 20 | `iap_data_write` |

## boards

[board_projects.json](../tools/board_projects.json)

### ch32f20x · [openwch/ch32f20x `d54bae0574c2`](https://github.com/openwch/ch32f20x/tree/d54bae0574c23504c31c40f036718d4320962950)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/CAN/Networking/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203C8` | 31 | `CAN_Init`、`CAN_FIFORelease` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/DVP/DVP_TFTLCD/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203RC` | 33 | `DVP_Init`、`DMA_SRAMLCD_Init` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/FSMC/LCD/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203RC` | 32 | `LCD_Init`、`LCD_Clear` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/FSMC/NANDFLASH/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203RC` | 32 | `NAND_Init`、`NAND_ReadPageWithEcc` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/FSMC/SRAM/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203RC` | 31 | `FSMC_SRAM_Init` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/IAP/USB_UART/CH32F20x_APP/CH32F203_APP/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203C8` | 43 | `APP_2_IAP` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/IAP/USB_UART/CH32F20x_IAP/CH32F20x_IAP/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203RC` | 43 | `CH32_IAP_Program`、`IAP_2_APP` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/SDIO/SDIO_SD/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203C8` | 32 | `SD_ReadDisk`、`SD_WriteDisk` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/SDIO/SDIO_eMMC/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203C8` | 32 | `SD_ReadDisk`、`SD_WriteDisk` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/SPI/SPI_LCD/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203C8` | 34 | `LCD_Init`、`LCD_drawImageWithSize` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBD/CH372/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203RC` | 43 | `USB_Init`、`USBD_Data_Setup` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBD/CompatibilityHID/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203RC` | 44 | `USB_Init`、`USBD_Data_Setup` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBD/CompositeKM/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203RC` | 44 | `USB_Init`、`USBD_Data_Setup` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBD/MSC_CD-ROM/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203RC` | 45 | `USB_Init`、`USBD_Data_Setup` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBD/MSC_U-Disk/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203RC` | 46 | `USB_Init`、`USBD_Data_Setup` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBD/SimulateCDC-HID/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203C8` | 44 | `USB_Init`、`USBD_Data_Setup` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBD/SimulateCDC/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203C8` | 44 | `USB_Init`、`USBD_Data_Setup` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBFS/DEVICE/CH372Device/CH32F20x.uvprojx) | `CH32F20x` | `CH32F207VC` | 33 | `USBFS_Device_Init`、`USBFS_RCC_Init` |
| [`CompatibilityHID_FS.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBFS/DEVICE/CompatibilityHID/CompatibilityHID_FS.uvprojx) | `CH32F20x` | `CH32F203C8` | 34 | `USBFS_Device_Init`、`USBFS_RCC_Init` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBFS/DEVICE/CompositeKM/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203C8` | 34 | `USBFS_Device_Init`、`USBFS_RCC_Init` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBFS/DEVICE/MSC_CD-ROM/CH32F20x.uvprojx) | `CH32F20x` | `CH32F207VC` | 35 | `USBFS_Device_Init`、`USBFS_RCC_Init` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBFS/DEVICE/MSC_U-Disk/CH32F20x.uvprojx) | `CH32F20x` | `CH32F207VC` | 36 | `USBFS_Device_Init`、`USBFS_RCC_Init` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBFS/DEVICE/SimulateCDC-HID/CH32F20x.uvprojx) | `CH32F20x` | `CH32F207VC` | 34 | `USBFS_Device_Init`、`USBFS_RCC_Init` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBFS/DEVICE/SimulateCDC/CH32F20x.uvprojx) | `CH32F20x` | `CH32F207VC` | 34 | `USBFS_Device_Init`、`USBFS_RCC_Init` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBFS/HOST_IAP/APP/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203RC` | 31 | `DBGMCU_GetCHIPID`、`USART_Printf_Init` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBFS/HOST_IAP/HOST_IAP/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203C8` | 34 | `CH103LibInit`、`IAP_Main_Deal` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBFS/HOST_KM/CH32F20x.uvprojx) | `CH32F20x` | `CH32F207VC` | 36 | `USBFS_Host_Init`、`HID_SetReport` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBFS/HOST_MTP_FileSystem/CH32F20x.uvprojx) | `CH32F20x` | `CH32F207VC` | 34 | `MTP_Init_Process`、`MTP_RecvData` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBFS/HOST_Udisk/CH32F20x.uvprojx) | `CH32F20x` | `CH32F207VC` | 38 | `CH103LibInit`、`CH103FileOpen` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBHS/DEVICE/CH372Device/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203RC` | 33 | `USBHS_Device_Init`、`USBHS_RCC_Init` |
| [`CompatibilityHID.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBHS/DEVICE/CompatibilityHID/CompatibilityHID.uvprojx) | `CH32F20x` | `CH32F207VC` | 34 | `USBHS_Device_Init`、`USBHS_RCC_Init` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBHS/DEVICE/CompositeKM/CH32F20x.uvprojx) | `CH32F20x` | `CH32F207VC` | 34 | `USBHS_Device_Init`、`USBHS_RCC_Init` |
| [`MSC_CD-ROM.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBHS/DEVICE/MSC_CD-ROM/MSC_CD-ROM.uvprojx) | `CH32F20x` | `CH32F203RC` | 35 | `USBHS_Device_Init`、`USBHS_RCC_Init` |
| [`MSC_U-Disk.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBHS/DEVICE/MSC_U-Disk/MSC_U-Disk.uvprojx) | `CH32F20x` | `CH32F203RC` | 36 | `USBHS_Device_Init`、`USBHS_RCC_Init` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBHS/DEVICE/SimulateCDC-HID/CH32F20x.uvprojx) | `CH32F20x` | `CH32F207VC` | 34 | `USBHS_Device_Init`、`USBHS_RCC_Init` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBHS/DEVICE/SimulateCDC/CH32F20x.uvprojx) | `CH32F20x` | `CH32F207VC` | 34 | `USBHS_Device_Init`、`USBHS_RCC_Init` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBHS/HOST_IAP/APP/CH32F20x.uvprojx) | `CH32F20x` | `CH32F203RC` | 31 | `DBGMCU_GetCHIPID`、`USART_Printf_Init` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBHS/HOST_IAP/HOST_IAP/CH32F20x.uvprojx) | `CH32F20x` | `CH32F207VC` | 34 | `CH103LibInit`、`IAP_Main_Deal` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBHS/HOST_KM/CH32F20x.uvprojx) | `CH32F20x` | `CH32F207VC` | 36 | `USBHS_Host_Init`、`HID_SetReport` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBHS/HOST_MTP_FileSystem/CH32F20x.uvprojx) | `CH32F20x` | `CH32F207VC` | 34 | `MTP_Init_Process`、`MTP_RecvData` |
| [`CH32F20x.uvprojx`](https://github.com/openwch/ch32f20x/blob/d54bae0574c23504c31c40f036718d4320962950/EVT/EXAM/USB/USBHS/HOST_Udisk/CH32F20x.uvprojx) | `CH32F20x` | `CH32F207VC` | 38 | `CH103LibInit`、`CH103FileOpen` |

### m55 · [OpenNuvoton/M55M1BSP `066a66f97d5e`](https://github.com/OpenNuvoton/M55M1BSP/tree/066a66f97d5e7e20b8b4e4faf650db631dd02615)

| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |
| --- | --- | --- | ---: | --- |
| [`Blinky.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/FreeRTOS/Blinky/Keil/Blinky.uvprojx) | `Blinky` | `M55M1H2LJAE` | 25 | `FreeRTOS`、`main_full`、`vApplicationTickHook` |
| [`TicklessIdle.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/FreeRTOS/TicklessIdle/Keil/TicklessIdle.uvprojx) | `TicklessIdle` | `M55M1H2LJAE` | 19 | `FreeRTOS`、`PowerDownFunction`、`RTC_SetAlarmDateAndTime` |
| [`Jpeg_Display.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/Jpeg_Display/Keil/Jpeg_Display.uvprojx) | `Jpeg_Display` | `M55M1H2LJAE` | 81 | `FatFs-read`、`jpeg_read_header`、`jpeg_start_decompress` |
| [`LwIP_SSL_Client.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_SSL_Client/Keil/LwIP_SSL_Client.uvprojx) | `LwIP_SSL_Client` | `M55M1H2LJAE` | 151 | `FreeRTOS`、`lwIP`、`mbedtls_ssl_handshake`、`lwip_connect` |
| [`LwIP_SSL_Server.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/LwIP_SSL_Server/Keil/LwIP_SSL_Server.uvprojx) | `LwIP_SSL_Server` | `M55M1H2LJAE` | 151 | `FreeRTOS`、`lwIP`、`mbedtls_ssl_handshake`、`lwip_accept` |
| [`MP3_Recorder.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/MP3_Recorder/Keil/MP3_Recorder.uvprojx) | `MP3_Recorder_SDH` | `M55M1H2LJAE` | 45 | `FatFs`、`shine_encode_buffer_interleaved`、`MP3_Storage_Init` |
| [`MP3_Recorder.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/MP3_Recorder/Keil/MP3_Recorder.uvprojx) | `MP3_Recorder_USBH` | `M55M1H2LJAE` | 53 | `FatFs`、`shine_encode_buffer_interleaved`、`MP3_Storage_Init` |
| [`NuvotonAudioGUI_Firmware.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/NuvotonAudioGUI_Firmware/Keil/NuvotonAudioGUI_Firmware.uvprojx) | `NuvotonAudioGUI_Firmware` | `M55M1H2LJAE` | 22 | `AudioDeviceCtrl`、`HSUSBD_Init` |
| [`WiFi_bypass.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/WiFi_bypass/Keil/WiFi_bypass.uvprojx) | `WiFi_bypass` | `M55M1H2LJAE` | 8 | `UART_Open`、`UART_Write` |
| [`xmodem.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/NuMaker-M55M1/xmodem/Keil/xmodem.uvprojx) | `xmodem` | `M55M1H2LJAE` | 9 | `XmodemRecv`、`XmodemSend` |
| [`EBI_NOR.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/EBI_NOR/Keil/EBI_NOR.uvprojx) | `EBI_NOR` | `M55M1H2LJAE` | 9 | `EBI_Open`、`NOR_MX29LV320T_READ` |
| [`EBI_SRAM.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/EBI_SRAM/Keil/EBI_SRAM.uvprojx) | `EBI_SRAM` | `M55M1H2LJAE` | 10 | `AccessEBIWithPDMA`、`EBI_Open` |
| [`HSUSBD_Audio20_Headset.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/HSUSBD_Audio20_Headset/Keil/HSUSBD_Audio20_Headset.uvprojx) | `HSUSBD_Audio20_Headset` | `M55M1H2LJAE` | 18 | `AudioStartPlay`、`AudioStartRecord` |
| [`HSUSBD_MassStorage_SD.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/HSUSBD_MassStorage_SD/Keil/HSUSBD_MassStorage_SD.uvprojx) | `HSUSBD_MassStorage_SD` | `M55M1H2LJAE` | 12 | `MSC_ReadMedia`、`MSC_ProcessCmd` |
| [`HSUSBD_RNDIS.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/HSUSBD_RNDIS/Keil/HSUSBD_RNDIS.uvprojx) | `HSUSBD_RNDIS` | `M55M1H2LJAE` | 17 | `RNDIS_ClassRequest`、`RNDIS_InData` |
| [`HSUSBD_Video_CAM.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/HSUSBD_Video_CAM/Keil/HSUSBD_Video_CAM.uvprojx) | `HSUSBD_Video_CAM` | `M55M1H2LJAE` | 14 | `UVC_Init`、`UVC_SendImage` |
| [`HSUSBH_USBH_SPIM_Writer.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/HSUSBH_USBH_SPIM_Writer/Keil/HSUSBH_USBH_SPIM_Writer.uvprojx) | `HSUSBH_USBH_SPIM_Writer` | `M55M1H2LJAE` | 20 | `FatFs-read`、`SPIM_DMA_Write`、`usbh_umas_init` |
| [`HSUSBH_USBH_UAC_HID.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/HSUSBH_USBH_UAC_HID/Keil/HSUSBH_USBH_UAC_HID.uvprojx) | `HSUSBH_USBH_UAC_HID` | `M55M1H2LJAE` | 20 | `usbh_uac_init`、`usbh_hid_init` |
| [`HSUSBH_USBH_UVC.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/HSUSBH_USBH_UVC/Keil/HSUSBH_USBH_UVC.uvprojx) | `HSUSBH_USBH_UVC` | `M55M1H2LJAE` | 84 | `usbh_uvc_start_streaming`、`jpeg_read_header` |
| [`HSUSBH_USBH_VCOM_MassStorage.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/HSUSBH_USBH_VCOM_MassStorage/Keil/HSUSBH_USBH_VCOM_MassStorage.uvprojx) | `HSUSBH_USBH_VCOM_MassStorage` | `M55M1H2LJAE` | 21 | `FatFs`、`usbh_cdc_init`、`usbh_umas_init` |
| [`I2S_MP3Player.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/I2S_MP3Player/Keil/I2S_MP3Player.uvprojx) | `I2S_MP3Player` | `M55M1H2LJAE` | 31 | `FatFs-read`、`MP3Player`、`I2S_Open` |
| [`I2S_WAVEPlayer.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/I2S_WAVEPlayer/Keil/I2S_WAVEPlayer.uvprojx) | `I2S_WAVEPlayer` | `M55M1H2LJAE` | 17 | `FatFs-read`、`WAVPlayer`、`I2S_Open` |
| [`QSPI_QuadMode_Flash.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/QSPI_QuadMode_Flash/Keil/QSPI_QuadMode_Flash.uvprojx) | `QSPI_QuadMode_Flash` | `M55M1H2LJAE` | 10 | `QSPI_Open`、`QSPI_SetBusClock` |
| [`SDH_FATFS.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/SDH_FATFS/Keil/SDH_FATFS.uvprojx) | `SDH_FATFS` | `M55M1H2LJAE` | 13 | `FatFs`、`SDH_Open`、`f_sync` |
| [`SPIM_DMM.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/SPIM_DMM/Keil/SPIM_DMM.uvprojx) | `SPIM_DMM` | `M55M1H2LJAE` | 10 | `SPIM_EnterDirectMapMode`、`SPIM_DMA_Write` |
| [`SPIM_HYPER_RW_MemMap.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/SPIM_HYPER_RW_MemMap/Keil/SPIM_HYPER_RW_MemMap.uvprojx) | `SPIM_HYPER_RW_MemMap` | `M55M1H2LJAE` | 11 | `SPIM_HYPER_DMARead`、`SPIM_HYPER_DMAWrite` |
| [`USBD_CCID.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/USBD_CCID/Keil/USBD_CCID.uvprojx) | `USBD_CCID` | `M55M1H2LJAE` | 14 | `CCID_DispatchMessage`、`CCID_ClassRequest` |
| [`USBD_HID_Transfer_And_MSC.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/USBD_HID_Transfer_And_MSC/Keil/USBD_HID_Transfer_And_MSC.uvprojx) | `USBD_HID_Transfer_And_MSC` | `M55M1H2LJAE` | 12 | `HID_MSC_Init`、`HID_CmdReadPages` |
| [`USBD_VCOM_And_MassStorage.uvprojx`](https://github.com/OpenNuvoton/M55M1BSP/blob/066a66f97d5e7e20b8b4e4faf650db631dd02615/SampleCode/StdDriver/USBD_VCOM_And_MassStorage/Keil/USBD_VCOM_And_MassStorage.uvprojx) | `USBD_VCOM_And_MassStorage` | `M55M1H2LJAE` | 14 | `MSC_Read`、`MSC_Write` |
