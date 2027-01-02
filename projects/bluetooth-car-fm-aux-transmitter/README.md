# #76 老车无损蓝牙转 FM/AUX 车载音频桥接器（FM-Link Car） / FM-Link Car: Open-Source Bluetooth A2DP to Stereo FM/AUX Car Adapter & Voltage Monitor

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![FM-Link Car: Open-Source Bluetooth A2DP to Stereo FM/AUX Car Adapter & Voltage Monitor](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/fm-link-car__3d_top.png" alt="PCB 3D PCBA 正面渲染（72×48mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（72×48mm · 4层）</sub> | <img src="hardware/pcb/renders_3d/fm-link-car__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（72×48mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（72×48mm · 4层）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/configurator-alarm-state.png" alt="告警与异常状态界面（Configurator Alarm State）" width="420" /><br/><code>Desktop</code> <sub>告警与异常状态界面（Configurator Alarm State）</sub> | <img src="docs/images/configurator-desktop.png" alt="软件与控制台界面（Configurator Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Configurator Desktop）</sub> |
| <img src="docs/images/configurator-mobile.png" alt="移动端界面预览（Configurator Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Configurator Mobile）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：大量 2005–2018 年出厂的经典燃油老车只有原厂 FM 收音机或 3.5mm AUX 接口，没有蓝牙音乐与快充口。市面热销的百元内点烟器蓝牙发射器往往存在三大缺陷：点烟器位置偏低导致开车低头盲操危险、共地充电引发严重的发电机电流啸叫（Alternator Whine）、以及无法自定义 RDS 文本与空白频点记忆。 FM-Link Car 采用「仪表台/空调口磁吸主机 + 点烟器独立宽压供电线」的分体式人体工学方案，将所有高频操作抬升至视线平齐位置：
- **English**：FM-Link Car: Open-Source Bluetooth A2DP to Stereo FM/AUX Car Adapter & Voltage Monitor: 100% original MIT open-source maker project inspired by Amazon & Walmart Best-Seller car Bluetooth FM transmitters with fast charger & voltage display, complete with interactive 3D models, engineering source files, standardized BOM, and step-by-step build guide.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥97 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| ESP32-WROOM-32E-N4 | Dual-Core MCU, 4MB Flash, Classic BT A2DP + BLE, PCB Antenna | 1 | pcs | 12.50 | 12.50 | LCSC C701341 / 立创商城现货 |
| PCM5102A | 32-bit/384kHz I2S Stereo Audio DAC, TSSOP-20, 112dB SNR | 1 | pcs | 6.80 | 6.80 | LCSC C132189 / 淘宝芯片散买 |
| QN8027 | Micro-Power Stereo FM Transmitter with RDS, MSOP-10 (alt: KT0803L) | 1 | pcs | 3.20 | 3.20 | 淘宝/1688 射频芯片散买 (C2689412) |
| 24.000MHz Crystal | SMD 3225 ±10ppm 12pF Quartz Resonator for QN8027 | 1 | pcs | 0.45 | 0.45 | LCSC C9002 / 立创基础库 |
| B600 Audio Isolation Transformer | 600:600 Ohm Dual-Channel EI14 Transformer (Ground-Loop Eliminator) | 1 | pcs | 3.80 | 3.80 | 淘宝/1688 音频隔离变压器 |
| LMR33630ADDAR | 3.8V-36V Wide-Input 5V/3A Sync Buck Converter, SOIC-8-EP (12V/24V Car) | 2 | pcs | 5.20 | 10.40 | LCSC C466016 / 车规宽压双路独立 |
| TPS2514ADBVR | USB Dedicated Charging Port (DCP) Controller, SOT-23-6 | 2 | pcs | 1.40 | 2.80 | LCSC C129229 / 立创商城 |
| AP2112K-3.3TRG1 | Low-Noise 3.3V 600mA LDO (1x Digital VDD, 1x Analog DAC AVDD) | 2 | pcs | 0.55 | 1.10 | LCSC C51118 / 立创基础库 |
| CP2102N-A02-GQFN24 | USB-to-UART Bridge for ESP-IDF Flashing & WebSerial Config | 1 | pcs | 5.50 | 5.50 | LCSC C969151 / 立创商城 |
| AOD403 | P-Channel MOSFET -30V -70A Reverse Polarity Protection, TO-252 | 1 | pcs | 0.90 | 0.90 | LCSC C155537 / 淘宝散买 |
| SMBJ30A | 30V 600W Unidirectional Automotive TVS Surge Suppressor, SMB | 1 | pcs | 0.35 | 0.35 | LCSC C78379 / 车规抛负载防护 |
| PPTC 3.0A 36V Fuse | SMD 1812 3.0A Resettable Polyfuse for Input Overcurrent | 1 | pcs | 0.60 | 0.60 | LCSC C883179 / 立创商城 |
| Shielded Power Inductors 10uH 4.5A | SMD 0630 Shielded Ferrite Inductors (2x Buck + 1x Input Pi-Filter) | 3 | pcs | 1.10 | 3.30 | LCSC C167217 / 立创商城 |
| 1.3-inch OLED Module | SH1106 128x64 I2C High-Contrast White/Cyan OLED Display (4-Pin) | 1 | pcs | 11.50 | 11.50 | 淘宝/拼多多 1.3寸OLED模块 |
| EC11 Rotary Encoder | 20-Detent D-Shaft 15mm Rotary Encoder with Push Switch | 1 | pcs | 1.80 | 1.80 | 淘宝/立创 EC11 编码器 |
| 3.5mm TRS Stereo Audio Jack | PJ-320A 5-Pin SMD/THT Stereo Jack with Insert Detection Switch | 1 | pcs | 0.65 | 0.65 | LCSC C95562 / 淘宝散买 |
| USB Power & Config Connectors | 1x 16P USB-C (Config) + 1x USB-C (5V/3A) + 1x USB-A (5V/3A) | 3 | pcs | 0.85 | 2.55 | LCSC C165948 / 立创基础库 |
| Passives & Protection Kit | 0.1% 100k/10k ADC Divider, 20dB RF Attenuator, 50V MLCC/Electrolytic, Ferrite Beads, USBLC6 ESD, WS2812B | 1 | set | 5.80 | 5.80 | 立创基础库贴片散件打包 |
| 4-Layer FR-4 PCB (72x48mm) | 72x48mm 1.6mm Matte Black HASL Lead-Free (JLCPCB 5pcs avg per unit) | 1 | pcs | 7.00 | 7.00 | 嘉立创4层板打样均摊价 |
| 12V/24V Cigarette Lighter Cable | 18AWG 1.2m Automotive Power Cord with 5A Glass Fuse & XH-2P Plug | 1 | pcs | 5.50 | 5.50 | 淘宝/1688 车充点烟器带保险丝线 |
| 3D Printed ASA Enclosure & Mount | Top/Bottom Housing + Knurled Knob + Air-Vent Magnetic Base (~48g Heat-Resistant ASA) | 1 | set | 6.50 | 6.50 | 自打ASA耐高温耗材均摊 / 嘉立创3D打印 |
| N52 Magnets & M2.5 Fasteners | 8x D10x2mm N52 Neodymium Magnets + 4x M2.5x10 Screws + 4x M2.5 Brass Inserts + 3M VHB Pad | 1 | set | 4.20 | 4.20 | 淘宝五金件散买 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 32 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 10 个嵌入式固件源码与测试文件
- `software/` — 11 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/fm_link_car_assembly.glb`](hardware/3d-models/fm_link_car_assembly.glb)
- [`hardware/3d-models/mechanical/glb/fm_link_car_assembly.glb`](hardware/3d-models/mechanical/glb/fm_link_car_assembly.glb)
- [`hardware/pcb/production/fm-link-car-gerbers.zip`](hardware/pcb/production/fm-link-car-gerbers.zip)

## 预览图集 / Gallery

![configurator-desktop.png](docs/images/configurator-desktop.png)
![configurator-desktop.png](docs/images/configurator-desktop.png)
![configurator-alarm-state.png](docs/images/configurator-alarm-state.png)
![configurator-mobile.png](docs/images/configurator-mobile.png)
![configurator-alarm-state.png](docs/images/configurator-alarm-state.png)
![configurator-mobile.png](docs/images/configurator-mobile.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
