# #64 自托管智能信箱与快递传感枢纽（MailGuard） / MailGuard: Self-Hosted Smart Mailbox Sensor & Parcel Alert Hub

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![MailGuard: Self-Hosted Smart Mailbox Sensor & Parcel Alert Hub](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/inside.png" alt="内部结构透视与开盖视图" width="420" /><br/><code>内部结构</code> <sub>内部结构透视与开盖视图</sub> | <img src="docs/images/rear.png" alt="背面与接口视图" width="420" /><br/><code>背面</code> <sub>背面与接口视图</sub> |
| <img src="docs/images/covers.png" alt="3D 模型与成品视图（Covers）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Covers）</sub> |   |


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/mailguard-field__3d_top.png" alt="PCB 3D PCBA 正面渲染（mailguard-field · 60×38mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（mailguard-field · 60×38mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/mailguard-field__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（mailguard-field · 60×38mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（mailguard-field · 60×38mm · 2层）</sub> |
| <img src="hardware/pcb/renders_3d/mailguard-dock__3d_top.png" alt="PCB 3D PCBA 正面渲染（mailguard-dock · 48×48mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（mailguard-dock · 48×48mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/mailguard-dock__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（mailguard-dock · 48×48mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（mailguard-dock · 48×48mm · 2层）</sub> |
| <img src="hardware/pcb/field-sensor-pcb/preview-field.svg" alt="PCB 2D 正面 / 布局图（Preview Field）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Preview Field）</sub> | <img src="hardware/pcb/indoor-dock-pcb/preview-dock.svg" alt="PCB 2D 正面 / 布局图（Preview Dock）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Preview Dock）</sub> |


### 组装与结构图解

![多视角与结构工程表（Sheet）](docs/images/sheet.png)

*多视角与结构工程表（Sheet）*


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="docs/images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：MailGuard 零月费自托管智能信箱与快递传感枢纽：户外深度睡眠 ESP32 磁簧/投递传感节点经 ESP-NOW 超低功耗唤醒室内底座，本地自托管 Hub 记录开箱/投递事件并推送 Webhook/通知，彻底摆脱云端订阅锁定。
- **English**：MailGuard zero-subscription self-hosted smart mailbox sensor and parcel alert hub pairing a weather-resistant deep-sleep outdoor sensor with an indoor ESP-NOW dock and local web/webhook hub—complete with 3D cases, dual KiCad PCBs, firmware, and hub software.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 联网服务 / Online Service (`online-service`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥165 |
| 当前状态 / Status | 完整交付 (CadQuery 户外防雨传感器+室内底座外壳 + 双板 KiCad PCB + ESP-NOW 低功耗固件 + 自托管推送看板) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 外盒打印耗材 | 耐候 ASA 深绿与米白 含试印余量 (field_tray + field_cap) | 60 | g | 0.13 | 7.80 | 淘宝卷料按用量估算 (Phase 1) |
| 室内坞打印耗材 | PLA/PETG 墨绿米白红橙 含支撑余量 (dock 6件) | 78 | g | 0.08 | 6.24 | 淘宝卷料按用量估算 (Phase 1) |
| 条形扩散片耗材 | 半透明琥珀 PETG 含试片 (slot_diffuser) | 3 | g | 0.12 | 0.36 | 淘宝耗材分摊 (Phase 1) |
| 钕铁硼背磁 | 镀镍/环氧防腐 N42 Ø10×3mm 轴向充磁 | 4 | 片 | 1.50 | 6.00 | 1688 磁材小包参考 |
| 940nm 红外光学窗片 | 透 940nm 黑色滤光 PMMA/PC 23×11×1.5mm R4.8 按 window.dxf 下料 | 1 | 片 | 8.00 | 8.00 | 淘宝红外滤光片边料定制 |
| 硅胶防水密封条 | 实心圆绳 Ø1.2mm 软质 长 300mm (密封槽中心线 210mm) | 1 | 段 | 2.00 | 2.00 | 淘宝硅橡胶条 (可换闭环) |
| 防水胶与结构胶 | 中性防水 RTV + 双组分环氧胶分摊 (磁铁/窗片/钉头密封) | 1 | 套 | 4.50 | 4.50 | 淘宝五金耗材 |
| 泡棉遮光隔片与定位垫 | 黑色泡棉遮光隔断 (VL53L0X Tx/Rx防串扰) 与舵机垫片 | 1 | 份 | 2.00 | 2.00 | 淘宝自裁泡棉 |
| 室外盖螺钉 | M2×10 塑胶自攻低头螺钉 头径≤4.1mm 头高≤1.1mm | 4 | 颗 | 0.25 | 1.00 | 淘宝紧固件 (与室外板共用4孔) |
| 室内合壳螺钉 | M2×10 塑胶自攻盘头螺钉 头径≤4.3mm 头高≤1.9mm | 4 | 颗 | 0.15 | 0.60 | 淘宝紧固件 |
| 室内板固定螺钉 | M2×6 塑胶自攻盘头螺钉 | 4 | 颗 | 0.12 | 0.48 | 淘宝紧固件 |
| 旗臂固定螺钉 | M1.4×4 自攻螺钉 (配合预钻 Ø1.7mm 舵臂孔) | 2 | 颗 | 0.20 | 0.40 | 淘宝航模五金 |
| AA 电池弹片触片 | 单节一平一簧 宽≤9mm 高≤11mm 压缩总厚≤3.5mm | 2 | 对 | 0.90 | 1.80 | 淘宝电池弹片 (双AA串联) |
| AA 碱性电池 | LR6 1.5V 2500mAh Ø14.5×50.5mm 以内 | 2 | 节 | 2.20 | 4.40 | 商超同批次散买 (续航6-12月) |
| 3.7g 无耳微舵机 | 19×20×9mm 限界含单臂及中心螺丝 (兼容50Hz PWM/另壳可选SG90) | 1 | 套 | 22.00 | 22.00 | 淘宝航模微舵机 (严格核对Phase 1限界) |
| 柔性连接线与热缩管 | 30AWG 硅胶细线 + JST 插头线束 + 热缩套管 | 1 | 份 | 2.50 | 2.50 | 淘宝电子辅料分摊 |
| 室外传感板 PCB 打样 | mailguard-field 60×38×1.0mm FR4 双层沉金/喷锡 5片拼单分摊 | 1 | 片 | 5.00 | 5.00 | 嘉立创打样 (Gerber已输出) |
| 室内指示板 PCB 打样 | mailguard-dock 48×48×1.6mm FR4 双层喷锡 5片拼单分摊 | 1 | 片 | 5.00 | 5.00 | 嘉立创打样 (Gerber已输出) |
| 室外板主控 SoC | ESP32-C3FH4 QFN-32 (0.85mm超薄 · 4MB Flash · 40MHz晶振) | 1 | 套 | 11.50 | 11.50 | 立创商城 C2858491 + C9006 |
| 超低静态升压降压芯片 | TPS63900DSKR WSON-10 (Iq=75nA · 1.8-5.5V转3.3V) + 2.2uH电感 | 1 | 套 | 13.50 | 13.50 | 立创商城 C2891378 + C408335 |
| 激光测距子板与干簧管 | VL53L0X 薄型子板 (14×8×3mm内) + 贴片干簧管门磁 + 门侧小磁铁 | 1 | 套 | 16.50 | 16.50 | 立创/淘宝 VL53L0X + C5149257 |
| 室外板电源开关与阻容 | SI2301CDS×2 + 0402/0603 精密分压电阻电容 + 调试LED | 1 | 套 | 3.20 | 3.20 | 立创商城基础库 (见 field jlcpcb-bom.csv) |
| 室内板无线模组 | ESP32-C3-MINI-1-N4 (Wi-Fi/BLE/ESP-NOW · 4MB Flash) | 1 | 片 | 13.00 | 13.00 | 立创商城 C2838502 |
| 室内板电源与舵机驱动 | AP2112K-3.3 + 470uF低ESR电容 + PPTC 1.5A + SMBJ5.0A + SI2301/2N7002/SS34 | 1 | 套 | 5.80 | 5.80 | 立创商城 (见 dock jlcpcb-bom.csv) |
| USB-C 插座与尾线延展 | TYPE-C-31-M-12 (5.1k CC1/CC2) + JST-XH 2P 尾线延伸至后口 Y=31 | 1 | 套 | 2.60 | 2.60 | 立创商城 C165948 + C157996 |
| 顶部复位轻触开关 | 6×6×7.0mm 轻触开关 (精准对齐室内板 X=-7.0 Y=+1.0 坐标) | 1 | 颗 | 0.40 | 0.40 | 立创商城 C318884 |
| 双色前灯驱动与灯条 | AO3400A×2 + 暖白/绿双色 0805 LED + 前扩散窗 3P 灯条模块 | 1 | 套 | 3.40 | 3.40 | 立创商城 C20917 + C2296 + C2297 |
| 室内 5V 电源与线材 | 5V 2A 合规 USB 电源头 + 细头 USB-C 供电线 (可复用已有电源) | 1 | 套 | 15.00 | 15.00 | 淘宝常规配件 (不含自托管主机) |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 77 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 29 个嵌入式固件源码与测试文件
- `software/` — 17 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 4 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/dock.3mf`](hardware/3d-models/dock.3mf)
- [`hardware/3d-models/field.3mf`](hardware/3d-models/field.3mf)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/parts/dock_base.step`](hardware/3d-models/parts/dock_base.step)
- [`hardware/3d-models/parts/dock_hood.step`](hardware/3d-models/parts/dock_hood.step)
- [`hardware/3d-models/parts/field_cap.step`](hardware/3d-models/parts/field_cap.step)
- [`hardware/3d-models/parts/field_tray.step`](hardware/3d-models/parts/field_tray.step)
- [`hardware/3d-models/parts/key_keeper.step`](hardware/3d-models/parts/key_keeper.step)
- [`hardware/3d-models/parts/mail_door.step`](hardware/3d-models/parts/mail_door.step)
- [`hardware/3d-models/parts/reset_key.step`](hardware/3d-models/parts/reset_key.step)
- [`hardware/3d-models/parts/signal_flag.step`](hardware/3d-models/parts/signal_flag.step)
- [`hardware/3d-models/parts/slot_diffuser.step`](hardware/3d-models/parts/slot_diffuser.step)
- [`hardware/3d-models/parts/window_pattern.step`](hardware/3d-models/parts/window_pattern.step)
- [`hardware/3d-models/validation/fit_reference.step`](hardware/3d-models/validation/fit_reference.step)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![covers.png](docs/images/covers.png)
![inside.png](docs/images/inside.png)
![rear.png](docs/images/rear.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
