# #62 WiFi 无线调试器与浏览器逻辑分析仪（AirProbe） / AirProbe: Wireless WiFi JTAG/SWD Debugger & Browser Logic Analyzer

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![AirProbe: Wireless WiFi JTAG/SWD Debugger & Browser Logic Analyzer](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/back.png" alt="背面与接口视图" width="420" /><br/><code>背面</code> <sub>背面与接口视图</sub> | <img src="docs/images/inside.png" alt="内部结构透视与开盖视图" width="420" /><br/><code>内部结构</code> <sub>内部结构透视与开盖视图</sub> |
| <img src="docs/images/plain.png" alt="3D 模型与成品视图（Plain）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Plain）</sub> | <img src="docs/images/plug.png" alt="3D 模型与成品视图（Plug）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Plug）</sub> |
| <img src="docs/images/top.png" alt="3D 模型与成品视图（Top）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Top）</sub> |   |


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/airprobe__3d_top.png" alt="PCB 3D PCBA 正面渲染（68×35mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（68×35mm · 4层）</sub> | <img src="hardware/pcb/renders_3d/airprobe__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（68×35mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（68×35mm · 4层）</sub> |
| <img src="docs/images/software-pcb-overview.png" alt="PCB 2D 正面 / 布局图（Software Pcb Overview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Software Pcb Overview）</sub> | <img src="hardware/pcb/fab/pcb_bottom.svg" alt="PCB 2D 背面图（Pcb Bottom）" width="420" /><br/><code>2D 背面</code> <sub>PCB 2D 背面图（Pcb Bottom）</sub> |
| <img src="hardware/pcb/fab/pcb_top.svg" alt="PCB 2D 正面 / 布局图（Pcb Top）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Top）</sub> |   |


### 组装与结构图解

![多视角与结构工程表（Sheet）](docs/images/sheet.png)

*多视角与结构工程表（Sheet）*


### 软件与控制台界面

![软件界面与硬件总览（Software + PCB Overview）](docs/images/software-pcb-overview.png)

*软件界面与硬件总览（Software + PCB Overview）*
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：AirProbe 口袋级 WiFi 无线调试器与 8 通道浏览器逻辑分析仪：将无线 JTAG/SWD 调试、双路串口桥与 8 通道高速逻辑采样集成于 76 × 42 × 17 mm 磁吸外壳，零安装浏览器 Canvas 实时解码 SPI/I2C/UART 波形。
- **English**：AirProbe pocket (76 × 42 × 17 mm) magnetic wireless WiFi JTAG/SWD debugger, dual UART bridge, and 8-channel browser logic analyzer on a 4-layer ESP32-S3 KiCad PCB with zero-install browser Canvas waveform viewer and protocol decoders.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 联网服务 / Online Service (`online-service`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥40 |
| 当前状态 / Status | 完整交付 (CadQuery 76×42×17mm 磁吸口袋壳体 + 4层 ESP32-S3 KiCad PCB + 无线 JTAG/串口/逻辑分析固件 + 浏览器波形工作台) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 白色面盖耗材 | PETG 冷白 1.75 mm（Phase 1 壳体上盖） | 15 | g | 0.080 | 1.20 | 淘宝 1 kg 约80元按含损耗用量分摊 |
| 深色底托护罩与夹耗材 | 韧性 PETG 石墨蓝 1.75 mm（底托/防呆护罩/折线夹） | 13 | g | 0.085 | 1.11 | 淘宝 1 kg 约85元按含损耗用量分摊 |
| 橙色按帽耗材 | PETG 橙色 1.75 mm（触发/配网按帽） | 1 | g | 0.090 | 0.09 | 淘宝 小样线材按用量分摊 |
| 光柱耗材 | 透明光敏树脂 三枚导光柱（PWR/WiFi/TRIG） | 3 | g | 0.180 | 0.54 | 淘宝 光固化耗材按用量分摊 不含外协起步费 |
| 紧固螺钉 | M2.5×12 塑料用成形自攻 90°十字沉头（头径5 mm） | 2 | 颗 | 0.180 | 0.36 | 淘宝 螺丝小包拆零 |
| 磁铁 | 镀镍钕铁硼圆片 N42 Ø10×2 mm | 2 | 片 | 0.850 | 1.70 | 淘宝或1688 磁材小量拆零 |
| 固定胶与光学胶 | 绝缘环氧胶+透明无雾化光学胶（磁铁/护罩/光柱） | 1 | 份 | 0.850 | 0.85 | 淘宝 小包装按次分摊 |
| 面板标识 | 76×42 mm 画布 UV 转印小拼版单枚（配光面盖） | 1 | 枚 | 3.000 | 3.00 | 淘宝 拼版估算（选用凹字3MF可省） |
| 前端2×5弯针 | 2×5 P2.54 裸直角长针 0.64方针（J1，配独立护罩） | 1 | 组 | 1.200 | 1.20 | 立创商城 C2337 或淘宝散买 |
| IDC10排线母头与排线 | IDC10 P2.54 上键双肩母头 + 10芯 P1.27 灰排线 0.2 m | 1 | 套 | 1.600 | 1.60 | 淘宝或立创商城 含母头与0.2m排线 |
| 4层沉金功能PCB | 68×35×1.6 mm FR4 4层 JLC04161H-7628（含拼单分摊） | 1 | 片 | 4.000 | 4.00 | 嘉立创 4层打样5片约20元折合单片 |
| 主控WiFi模组(U1) | ESP32-S3-MINI-1-N8（双核240MHz/8MB Flash/原生USB/LCD_CAM） | 1 | 颗 | 16.800 | 16.80 | 立创商城 C2913202 散买参考价 |
| 8通道电平转换(U3) | TXS0108EPWR TSSOP-20（1.8V–5.5V 自动双向电平转换） | 1 | 颗 | 1.450 | 1.45 | 立创商城 C17206 |
| 探针TVS静电保护阵列(U5/U6) | SRV05-4 SOT-23-6 4通道低电容ESD保护（覆盖CH0–CH7） | 2 | 颗 | 0.350 | 0.70 | 立创商城 C85364 |
| USB静电保护芯片(U7) | USBLC6-2SC6 SOT-23-6（USB D+/D-/VBUS ESD保护） | 1 | 颗 | 0.450 | 0.45 | 立创商城 C7519 |
| 自恢复保险丝(F1) | MF-MSMF050-2 1812 500mA/16V PPTC 自恢复保险丝 | 1 | 颗 | 0.450 | 0.45 | 立创商城 C70072 |
| 3.3V低压差稳压器(U2) | AP2112K-3.3TRG1 SOT-23-5 600mA 低噪声LDO | 1 | 颗 | 0.480 | 0.48 | 立创商城 C51118 |
| VREF自动选通二极管(D4) | BAT54C SOT-23 双共阴肖特基二极管（VREF自动适配） | 1 | 颗 | 0.180 | 0.18 | 立创商城 C37704 |
| USB-C卧式母座(J3) | 16P 卧式外伸 USB Type-C 母座（TYPE-C-31-M-12） | 1 | 只 | 1.200 | 1.20 | 立创商城 C165948 |
| 触发与BOOT轻触开关(SW1/SW2) | 6×6×7mm SMD贴片轻触开关 + 3×4mm BOOT贴片微动 | 2 | 只 | 0.450 | 0.90 | 立创商城 C318884 / C115357 |
| 贴片指示灯(D1/D2/D3) | 0603 LED 绿/蓝/琥珀各1颗（高约0.85mm 对位导光柱） | 3 | 颗 | 0.120 | 0.36 | 立创商城 C72043 / C72041 / C72038 |
| 外接VREF测试排针(J2) | 1×2 P2.54 直插排针（内部可选外部1.8V–5V VREF检测口） | 1 | 只 | 0.150 | 0.15 | 立创商城 C492401 |
| 0603贴片阻容套料(R1–R27/C1–C10) | 0603电阻18颗（5.1k/10k/100k/1k/22R）+ 0603电容10颗（10uF/1uF/100nF） | 1 | 套 | 1.600 | 1.60 | 立创商城基础库小批分摊（含LCSC编码） |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 66 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 21 个嵌入式固件源码与测试文件
- `software/` — 20 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 7 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/alternative/printed_only.glb`](hardware/3d-models/alternative/printed_only.glb)
- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/alternative/parts_plain.3mf`](hardware/3d-models/alternative/parts_plain.3mf)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/alternative/cover_plain.step`](hardware/3d-models/alternative/cover_plain.step)
- [`hardware/3d-models/artwork/pcb_reference.step`](hardware/3d-models/artwork/pcb_reference.step)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/parts/cable_clip.step`](hardware/3d-models/parts/cable_clip.step)
- [`hardware/3d-models/parts/cover.step`](hardware/3d-models/parts/cover.step)
- [`hardware/3d-models/parts/hood.step`](hardware/3d-models/parts/hood.step)
- [`hardware/3d-models/parts/key.step`](hardware/3d-models/parts/key.step)
- [`hardware/3d-models/parts/power.step`](hardware/3d-models/parts/power.step)
- [`hardware/3d-models/parts/tray.step`](hardware/3d-models/parts/tray.step)
- [`hardware/3d-models/parts/trigger.step`](hardware/3d-models/parts/trigger.step)
- [`hardware/3d-models/parts/wifi.step`](hardware/3d-models/parts/wifi.step)
- [`hardware/3d-models/artwork/pcb_datum.dxf`](hardware/3d-models/artwork/pcb_datum.dxf)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![back.png](docs/images/back.png)
![inside.png](docs/images/inside.png)
![plain.png](docs/images/plain.png)
![plug.png](docs/images/plug.png)
![sheet.png](docs/images/sheet.png)
![software-pcb-overview.png](docs/images/software-pcb-overview.png)
![top.png](docs/images/top.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
