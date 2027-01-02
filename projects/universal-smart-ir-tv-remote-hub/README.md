# #74 360° 全向智能红外万能遥控中枢（IR-Blaster Hub） / IR-Blaster Hub: 360-Degree Wi-Fi Universal Smart TV & AC IR Remote Hub

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![IR-Blaster Hub: 360-Degree Wi-Fi Universal Smart TV & AC IR Remote Hub](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/ir-blaster-hub__3d_top.png" alt="PCB 3D PCBA 正面渲染（64×64mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（64×64mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/ir-blaster-hub__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（64×64mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（64×64mm · 2层）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/desktop-automation.png" alt="软件与控制台界面（Desktop Automation）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Desktop Automation）</sub> | <img src="docs/images/desktop-studio.png" alt="软件与控制台界面（Desktop Studio）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Desktop Studio）</sub> |
| <img src="docs/images/mobile-studio.png" alt="移动端界面预览（Mobile Studio）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Mobile Studio）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：灵感源自亚马逊 / 沃尔玛热销的万能电视遥控器与智能红外中枢品类（如客厅老电视、变频空调、风扇、功放/音响仍大量依赖传统红外遥控，遥控器散落且无法接入本地智能家居的痛点）。本项目为 100% 独立原创 MIT 开源软硬件实现，不含任何第三方商标、云端绑定或专有协议依赖，整机物料成本仅约 ¥46.26 RMB，即可把家中所有老旧红外家电一键接入手机浏览器与 Home Assistant 本地局域网控制。 颗 940nm 大功率红外发射管：环周 5 颗（间隔 72° 水平外射）+ 中心 1 颗广角向上（天花板漫反射补盲），采用 3 路串联平衡限流 + AO3400A N-MOSFET 脉冲大电流驱动（33% 占空比峰值约 660mA）+ 470µF 低 ESR 储能电容，轻松覆盖 10 米房间无死角；
- **English**：IR-Blaster Hub 360 is a 100% original, MIT-licensed, local-first Wi-Fi universal IR hub inspired by the everyday consumer need to unify legacy TV, inverter AC, fan, and Hi-Fi remotes into modern mobile and Home Assistant workflows—without cloud lock-in or subscriptions.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥46 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| Ø64mm 圆形双层 PCB 主板 | FR4 1.6mm 哑黑阻焊沉金/喷锡 直径64mm | 1 | pcs | 4.00 | 4.00 | 嘉立创打样(5片¥20折合单片¥4，或每月免费打样券¥0) |
| ESP32-C3-MINI-1-N4 主控模组 | RISC-V 160MHz 4MB Flash Wi-Fi 2.4G + BLE 5.0 (LCSC C2838502) | 1 | pcs | 11.50 | 11.50 | 立创商城 / 淘宝乐鑫代理散买 |
| 940nm 大功率水平红外发射管 (D1-D5) | TSAL6200 / IR333C-A 5mm 940nm 脉冲峰值1A (LCSC C2682619) | 5 | pcs | 0.45 | 2.25 | 立创商城 / 淘宝散买 |
| 940nm 顶部广角红外发射管 (D6) | TSAL6400 5mm 940nm ±25°广角向上发射 (LCSC C2682620) | 1 | pcs | 0.55 | 0.55 | 立创商城 / 淘宝散买 |
| AO3400A 逻辑电平 N-MOSFET (Q1) | SOT-23 30V 5.7A Rds(on)<40mΩ (LCSC C20917) | 1 | pcs | 0.18 | 0.18 | 立创商城 / 嘉立创 SMT 基础库 |
| 38kHz 红外一体接收解码头 (U3) | VS1838B / TSOP4838 38kHz 带通滤波 (LCSC C492401) | 1 | pcs | 0.80 | 0.80 | 立创商城 / 淘宝电子元件散买 |
| SHT40 温湿度传感器 (U4) | Sensirion SHT40-AD1B-R2 DFN-4 ±0.2°C I2C 0x44 (LCSC C2691704) | 1 | pcs | 7.80 | 7.80 | 立创商城 / 1688 原装散片 |
| USB Type-C 16P 母座 (J1) | HRO TYPE-C-31-M-12 贴片16脚 (LCSC C165948) | 1 | pcs | 0.65 | 0.65 | 立创商城 / 嘉立创 SMT 基础库 |
| 3.3V 低压差稳压器 LDO (U2) | ME6211C33M5G-N SOT-23-5 500mA (LCSC C82942) | 1 | pcs | 0.28 | 0.28 | 立创商城 / 嘉立创 SMT 基础库 |
| USB 2.0 ESD 静电保护阵列 (D7) | USBLC6-2SC6 SOT-23-6 (LCSC C7519) | 1 | pcs | 0.35 | 0.35 | 立创商城 / 嘉立创 SMT 基础库 |
| 1.5A 自恢复保险丝 (F1) | 1206 1.5A/6V PTC 过流保护 (LCSC C369159) | 1 | pcs | 0.30 | 0.30 | 立创商城 / 淘宝散买 |
| 470uF 10V 低 ESR 储能电解电容 (C1) | SMD 6.3x7.7mm 红外大电流脉冲缓冲 (LCSC C134793) | 1 | pcs | 0.45 | 0.45 | 立创商城 / 淘宝散买 |
| WS2812B-2020 状态灯珠 (D8) | PLCC-4 2.0x2.0mm 可编程 RGB (LCSC C2976072) | 1 | pcs | 0.35 | 0.35 | 立创商城 / 淘宝散买 |
| 贴片轻触按键 (SW1/SW2) | PTS810 4.2x3.2mm BOOT与RESET微动开关 (LCSC C318884) | 2 | pcs | 0.25 | 0.50 | 立创商城 / 嘉立创 SMT 扩展库 |
| 阻容及排针辅料包 | 10Ω/1206×3 + 5.1k/4.7k/10k/100Ω 0603阻容×15 + 4P排针×1 | 1 | set | 1.80 | 1.80 | 立创商城 / 淘宝0603样品册散配 |
| 3D打印哑光底座 (ir_hub_base.stl) | Ø70mm 黑色 PETG/PLA+ FDM 打印（约16g耗材） | 1 | pcs | 4.50 | 4.50 | 桌面3D打印自制或嘉立创三维猴代打 |
| 透红外磨砂圆顶罩 (ir_hub_dome.stl) | Ø70mm 1.4mm等厚 深色透明PC/PETG光固化或透红外亚克力罩 | 1 | pcs | 7.50 | 7.50 | 嘉立创三维猴半透树脂染色/淘宝Ø70透红外半球罩 |
| 紧固螺丝与防滑脚垫 | M2.5×6mm 螺丝×4 + 底部硅胶防滑垫圈 + USB-C 供电线 | 1 | set | 2.50 | 2.50 | 淘宝 / 1688 五金配件散买 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 25 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 21 个嵌入式固件源码与测试文件
- `software/` — 17 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/enclosure/ir_hub_assembly.glb`](hardware/3d-models/enclosure/ir_hub_assembly.glb)
- [`hardware/3d-models/ir_hub_assembly.glb`](hardware/3d-models/ir_hub_assembly.glb)
- [`hardware/pcb/fab/gerbers.zip`](hardware/pcb/fab/gerbers.zip)

## 预览图集 / Gallery

![desktop-automation.png](docs/images/desktop-automation.png)
![desktop-automation.png](docs/images/desktop-automation.png)
![desktop-studio.png](docs/images/desktop-studio.png)
![desktop-studio.png](docs/images/desktop-studio.png)
![mobile-studio.png](docs/images/mobile-studio.png)
![mobile-studio.png](docs/images/mobile-studio.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
