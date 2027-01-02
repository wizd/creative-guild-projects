# #54 口袋 USB-PD 数控可调实验电源（MiniPSU） / MiniPSU: Pocket USB-PD Programmable Lab Power Supply (1–20V / 3A)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![MiniPSU: Pocket USB-PD Programmable Lab Power Supply (1–20V / 3A)](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![整机外观主视觉渲染](docs/images/hero.png)

*整机外观主视觉渲染*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/minipsu__3d_top.png" alt="PCB 3D PCBA 正面渲染（86×54mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（86×54mm · 4层）</sub> | <img src="hardware/pcb/renders_3d/minipsu__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（86×54mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（86×54mm · 4层）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="docs/images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：MiniPSU 信用卡尺寸口袋 USB-PD 数控可调实验电源（1.2–20 V / 0–3 A CV·CC）：4 层功率板集成 CH224K PD 诱骗、TPS55288 同步升降压、INA226 16-bit 采样、1.47 寸 IPS 彩屏、物理红键急停及浏览器实时波形绘图仪。
- **English**：MiniPSU credit-card-sized programmable USB-PD lab power supply (1.2–20 V / 0–3 A CV/CC) built on an 86 × 54 mm 4-layer KiCad PCB with CH224K PD sink, TPS55288 buck-boost, INA226 16-bit sensing, 1.47" IPS screen, physical output kill switch, web plotter, and 3D case.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥118 |
| 当前状态 / Status | 完整交付 (86×54mm 4层功率 PCB + 嘉立创 Gerber/BOM/CPL + ESP32-S3 稳压固件 + Web 波形记录仪 + 3D 壳体 GLB/STL) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 4-Layer PCB Fabrication | 86x54mm, 4-Layer FR4 TG155, 1.6mm, 1oz outer/0.5oz inner, Matte Black ENIG, JLC04161H-7628 | 1 | pcs | 12.00 | 12.00 | 嘉立创(JLCPCB) 4层板打样折算单片成本(5片约60元) |
| ESP32-C3-MINI-1-N4 | RISC-V Wi-Fi/BLE MCU Module, 4MB Flash, Native USB-CDC, LCSC C2838502 | 1 | pcs | 11.50 | 11.50 | 立创商城/淘宝散买 |
| TPS55288RPMR | I2C Programmable 4-Switch Synchronous Buck-Boost Converter, 36V/16A Switch, QFN-26, LCSC C2832956 | 1 | pcs | 14.80 | 14.80 | 立创商城/优信电子散买 |
| CH224K | USB PD 3.0 / QC Fast-Charge Sink Protocol IC, ESSOP-10, 20V Request, LCSC C970725 | 1 | pcs | 1.60 | 1.60 | 立创商城散买(含FUSB302B备用封装位) |
| INA226AIDGSR | 16-Bit Bidirectional I2C Voltage/Current/Power Monitor, 36V Common-Mode, VSSOP-10, LCSC C48996 | 1 | pcs | 6.80 | 6.80 | 立创商城/淘宝散买 |
| Power Inductor 4.7uH 10A | Molded Alloy Shielded Inductor, 10x10x4mm, Isat>=12A, DCR<=15mOhm (XAL1010/CSAB1040) | 1 | pcs | 3.50 | 3.50 | 立创商城/顺络或台达同规格 |
| Current Sense Resistor 10mOhm | 2512 SMD Metal Foil Shunt Resistor, 10mOhm 1% 2W, 50ppm/C, LCSC C2906808 | 1 | pcs | 1.20 | 1.20 | 立创商城散买(用于INA226高精度采样) |
| Current Sense Resistor 20mOhm | 1206 SMD Shunt Resistor, 20mOhm 1% 1W (TPS55288 ISP/ISN限流采样) | 1 | pcs | 0.60 | 0.60 | 立创商城散买 |
| Back-to-Back N-MOSFET Pair | AON6354 / CSD18534Q5A, 30V 60A N-Ch MOSFET, DFN5x6, Low Rds(on)<=3.3mOhm (防反灌+输出开关) | 2 | pcs | 2.40 | 4.80 | 立创商城散买 |
| TPS2121 / Gate Charge Pump + LDO | SY8303 / ME6217C33M5G 3.3V 500mA High-PSRR LDO + SGM2036 + Gate Driver | 1 | pcs | 3.20 | 3.20 | 立创商城散买 |
| USB-C 16-Pin Receptacle | USB Type-C 16P Mid-Mount/SMD 5A High-Current PD Port, LCSC C2765186 | 1 | pcs | 1.40 | 1.40 | 立创商城散买 |
| 1.47-inch IPS TFT Display | 172x320 RGB IPS LCD, ST7789V3 SPI Interface, 8-Pin 0.5mm FPC / Header Module | 1 | pcs | 14.50 | 14.50 | 淘宝/1688 景鑫或中景园模块 |
| EC11 Rotary Encoder | EC11E 20-Pulse Detent Encoder with Push Switch, 15mm D-Shaft + Aluminum Knurled Knob | 1 | pcs | 3.80 | 3.80 | 淘宝/立创散买(含CNC铝合金旋钮帽) |
| Red OUTPUT Safety Switch | 12x12mm Tactile/Latching Push Switch + Red Anodized Safety Keycap (物理急停键) | 1 | pcs | 2.20 | 2.20 | 淘宝电子元件店 |
| 4mm Banana Jack Sockets | 4mm Panel-Mount Copper Safety Banana Jacks (1x Red + 1x Black), 10A Rated | 2 | pcs | 2.60 | 5.20 | 淘宝/1688 五金接插件 |
| XT30PW-M Right-Angle Connector | Amass XT30PW-M Gold-Plated Horizontal PCB Output Connector, 15A Continuous | 1 | pcs | 1.80 | 1.80 | 淘宝艾迈斯正品散买 |
| MLCC / Electrolytic / Passives Kit | 22uF 35V X7R 1210 x8, 100uF 35V Polymer Caps x2, 0603 R/C, 10k B3950 NTC, SMBJ24A TVS, LEDs | 1 | kit | 9.50 | 9.50 | 立创商城贴片阻容感散料包 |
| Enclosure Shell (3D Printed / CNC) | MiniPSU 90x58x22mm 2-Piece Enclosure (PETG/ABS 3D Print or Optional CNC 6061 Aluminum) | 1 | set | 16.00 | 16.00 | 三维猴/嘉立创3D打印(树脂或PETG约16元;CNC铝壳可选约85元) |
| M2.5 Fasteners & Thermal Pad | M2.5x12mm Countersunk Screws x4, Brass Inserts x4, 1.5mm 6W/mK Silicone Thermal Pad | 1 | set | 3.50 | 3.50 | 淘宝紧固件散买 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 26 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 22 个嵌入式固件源码与测试文件
- `software/` — 14 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 1 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/minipsu-enclosure-assembly.glb`](hardware/3d-models/minipsu-enclosure-assembly.glb)
- [`hardware/3d-models/minipsu-bottom-shell.stl`](hardware/3d-models/minipsu-bottom-shell.stl)
- [`hardware/3d-models/minipsu-knob.stl`](hardware/3d-models/minipsu-knob.stl)
- [`hardware/3d-models/minipsu-output-button.stl`](hardware/3d-models/minipsu-output-button.stl)
- [`hardware/3d-models/minipsu-top-shell.stl`](hardware/3d-models/minipsu-top-shell.stl)
- [`hardware/pcb/kicad/minipsu.kicad_pcb`](hardware/pcb/kicad/minipsu.kicad_pcb)
- [`hardware/pcb/kicad/minipsu.kicad_sch`](hardware/pcb/kicad/minipsu.kicad_sch)

## 预览图集 / Gallery

![hero.png](docs/images/hero.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
