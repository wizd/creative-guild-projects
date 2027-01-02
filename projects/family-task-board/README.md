# #25 家庭任务看板 / Family Task Board (Next.js + ESP32-S3)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![Family Task Board (Next.js + ESP32-S3)](docs/images/device-tasks.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

![电路原理图（Family Board Schematic）](hardware/pcb/family_board_schematic.png)

*电路原理图（Family Board Schematic）*


### 软件与控制台界面

![硬件屏显界面实测（Device Tasks）](docs/images/device-tasks.png)

*硬件屏显界面实测（Device Tasks）*
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：端云实时同步的开源家庭任务看板：Next.js 16 + WebSocket + SQLite 后台（含任务清单、家庭成员、天气、中国农历节气与微信提醒）联动 ESP32-S3 + 3.5 寸 ILI9488 LVGL 9.6 触摸屏终端，通过 Playwright + QEMU 双端联调。
- **English**：Full-stack family task & calendar dashboard pairing a Next.js 16 / SQLite / WebSocket server (tasks, members, weather, Chinese lunar calendar) with an ESP32-S3 + 3.5" ILI9488 LVGL 9.6 touchscreen terminal and KiCad 9 wiring schematic.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 联网服务 / Online Service (`online-service`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥78 (ESP32-S3 N16R8 + 3.5寸 ILI9488 触摸屏与外围件) |
| 当前状态 / Status | 完整交付 (Next.js 16 + SQLite/WS 实时服务 + ESP32-S3 LVGL 9.6 触控固件 + KiCad 9 接线图) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| 位号 | 名称 | 规格 | 数量 | 估价(元) | 说明 |
| --- | --- | --- | --- | --- | --- |
| U1 | ESP32-S3-DevKitC-1 兼容开发板 | 模组必须是 N16R8（16MB flash + 8MB PSRAM） | 1 | 30 | 字库约 3MB，4MB flash 的型号装不下 |
| DS1 | 3.5 寸 SPI 触摸屏模块 | 480x320, ILI9488 + XPT2046, 14 针 | 1 | 45 | 要买带电阻触摸的版本 |
| Q1 | P 沟道 MOS 管 | AO3401A (SOT-23) | 1 | 0.5 | 可买带转接板的，方便手工接线 |
| R1 R2 | 电阻 | 10k | 2 | 0.1 |  |
| C1 | 电解电容 | 100uF 10V | 1 | 0.3 |  |
|  | 母对母杜邦线 | 20cm | 20 | 2 | 屏幕 SPI 线越短越好 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 9 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 52 个嵌入式固件源码与测试文件
- `software/` — 66 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 1 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/pcb/check_pins.py`](hardware/pcb/check_pins.py)
- [`hardware/pcb/family_board.kicad_sch`](hardware/pcb/family_board.kicad_sch)
- [`hardware/pcb/family_board.pdf`](hardware/pcb/family_board.pdf)

## 预览图集 / Gallery

![device-tasks.png](docs/images/device-tasks.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
