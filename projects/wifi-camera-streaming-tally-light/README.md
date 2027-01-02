# #73 相机热靴与桌面 Wi-Fi 直播提示灯（AirTally OBS） / AirTally OBS: Wireless Wi-Fi Camera Hot-Shoe & Desk OBS Tally Light

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![AirTally OBS: Wireless Wi-Fi Camera Hot-Shoe & Desk OBS Tally Light](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/airtally-obs__3d_top.png" alt="PCB 3D PCBA 正面渲染（46×36mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（46×36mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/airtally-obs__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（46×36mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（46×36mm · 2层）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/console-desktop.png" alt="软件与控制台界面（Console Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Console Desktop）</sub> | <img src="docs/images/console-mobile.png" alt="移动端界面预览（Console Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Console Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：多机位直播、播客录制与桌面评测创作者在切换机位时，出镜主播常常不知道哪一台相机正在直播（Program），而摄影师在暗光环境下又需要低眩光的提示灯确认当前预监（Preview）或录音静音状态。借鉴亚马逊热销直播演播室配件与 OBS Live 提示灯的品类痛点，AirTally OBS 是一套 100% 独立原创、MIT 开源 的 Wi-Fi 无线相机热靴/桌面双面直播状态提示灯系统，包含：
- **English**：Multi-camera livestreamers, studio podcasters, and solo tech creators need instant visual feedback showing which camera is On-Air (Program) vs Preview, without blinding the camera operator behind the viewfinder. Inspired by popular streaming studio tally accessories, AirTally OBS is a 100% independent, original MIT open-source hardware, firmware, and web director console stack:

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥47 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| PCB 主板打样 (AirTally Mainboard) | 46×36mm 2层 FR4 1.6mm 哑光黑沉金/喷锡 | 1 | pcs | 4.00 | 4.00 | 嘉立创 5片打样约¥20折合单片¥4（新人/月券可免费） |
| 主控模组 ESP32-C3-MINI-1-N4 | RISC-V 160MHz Wi-Fi 4 + BLE 5 4MB Flash (LCSC C2838502) | 1 | pcs | 11.50 | 11.50 | 立创商城 / 淘宝乐鑫代理散买 |
| 双面 RGB 指示灯 WS2812B-2020 | 2.0×2.0mm 内置IC高亮度广角RGB LED（正面6颗+背面2颗，C2976072） | 8 | pcs | 0.28 | 2.24 | 立创商城 / 淘宝散买（单颗约¥0.25-0.30） |
| 电平转换芯片 SN74LVC1T45DBVR | SOT-23-6 3.3V转V_SYS单比特总线电平转换 (C7843) | 1 | pcs | 0.65 | 0.65 | 立创商城散买 |
| 锂电池充电管理 IC TP4056 | ESOP-8 线性充电芯片，配2.4kΩ设定500mA安全充电 (C16581) | 1 | pcs | 0.45 | 0.45 | 立创商城 / 1688 |
| 电源路径 P-MOSFET AO3401A | SOT-23 30V 4A USB/锂电自动无缝切换 (C15127) | 1 | pcs | 0.25 | 0.25 | 立创商城基础库 |
| 肖特基防反二极管 SS34 | SOD-123FL 40V 3A 电源路径隔离 (C8678) | 1 | pcs | 0.22 | 0.22 | 立创商城基础库 |
| 3.3V 低压差稳压器 ME6211C33M5G-N | SOT-23-5 3.3V 500mA LDO (C82942) | 1 | pcs | 0.35 | 0.35 | 立创商城基础库 |
| USB-C 16Pin 母座 TYPE-C-31-M-12 | 贴片 16Pin 支持原生 USB-JTAG 烧录与供电 (C165948) | 1 | pcs | 0.85 | 0.85 | 立创商城 / 淘宝 |
| USB ESD 静电保护 USBLC6-2SC6 | SOT-23-6 低容值双向ESD保护 (C7519) | 1 | pcs | 0.45 | 0.45 | 立创商城基础库 |
| 自恢复保险丝 500mA PPTC | 0805 6V 500mA SELV 过流保护 (C369159) | 1 | pcs | 0.30 | 0.30 | 立创商城 |
| 充电状态指示灯 0603 红/绿 LED | 0603 红灯(CHRG) + 绿灯(STDBY) (C2286/C72043) | 2 | pcs | 0.08 | 0.16 | 立创商城基础库 |
| 贴片阻容套件 (0402/0603/0805) | 5.1k×2/2.4k/330R/1k×2/10k×3/100k 1%×2/100nF×10/1uF/10uF×4/100uF | 1 | kit | 2.60 | 2.60 | 立创商城基础库散料包 |
| 拨动电源开关 + 轻触按键 | MSK12C02 侧拨开关×1 + TS-1187A 贴片轻触键×2 | 3 | pcs | 0.45 | 1.35 | 立创商城 / 淘宝 |
| 电池座 JST-PH-2.0 2Pin 贴片 | 卧贴 2.0mm 间距带防呆卡扣 (C295747) | 1 | pcs | 0.35 | 0.35 | 立创商城 / 淘宝 |
| 聚合物锂电池 603035 700mAh 3.7V | 带保护板(DW01+8205A)及JST-PH2.0插头（续航约6-8h） | 1 | pcs | 11.00 | 11.00 | 淘宝 / 1688 散买（确认正负极序与PCB丝印一致） |
| 3D打印外壳与乳白匀光扩散罩 | 主壳哑光黑PETG/PLA + 正背面扩散罩乳白PLA（总重约28g） | 1 | set | 8.50 | 8.50 | 自备FDM 3D打印约¥3耗材，三维猴/嘉立创3D打印代打约¥8.5 |
| 1/4"-20 英制六角螺母 (冷靴底座嵌件) | 黄铜或304不锈钢 1/4-20 标准相机三脚架内嵌螺母 | 1 | pcs | 0.80 | 0.80 | 淘宝 / 1688 摄影配件散买 |
| M2×6mm 沉头自攻螺丝 | 固定主板与背盖（4颗） | 4 | pcs | 0.15 | 0.60 | 淘宝紧固件散买 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 31 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 21 个嵌入式固件源码与测试文件
- `software/` — 16 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 4 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/airtally-assembly.glb`](hardware/3d-models/airtally-assembly.glb)
- [`hardware/3d-models/enclosure/airtally-assembly.glb`](hardware/3d-models/enclosure/airtally-assembly.glb)
- [`hardware/pcb/manufacturing/airtally-obs-gerbers.zip`](hardware/pcb/manufacturing/airtally-obs-gerbers.zip)

## 预览图集 / Gallery

![console-desktop.png](docs/images/console-desktop.png)
![console-desktop.png](docs/images/console-desktop.png)
![console-mobile.png](docs/images/console-mobile.png)
![console-mobile.png](docs/images/console-mobile.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
