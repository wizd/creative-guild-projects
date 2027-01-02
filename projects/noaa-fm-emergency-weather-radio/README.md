# #77 太阳能应急气象波段收音机与信标（SolarAlert Radio） / SolarAlert Radio: Open-Source FM/AM/NOAA Weather Band Emergency Solar Radio

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![SolarAlert Radio: Open-Source FM/AM/NOAA Weather Band Emergency Solar Radio](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/solaralert-radio__3d_top.png" alt="PCB 3D PCBA 正面渲染（112×64mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（112×64mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/solaralert-radio__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（112×64mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（112×64mm · 2层）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/web-desktop.png" alt="软件与控制台界面（Web Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Web Desktop）</sub> | <img src="docs/images/web-mobile.png" alt="移动端界面预览（Web Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Web Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：设计灵感 / Inspiration：本项目汲取亚马逊与沃尔玛热销应急防灾气象收音机（如 Midland / FosPower 应急手摇太阳能气象收音机品类）在户外露营、停电防汛、飓风/地震应急场景下的真实用户痛点，以 100% 独立原创 MIT 开源硬件、固件与 Web 配置器 重新设计： 全波段双芯数字接收 / Full-Band Dual-Chip RF: ESP32-C3 主控通过共享 I2C 总线驱动 Si4735-D60（FM 64–108 MHz / AM 520–1710 kHz / SW）+ Si4707-B20（北美 NOAA 7 频道 162.400–162.550 MHz 气象警报波段），配合 380 mm 拉杆天线、AM 磁棒天线及 3.5 mm 耳机线 FM 天线复用（10。
- **English**：SolarAlert Radio: Open-Source FM/AM/NOAA Weather Band Emergency Solar Radio: 100% original MIT open-source maker project inspired by Amazon & Walmart Best-Seller Midland & FosPower solar NOAA emergency weather radios, complete with interactive 3D models, engineering source files, standardized BOM, and step-by-step build guide.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥138 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| ESP32-C3-WROOM-02-N4 | RISC-V Wi-Fi/BLE MCU Module 4MB Flash SMD | 1 | pcs | 11.50 | 11.50 | 立创商城 C2934560 / 淘宝电子元器件散买 |
| Si4735-D60-GU | FM/AM/SW Digital Broadcast Radio Receiver SSOP-24 | 1 | pcs | 24.00 | 24.00 | 淘宝/优信电子散片或立创订货 |
| Si4707-B20-GM | NOAA Weather Band 162.400-162.550MHz & SAME Receiver QFN-20 | 1 | pcs | 26.00 | 26.00 | 淘宝/1688 现货散买（可选单装或双芯全频配置） |
| PAM8403DR | 3W Dual/Bridge Class-D Audio Power Amplifier SOP-16 | 1 | pcs | 0.85 | 0.85 | 立创商城 C113367（基础库） |
| CN3791 | 6V Solar Panel MPPT 1S Li-ion Battery Charger SOP-10 | 1 | pcs | 3.20 | 3.20 | 立创商城 C174717 / 淘宝散买 |
| IP5306 | 1A Charge + 5V/2.1A Boost Emergency Powerbank PMIC ESOP-8 | 1 | pcs | 1.40 | 1.40 | 立创商城 C181692 / 1688 现货 |
| DW01A + FS8205A | Single-Cell Li-ion Battery Protection IC + Dual N-MOSFET | 1 | set | 0.60 | 0.60 | 立创商城 C14213 + C16095 |
| ME6211C33M5G-N | 3.3V 500mA Low-Iq LDO Regulator SOT-23-5 | 1 | pcs | 0.45 | 0.45 | 立创商城 C82942（基础库） |
| 32.768kHz Crystal & RF Inductors | 32.768kHz 12.5pF XTAL + 100nH/270nH RF Chokes + Ferrite Rod AM Coil | 1 | set | 4.50 | 4.50 | 立创商城 / 淘宝收音机磁棒天线套件 |
| USB-C 16P + USB-A Female + 3.5mm TRS Jack | TYPE-C-31-M-12 + USB-A 5V Output + PJ-320A 3.5mm Headphone/FM-Ant Mux | 1 | set | 3.80 | 3.80 | 立创商城 C165948 / 淘宝接插件 |
| 1W White Spotlight LED + Dual SOS LEDs | 3535 1W Cool White 6000K + 5mm/2835 High-Brightness Red/White LED + AO3400 MOSFET | 1 | set | 3.60 | 3.60 | 淘宝 LED 散件 + 立创商城 C20917 |
| 0.96 inch I2C OLED Display | 128x64 Monochrome SSD1306 White/Yellow-Blue 4-Pin Module | 1 | pcs | 9.50 | 9.50 | 淘宝/1688 现成模块 |
| EC11 Rotary Encoder + Tactile Switches | EC11 Tuning Knob w/ Push Switch + 4x 6x6mm Silicone Tactile Buttons + Slide Power Switch | 1 | set | 4.80 | 4.80 | 淘宝/立创基础开关件 |
| 40mm 4Ohm 3W Waterproof Speaker | NdFeB Full-Range Voice Cavity Speaker (IP65 Mylar Cone) | 1 | pcs | 6.50 | 6.50 | 淘宝/1688 户外防水喇叭 |
| Telescopic Whip Antenna | 5-Section Stainless Steel 380mm FM/WB Rod Antenna w/ M2.5 Lug | 1 | pcs | 3.50 | 3.50 | 淘宝收音机拉杆天线 |
| 6V 1.5W Monocrystalline Solar Panel | 95x55mm Epoxy Laminated 6V 250mA Solar Cell w/ JST-PH2.0 Lead | 1 | pcs | 9.80 | 9.80 | 淘宝/1688 小型太阳能滴胶板 |
| 18650 3200mAh Protected Li-ion Cell + Holder | 3.7V INR18650 Brand Cell + Spring PCB Battery Holder (BH-18650-PC) | 1 | set | 16.50 | 16.50 | 淘宝亿纬/力神正品电芯 + 电池盒 |
| Passives & Protection Kit | 0603/0805 Resistors | 1 | SS34 Schottky | 6.00 | 10.00 | 1 |
| 2-Layer FR-4 PCB (112x64mm) | 1.6mm FR-4 HASL Lead-Free Matte Black/Orange Silkscreen (5pcs avg per board) | 1 | pcs | 6.00 | 6.00 | 嘉立创打样 ¥30/5片 折合单片成本 |
| 3D Printed Rugged Enclosure + TPU Bumper | PETG Front/Back Shells + Safety Orange TPU 95A Bumper & Carry Handle + M3 Brass Inserts/Screws | 1 | set | 18.00 | 18.00 | 自有 FDM 打印耗材（约 85g PETG+TPU）+ 淘宝 M3 滚花螺母螺丝包 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 33 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 22 个嵌入式固件源码与测试文件
- `software/` — 17 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 4 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/enclosure/solaralert_assembly.glb`](hardware/3d-models/enclosure/solaralert_assembly.glb)
- [`hardware/3d-models/solaralert_assembly.glb`](hardware/3d-models/solaralert_assembly.glb)
- [`hardware/pcb/kicad/fab/solaralert-radio-gerbers.zip`](hardware/pcb/kicad/fab/solaralert-radio-gerbers.zip)

## 预览图集 / Gallery

![web-desktop.png](docs/images/web-desktop.png)
![web-desktop.png](docs/images/web-desktop.png)
![web-mobile.png](docs/images/web-mobile.png)
![web-mobile.png](docs/images/web-mobile.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
