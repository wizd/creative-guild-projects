# #18 ESP32 蓝牙音箱 / ESP32 Bluetooth Stereo Speaker

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![ESP32 Bluetooth Stereo Speaker](docs/images/board-top.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/bt-speaker__3d_top.png" alt="PCB 3D PCBA 正面渲染（80×50mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（80×50mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/bt-speaker__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（80×50mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（80×50mm · 2层）</sub> |
| <img src="docs/images/board-bottom.png" alt="PCB 2D 背面图（Board Bottom）" width="420" /><br/><code>2D 背面</code> <sub>PCB 2D 背面图（Board Bottom）</sub> | <img src="docs/images/board-top.png" alt="PCB 2D 正面 / 布局图（Board Top）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Board Top）</sub> |
| <img src="hardware/pcb/docs/oled.png" alt="PCB 2D 正面 / 布局图（Oled）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Oled）</sub> |   |


### 软件与控制台界面

![OLED 机身屏显界面（Oled）](docs/images/oled.png)

*OLED 机身屏显界面（Oled）*
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：基于 ESP32-WROOM-32E 经典蓝牙 A2DP 的双声道数字蓝牙音箱主板（80×50 mm）：双 MAX98357A I2S 功放直推立体声扬声器 + PCM5102A 3.5 mm 线路输出 + 18650 边充边放保护 + 0.96 寸 OLED 状态屏。
- **English**：ESP32-WROOM-32E A2DP stereo Bluetooth speaker board (80×50 mm) combining dual MAX98357A I2S Class-D amplifiers, PCM5102A 3.5 mm line-out DAC, 18650 power-path charging protection, and optional SSD1306 OLED.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥91 (单台 LCSC + 电池喇叭估算，10 台约 ¥83) |
| 当前状态 / Status | 完整交付 (ESP32 A2DP 固件 + KiCad 7 双层 80×50 mm PCB + 嘉立创 Gerber/BOM/CPL) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| Qty | Designator | Value | Description | Footprint | MPN | LCSC | Assembly |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | BZ1 | 5V active | Active buzzer 3-7V 30mA | Buzzer_12x9.5RM7.6 | HYT-1205 | C7544833 | hand |
| 7 | C1 C2 C5 C13 C15 C22 C24 | 10u | MLCC | C_0603_1608Metric | CL10A106KP8NNNC | C19702 | SMT |
| 9 | C3 C7 C10 C11 C12 C14 C16 C23 C25 | 100n | MLCC | C_0603_1608Metric | CC0603KRX7R9BB104 | C14663 | SMT |
| 1 | C4 | 220u/10V | Aluminium electrolytic | CP_Elec_6.3x5.4 | RVT1A221M0605 | C72494 | SMT |
| 2 | C6 C8 | 22u | MLCC | C_0805_2012Metric | CL21A226MAQNNNE | C45783 | SMT |
| 2 | C9 C19 | 1u | MLCC | C_0603_1608Metric | CL10A105KB8NNNC | C15849 | SMT |
| 2 | C17 C18 | 2u2 | MLCC | C_0603_1608Metric | CL10A225KO8NNNC | C23630 | SMT |
| 2 | C20 C21 | 2n2 | MLCC | C_0603_1608Metric | 0603CG222J500NT | C2991172 | SMT |
| 1 | D1 | SS34 | Schottky 40V 3A | D_SMA | SS34 | C8678 | SMT |
| 2 | D2 D3 | 1N4148W | Blocks VSYS from the unpowered MCU | D_SOD-123 | 1N4148W | C81598 | SMT |
| 1 | D4 | BLUE | Bluetooth status | LED_0603_1608Metric | NCD0603B1 | C84266 | SMT |
| 1 | D5 | RED | Charging / low battery | LED_0603_1608Metric | KT-0603R | C2286 | SMT |
| 1 | FB1 | 600R@100MHz | Ferrite bead | L_0603_1608Metric | GZ1608D601TF | C1002 | SMT |
| 1 | J1 | USB-C | USB-C 2.0 16P receptacle | USB_C_Receptacle_HRO_TYPE-C-31-M-12 | TYPE-C-31-M-12 | C165948 | SMT |
| 1 | J2 | BAT 18650 | Battery connector, pin 1 = + | JST_XH_S2B-XH-A_1x02_P2.50mm_Horizontal | S2B-XH-A(LF)(SN) | C157931 | hand |
| 1 | J3 | LINE OUT | 3.5mm jack, line level | Jack_3.5mm_PJ320D_Horizontal | PJ-320D | C431535 | SMT |
| 1 | J4 | SPK L | Speaker connector | JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal | S2B-PH-K-S(LF)(SN) | C173752 | hand |
| 1 | J5 | SPK R | Speaker connector | JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal | S2B-PH-K-S(LF)(SN) | C173752 | hand |
| 1 | J6 | OLED | Optional 0.96in SSD1306 I2C module (GND VCC SCL SDA) | PinHeader_1x04_P2.54mm_Vertical | PZ254V-11-04P | C2691448 | hand |
| 1 | Q1 | AO3401A | P-MOS power-path switch | SOT-23 | AO3401A | C15127 | SMT |
| 4 | Q2 Q3 Q4 Q5 | SS8050 | NPN 25V 1.5A | SOT-23 | SS8050 | C2150 | SMT |
| 1 | Q6 | FS8205A | Dual N-MOS, common drain | SOT-23-6 | FS8205A | C2830320 | SMT |
| 3 | R1 R2 R3 | 5k1 | Resistor 1% 0603 | R_0603_1608Metric | 0603WAF5101T5E | C23186 | SMT |
| 1 | R4 | 2k | Resistor 1% 0603 | R_0603_1608Metric | 0603WAF2001T5E | C22975 | SMT |

> 共 46 项，完整物料表见 [hardware/bom.csv](hardware/bom.csv)。

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 32 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 52 个嵌入式固件源码与测试文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 3 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/pcb/bt-speaker.kicad_pcb`](hardware/pcb/bt-speaker.kicad_pcb)
- [`hardware/pcb/bt-speaker.kicad_sch`](hardware/pcb/bt-speaker.kicad_sch)
- [`hardware/pcb/docs/assembly.pdf`](hardware/pcb/docs/assembly.pdf)
- [`hardware/pcb/docs/schematic.pdf`](hardware/pcb/docs/schematic.pdf)
- [`hardware/pcb/fab/bt-speaker-gerbers.zip`](hardware/pcb/fab/bt-speaker-gerbers.zip)
- [`hardware/pcb/scripts/check_netlist.py`](hardware/pcb/scripts/check_netlist.py)
- [`hardware/pcb/scripts/check_pins.py`](hardware/pcb/scripts/check_pins.py)
- [`hardware/pcb/scripts/check_vias.py`](hardware/pcb/scripts/check_vias.py)
- [`hardware/pcb/scripts/design.py`](hardware/pcb/scripts/design.py)
- [`hardware/pcb/scripts/finish_pcb.py`](hardware/pcb/scripts/finish_pcb.py)
- [`hardware/pcb/scripts/gen_fab.py`](hardware/pcb/scripts/gen_fab.py)
- [`hardware/pcb/scripts/gen_lib.py`](hardware/pcb/scripts/gen_lib.py)
- [`hardware/pcb/scripts/gen_pcb.py`](hardware/pcb/scripts/gen_pcb.py)
- [`hardware/pcb/scripts/gen_sch.py`](hardware/pcb/scripts/gen_sch.py)
- [`hardware/pcb/scripts/kisym.py`](hardware/pcb/scripts/kisym.py)

## 预览图集 / Gallery

![board-bottom.png](docs/images/board-bottom.png)
![board-top.png](docs/images/board-top.png)
![oled.png](docs/images/oled.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
