# #66 USB-C PD 3.1 140W 功率计与线缆检测仪（WattMeter PD） / WattMeter PD: Inline USB-C PD 3.1 (28V/5A) Power Meter & E-Marker Tester

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![WattMeter PD: Inline USB-C PD 3.1 (28V/5A) Power Meter & E-Marker Tester](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/scenes/scene_01_laptop_gan_desk.png" alt="桌面 GaN 140W 快充串联场景（UI 演示）" width="420" /><br/><code>场景预览</code> <sub>桌面 GaN 140W 快充串联场景（UI 演示）</sub> | <img src="docs/scenes/scene_02_engineer_workbench.png" alt="硬件工程师防静电工作台场景" width="420" /><br/><code>场景预览</code> <sub>硬件工程师防静电工作台场景</sub> |
| <img src="docs/scenes/scene_03_closeup_oled_hero.png" alt="45° 俯角屏窗与三向侧键特写" width="420" /><br/><code>场景预览</code> <sub>45° 俯角屏窗与三向侧键特写</sub> | <img src="docs/images/thumb.jpg" alt="3D 成品外观主预览图" width="420" /><br/><code>外观主图</code> <sub>3D 成品外观主预览图</sub> |


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/wattmeter-pd__3d_top.png" alt="PCB 3D PCBA 正面渲染（58×28mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（58×28mm · 4层）</sub> | <img src="hardware/pcb/renders_3d/wattmeter-pd__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（58×28mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（58×28mm · 4层）</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/assembly/assembly_00_exploded_master.png" alt="00 总装爆炸图、01–07 零件与 R1 放大（Gerber/结构 HOLD）" width="420" /><br/><code>爆炸图</code> <sub>00 总装爆炸图、01–07 零件与 R1 放大（Gerber/结构 HOLD）</sub> | <img src="docs/assembly/assembly_step_01_pcb_ports.png" alt="01 主板、J1/J2 槽口与 37.0×21.6 孔位干配（背面 J3 复核）" width="420" /><br/><code>Step 01</code> <sub>01 主板、J1/J2 槽口与 37.0×21.6 孔位干配（背面 J3 复核）</sub> |
| <img src="docs/assembly/assembly_step_02_oled_buttons.png" alt="02 1.14&quot; IPS 屏 J4 8P FPC 与 SW1 侧向三向键" width="420" /><br/><code>Step 02</code> <sub>02 1.14&quot; IPS 屏 J4 8P FPC 与 SW1 侧向三向键</sub> | <img src="docs/assembly/assembly_step_03_cover_screws.png" alt="03 视窗干合与紧固结构停检（M2×6 叠层 HOLD）" width="420" /><br/><code>Step 03</code> <sub>03 视窗干合与紧固结构停检（M2×6 叠层 HOLD）</sub> |
| <img src="docs/assembly/assembly_step_04_qc_sheet.png" alt="04 三向正交尺寸（62×32×12.6 / 总长 69 mm）与首件质检卡" width="420" /><br/><code>Step 04</code> <sub>04 三向正交尺寸（62×32×12.6 / 总长 69 mm）与首件质检卡</sub> |   |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/desktop-dark-epr140w.png" alt="桌面端深色界面（Desktop Dark Epr140w）" width="420" /><br/><code>Desktop</code> <sub>桌面端深色界面（Desktop Dark Epr140w）</sub> | <img src="docs/images/desktop-light-ripple.png" alt="桌面端浅色界面（Desktop Light Ripple）" width="420" /><br/><code>Desktop</code> <sub>桌面端浅色界面（Desktop Light Ripple）</sub> |
| <img src="docs/images/mobile-dark.png" alt="移动端界面预览（Mobile Dark）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Mobile Dark）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：本项目为 创客公会（Creative Guild · https://guild.vcorp.ai）Batch 3 #66 开源样例工程（slug: usbc-pd-power-meter-tester，分类：electronics）。品类方向受亚马逊热销 USB-C 快充功率测试仪与高功率多口 GaN 快充生态（如 Anker Prime 快充配件与在线 USB-C 功率/线缆检测仪用户痛点）启发，面向电子极客、硬件开发者与维修工程师，解决「虚标 100W/240W 线缆难以分辨、PD 3.1 EPR 28V 握手黑盒、充电头纹波与线损压降不可视」三大痛点。
- **English**：WattMeter PD: Inline USB-C PD 3.1 (28V/5A) Power Meter & E-Marker Tester: 100% original MIT open-source maker project inspired by Amazon Best-Seller Anker Prime chargers & inline USB-C PD power/cable testers, complete with interactive 3D models, engineering source files, standardized BOM, and step-by-step build guide.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥90 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 4层沉金PCB (2oz外层/1.6mm) | 58x28mm 4层 JLC04161H-7628 沉金 2oz外层铜厚 (5片起订折合单片) | 1 | pcs | 14.00 | 14.00 | 嘉立创JLCPCB 4层2oz打样单片均摊(5片约¥70) |
| ESP32-C3-MINI-1-N4 | RISC-V 160MHz Wi-Fi/BLE 4MB Flash 模组 (LCSC C2838502) | 1 | pcs | 10.50 | 10.50 | 立创商城 / 淘宝乐鑫官方授权店 |
| INA228AIDGSR | TI 20-bit 85V 双向高精度功率/能量/电荷监测芯片 VSSOP-10 (LCSC C2841608) | 1 | pcs | 21.50 | 21.50 | 立创商城 / 优信电子散买 |
| FUSB302BMPX | onsemi USB-C PD 3.0/3.1 CC 协议芯片 MLP-14 (LCSC C132291) | 1 | pcs | 5.80 | 5.80 | 立创商城 / 淘宝 |
| MP2451DT-LF-Z | MPS 3.3V-36V宽压输入 600mA 2MHz同步降压芯片 SOT-23-6 (LCSC C78161) | 1 | pcs | 2.20 | 2.20 | 立创商城(耐压36V覆盖28V EPR安全裕量) |
| QMA7981 / LIS3DH | 3轴重力加速度传感器 LGA-12(支持180度自动翻转屏幕) (LCSC C457290) | 1 | pcs | 2.60 | 2.60 | 立创商城 / 1688 |
| 1.14寸 IPS LCD 彩屏模组 | 135x240 ST7789V SPI 8-pin 0.5mm FPC 焊盘/插接屏 | 1 | pcs | 9.80 | 9.80 | 淘宝中景园电子 / 1688 |
| USB-C 24P 5A 公头 (J1) | 24-pin 直通大电流 EPR 5A 夹板/贴片公头 | 1 | pcs | 2.40 | 2.40 | 立创商城 / 淘宝康信达 |
| USB-C 24P 5A 母座 (J2) | 24-pin 全功能大电流 EPR 5A 贴片母座 (LCSC C2765186) | 1 | pcs | 1.80 | 1.80 | 立创商城 / 淘宝韩荣 |
| USB-C 16P 辅助通讯口 (J3) | 16-pin 贴片母座 用于PC WebSerial 100Hz采集与独立供电 (LCSC C2765186) | 1 | pcs | 0.85 | 0.85 | 立创商城 |
| 精密合金采样电阻 (R1) | 10mΩ ±0.5% 2W 2512 低温漂(±50ppm/°C) 锰铜合金电阻 | 1 | pcs | 1.60 | 1.60 | 立创商城 / 淘宝风华高科/大毅 |
| SMBJ33CA 双向TVS (D1/D2) | 33V 600W SMB 封装 VBUS EPR防浪涌保护管 (LCSC C113292) | 2 | pcs | 0.65 | 1.30 | 立创商城(高于28V EPR工作电压且低于36V Buck耐压) |
| PESD24VL1BA / ESD24V (D3/D4) | 24V工作耐压低容值 CC1/CC2/D+/D- ESD保护器件 | 2 | pcs | 0.55 | 1.10 | 立创商城(防28V VBUS与CC短接击穿) |
| B5819W 肖特基二极管 (D5-D7) | 40V 1A SOD-123 电源OR-ing防倒灌二极管 (LCSC C8598) | 3 | pcs | 0.18 | 0.54 | 立创商城 |
| 3向拨轮按键开关 (SW1) | 侧按左/右/下压三向导航拨动开关 贴片 | 1 | pcs | 1.40 | 1.40 | 淘宝 / 立创商城 |
| 8-pin 0.5mm FPC连接器 (J4) | 下接翻盖式 0.5mm间距 IPS屏幕连接座 | 1 | pcs | 0.45 | 0.45 | 立创商城 |
| 功率电感 10uH (L1) | 10uH ±20% 1.2A 屏蔽功率电感 3015封装 (LCSC C167220) | 1 | pcs | 0.55 | 0.55 | 立创商城 |
| 阻容套件 (0402/0603/0805) | 10uF/50V X7R陶瓷电容、100nF去耦、4.7kΩ/10kΩ/5.1kΩ 1%电阻等共26颗 | 1 | set | 3.20 | 3.20 | 立创商城贴片散料套装 |
| 3D打印外壳 (上下壳) | PLA+/PETG/光固化树脂打印 (62x32x12.6mm 双片卡扣+螺丝固定) | 1 | set | 6.50 | 6.50 | 自打耗材约12g(约¥1.5)或嘉立创三维猴树脂代打(约¥6.5) |
| 透明亚克力屏幕视窗片 | 28.4x16.8x1.2mm 激光切割高透PC/PMMA保护镜片 | 1 | pcs | 1.80 | 1.80 | 淘宝激光切割亚克力定制 |
| M2x6 沉头自攻/机牙螺丝 | 304不锈钢黑化 M2x6mm 外壳紧固螺丝 | 4 | pcs | 0.15 | 0.60 | 淘宝五金件 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 32 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 19 个嵌入式固件源码与测试文件
- `software/` — 20 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/enclosure/wattmeter-pd-assembly.glb`](hardware/3d-models/enclosure/wattmeter-pd-assembly.glb)
- [`hardware/3d-models/wattmeter-pd-assembly.glb`](hardware/3d-models/wattmeter-pd-assembly.glb)
- [`hardware/pcb/fab/wattmeter-pd-gerbers.zip`](hardware/pcb/fab/wattmeter-pd-gerbers.zip)

## 预览图集 / Gallery

![desktop-dark-epr140w.png](docs/images/desktop-dark-epr140w.png)
![desktop-dark-epr140w.png](docs/images/desktop-dark-epr140w.png)
![desktop-light-ripple.png](docs/images/desktop-light-ripple.png)
![desktop-light-ripple.png](docs/images/desktop-light-ripple.png)
![mobile-dark.png](docs/images/mobile-dark.png)
![mobile-dark.png](docs/images/mobile-dark.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
