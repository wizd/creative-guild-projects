# #52 口袋级开源复音电子合成器（PocketSynth） / PocketSynth: Open-Source 4-Track Pocket Groovebox & MIDI Synth

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![PocketSynth: Open-Source 4-Track Pocket Groovebox & MIDI Synth](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![整机外观主视觉渲染](docs/images/hero.png)

*整机外观主视觉渲染*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/pocketsynth__3d_top.png" alt="PCB 3D PCBA 正面渲染（125×72mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（125×72mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/pocketsynth__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（125×72mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（125×72mm · 2层）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="docs/images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：PocketSynth 掌机级开源 4 轨步进音序器与复音合成器：125 × 72 mm 双层 PCB 集成 ESP32-S3、PCM5102A 立体声 DAC、MAX97220 耳放与 1.3 寸 OLED，配备实时 C 语言合成引擎、USB/TRS MIDI 与浏览器 Patch Studio。
- **English**：PocketSynth palm-sized open-source 4-track step sequencer and polyphonic synth on a 125 × 72 mm 2-layer KiCad PCB (ESP32-S3 + PCM5102A I2S DAC + MAX97220 headphone amp + 1.3" OLED) with C DSP engine, MIDI I/O, web Patch Studio, and 3D enclosure.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥117 |
| 当前状态 / Status | 完整交付 (ESP32-S3 KiCad 8/9 双层 PCB + 嘉立创 Gerber/BOM/CPL + C 复音 DSP 固件 + Web 音色编辑器 + 3D 壳体 GLB/STL) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 2-Layer FR-4 PCB (125x72mm) | 125x72mm 1.6mm 2-Layer Matte Black HASL/ENIG (5pcs batch unit share) | 1 | pcs | 6.00 | 6.00 | 嘉立创打样 (¥25-30/5片均摊) |
| ESP32-S3-WROOM-1-N16R8 MCU | Dual-Core 240MHz 16MB Flash 8MB Octal PSRAM USB-OTG (LCSC C2913202) | 1 | pcs | 22.50 | 22.50 | 立创商城 / 淘宝优信电子 |
| PCM5102APWR Stereo I2S DAC | 24-bit 112dB SNR TSSOP-20 I2S Audio DAC (LCSC C132291) | 1 | pcs | 7.80 | 7.80 | 立创商城 / 淘宝原装散片 |
| MAX97220AETE+ Headphone Amp | DirectDrive 125mW Stereo Headphone Amp TQFN-16 (LCSC C492412) | 1 | pcs | 6.50 | 6.50 | 立创商城 / 1688 音频芯片 |
| 1.3-inch SH1106 I2C OLED Module | 128x64 Monochrome 4-Pin I2C 0x3C Display Module | 1 | pcs | 12.80 | 12.80 | 淘宝中景园 / 优信电子 |
| Tactile Switches (SW1-SW20) | SKQG 5.2x5.2mm SMD Low-Profile Tactile Switch (LCSC C318884) | 20 | pcs | 0.35 | 7.00 | 立创商城 / 1688 轻触开关 |
| 0603 Status LEDs (LED1-LED18) | 16x Step Amber/Cyan + 2x Charge Red/Green (C2297/C72041/C2286/C72043) | 18 | pcs | 0.08 | 1.44 | 立创商城 / 嘉立创 SMT 基础库 |
| 74HC595D Shift Registers (U6-U7) | SOIC-16 8-Bit Serial-In Parallel-Out LED Driver (LCSC C5947) | 2 | pcs | 0.45 | 0.90 | 立创商城基础库 |
| RK09K 10k Linear Potentiometers | 9mm Vertical B10K Rotary Potentiometer for Cutoff/Reso (LCSC C2895544) | 2 | pcs | 2.40 | 4.80 | 淘宝 / 立创商城 |
| USB-C Receptacle & ESD Protection | TYPE-C-31-M-12 16-Pin (C165948) + USBLC6-2SC6 SOT-23-6 (C7519) | 1 | set | 2.20 | 2.20 | 立创商城 |
| 3.5mm Stereo TRS Audio Jack | PJ-320A Horizontal 3.5mm Headphone Socket (LCSC C95562) | 1 | pcs | 0.85 | 0.85 | 立创商城 / 淘宝 |
| Li-Po Charger & 3.3V Power IC Kit | TP4056 + ME6211C33M5G + AO3401A + SS34 + SK-12D07 Switch + JST-PH-2P | 1 | set | 4.60 | 4.60 | 立创商城基础库 |
| 1000mAh 3.7V Li-Po Battery | 603450 3.7V 1000mAh Lithium Polymer Cell w/ PCM + JST-PH 2.0mm | 1 | pcs | 13.50 | 13.50 | 淘宝 / 1688 锂电池 |
| Matrix Diodes & 0603 Passives Pack | 20x 1N4148WS (C2128) + 31x 0603 Resistors + 16x 0603 MLCC + 600R Ferrite | 1 | pack | 5.50 | 5.50 | 立创商城 / 嘉立创 SMT 贴片 |
| 3D Printed Enclosure & Keycap Set | Matte Charcoal Bottom Shell + Top Faceplate + 20 Keycaps + 2 Knobs (STL) | 1 | set | 18.00 | 18.00 | 嘉立创 3D 打印 / 自印耗材均摊 |
| M2.5 Fasteners & Brass Inserts | 4x M2.5x6mm Stainless Hex Screws + 4x M2.5x3.5mm Heat-Set Inserts | 1 | set | 2.50 | 2.50 | 淘宝五金标准件 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 23 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 21 个嵌入式固件源码与测试文件
- `software/` — 14 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 1 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/pocketsynth-assembly.glb`](hardware/3d-models/pocketsynth-assembly.glb)
- [`hardware/3d-models/pocketsynth-bottom-case.stl`](hardware/3d-models/pocketsynth-bottom-case.stl)
- [`hardware/3d-models/pocketsynth-keycap-set.stl`](hardware/3d-models/pocketsynth-keycap-set.stl)
- [`hardware/3d-models/pocketsynth-top-plate.stl`](hardware/3d-models/pocketsynth-top-plate.stl)
- [`hardware/pcb/kicad/pocketsynth.kicad_pcb`](hardware/pcb/kicad/pocketsynth.kicad_pcb)
- [`hardware/pcb/kicad/pocketsynth.kicad_sch`](hardware/pcb/kicad/pocketsynth.kicad_sch)

## 预览图集 / Gallery

![hero.png](docs/images/hero.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
