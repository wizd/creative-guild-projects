# #80 重力翻转六面体专注计时魔方（StudyFocus Flip） / StudyFocus Flip: Gravity-Flip 6-Face Haptic Productivity Cube Timer

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![StudyFocus Flip: Gravity-Flip 6-Face Haptic Productivity Cube Timer](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/studyfocus-flip__3d_top.png" alt="PCB 3D PCBA 正面渲染（44×44mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（44×44mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/studyfocus-flip__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（44×44mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（44×44mm · 2层）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/desktop-1440x900.png" alt="软件与控制台界面（Desktop 1440x900）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Desktop 1440x900）</sub> | <img src="docs/images/mobile-390x844.png" alt="移动端界面预览（Mobile 390x844）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Mobile 390x844）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：受亚马逊热销桌面重力翻转专注计时品类（Ticktime / Hexagon 等）的用户痛点启发，StudyFocus Flip 是 100% 独立原创的 MIT 开源硬件、固件与网页配套生态方案——专为图书馆、自习室与深度工作场景打造「极简零干扰」的实体专注仪表： 六面一翻即计时，倒扣即暂停：将 5 / 10 / 15 / 25 / 45 / 60 分钟（可自由改写为 1–180 分钟）以浮雕/凹刻形式刻在 56mm 倒角正方体六面；翻至任意一面稳定 400ms 即锁定时长并自动计时，计时中将屏幕面朝下倒扣（-Z）即瞬间暂停并熄屏省电，翻回原面自动续接。
- **English**：Inspired by the ergonomics of desk gravity-flip productivity timers, StudyFocus Flip is a 100% original, MIT-licensed open-source hardware, firmware, and web companion project engineered for distraction-free study and deep work: Flip to Focus, Face-Down to Pause: Six engraved durations (5 / 10 / 15 / 25 / 45 / 60 min, customizable 1–180 min) on a 56mm chamfered cube.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥93 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 44x44mm 2-Layer Mainboard PCB | FR-4 1.6mm HASL Lead-Free Matte Black (studyfocus-flip-gerbers.zip) | 1 | pcs | 4.00 | 4.00 | 嘉立创打样 5片20元折合单片4元 |
| RP2040 Microcontroller | QFN-56 Dual-Core ARM Cortex-M0+ (LCSC C2040) | 1 | pcs | 5.50 | 5.50 | 立创商城/淘宝散买 |
| W25Q16JVSSIQ QSPI Flash | 16Mbit / 2MB SOIC-8 NOR Flash (LCSC C179173) | 1 | pcs | 1.80 | 1.80 | 立创商城/淘宝散买 |
| LIS3DH 3-Axis Accelerometer | LGA-16 Ultra-Low-Power MEMS I2C + INT1 Wake (LCSC C15134) | 1 | pcs | 4.80 | 4.80 | 立创商城/淘宝散买 |
| DRV2605LDGS Haptic Driver | VSSOP-10 I2C LRA/ERM Smart Haptic Driver (LCSC C527464) | 1 | pcs | 9.50 | 9.50 | 立创商城/淘宝散买 |
| 1.28-inch Circular IPS/OLED Display | 240x240 GC9A01 SPI Circular Display Module (or 0.96in I2C OLED alt) | 1 | pcs | 24.00 | 24.00 | 淘宝/1688 电子模块散买 |
| 8mm Coin LRA Linear Resonant Actuator | 0832 175Hz/235Hz Z-Axis Haptic Motor with Adhesive | 1 | pcs | 6.50 | 6.50 | 淘宝/1688 散买 |
| 600mAh 3.7V Protected LiPo Battery | 602535 Li-Polymer Cell with Built-in PCM & JST-PH 2.0mm Plug | 1 | pcs | 12.00 | 12.00 | 淘宝/1688 航模电池散买 |
| USB-C 16-Pin Receptacle & ESD/PTC Protection | TYPE-C-31-M-12 + USBLC6-2SC6 + 500mA 1206 PTC Fuse | 1 | set | 2.20 | 2.20 | 立创商城基础/扩展库 |
| LiPo Charger & Power-Path IC Set | TP4056 ESOP-8 + AO3401A P-MOSFET + SS14 + ME6211C33M5G LDO | 1 | set | 3.20 | 3.20 | 立创商城基础库 |
| MLT-5020 SMD Passive Buzzer & Mute Switch | 5x5mm Passive Piezo + 2N7002 + MSK12C02 SPDT Slide Switch | 1 | set | 2.80 | 2.80 | 立创商城/淘宝散买 |
| WS2812B-2020 LED & 12MHz Crystal & Tactile Switch | WS2812B-2020 + 12MHz 3225 XTAL + TS-1187A + JST Connectors | 1 | set | 3.50 | 3.50 | 立创商城散买 |
| 0603 SMD Resistors & Capacitors Kit | 12x Resistors (5.1k/27R/4.7k/4k/10k/100k/1k) + 10x MLCC Caps | 1 | set | 2.50 | 2.50 | 立创商城基础库/淘宝样书 |
| 3D Printed 56mm Chamfered Cube Enclosure | Matte PLA/PETG Body + Lid (~42g filament studyfocus-body/lid.stl) | 1 | set | 8.50 | 8.50 | 自打PLA耗材约4元或嘉立创三维猴SLA约18元 |
| M2.5x6mm Screws & Heat-Set Inserts + Silicone Feet | 4x M2.5 Brass Inserts + 4x M2.5 Countersunk Screws + Rubber Pads | 1 | set | 2.20 | 2.20 | 淘宝五金件散买 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 27 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 12 个嵌入式固件源码与测试文件
- `software/` — 20 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 4 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/cad/studyfocus-cube.glb`](hardware/3d-models/cad/studyfocus-cube.glb)
- [`hardware/3d-models/studyfocus-cube.glb`](hardware/3d-models/studyfocus-cube.glb)
- [`hardware/pcb/manufacturing/studyfocus-flip-gerbers.zip`](hardware/pcb/manufacturing/studyfocus-flip-gerbers.zip)

## 预览图集 / Gallery

![desktop-1440x900.png](docs/images/desktop-1440x900.png)
![desktop-1440x900.png](docs/images/desktop-1440x900.png)
![mobile-390x844.png](docs/images/mobile-390x844.png)
![mobile-390x844.png](docs/images/mobile-390x844.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
