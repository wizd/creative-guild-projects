# #15 ESP32-C3 桌面番茄钟（固件 + KiCad PCB） / ESP32-C3 Desktop Pomodoro Timer (Firmware + KiCad PCB)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![ESP32-C3 Desktop Pomodoro Timer (Firmware + KiCad PCB)](docs/images/assembly.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/pomodoro__3d_top.png" alt="PCB 3D PCBA 正面渲染（50×40mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（50×40mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/pomodoro__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（50×40mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（50×40mm · 2层）</sub> |
| <img src="docs/images/board-bottom.png" alt="PCB 2D 背面图（Board Bottom）" width="420" /><br/><code>2D 背面</code> <sub>PCB 2D 背面图（Board Bottom）</sub> | <img src="docs/images/board-top.png" alt="PCB 2D 正面 / 布局图（Board Top）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Board Top）</sub> |
| <img src="docs/images/schematic.png" alt="电路原理图（Schematic）" width="420" /><br/><code>原理图</code> <sub>电路原理图（Schematic）</sub> |   |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/assembly.png" alt="装配指引图（Assembly）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly）</sub> | <img src="docs/images/wiring.png" alt="电气接线与布线图" width="420" /><br/><code>Step 02</code> <sub>电气接线与布线图</sub> |
| <img src="docs/images/wiring.svg" alt="电气接线与布线图" width="420" /><br/><code>Step 03</code> <sub>电气接线与布线图</sub> |   |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/screens.png" alt="OLED 机身屏显界面（Screens）" width="420" /><br/><code>OLED</code> <sub>OLED 机身屏显界面（Screens）</sub> | <img src="docs/images/web.png" alt="软件与控制台界面（Web）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Web）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：基于 ESP32-C3 的桌面番茄钟完整开源硬件与固件：OLED 显示、旋转编码器、12 颗 WS2812 灯环、蜂鸣器与本地统计 Web UI，含嘉立创一键打板生产文件。
- **English**：Complete open-source ESP32-C3 Pomodoro timer with ESP-IDF firmware, embedded web dashboard, KiCad schematics/PCB, and JLCPCB Gerber/BOM/CPL production files.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥45 (元器件 LCSC 估算) |
| 当前状态 / Status | 完整交付 (ESP-IDF 固件 + KiCad 原理图/PCB + 嘉立创 Gerber/BOM/CPL) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| Comment | Designator | Footprint | JLCPCB Part # |
| --- | --- | --- | --- |
| ESP32-C3-MINI-1-N4 | U1 | ESP32-C3-MINI-1 | C2838502 |
| TP4056 | U2 | SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm | C16581 |
| DW01A | U3 | SOT-23-6 | C2927799 |
| ME6211C33M5G | U4 | SOT-23-5 | C82942 |
| USBLC6-2SC6 | U5 | SOT-23-6 | C2827654 |
| AO3401A | Q1,Q2 | SOT-23 | C15127 |
| AO3400A | Q3,Q4 | SOT-23 | C20917 |
| FS8205A | Q5 | SOT-23-6 | C2830320 |
| B5819W | D1 | D_SOD-123 | C8598 |
| 1N4148WS | D2 | D_SOD-323 | C2128 |
| RED | D3 | LED_0603_1608Metric | C2286 |
| GREEN | D4 | LED_0603_1608Metric | C12624 |
| WS2812B | D5,D6,D7,D8 | LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm | C52917433 |
| USB-C 16P | J1 | USB_C_Receptacle_HRO_TYPE-C-31-M-12 | C165948 |
| TS-1187A | SW2,SW3 | SW_Push_1P1T_XKB_TS-1187A | C318884 |
| MLT-8530 | LS1 | MagneticBuzzer_Kobitone_254-EMB84Q-RO | C94599 |
| 5.1k | R1,R2 | R_0603_1608Metric | C23186 |
| 2.4k | R3 | R_0603_1608Metric | C22940 |
| 1k | R4,R5,R7 | R_0603_1608Metric | C21190 |
| 100R | R6,R23 | R_0603_1608Metric | C22775 |
| 10k | R8,R11,R12,R13,R16 | R_0603_1608Metric | C25804 |
| 1M | R9,R10 | R_0603_1608Metric | C22935 |
| 100k | R14,R15,R19,R20,R21 | R_0603_1608Metric | C25803 |
| 4.7k | R17,R18 | R_0603_1608Metric | C23162 |

> 共 30 项，完整表格见 [hardware/bom.csv](hardware/bom.csv)。

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 23 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 36 个嵌入式固件源码与测试文件
- `software/` — 1 个配套 Web 应用/脚本文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 7 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/pcb/pomodoro.kicad_pcb`](hardware/pcb/pomodoro.kicad_pcb)
- [`hardware/pcb/pomodoro.kicad_sch`](hardware/pcb/pomodoro.kicad_sch)
- [`hardware/pcb/schematic.pdf`](hardware/pcb/schematic.pdf)
- [`hardware/pcb/scripts/check_netlist.py`](hardware/pcb/scripts/check_netlist.py)
- [`hardware/pcb/scripts/design.py`](hardware/pcb/scripts/design.py)
- [`hardware/pcb/scripts/export_fab.py`](hardware/pcb/scripts/export_fab.py)
- [`hardware/pcb/scripts/gen_pcb.py`](hardware/pcb/scripts/gen_pcb.py)
- [`hardware/pcb/scripts/gen_sch.py`](hardware/pcb/scripts/gen_sch.py)

## 预览图集 / Gallery

![assembly.png](docs/images/assembly.png)
![board-bottom.png](docs/images/board-bottom.png)
![board-top.png](docs/images/board-top.png)
![schematic.png](docs/images/schematic.png)
![screens.png](docs/images/screens.png)
![web.png](docs/images/web.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
