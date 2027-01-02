# #68 开源蓝牙/Wi-Fi 汽车 OBD2 故障诊断仪（AutoScan OBD2） / AutoScan OBD2: Open-Source BLE/Wi-Fi CAN-Bus Car Diagnostic Scanner

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![AutoScan OBD2: Open-Source BLE/Wi-Fi CAN-Bus Car Diagnostic Scanner](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/autoscan-obd2__3d_top.png" alt="PCB 3D PCBA 正面渲染（48×38mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（48×38mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/autoscan-obd2__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（48×38mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（48×38mm · 2层）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/dtc-encyclopedia.png" alt="软件与控制台界面（Dtc Encyclopedia）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Dtc Encyclopedia）</sub> | <img src="docs/images/hud-desktop.png" alt="软件与控制台界面（Hud Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Hud Desktop）</sub> |
| <img src="docs/images/hud-mobile.png" alt="移动端界面预览（Hud Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Hud Mobile）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：本项目受亚马逊与沃尔玛车载电子爆款品类（TOPDON TopScan、ANCEL BD310、Hyper Tough OBD2 诊断仪）的真实车主痛点启发：原厂/商用诊断仪往往闭源、需要年度订阅费、无法导出原始行车日志、或协议黑盒不可扩展。 % 独立原创 MIT 开源声明：本项目仅借鉴该品类的功能方向与用户体验痛点，所有电路原理图、48×38 mm PCB 布局、防滑拔插 3D 外壳、ESP-IDF CAN/ELM327 固件、Web HUD 仪表台及故障码双语百科均为 100% 独立原创 MIT 开源设计，不含任何第三方商标、专有外壳外观或受版权保护的二进制固件。
- **English**：AutoScan OBD2: Open-Source BLE/Wi-Fi CAN-Bus Car Diagnostic Scanner: 100% original MIT open-source maker project inspired by Amazon & Walmart Best-Seller TOPDON TopScan, ANCEL BD310 & Hyper Tough OBD2 scanners, complete with interactive 3D models, engineering source files, standardized BOM, and step-by-step build guide.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥38 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| ESP32-C3-MINI-1-N4 | RISC-V 160MHz 4MB Flash BLE5.0/Wi-Fi/TWAI | 1 | pcs | 11.50 | 11.50 | LCSC C2838502 / 嘉立创商城现货 |
| SN65HVD230DR | 3.3V CAN Transceiver SOIC-8 (compatible with TJA1051T/3 variant) | 1 | pcs | 3.80 | 3.80 | LCSC C12084 / 嘉立创商城 (或 TJA1051T/3 C38695) |
| MP2451DT-LF-Z | 36V 0.6A Automotive-Grade Wide-Vin Step-Down Buck SOT-23-6 | 1 | pcs | 1.65 | 1.65 | LCSC C52010 / 嘉立创基础库 |
| SMBJ18A | 600W 18V Unidirectional TVS Load-Dump Surge Protector SMB | 1 | pcs | 0.45 | 0.45 | LCSC C109299 / 嘉立创商城 |
| SS34 | 3A 40V Schottky Reverse-Polarity Protection Diode SMA | 1 | pcs | 0.22 | 0.22 | LCSC C8678 / 嘉立创基础库 |
| SS24 | 2A 40V Buck Freewheeling Schottky Diode SMA | 1 | pcs | 0.18 | 0.18 | LCSC C14996 / 嘉立创基础库 |
| B5819W | 1A 40V USB/5V OR-ing Schottky Diode SOD-123 | 1 | pcs | 0.15 | 0.15 | LCSC C8598 / 嘉立创基础库 |
| PESD2CAN | Automotive CAN Bus ESD Protection Diode SOT-23 | 1 | pcs | 0.55 | 0.55 | LCSC C383217 / 嘉立创商城 |
| ACT45B-510-2P-TL003 | 51uH CAN Bus Common-Mode Choke 1812 | 1 | pcs | 1.40 | 1.40 | LCSC C86366 / 嘉立创商城 |
| PPTC 500mA 24V | 1812 Resettable Polyfuse Hold 500mA Trip 1A | 1 | pcs | 0.35 | 0.35 | LCSC C70091 / 嘉立创商城 |
| Inductor 10uH 1.5A | SMD Shielded Power Inductor 4x4x2mm (NR4018T100M) | 1 | pcs | 0.55 | 0.55 | LCSC C408412 / 嘉立创基础库 |
| Zener 3.3V BZT52C3V3 | 3.3V ADC Clamp Zener Diode SOD-123 | 1 | pcs | 0.08 | 0.08 | LCSC C8066 / 嘉立创基础库 |
| OBD-II J1962 16-Pin Male Plug | Right-Angle Through-Hole Automotive J1962 Connector 48x38mm PCB Match | 1 | pcs | 4.20 | 4.20 | 淘宝/1688 汽车诊断插头工厂散买 |
| USB Type-C 16-Pin Receptacle | SMD Mid-Mount USB-C 2.0 Connector (TYPE-C-31-M-12) | 1 | pcs | 0.85 | 0.85 | LCSC C165948 / 嘉立创基础库 |
| LED 0603 Status Trio | 1x Green (Power) + 1x Amber (CAN) + 1x Blue (BLE/Wi-Fi) | 3 | pcs | 0.06 | 0.18 | LCSC C72043/C72038/C72041 嘉立创基础库 |
| Tactile Switch 3x4mm | SMD Side/Top Tactile Switch (RESET + BOOT) | 2 | pcs | 0.15 | 0.30 | LCSC C318884 / 嘉立创基础库 |
| 2-Pin 2.54mm Jumper Header | Optional 120R CAN Termination Jumper (Open by Default) | 1 | pcs | 0.12 | 0.12 | LCSC C124375 / 淘宝散买 |
| SMD Resistors 0603 Assortment | 100k 1% / 15k 1% / 10k / 5.1k / 1k / 120R / 330R / 49.9k / 15.8k (14 pcs) | 14 | pcs | 0.02 | 0.28 | 嘉立创基础库贴片电阻 |
| SMD Capacitors 0603/0805/1206 | 10uF 50V X7R / 22uF 10V / 100nF 50V / 1uF 16V / 22pF (10 pcs) | 10 | pcs | 0.08 | 0.80 | 嘉立创基础库贴片电容 |
| 2-Layer FR-4 PCB 48x38mm | 1.6mm Matte Black HASL Lead-Free (JLCPCB 5pcs Prototype Amortized per Unit) | 1 | pcs | 4.00 | 4.00 | 嘉立创打样 5片约 ¥20 (单套折算) |
| 3D Printed Anti-Slip Enclosure | PETG / ABS Matte Dark Charcoal Body + End Cap (85C Cabin Heat Resistant) | 1 | set | 6.50 | 6.50 | 自主 3D 打印或嘉立创三维猴 PETG/尼龙代打 |
| M2x6mm Self-Tapping Screws | Black Oxide Pan Head Screws for PCB Retention | 2 | pcs | 0.10 | 0.20 | 淘宝标准件散买 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 26 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 19 个嵌入式固件源码与测试文件
- `software/` — 16 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/autoscan_obd2_enclosure.glb`](hardware/3d-models/autoscan_obd2_enclosure.glb)
- [`hardware/3d-models/enclosure/autoscan_obd2_enclosure.glb`](hardware/3d-models/enclosure/autoscan_obd2_enclosure.glb)
- [`hardware/pcb/kicad/fabrication/autoscan-obd2-gerbers.zip`](hardware/pcb/kicad/fabrication/autoscan-obd2-gerbers.zip)

## 预览图集 / Gallery

![hud-desktop.png](docs/images/hud-desktop.png)
![hud-desktop.png](docs/images/hud-desktop.png)
![dtc-encyclopedia.png](docs/images/dtc-encyclopedia.png)
![hud-mobile.png](docs/images/hud-mobile.png)
![dtc-encyclopedia.png](docs/images/dtc-encyclopedia.png)
![hud-mobile.png](docs/images/hud-mobile.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
