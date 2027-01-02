# #55 离网 LoRa 口袋加密对讲机（MeshDeck） / MeshDeck: Off-Grid LoRa Mesh Pocket Communicator (QWERTY + E-Ink)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![MeshDeck: Off-Grid LoRa Mesh Pocket Communicator (QWERTY + E-Ink)](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/front.jpg" alt="正面外观视图" width="420" /><br/><code>正面</code> <sub>正面外观视图</sub> | <img src="docs/images/interior.png" alt="内部结构透视与开盖视图" width="420" /><br/><code>内部结构</code> <sub>内部结构透视与开盖视图</sub> |
| <img src="docs/images/rear.png" alt="背面与接口视图" width="420" /><br/><code>背面</code> <sub>背面与接口视图</sub> |   |


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/meshdeck__3d_top.png" alt="PCB 3D PCBA 正面渲染（57.4×103.4mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（57.4×103.4mm · 4层）</sub> | <img src="hardware/pcb/renders_3d/meshdeck__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（57.4×103.4mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（57.4×103.4mm · 4层）</sub> |
| <img src="hardware/pcb/verification/pcb_overview.png" alt="PCB 2D 正面 / 布局图（Pcb Overview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Overview）</sub> | <img src="hardware/pcb/verification/pcb_overview.svg" alt="PCB 2D 正面 / 布局图（Pcb Overview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Overview）</sub> |


### 组装与结构图解

![多视角与结构工程表（Sheet）](docs/images/sheet.png)

