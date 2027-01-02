# #75 智能定扭力电动精密螺丝刀驱动套件（SpinDrive Mini） / SpinDrive Mini: Torque-Limiting Smart Electric Precision Screwdriver Controller

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![SpinDrive Mini: Torque-Limiting Smart Electric Precision Screwdriver Controller](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/spindrive_mini__3d_top.png" alt="PCB 3D PCBA 正面渲染（105×14.5mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（105×14.5mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/spindrive_mini__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（105×14.5mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（105×14.5mm · 2层）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/spindrive-cal-desktop.png" alt="软件与控制台界面（Spindrive Cal Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Spindrive Cal Desktop）</sub> | <img src="docs/images/spindrive-cal-mobile.png" alt="移动端界面预览（Spindrive Cal Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Spindrive Cal Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：本项目为 创客公会（Creative Guild · https://guild.vcorp.ai）Batch 3 开源样例项目 #75。品类方向与核心痛点汲取自亚马逊维修工具热销爆款 Fanttik E1 Max 与 Xiaomi Wowstick 等笔式电动精密螺丝刀——传统入门款电动螺丝刀往往缺乏真实电流闭环扭力控制，在拆装手机主板（M1.2–M1.4）或笔记本铜柱时极易打滑滑丝，且厂商固件封闭、无法自定义各档扭力或查看拧紧曲线。 SpinDrive Mini 是一款 100% 独立原创、MIT 开源 的可编程定扭力电动精密螺丝刀全栈驱动套件，适配标准 4mm（H4）精密批头、N20 全金属减速电机 与 14500 圆柱锂电池：
- **English**：SpinDrive Mini: Torque-Limiting Smart Electric Precision Screwdriver Controller: 100% original MIT open-source maker project inspired by Amazon Best-Seller Fanttik E1 Max & Xiaomi Wowstick electric precision screwdrivers, complete with interactive 3D models, engineering source files, standardized BOM, and step-by-step build guide.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥70 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| Slim Pen PCB (2-Layer FR-4) | 105.0×14.5mm 1.0mm Matte Black HASL Lead-Free (5pcs min order amortized/single DIY) | 1 | pcs | 5.00 | 5.00 | 嘉立创 JLCPCB 打样（5片¥20折合单片约¥4–5，支持免费券） |
| RP2040 MCU | QFN-56 7×7mm Dual-Core Cortex-M0+ 133MHz (LCSC C2040) | 1 | pcs | 4.80 | 4.80 | 立创商城 / 淘宝散买 |
| W25Q16JVUXIQ QSPI Flash | 16Mbit (2MB) USON-8 2×3mm NOR Flash (LCSC C2843335) | 1 | pcs | 1.40 | 1.40 | 立创商城 / 嘉立创 SMT 基础/扩展库 |
| 12MHz SMD Crystal | SMD-3225 4-Pin 10ppm + 2×22pF 0402 load caps (LCSC C9002) | 1 | set | 0.65 | 0.65 | 立创商城 |
| DRV8837C H-Bridge Motor Driver | WSON-8 2×2mm 1.8A Low-Voltage DC Motor Driver (LCSC C92483) | 1 | pcs | 2.80 | 2.80 | 立创商城 / 淘宝（TI 原装或国产兼容） |
| INA180A1IDBVR Current Sense Amp | SOT-23-5 Gain 20V/V High-Side Current Shunt Monitor (LCSC C2649811) | 1 | pcs | 2.60 | 2.60 | 立创商城（0.10Ω采样实现 2.0V/A） |
| 0.10Ω Precision Shunt Resistor | 1206 1% 0.5W Current Sense Resistor (LCSC C25122) | 1 | pcs | 0.35 | 0.35 | 立创商城 |
| TP4056 Li-Ion Charger IC | SOP-8-EP 1S Linear Charger + 2.4kΩ PROG (500mA limit) (LCSC C16581) | 1 | pcs | 0.55 | 0.55 | 立创商城 / 淘宝 |
| DW01A + FS8205A BMS Protection | SOT-23-6 + TSSOP-8 1S Li-Ion Overcharge/Discharge/OC Protection (C351410/C16052) | 1 | set | 0.75 | 0.75 | 立创商城 |
| ME6211C33M5G 3.3V LDO | SOT-23-5 3.3V 500mA Low-Iq High-PSRR Regulator (LCSC C82942) | 1 | pcs | 0.45 | 0.45 | 立创商城 |
| USB Type-C 16-Pin Receptacle | TYPE-C-31-M-12 2.0 + USBLC6-2SC6 ESD Diode (C165948/C7519) | 1 | set | 1.45 | 1.45 | 立创商城 |
| Tactile Micro-Switches (FWD/REV/MODE/BOOT) | 2× Side-Actuated EVPBF + 2× Top PTS810 SMD Tactile Switches (C318888/C318884) | 4 | pcs | 0.55 | 2.20 | 立创商城 / 淘宝 |
| Front 3× Warm-White 3000K Ring LEDs + AO3400A | 3× 0603 3000K High-CRI LEDs + AO3400A N-MOSFET + 3× 33Ω Ballast (C2290/C20917) | 1 | set | 1.20 | 1.20 | 立创商城 |
| Status LEDs & SMD Passives Kit | 3× 0603 Ice-Blue + 1× Red Charge LED + 0402/0603 R/C Decoupling Assortment | 1 | kit | 2.50 | 2.50 | 立创商城 / 样片本 |
| N20 Full-Metal Gear DC Motor | 3.7V–6V 150RPM High-Torque N20 Mini Gearmotor (D-Shaft 3mm) | 1 | pcs | 11.50 | 11.50 | 淘宝 / 1688 精密减速电机直供 |
| H4 (4mm) Magnetic Bit Chuck Coupler | 3mm D-Shaft to 4mm (H4) Hex Brass/Steel Coupler with Inner Magnet | 1 | pcs | 5.80 | 5.80 | 淘宝 / 1688（适配标准4mm精密批头） |
| 14500 3.7V Li-Ion Cylindrical Cell | 800mAh Flat/Button-Top High-Drain (≥3C) 14500 Lithium Cell + Spring Contacts | 1 | pcs | 8.50 | 8.50 | 淘宝品牌电芯（亿纬/力神/松下拆机） |
| 3D Printed Hex Handle + Magnetic Tail Cap | PETG/ABS Matte Charcoal 0.16mm Layer (spindrive_hex_handle_body.stl + tailcap.stl) | 1 | set | 6.50 | 6.50 | 自备FDM/光固化打印或三维猴/嘉立创3D打印 |
| N52 Neodymium Disc Magnet | Ø6×2mm Strong Magnet for Tail Cap H4 Bit Storage | 1 | pcs | 0.60 | 0.60 | 淘宝 / 1688 强磁散买 |
| S2 Tool-Steel 4mm (H4) Precision Bit Set | PH000 / PH00 / PH0 / T2 / T5 / SL1.5 (6-piece starter pack) | 1 | set | 9.90 | 9.90 | 淘宝 / 1688 S2 合金钢批头 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 25 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 14 个嵌入式固件源码与测试文件
- `software/` — 14 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 4 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/cad/spindrive_assembly.glb`](hardware/3d-models/cad/spindrive_assembly.glb)
- [`hardware/3d-models/spindrive_assembly.glb`](hardware/3d-models/spindrive_assembly.glb)
- [`hardware/pcb/kicad/fab/spindrive_mini_gerbers.zip`](hardware/pcb/kicad/fab/spindrive_mini_gerbers.zip)

## 预览图集 / Gallery

![spindrive-cal-desktop.png](docs/images/spindrive-cal-desktop.png)
![spindrive-cal-desktop.png](docs/images/spindrive-cal-desktop.png)
![spindrive-cal-mobile.png](docs/images/spindrive-cal-mobile.png)
![spindrive-cal-mobile.png](docs/images/spindrive-cal-mobile.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
