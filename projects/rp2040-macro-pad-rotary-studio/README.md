# #51 RP2040 12键热插拔双旋钮宏键盘（MacroDeck） / MacroDeck: RP2040 12-Key Hot-Swap Dual-Encoder Macro Pad

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![MacroDeck: RP2040 12-Key Hot-Swap Dual-Encoder Macro Pad](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![整机外观主视觉渲染](docs/images/hero.png)

*整机外观主视觉渲染*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/macrodeck__3d_top.png" alt="PCB 3D PCBA 正面渲染（104×88mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（104×88mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/macrodeck__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（104×88mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（104×88mm · 2层）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="docs/images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：MacroDeck RP2040 12 键热插拔双旋钮宏键盘：搭载 Kailh 热插拔轴座、双 EC11 精密旋钮、独立层状态 OLED 屏、C11 嵌入式 USB HID 固件与免驱动浏览器 WebHID 按键宏配置器，含完整 KiCad PCB、嘉立创生产包与 3D 外壳。
- **English**：MacroDeck RP2040 12-key hot-swap macro pad with dual EC11 rotary encoders, layer-status OLED display, C11 USB HID firmware, driver-free browser WebHID configurator, complete KiCad 8/9 PCB + JLCPCB Gerber/BOM/CPL, and 3D-printable enclosure GLB/STL.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥108 |
| 当前状态 / Status | 完整交付 (KiCad 8/9 PCB + 嘉立创 Gerber/BOM/CPL + RP2040 C11 固件 + 免驱动 WebHID 配置器 + 3D 壳体 GLB/STL) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| PCB 2-Layer FR-4 | 104x88mm 1.6mm Matte Black HASL Lead-Free (JLCPCB 5pcs min batch, per-unit amortized) | 1 | pcs | 5.00 | 5.00 | 嘉立创标准打样 ¥25/5片折算单片 |
| RP2040 MCU | Dual-core Cortex-M0+ QFN-56 (LCSC C2040) | 1 | pcs | 4.80 | 4.80 | 立创商城/嘉立创 SMT 基础件 |
| W25Q16JVUXIQ Flash | 2MB (16Mbit) QSPI NOR Flash USON-8 (LCSC C179173) | 1 | pcs | 1.60 | 1.60 | 立创商城/嘉立创 SMT |
| 12MHz Crystal | SMD 3225 4-Pin 12MHz ±10ppm 18pF (LCSC C9002) | 1 | pcs | 0.45 | 0.45 | 立创商城/嘉立创 SMT 基础件 |
| USB-C 16-Pin Receptacle | TYPE-C-31-M-12 Mid-Mount SMT 16P (LCSC C165948) | 1 | pcs | 1.10 | 1.10 | 立创商城/嘉立创 SMT 基础件 |
| USBLC6-2SC6 ESD Diode | USB 2.0 Low-Cap ESD Array SOT-23-6 (LCSC C7519) | 1 | pcs | 0.65 | 0.65 | 立创商城/嘉立创 SMT 基础件 |
| ME6211C33M5G LDO | 3.3V 500mA Low-Dropout Regulator SOT-23-5 (LCSC C82942) | 1 | pcs | 0.40 | 0.40 | 立创商城/嘉立创 SMT 基础件 |
| 500mA PTC Fuse | 0805 Resettable Polyfuse 6V 500mA (LCSC C70075) | 1 | pcs | 0.35 | 0.35 | 立创商城/嘉立创 SMT |
| Kailh MX Hot-Swap Socket | CPG151101S11 SMD Hot-Swap Socket (LCSC C2803347) | 12 | pcs | 0.55 | 6.60 | 淘宝/立创商城散买 |
| 1N4148W Diode | SOD-123 Fast Switching Diode 100V (LCSC C2098) | 12 | pcs | 0.06 | 0.72 | 嘉立创 SMT 基础件 |
| SK6812MINI-E RGB LED | Reverse-Mount 3528 Addressable RGB LED (LCSC C2843785) | 12 | pcs | 0.32 | 3.84 | 淘宝/立创商城散买 |
| EC11 Rotary Encoder | 20-Detent Plum/D-Shaft 15mm w/ Push Switch | 2 | pcs | 2.50 | 5.00 | 淘宝/1688 电子元件散买 |
| CNC Aluminum Knob | 15mm Dia x 14mm Knurled 6mm Shaft Rotary Knob (Matte Black) | 2 | pcs | 4.50 | 9.00 | 淘宝/1688 电位器旋钮 |
| 0.91-inch I2C OLED Module | 128x32 SSD1306 4-Pin I2C White/Cyan Module | 1 | pcs | 9.50 | 9.50 | 淘宝/1688 现货模块 |
| Tactile Switch (BOOT/RST) | 3x6x2.5mm SMD Tactile Button (LCSC C318884) | 2 | pcs | 0.20 | 0.40 | 嘉立创 SMT 基础件 |
| SMD Passives Kit (0603) | 100nF/1uF/10uF/18pF MLCC + 27.4R/330R/1k/4.7k/5.1k/10k Resistors | 1 | set | 3.20 | 3.20 | 嘉立创 SMT 基础件汇总 |
| MX Mechanical Switches | Linear/Tactile 5-Pin MX Switches (e.g. KTT/Gateron/Outemu) | 12 | pcs | 1.10 | 13.20 | 淘宝散买 12 颗装 |
| DSA/XDA Blank Keycaps | 1U PBT Matte Dark Translucent/Blank Keycaps | 12 | pcs | 1.20 | 14.40 | 淘宝/1688 12 颗套装 |
| 3D Printed Case & Plate | PLA+/PETG Matte Charcoal (6-deg Bottom Case + 1.5mm Switch Plate) | 1 | set | 16.00 | 16.00 | 三维猴/嘉立创3D打印或自打折算 |
| Fasteners & Feet | M2.5x6mm Hex Screws x4 + M2.5 Brass Heat-Set Inserts x4 + Silicone Feet x4 | 1 | set | 4.00 | 4.00 | 淘宝五金件散买 |
| USB-C Braided Cable | USB-A/C to USB-C Data Cable 1.2m | 1 | pcs | 8.00 | 8.00 | 淘宝/1688 通用数据线 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 28 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 10 个嵌入式固件源码与测试文件
- `software/` — 12 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 1 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/macrodeck_assembly.glb`](hardware/3d-models/macrodeck_assembly.glb)
- [`hardware/3d-models/macrodeck_case_bottom.glb`](hardware/3d-models/macrodeck_case_bottom.glb)
- [`hardware/3d-models/macrodeck_plate.glb`](hardware/3d-models/macrodeck_plate.glb)
- [`hardware/3d-models/macrodeck_case_bottom.stl`](hardware/3d-models/macrodeck_case_bottom.stl)
- [`hardware/3d-models/macrodeck_plate.stl`](hardware/3d-models/macrodeck_plate.stl)
- [`hardware/pcb/kicad/macrodeck.kicad_pcb`](hardware/pcb/kicad/macrodeck.kicad_pcb)
- [`hardware/pcb/kicad/macrodeck.kicad_sch`](hardware/pcb/kicad/macrodeck.kicad_sch)

## 预览图集 / Gallery

![hero.png](docs/images/hero.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