*多视角与结构工程表（Sheet）*


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="docs/images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：MeshDeck 离网 LoRa 加密多跳口袋对讲机：集 35 键 QWERTY 实体拇指键盘、2.13 寸强光可读电子墨水屏、免工具快换 18650 电池仓、ESP32-S3 + SX1262 射频 4 层主板、加密 Mesh 固件与 Web 配置工具于一体。
- **English**：MeshDeck off-grid encrypted LoRa mesh pocket communicator combining a 35-key QWERTY thumb keyboard, sunlight-readable 2.13" E-Ink screen, tool-free 18650 bay, 4-layer ESP32-S3 + SX1262 KiCad PCB, encrypted multi-hop firmware, and browser config/simulator.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★★★ (5/5) |
| 估算成本 / Est. Cost | ¥210 |
| 当前状态 / Status | 完整交付 (CadQuery 35键拇指键盘壳体 + 4层 ESP32-S3/SX1262 KiCad PCB + 加密路由固件 + 浏览器配置仿真台) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| M01 机架与面盖 (Phase 1) | PETG 含支撑损耗 0.4mm 喷嘴 (chassis+fascia) | 110 | g | 0.065 | 7.15 | 淘宝常规 1kg 卷材按克估算（仅计耗材） |
| M02 插舌式电池盖 (Phase 1) | PA12 SLS 尼龙烧结 26×88.15×11.5mm (hatch) | 1 | 件 | 12.00 | 12.00 | 国内尼龙打印拼单估算（最低消费另计） |
| M03 键垫及侧键胶塞 (Phase 1) | 软 TPU 85A 试样含试印 (keymat+usb_boot+sos) | 20 | g | 0.18 | 3.60 | 淘宝软料分摊（量产建议硅胶翻模） |
| M04 屏幕盖片 (Phase 1) | 透明硬涂层 PC 片厚 0.5mm 圆角裁切 (lens) | 1 | 片 | 3.00 | 3.00 | 淘宝 PC 片材激光/手工裁切分摊 |
| M05 状态光导 (Phase 1) | 透明光敏树脂或 PMMA 车制 (lightpipe) | 1 | 件 | 3.00 | 3.00 | 国内树脂打样拼单估算 |
| M06 GPS 透波片 (Phase 1) | 非导电本色 PETG 厚 1.3mm (gps_radome) | 2 | g | 0.065 | 0.13 | 淘宝无金属填料 PETG 卷材按用量 |
| M07 热熔铜嵌件 (Phase 1) | M2.5 外径 3.8 长 5mm 滚花黄铜 | 4 | 个 | 0.35 | 1.40 | 1688 标准件零拆估算 |
| M08 超薄头螺钉 (Phase 1) | M2.5×6 不锈钢超低头 头径≤5.2 头高≤0.90 | 4 | 颗 | 0.65 | 2.60 | 淘宝超薄头机丝螺丝 |
| M09 18650 电池触片 (Phase 1) | 单节正负极镀镍弹片 宽≤6mm 折弯适配 | 1 | 对 | 2.00 | 2.00 | 淘宝电池盒弹片原坯手工修整 |
| M10 绝缘及定位辅料 (Phase 1) | 薄 PET 电池绝缘膜+窄双面胶+端垫 | 1 | 套 | 3.50 | 3.50 | 淘宝绝缘膜与泡棉辅料分摊（务必贴装于板底电池区） |
| M11 便携挂绳 (Phase 1) | 细绳环线径约 1mm 穿挂绳孔 | 1 | 条 | 1.00 | 1.00 | 1688 普通尼龙手绳 |
| E01 四层沉金主 PCB | FR4 57.4×103.4×0.8mm 4层 ENIG 沉金 (50Ω控阻) | 1 | 片 | 14.00 | 14.00 | 嘉立创 4层 0.8mm 沉金 5片打样分摊单价 |
| E02 主控模组 ESP32-S3 | ESP32-S3-MINI-1-N8 (8MB Flash 原生 USB-S3) | 1 | 颗 | 18.50 | 18.50 | 嘉立创商城 C2913202 散买参考价 |
| E03 LoRa 射频芯片 | Semtech SX1262IMLTRT QFN-24 (+22dBm 150-960MHz) | 1 | 颗 | 16.80 | 16.80 | 嘉立创商城 C2654657 散买参考价 |
| E04 32MHz 温补晶振 | 32MHz ±1.5ppm 1.8V TCXO SMD 3225 (Y1) | 1 | 颗 | 4.20 | 4.20 | 嘉立创商城 C255961 |
| E05 射频切换开关 | PE4259-63 SC70-6 SPDT 10MHz-3GHz (U3) | 1 | 颗 | 2.60 | 2.60 | 嘉立创商城 C139724 |
| E06 2.13英寸黑白墨水屏 | 2.13" 250×122 SSD1680 薄裸屏 24-pin 0.5mm FPC | 1 | 片 | 39.00 | 39.00 | 淘宝同类 2.13 裸屏（不含驱动板，采购前复核排线方向） |
| E07 24-pin FPC 排线座 | 0.5mm 间距下接翻盖式 24P FPC 座 (J_EPD) | 1 | 个 | 1.20 | 1.20 | 嘉立创商城 C2856800 |
| E08 35键金属锅仔片 | Ø3.2mm 不锈钢锅仔片+PET定位膜 总高≤0.30mm | 35 | 片 | 0.12 | 4.20 | 1688 锅仔片散买及贴膜分摊 |
| E09 防鬼影双肖特基二极管 | BAT54C SOT-323 共阴双二极管 (D10-D28) | 19 | 颗 | 0.09 | 1.71 | 嘉立创商城 C37704 覆盖全部 35 键独立隔离 |
| E10 18650 充电管理芯片 | TP4056-42-ESOP8 1A 线性充电 IC (U4) | 1 | 颗 | 0.65 | 0.65 | 嘉立创商城 C16581 |
| E11 18650 锂电保护套装 | DW01A (SOT-23-6) + FS8205A (TSSOP-8) 双MOS保护 | 1 | 套 | 0.85 | 0.85 | 嘉立创商城 C351410 + C16052（过充/过放/短路保护） |
| E12 3.3V 同步降压稳压器 | SY8089AAAC SOT-23-5 2A 高效降压 + 2.2uH 电感 | 1 | 套 | 1.40 | 1.40 | 嘉立创商城 C78989 + C167217 |
| E13 E-Ink 升压电路器件 | SI2302 + 47uH 电感 + 3×MBR0530 + 6×1uF/25V 电容 | 1 | 套 | 2.90 | 2.90 | 嘉立创商城基础/扩展库组合 |
| E14 USB-C 侧板与 ESD 保护 | 紧凑 USB-C 16P 尾线转接小板 + USBLC6-2SC6 ESD | 1 | 套 | 4.30 | 4.30 | 淘宝窄壳 USB-C 小板 + 嘉立创商城 C7519 |
| E15 贴片蜂鸣器与驱动 | MLT-5020 5×5×2mm 贴片蜂鸣器 + S8050 + 1N4148WS | 1 | 套 | 2.10 | 2.10 | 嘉立创商城 C95299 + C2146 + C2128 |
| E16 反贴状态 LED | 1206 反贴琥珀色 LED 穿 Ø2.2mm 光孔 (D1) | 1 | 颗 | 0.35 | 0.35 | 嘉立创商城 C72041 |
| E17 侧控开关与接插件包 | 电源滑动开关 + SOS 瞬动小板 + JST-SH/PH 卧贴座与线束 | 1 | 套 | 5.80 | 5.80 | 嘉立创商城/淘宝组合（对接右侧电源/SOS/电池/GNSS） |
| E18 射频连接器与尾线天线 | U.FL 座 + IPEX转SMA-K穿墙尾线 + 868/915/433MHz 胶棒天线 | 1 | 套 | 12.50 | 12.50 | 淘宝射频尾线及对应频段外置胶棒天线（按所选频段采购） |
| E19 阻容感与射频匹配包 | 0402/0603 电阻电容+NP0 射频π型匹配件（共34颗） | 1 | 套 | 3.20 | 3.20 | 嘉立创基础库贴片散件分摊（频段选装表见 rf_matching_variants.csv） |
| E20 GNSS 定位模组（可选） | ATGM336H / 陶瓷天线 12×12×4mm 串口 GPS/北斗模组 | 1 | 套 | 18.00 | 18.00 | 淘宝陶瓷一体模组（适配顶部 16×13mm 透波窗） |
| E21 单节 18650 平头电芯 | 3.7V 3200mAh 原厂平头 18650 (≤Ø18.2×65.2mm) | 1 | 节 | 16.00 | 16.00 | 正规渠道原厂高容电芯（装配前须完成保护电路测试） |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 68 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 28 个嵌入式固件源码与测试文件
- `software/` — 12 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 4 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/parts/chassis.step`](hardware/3d-models/parts/chassis.step)
- [`hardware/3d-models/parts/fascia.step`](hardware/3d-models/parts/fascia.step)
- [`hardware/3d-models/parts/gps_radome.step`](hardware/3d-models/parts/gps_radome.step)
- [`hardware/3d-models/parts/hatch.step`](hardware/3d-models/parts/hatch.step)
- [`hardware/3d-models/parts/keymat.step`](hardware/3d-models/parts/keymat.step)
- [`hardware/3d-models/parts/lens.step`](hardware/3d-models/parts/lens.step)
- [`hardware/3d-models/parts/lightpipe.step`](hardware/3d-models/parts/lightpipe.step)
- [`hardware/3d-models/parts/sos.step`](hardware/3d-models/parts/sos.step)
- [`hardware/3d-models/parts/usb_boot.step`](hardware/3d-models/parts/usb_boot.step)
- [`hardware/3d-models/reference/PCB_blank.step`](hardware/3d-models/reference/PCB_blank.step)
- [`hardware/3d-models/reference/with_keepouts.step`](hardware/3d-models/reference/with_keepouts.step)
- [`hardware/3d-models/reference/Edge_Cuts.dxf`](hardware/3d-models/reference/Edge_Cuts.dxf)
- [`hardware/pcb/mechanical/Edge_Cuts.dxf`](hardware/pcb/mechanical/Edge_Cuts.dxf)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![front.jpg](docs/images/front.jpg)
![interior.png](docs/images/interior.png)
![rear.png](docs/images/rear.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
