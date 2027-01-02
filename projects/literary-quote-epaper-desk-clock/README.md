# #56 文学名句水墨屏桌面时钟（QuoteClock） / QuoteClock: Literary Quote E-Paper Desk Clock

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![QuoteClock: Literary Quote E-Paper Desk Clock](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/hero.jpg" alt="整机外观主视觉渲染" width="420" /><br/><code>主视图</code> <sub>整机外观主视觉渲染</sub> | <img src="docs/images/crown.jpg" alt="局部细节与结构特写（Crown）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Crown）</sub> |


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/quoteclock__3d_top.png" alt="PCB 3D PCBA 正面渲染（109×77mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（109×77mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/quoteclock__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（109×77mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（109×77mm · 2层）</sub> |


### 组装与结构图解

![工程质检与多视图总览（Qa Sheet）](docs/images/qa_sheet.png)

*工程质检与多视图总览（Qa Sheet）*


### 软件与控制台界面

![硬件屏显界面实测（Preview 400x300）](docs/images/preview_400x300.png)

*硬件屏显界面实测（Preview 400x300）*
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：QuoteClock 文学名句水墨屏桌面时钟：12° 后倾书本造型壳体搭配滚花黄铜旋钮与磁吸快拆背板，内置低功耗 ESP32 + 精密 RTC 与 4.2 寸水墨屏驱动板，随时间流转自动切换中英文精选文学名句并支持自建语录包。
- **English**：QuoteClock literary e-paper desk clock uniting a 12° angled book-inspired enclosure, knurled brass knob, and magnetic backplate with a low-power ESP32 + RTC KiCad PCB, curated bilingual literary quote database, and custom quote pack web portal.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥202 |
| 当前状态 / Status | 完整交付 (Blender 书本造型胡桃木纹外壳 + 低功耗 ESP32-C3/RTC KiCad PCB + 固件 + 双语文学名句库与配置门户) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 主体与后盖耗材 | 深棕 PETG 1.75 mm 含支撑预算 | 210 | g | 0.065 | 13.65 | 淘宝耗材按65元/kg折算（Phase 1 外壳） |
| 前框耗材 | 暖白哑光 PETG 1.75 mm | 15 | g | 0.08 | 1.20 | 淘宝耗材按80元/kg折算（Phase 1 外壳） |
| 旋钮耗材 | 细喷嘴 PETG 原色后喷金属漆 | 5 | g | 0.07 | 0.35 | 淘宝耗材 含小样（Phase 1 外壳） |
| 表面处理 | 木纹擦色剂/哑光罩面漆/黄铜色漆/烫金转印膜分摊 | 1 | 套 | 12.00 | 12.00 | 淘宝模型涂装材料按用量估算（Phase 1） |
| 钕铁硼圆磁铁 | N35 镀镍 轴向充磁 Ø5×2 mm | 8 | 粒 | 0.35 | 2.80 | 1688小批散价估算 4对（Phase 1 后盖） |
| 螺钉 | M2.5×6 十字盘头机牙 | 4 | 颗 | 0.15 | 0.60 | 淘宝不锈钢紧固件（Phase 1 固定主板） |
| 粘接辅料 | 0.15/0.20 mm窄幅双面胶及双组分环氧胶分摊 | 1 | 份 | 4.80 | 4.80 | 淘宝胶粘材料（Phase 1） |
| 电池固定 | 薄型可拉伸电池胶条及绝缘片 | 1 | 套 | 1.80 | 1.80 | 淘宝维修材料（Phase 1） |
| 电子纸裸屏 | 黑白4.2英寸 400×300 SSD1683/GDEY042T81 玻璃91×77 mm 下出24P FPC | 1 | 片 | 89.00 | 89.00 | 淘宝/佳显/微雪裸屏估算 需核对玻璃偏心与排线 |
| 编码器 | EC11带按键 M7轴套 Ø6 D轴 带薄螺母 | 1 | 只 | 3.80 | 3.80 | 淘宝散件 接主板 J3 5P接口 |
| 充电端口小板 | USB-C母座转接小板 15×8 mm（带5.1kΩ CC受电电阻）配4P线 | 1 | 块 | 2.50 | 2.50 | 淘宝散件 接主板 J2 4P接口 |
| 锂聚合物电池 | 1S 3.7V 2000mAh 带保护板 ≤68×42×7 mm JST-PH 2P防反插 | 1 | 只 | 25.00 | 25.00 | 淘宝品牌电芯散买估算 接主板 J4 |
| 内部线束 | JST-PH 2.0mm 软硅胶带端子线束（5P编码器 + 4P USB-C） | 2 | 套 | 1.80 | 3.60 | 淘宝散买 预留磁吸后盖开盖余量 |
| 主控 PCB 制板 | 109×77×1.6 mm 2层 FR4 右侧EC11缺口 + 4×Ø2.9 NPTH | 1 | 片 | 6.00 | 6.00 | 嘉立创5片常规打样¥30折算单片（见 hardware/production/gerber.zip） |
| 主控模组 U1 | ESP32-C3-MINI-1-N4 4MB Flash RISC-V Wi-Fi/BLE | 1 | 颗 | 10.50 | 10.50 | 立创商城 C2934560 |
| 高精度 RTC U2 | DS3231SN ±2ppm 温补I2C实时时钟 SOIC-16W | 1 | 颗 | 8.80 | 8.80 | 立创商城 C9055 |
| 纽扣电池座 BT1 + 电池 | CR2032 贴片电池座（Keystone 3000同款）+ CR2032 纽扣电池 | 1 | 套 | 2.60 | 2.60 | 立创商城 C70377 + 淘宝散买 |
| 锂电充电管理 U3 | TP4056X 1A 线性充电管理（500mA配置）SOIC-8 | 1 | 颗 | 0.65 | 0.65 | 立创商城 C16581 |
| 超低静态电流 LDO U4 | XC6220B331MR-G 3.3V 1A 8µA静态电流 SOT-23-5 | 1 | 颗 | 1.45 | 1.45 | 立创商城 C86534 |
| 24P FPC 连接器 J1 | 0.5mm间距下接翻盖式24pin FPC座（4.2寸水墨屏） | 1 | 只 | 0.90 | 0.90 | 立创商城 C2856803 |
| 水墨屏升压电感 L1 | 47µH 4×4×2 mm 屏蔽功率电感 | 1 | 颗 | 0.75 | 0.75 | 立创商城 C169395 |
| MOSFET 套件 Q1-Q4 | AO3400A NMOS×2（升压/ADC开关）+ AO3401A PMOS×2（电源路径/屏供电开关） | 4 | 颗 | 0.18 | 0.72 | 立创商城 C20917 / C15127 |
| 肖特基与 ESD 保护 D1-D5 | MBR0530×3 + USBLC6-2SC6×1 + SS34×1 | 5 | 颗 | 0.32 | 1.60 | 立创商城 C8598 / C7519 / C8678 |
| 板载接插件与微动开关 | JST-PH 2P/4P/5P立贴座 + 贴片轻触开关 SW1/SW2 | 5 | 只 | 0.35 | 1.75 | 立创商城 C131335 / C131337 / C131338 / C318884 |
| 贴片阻容与指示灯 | 0603/0805电阻26颗 + 电容23颗（含50V高压X7R）+ 红绿充电LED×2 | 1 | 套 | 4.80 | 4.80 | 立创商城/嘉立创SMT基础库打包估算（明细见 jlc_bom.csv） |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 46 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 31 个嵌入式固件源码与测试文件
- `software/` — 21 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 4 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/model.glb`](hardware/3d-models/model.glb)
- [`hardware/3d-models/model.3mf`](hardware/3d-models/model.3mf)
- [`hardware/3d-models/print/01_Mat.3mf`](hardware/3d-models/print/01_Mat.3mf)
- [`hardware/3d-models/print/02_Case.3mf`](hardware/3d-models/print/02_Case.3mf)
- [`hardware/3d-models/print/03_Door.3mf`](hardware/3d-models/print/03_Door.3mf)
- [`hardware/3d-models/print/04_Crown.3mf`](hardware/3d-models/print/04_Crown.3mf)
- [`hardware/3d-models/PCB_OUTLINE.dxf`](hardware/3d-models/PCB_OUTLINE.dxf)
- [`hardware/3d-models/print/01_Mat.stl`](hardware/3d-models/print/01_Mat.stl)
- [`hardware/3d-models/print/02_Case.stl`](hardware/3d-models/print/02_Case.stl)
- [`hardware/3d-models/print/03_Door.stl`](hardware/3d-models/print/03_Door.stl)
- [`hardware/3d-models/print/04_Crown.stl`](hardware/3d-models/print/04_Crown.stl)
- [`hardware/pcb/kicad/quoteclock.kicad_pcb`](hardware/pcb/kicad/quoteclock.kicad_pcb)
- [`hardware/pcb/kicad/quoteclock.kicad_sch`](hardware/pcb/kicad/quoteclock.kicad_sch)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![crown.jpg](docs/images/crown.jpg)
![hero.jpg](docs/images/hero.jpg)
![preview_400x300.png](docs/images/preview_400x300.png)
![qa_sheet.png](docs/images/qa_sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
