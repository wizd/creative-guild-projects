# #72 口袋智能自动量程低压数字万用表（PocketMeter DMM） / PocketMeter DMM: Safe Low-Voltage Auto-Ranging Smart Pocket Multimeter

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![PocketMeter DMM: Safe Low-Voltage Auto-Ranging Smart Pocket Multimeter](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 模型与成品视图（Enclosure 3d Render）](docs/images/enclosure-3d-render.png)

*3D 模型与成品视图（Enclosure 3d Render）*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/pocketmeter-dmm__3d_top.png" alt="PCB 3D PCBA 正面渲染（52×108mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（52×108mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/pocketmeter-dmm__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（52×108mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（52×108mm · 2层）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/web-desktop-dark.png" alt="桌面端深色界面（Web Desktop Dark）" width="420" /><br/><code>Desktop</code> <sub>桌面端深色界面（Web Desktop Dark）</sub> | <img src="docs/images/web-desktop-light-pwm.png" alt="桌面端浅色界面（Web Desktop Light Pwm）" width="420" /><br/><code>Desktop</code> <sub>桌面端浅色界面（Web Desktop Light Pwm）</sub> |
| <img src="docs/images/web-mobile-dark.png" alt="移动端界面预览（Web Mobile Dark）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Web Mobile Dark）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：品类灵感 / Category Inspiration：汲取亚马逊与沃尔玛工具类畅销自动量程万用表（AstroAI / Klein Tools auto-ranging DMMs）的品类方向与创客核心痛点——传统台式/便携表笨重、无电脑实时趋势记录、弱电调试（树莓派/Arduino/ESP32）缺乏低电压高分辨率与安全限流保护。 % 独立原创 MIT 开源 / 100% Original MIT Design：本项目所有电路原理图、108×52 mm PCB 版图、防滑人体工学外壳 3D 几何结构（STL/GLB）、ESP-IDF 固件及浏览器大屏记录仪代码均为 100% 独立原创 MIT 开源工程，不包含任何第三方商标、Logo 或受版权保护的专有外观。
- **English**：PocketMeter DMM: Safe Low-Voltage Auto-Ranging Smart Pocket Multimeter: 100% original MIT open-source maker project inspired by Amazon & Walmart Best-Seller AstroAI & Klein Tools auto-ranging digital multimeters, complete with interactive 3D models, engineering source files, standardized BOM, and step-by-step build guide.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥103 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| ESP32-C3-MINI-1-N4 | RISC-V 160MHz 4MB Flash BLE 5.0 USB-Serial MCU (LCSC C2934560) | 1 | pcs | 11.50 | 11.50 | 立创商城/淘宝散买 |
| ADS1115IDGSR | 16-bit 860SPS I2C Differential ADC MSOP-10 (LCSC C37593) | 1 | pcs | 9.80 | 9.80 | 立创商城/嘉立创SMT |
| TMUX1204DCKR | 4:1 Low-Leakage CMOS Analog Mux VSSOP-10 (LCSC C2684369) | 2 | pcs | 3.60 | 7.20 | 立创商城/嘉立创SMT |
| MCP6002-I/SN | Dual RRIO Op-Amp SOIC-8 (LCSC C7377) | 1 | pcs | 2.10 | 2.10 | 立创商城/嘉立创SMT |
| REF3030AIDBZR | 3.000V 0.2% Precision Voltage Reference SOT-23 (LCSC C39711) | 1 | pcs | 3.40 | 3.40 | 立创商城/嘉立创SMT |
| INA180A1IDBVR | 20V/V Current Sense Amplifier SOT-23-5 (LCSC C181414) | 1 | pcs | 2.80 | 2.80 | 立创商城/嘉立创SMT |
| SN74LVC1G17DBVR | Single Schmitt Trigger Buffer SOT-23-5 (LCSC C7842) | 1 | pcs | 0.45 | 0.45 | 立创商城基础库 |
| TP4056 + DW01A + FS8205A | 500mA LiPo Charger & Battery Protection IC Set | 1 | set | 1.60 | 1.60 | 立创商城/嘉立创基础库 |
| ME6211C33M5G-N + USBLC6-2SC6 | 3.3V 500mA Low-Noise LDO + USB ESD Array | 1 | set | 1.15 | 1.15 | 立创商城基础库 |
| Precision 0.1% Thin-Film Resistor Kit | 0805 0.1% (1.00M / 90.9k / 100k / 10.0k / 1.00k) | 7 | pcs | 0.35 | 2.45 | 立创商城精密电阻 |
| Current Sense Shunt & PTC Polyfuse | 2512 0.100R 1% 1W Shunt + 1812 MF-MSMF200/24 2A PTC | 1 | set | 2.20 | 2.20 | 立创商城/淘宝 |
| Protection & Passives Pack | SMBJ36A TVS + 2x BAT54S + 2N7002 + 0603 R/C/LEDs | 1 | lot | 3.50 | 3.50 | 立创商城基础库 |
| MLT-7525 SMD Buzzer | 7.5x7.5mm 4kHz Magnetic Continuity Buzzer (LCSC C94599) | 1 | pcs | 1.40 | 1.40 | 立创商城/淘宝 |
| 1.47-inch IPS TFT Display Module | 172x320 ST7789V3 SPI High-Brightness Color Screen | 1 | pcs | 14.50 | 14.50 | 淘宝/1688模组 |
| USB-C 16P Receptacle + 3x Tactile Switches | TYPE-C-31-M-12 + 3x TS-1187A + JST-PH-2P Header | 1 | set | 2.40 | 2.40 | 立创商城/淘宝 |
| 4mm Shrouded Safety Banana Jacks | Red / Black / Amber PCB-Mount 4mm Safety Sockets | 3 | pcs | 1.80 | 5.40 | 淘宝/1688仪器配件 |
| 603048 3.7V 1000mAh LiPo Battery | With JST-PH-2.0 Connector & Built-in Protection Board | 1 | pcs | 11.00 | 11.00 | 淘宝/1688锂电池 |
| Custom 2-Layer FR4 PCB (108x52mm) | 1.6mm HASL/ENIG Matte Black/Green (JLCPCB 5pcs prorated) | 1 | pcs | 4.00 | 4.00 | 嘉立创打样(5片¥20均摊) |
| 3D-Printed Clamshell + Anti-Slip Bumper | PLA+/PETG Matte Charcoal Shell + TPU Amber Bumper & Keys | 1 | set | 7.50 | 7.50 | 自打耗材/三维猴代打 |
| Silicone 4mm Test Lead Probes + M2.5 Hardware | Soft Silicone 10A 4mm Probes + 4x M2.5x12 Screws & Inserts | 1 | set | 8.80 | 8.80 | 淘宝/1688表笔与紧固件 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 35 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 9 个嵌入式固件源码与测试文件
- `software/` — 16 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/enclosure/pocketmeter-dmm-assembly.glb`](hardware/3d-models/enclosure/pocketmeter-dmm-assembly.glb)
- [`hardware/3d-models/pocketmeter-dmm-assembly.glb`](hardware/3d-models/pocketmeter-dmm-assembly.glb)
- [`hardware/pcb/fabrication/pocketmeter-dmm-gerbers.zip`](hardware/pcb/fabrication/pocketmeter-dmm-gerbers.zip)

## 预览图集 / Gallery

![web-desktop-dark.png](docs/images/web-desktop-dark.png)
![web-desktop-dark.png](docs/images/web-desktop-dark.png)
![web-desktop-light-pwm.png](docs/images/web-desktop-light-pwm.png)
![web-desktop-light-pwm.png](docs/images/web-desktop-light-pwm.png)
![enclosure-3d-render.png](docs/images/enclosure-3d-render.png)
![web-mobile-dark.png](docs/images/web-mobile-dark.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
