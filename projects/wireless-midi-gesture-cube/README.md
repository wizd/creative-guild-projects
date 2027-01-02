# #59 无线姿态感应音乐魔方控制器（PipoCube） / PipoCube: Wireless IMU Gesture & Motion MIDI/OSC Controller

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![PipoCube: Wireless IMU Gesture & Motion MIDI/OSC Controller](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/inside.png" alt="内部结构透视与开盖视图" width="420" /><br/><code>内部结构</code> <sub>内部结构透视与开盖视图</sub> | <img src="docs/images/base.png" alt="局部细节与结构特写（Base）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Base）</sub> |


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/pipocube__3d_top.png" alt="PCB 3D PCBA 正面渲染（42×42mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（42×42mm · 4层）</sub> | <img src="hardware/pcb/renders_3d/pipocube__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（42×42mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（42×42mm · 4层）</sub> |


### 组装与结构图解

![多视角与结构工程表（Sheet）](docs/images/sheet.png)

*多视角与结构工程表（Sheet）*


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="docs/images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：PipoCube 掌心无线姿态与压感音乐魔方控制器（54 × 54 × 24 mm）：42 × 42 mm 4 层主板搭载 ESP32-S3、ICM-42688-P 6 轴低噪声 IMU、圆形 FSR 压感与侧射 RGB 灯带，支持 BLE-MIDI / WiFi-OSC 与浏览器实时映射工作台。
- **English**：PipoCube palm-sized (54 × 54 × 24 mm) wireless IMU gesture and pressure MIDI/OSC controller with a 4-layer ESP32-S3 + ICM-42688-P + FSR KiCad PCB, BLE-MIDI/WiFi-OSC firmware, side-firing RGB feedback, and Pipo Studio web mapper.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥103 |
| 当前状态 / Status | 完整交付 (CadQuery 54mm 掌心魔方壳体 + 4层 ESP32-S3/ICM-42688-P KiCad PCB + BLE-MIDI/OSC 固件 + Web Studio) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| H01 深色 PETG | 下壳上盖隔板含少量损耗 0.4 mm 喷嘴 | 38 | g | 0.07 | 2.66 | Phase 1 机械：国内耗材零售约 70 元/kg 按用量分摊 |
| H02 半透 PETG | 本色雾透导光环 | 4 | g | 0.09 | 0.36 | Phase 1 机械：国内耗材零售估算含试挤 |
| H03 橙色 TPU | 85A 触发帽与止退按键 | 6 | g | 0.18 | 1.08 | Phase 1 机械：国内耗材零售估算含裙边和试挤 |
| H04 合壳螺丝 | M2×14 低圆头塑料自攻 头径≤3.7 高≤1.55 | 4 | pcs | 0.25 | 1.00 | Phase 1 机械：淘宝五金小包折算 |
| H05 板螺丝 | M2×6 塑料自攻 | 4 | pcs | 0.15 | 0.60 | Phase 1 机械：淘宝五金小包折算 |
| H06 三脚架薄螺母 | 1/4-20 UNC 对边 7/16 英寸 厚≤4.0 mm | 1 | pcs | 2.00 | 2.00 | Phase 1 机械：英制紧固件零售估价 |
| H07 绑带 | 20×300 mm 单层≤1.5 mm 无硬头可裁式魔术贴 | 1 | pcs | 4.00 | 4.00 | Phase 1 机械：淘宝/1688 运动绑带 |
| H08 装配胶材 | 0.10 mm 转移胶 + 0.15 mm TPU 胶带 + 0.30 mm 电池泡棉 | 1 | set | 2.50 | 2.50 | Phase 1 机械：单机裁片分摊 |
| E01 薄膜压力传感器 (FSR) | 圆形头外径 18 mm 尾宽约 6 mm 含背胶垫片调至 0.60 mm | 1 | pcs | 16.00 | 16.00 | 淘宝国产圆形 FSR（配 J2 接线） |
| E02 保护型锂聚合物电池 | 1S 3.7 V 约 500 mAh 含保护板≤30×35×5 mm | 1 | pcs | 17.00 | 17.00 | 淘宝/1688 503035 带保护板电芯（实测尺寸优先） |
| E03 定制 4 层沉金 PCB | FR4 42×42×1.6 mm R1.0 4×Ø2.4 孔距 36 ENIG 哑黑 | 1 | pcs | 7.00 | 7.00 | 嘉立创 4 层 5 片小批拼算（含 gerber/pipocube-gerber.zip） |
| E04 无线主控模组 (U1) | ESP32-S3-MINI-1-N8 (Wi-Fi/BLE5/USB-OTG/8MB Flash) | 1 | pcs | 18.50 | 18.50 | 立创商城 LCSC C2913206 |
| E05 六轴高精度 IMU (U2) | ICM-42688-P LGA-14 (SPI 24MHz 低噪声 6 轴) | 1 | pcs | 14.80 | 14.80 | 立创商城 LCSC C2681585 |
| E06 侧发光 RGB LED (D1-D4) | SK6812-SIDE-A 4020 侧射贴片 (B.Cu 朝外对准导光环) | 4 | pcs | 1.20 | 4.80 | 立创商城 LCSC C2890364 |
| E07 USB-C 16P 母座 (J1) | HRO TYPE-C-31-M-12 卧贴 SMD (口部 8.94×3.16 mm) | 1 | pcs | 1.50 | 1.50 | 立创商城 LCSC C165948 |
| E08 侧按轻触开关 (SW1) | 4.5×3.5×3.5 mm 右角侧贴轻触开关 (行程约 0.25 mm) | 1 | pcs | 0.80 | 0.80 | 立创商城 LCSC C318884 |
| E09 微型复位开关 (SW2) | 3×2×0.8 mm 超薄 SMD 复位键 (EN 复位) | 1 | pcs | 0.45 | 0.45 | 立创商城 LCSC C2936178 |
| E10 锂电充电管理 IC (U3) | MCP73831T-2ACI/OT SOT-23-5 (3.9kΩ 设定约 256 mA) | 1 | pcs | 2.80 | 2.80 | 立创商城 LCSC C424093 |
| E11 3.3V 低压差 LDO (U4) | ME6211C33M5G-N SOT-23-5 (3.3V 500 mA) | 1 | pcs | 0.65 | 0.65 | 立创商城 LCSC C82942 |
| E12 电平转换缓冲器 (U5) | SN74AHCT1G125DBVR SOT-23-5 (3.3V→VSYS LED 驱动) | 1 | pcs | 0.90 | 0.90 | 立创商城 LCSC C96839 |
| E13 USB ESD 防护芯片 (U6) | USBLC6-2SC6 SOT-23-6 (USB D+/D-/VBUS 防护) | 1 | pcs | 0.85 | 0.85 | 立创商城 LCSC C7519 |
| E14 电源路径 MOS 与肖特基 (Q1/D5) | SI2301CDS (C10487) + SS14 SOD-123F (C2480) | 1 | set | 0.60 | 0.60 | 立创商城基础库（USB/锂电自动切换） |
| E15 充电灯与 FSR TVS (D6/D7) | 0603 琥珀色 LED (C72038) + ESD5Z3V3 (C106887) | 1 | set | 0.30 | 0.30 | 立创商城基础库 |
| E16 板端排针与电池座 (J2/J3) | 2.54mm 2P 卧贴 (C124375) + JST-SH 1.0mm 2P (C160402) | 1 | set | 1.00 | 1.00 | 立创商城基础库（FSR 尾线 + 电池插头） |
| E17 0603 贴片电阻包 (R1-R14) | 5.1k/22R/3.9k/1k/10k/100k/330R 1% 贴片电阻 | 14 | pcs | 0.04 | 0.56 | 嘉立创 SMT 基础库散买折算 |
| E18 0603 贴片电容包 (C1-C14) | 10uF/1uF/100nF X5R/X7R 贴片电容 | 14 | pcs | 0.05 | 0.70 | 嘉立创 SMT 基础库散买折算 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 53 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 25 个嵌入式固件源码与测试文件
- `software/` — 22 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 3 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/plates/lens.3mf`](hardware/3d-models/plates/lens.3mf)
- [`hardware/3d-models/plates/rigid.3mf`](hardware/3d-models/plates/rigid.3mf)
- [`hardware/3d-models/plates/soft.3mf`](hardware/3d-models/plates/soft.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/checks/fit_reference.step`](hardware/3d-models/checks/fit_reference.step)
- [`hardware/3d-models/parts/deck.step`](hardware/3d-models/parts/deck.step)
- [`hardware/3d-models/parts/halo.step`](hardware/3d-models/parts/halo.step)
- [`hardware/3d-models/parts/key.step`](hardware/3d-models/parts/key.step)
- [`hardware/3d-models/parts/pad.step`](hardware/3d-models/parts/pad.step)
- [`hardware/3d-models/parts/shield.step`](hardware/3d-models/parts/shield.step)
- [`hardware/3d-models/parts/tray.step`](hardware/3d-models/parts/tray.step)
- [`hardware/3d-models/parts/deck.stl`](hardware/3d-models/parts/deck.stl)
- [`hardware/3d-models/parts/halo.stl`](hardware/3d-models/parts/halo.stl)
- [`hardware/3d-models/parts/key.stl`](hardware/3d-models/parts/key.stl)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![base.png](docs/images/base.png)
![inside.png](docs/images/inside.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
