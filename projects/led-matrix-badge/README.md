# #17 LED 矩阵徽章 / 8x8 WS2812B LED Matrix Badge

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![8x8 WS2812B LED Matrix Badge](docs/images/pcb-top.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/led-badge__3d_top.png" alt="PCB 3D PCBA 正面渲染（50×50mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（50×50mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/led-badge__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（50×50mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（50×50mm · 2层）</sub> |
| <img src="docs/images/pcb-bottom.png" alt="PCB 2D 背面图（Pcb Bottom）" width="420" /><br/><code>2D 背面</code> <sub>PCB 2D 背面图（Pcb Bottom）</sub> | <img src="docs/images/pcb-top.png" alt="PCB 2D 正面 / 布局图（Pcb Top）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Top）</sub> |


### 软件与控制台界面

![移动端界面预览（Web Mobile）](docs/images/web-mobile.png)

*移动端界面预览（Web Mobile）*
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：50×50 mm 可穿戴 8×8 WS2812B-2020 全彩 LED 矩阵徽章：搭载 ESP32-C3、MPU-6050 姿态感应、USB-C 锂电充放电保护及手机端 Wi-Fi 像素动画编辑器，附全套 KiCad 工程与嘉立创贴片文件。
- **English**：Compact 50×50 mm wearable 8×8 WS2812B-2020 RGB LED matrix badge powered by ESP32-C3, MPU-6050 motion sensing, USB-C LiPo charging, and mobile pixel-art web editor with full KiCad and JLCPCB SMT files.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥75–¥216 (自采 IMU 约 ¥75 / 全立创 SMT 约 ¥216) |
| 当前状态 / Status | 完整交付 (ESP32-C3 固件 + KiCad PCB + 嘉立创 Gerber/BOM/CPL + 手机端像素画 Web 编辑器) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| Comment | Designator | Footprint | LCSC Part # | MPN |
| --- | --- | --- | --- | --- |
| 10uF | C1,C2,C3,C4,C6,C7,C8 | C_0603_1608Metric | C19702 | CL10A106KP8NNNC |
| 100nF | C5,C9,C11,C12,C14,C15,C16,C17,C18,C19,C20,C21,C22,C23,C24,C25,C26,C27,C28,C29,C30,C31 | C_0402_1005Metric | C1525 | CL05B104KO5NNNC |
| 1uF | C10 | C_0402_1005Metric | C52923 | CL05A105KA5NQNC |
| 2.2nF | C13 | C_0402_1005Metric | C1531 | 0402B222K500NT |
| WS2812B-2020 | D1,D2,D3,D4,D5,D6,D7,D8,D9,D10,D11,D12,D13,D14,D15,D16,D17,D18,D19,D20,D21,D22,D23,D24,D25,D26,D27,D28,D29,D30,D31,D32,D33,D34,D35,D36,D37,D38,D39,D40,D41,D42,D43,D44,D45,D46,D47,D48,D49,D50,D51,D52,D53,D54,D55,D56,D57,D58,D59,D60,D61,D62,D63,D64 | LED_WS2812B-2020_PLCC4_2.0x2.0mm | C52917434 | WS2812B-2020-V6 |
| RED | D65 | LED_0603_1608Metric | C2286 | KT-0603R |
| B5819W | D66 | D_SOD-123 | C8598 | B5819W SL |
| TYPE-C-31-M-12 | J1 | USB_C_Receptacle_HRO_TYPE-C-31-M-12 | C165948 | TYPE-C-31-M-12 |
| LiPo 400mAh | J2 | JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal | C295747 | S2B-PH-SM4-TB(LF)(SN) |
| AO3401A | Q1,Q2 | SOT-23 | C15127 | AO3401A |
| 2N7002 | Q3 | SOT-23 | C8545 | 2N7002 |
| 5.1k | R1,R2,R17,R18 | R_0402_1005Metric | C25905 | 0402WGF5101TCE |
| 10k | R3,R7,R10,R11,R12,R13,R14 | R_0402_1005Metric | C25744 | 0402WGF1002TCE |
| 1k | R4 | R_0402_1005Metric | C11702 | 0402WGF1001TCE |
| 100k | R5,R6,R8,R15,R16 | R_0402_1005Metric | C25741 | 0402WGF1003TCE |
| 330 | R9 | R_0402_1005Metric | C25104 | 0402WGF3300TCE |
| TS-1187A | SW1,SW2 | SW_Push_1P1T_XKB_TS-1187A | C318884 | TS-1187A-B-A-B |
| ESP32-C3-MINI-1-N4 | U1 | ESP32-C3-MINI-1 | C2838502 | ESP32-C3-MINI-1-N4 |
| MPU-6050 | U2 | InvenSense_QFN-24_4x4mm_P0.5mm | C24112 | MPU-6050 |
| TP4056 | U3 | SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm | C16581 | TP4056-42-ESOP8 |
| ME6211C33M5 | U4 | SOT-23-5 | C82942 | ME6211C33M5G-N |
| USBLC6-2SC6 | U5 | SOT-23-6 | C2687116 | USBLC6-2SC6 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 20 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 15 个嵌入式固件源码与测试文件
- `software/` — 5 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 3 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/pcb/fab/gerber.zip`](hardware/pcb/fab/gerber.zip)
- [`hardware/pcb/fab/schematic.pdf`](hardware/pcb/fab/schematic.pdf)
- [`hardware/pcb/kicad/led-badge.kicad_pcb`](hardware/pcb/kicad/led-badge.kicad_pcb)
- [`hardware/pcb/kicad/led-badge.kicad_sch`](hardware/pcb/kicad/led-badge.kicad_sch)
- [`hardware/pcb/scripts/export_fab.py`](hardware/pcb/scripts/export_fab.py)
- [`hardware/pcb/scripts/gen_pcb.py`](hardware/pcb/scripts/gen_pcb.py)
- [`hardware/pcb/scripts/gen_sch.py`](hardware/pcb/scripts/gen_sch.py)
- [`hardware/pcb/scripts/parts.py`](hardware/pcb/scripts/parts.py)
- [`hardware/pcb/scripts/sexpr.py`](hardware/pcb/scripts/sexpr.py)

## 预览图集 / Gallery

![pcb-bottom.png](docs/images/pcb-bottom.png)
![pcb-top.png](docs/images/pcb-top.png)
![web-mobile.png](docs/images/web-mobile.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
