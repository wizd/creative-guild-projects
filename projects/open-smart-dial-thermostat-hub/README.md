# #91 开源旋钮圆形屏智能温控器（HaloThermostat） / HaloThermostat: Open-Source Rotary-Bezel Smart Wall Thermostat & Comfort Hub

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![HaloThermostat: Open-Source Rotary-Bezel Smart Wall Thermostat & Comfort Hub](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/scenes/scene_01_modern_living_wall.png" alt="现代客厅墙面实装场景（Cycles 日间写实渲染）" width="420" /><br/><code>场景预览</code> <sub>现代客厅墙面实装场景（Cycles 日间写实渲染）</sub> | <img src="docs/scenes/scene_02_closeup_dial_ui.png" alt="35° 旋钮与圆屏界面微距特写" width="420" /><br/><code>场景预览</code> <sub>35° 旋钮与圆屏界面微距特写</sub> |
| <img src="docs/scenes/scene_03_smart_home_workbench.png" alt="开源智能家居工作台与双板对照场景" width="420" /><br/><code>场景预览</code> <sub>开源智能家居工作台与双板对照场景</sub> | <img src="docs/images/hero.jpg" alt="整机外观主视觉渲染" width="420" /><br/><code>主视图</code> <sub>整机外观主视觉渲染</sub> |


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/halothermostat-backplate__3d_top.png" alt="背板 Backplate (Ø70mm · 2层) 3D PCBA 正面预览（HOLD 原型）" width="420" /><br/><code>3D 正面</code> <sub>背板 Backplate (Ø70mm · 2层) 3D PCBA 正面预览（HOLD 原型）</sub> | <img src="hardware/pcb/renders_3d/halothermostat-backplate__3d_bottom.png" alt="背板 Backplate (Ø70mm · 2层) 3D PCBA 背面预览（HOLD 原型）" width="420" /><br/><code>3D 背面</code> <sub>背板 Backplate (Ø70mm · 2层) 3D PCBA 背面预览（HOLD 原型）</sub> |
| <img src="hardware/pcb/renders_3d/halothermostat-front__3d_top.png" alt="前板 Front (Ø72mm · 4层) 3D PCBA 正面预览（HOLD 原型）" width="420" /><br/><code>3D 正面</code> <sub>前板 Front (Ø72mm · 4层) 3D PCBA 正面预览（HOLD 原型）</sub> | <img src="hardware/pcb/renders_3d/halothermostat-front__3d_bottom.png" alt="前板 Front (Ø72mm · 4层) 3D PCBA 背面预览（HOLD 原型）" width="420" /><br/><code>3D 背面</code> <sub>前板 Front (Ø72mm · 4层) 3D PCBA 背面预览（HOLD 原型）</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/assembly/assembly_00_exploded_master.png" alt="00 总装爆炸图与八层结构分解（HOLD 设计评审）" width="420" /><br/><code>爆炸图</code> <sub>00 总装爆炸图与八层结构分解（HOLD 设计评审）</sub> | <img src="docs/assembly/assembly_step_01_bezel_dial_display.png" alt="01 前框、144 齿旋钮、止推片与 2.1&quot; 圆屏装入" width="420" /><br/><code>Step 01</code> <sub>01 前框、144 齿旋钮、止推片与 2.1&quot; 圆屏装入</sub> |
| <img src="docs/assembly/assembly_step_02_pcb_encoder_sensor.png" alt="02 主控前板、96 极磁环双霍尔与热隔离传感仓" width="420" /><br/><code>Step 02</code> <sub>02 主控前板、96 极磁环双霍尔与热隔离传感仓</sub> | <img src="docs/assembly/assembly_step_03_backplate_wiring.png" alt="03 背板四针磁吸接口、六位 HVAC 端子与供电警示（HOLD）" width="420" /><br/><code>Step 03</code> <sub>03 背板四针磁吸接口、六位 HVAC 端子与供电警示（HOLD）</sub> |
| <img src="docs/assembly/assembly_step_04_snap_closure_mount.png" alt="04 合壳紧固、非对称导销防呆与磁吸上墙" width="420" /><br/><code>Step 04</code> <sub>04 合壳紧固、非对称导销防呆与磁吸上墙</sub> | <img src="docs/assembly/assembly_step_05_qc_sheet.png" alt="05 三视图外形尺寸核对与 H0–H6 质检停检门禁表" width="420" /><br/><code>Step 05</code> <sub>05 三视图外形尺寸核对与 H0–H6 质检停检门禁表</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/desktop-dark.png" alt="桌面端深色界面（Desktop Dark）" width="420" /><br/><code>Desktop</code> <sub>桌面端深色界面（Desktop Dark）</sub> | <img src="docs/images/desktop-light-en.png" alt="桌面端浅色界面（Desktop Light En）" width="420" /><br/><code>Desktop</code> <sub>桌面端浅色界面（Desktop Light En）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：本项目汲取沃尔玛 / 亚马逊热销智能壁挂温控器（Google Nest / Ecobee 品类方向）的用户痛点，以 100% 独立原创 MIT 开源工程 完整交付从 3D 外壳接口、KiCad 8/9 双板 24VAC 光耦暖通硬件、ESP-IDF C/C++ 防短循环固件到自托管全栈舒适度与节能调度 Web 平台的端到端方案： 墙面 24VAC 光耦背板（hardware/backplate-hvac-pcb/）：仅接入北美/中央空调标准 24VAC Class-2 安全低压控制线（R/C/W/Y/G/O-B），内置 500mA PTC + 40V TVS + 600V 整流桥 + LMR16010PDDAR（60V/1A）降压至限流 +5V_SELV；4 路 TLP222A（60V/500mA，2。
- **English**：Inspired by the popular smart rotary wall thermostat category (Google Nest / Ecobee pain points — blind nighttime adjustment, self-heating sensor bias, and rewiring hassle), HaloThermostat is a 100% original MIT-licensed full-stack open-source hardware & software reference: Dual-Board Safe 24VAC SELV KiCad 8/9 Hardware (hardware/):

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 联网服务 / Online Service (`online-service`) |
| 难度 / Difficulty | ★★★★★ (5/5) |
| 估算成本 / Est. Cost | ¥866 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| A01 固定背板外壳 | Ø77.2×4.4 黑色PA12 后加工配合孔 | 1 | 件 | 22.00 | 22.00 | 嘉立创三维打印或淘宝尼龙打印 |
| A10–13 磁吸磁钢 | Ø8×2 N52 镀镍轴向充磁 | 4 | 片 | 1.20 | 4.80 | 淘宝磁材零售 |
| A20–21 定位销 | Ø3×5 非磁不锈钢圆柱销 | 2 | 支 | 0.80 | 1.60 | 淘宝精密五金 |
| A40–43 C02 磁吸4针插接副 | 2.54mm 1×4 低插拔力圆针及插座 (GND/+5V_SELV/BUS_A/BUS_B) | 1 | 套 | 7.50 | 7.50 | 嘉立创商城 C2337/C225484 或淘宝定制针长 |
| B01 载盘 | Ø79.2×3.2 PA12黑色 | 1 | 件 | 21.00 | 21.00 | 嘉立创三维打印 |
| B02 风道环 | Ø83.9×5 36槽韧性工程树脂/耐热件 | 1 | 件 | 24.00 | 24.00 | 嘉立创光固化/工程料试制 |
| B03 磁编码读头(方案A) | 双路微型霍尔及薄FPC 1.309mm敏感点距(配96极磁环) | 1 | 套 | 68.00 | 68.00 | 嘉立创FPC试样分摊(与AS5600二选一) |
| B04 轴套 | Ø76.5内径73 高12.2 POM 车削 | 1 | 件 | 35.00 | 35.00 | 淘宝CNC车加工 |
| B05 D03 止推垫 | PTFE复合止推片 前0.25mm/后0.50mm | 1 | 对 | 12.00 | 12.00 | 淘宝背胶模切 |
| B06 B09 隔热组件 | U形隔热挡板及0.3mm低导热绝缘片 | 1 | 套 | 9.00 | 9.00 | 随载盘打印及淘宝云母/气凝胶片裁切 |
| B10–13 导磁片 | Ø8×1 防锈低碳钢吸合片 | 4 | 片 | 0.60 | 2.40 | 淘宝冲压铁片 |
| B20–23 绝缘支柱 | Ø4.9×6.9 PA尼龙平端支柱 | 4 | 支 | 0.80 | 3.20 | 淘宝尼龙棒定长切割 |
| C03 屏支撑环 | Ø57内径50 高6.8 带16mm排线口 | 1 | 件 | 10.00 | 10.00 | 嘉立创三维随批打印 |
| C05 红外隔光塔 | 11.4×4.6×8.7 黑色遮光罩 | 1 | 件 | 6.00 | 6.00 | 随壳体3D打印 |
| D01 香槟直纹旋转环 | 6061铝合金 Ø86×14.9 CNC直纹144槽 香槟阳极氧化 | 1 | 件 | 220.00 | 220.00 | 淘宝/1688精密CNC单件估价 |
| D02 96极编码磁环 | 外径81.8内径78.2厚1.2 轴向96极粘结磁环 | 1 | 件 | 95.00 | 95.00 | 1688多极磁材试样摊销 |
| E01 固定面盖 | Ø79.5 深色PC 开窗Ø54 | 1 | 件 | 45.00 | 45.00 | 淘宝CNC或精细树脂喷涂 |
| E02 透红外窗片 | 烟色透940nm PC 10.34×3.02×2.95 | 1 | 片 | 12.00 | 12.00 | 淘宝红外滤光片切削 |
| E03 光学盖片 | Ø53.8×1.16 透明强化光学玻璃/PMMA | 1 | 片 | 18.00 | 18.00 | 淘宝光学盖片定制 |
| C01 前面板四层PCB | Ø72×1.6mm 4层FR4沉金 (halothermostat-front) | 1 | 片 | 15.00 | 15.00 | 嘉立创4层打样5片单片摊销 |
| C04 ESP32-S3 主控模组 | ESP32-S3-MINI-1-N4R2 (4MB Flash/2MB PSRAM) | 1 | 块 | 24.00 | 24.00 | 嘉立创商城 C2913206 |
| C06 2.1英寸圆形IPS屏 | 2.1" 480×480 IPS 裸屏含FPC (包络≤Ø57.6×3.6) | 1 | 块 | 79.00 | 79.00 | 淘宝/1688 圆形屏散买 |
| U4 AS5600 磁编码芯片(方案B) | AS5600-ASOM 12位无接触磁角度传感器 SOIC-8 | 1 | 颗 | 5.50 | 5.50 | 嘉立创商城 C184968 (可选替代霍尔读头) |
| U5 VCNL4040 接近亮屏传感器 | VCNL4040M3OE-H5 940nm 接近+环境光 I2C | 1 | 颗 | 9.80 | 9.80 | 嘉立创商城 C2689522 |
| U6 SHT41 温湿度传感器及热隔离小板 | SHT41-AD1B-R2 (±0.2°C/±1.8%RH) 含12×7.6小板与SH1.0排线 | 1 | 套 | 18.50 | 18.50 | 嘉立创商城 C2919707 + 拼板 |
| 前面板电源接口与阻容套件 | AP2112K-3.3/SP3485EN/USB-C/SMBJ5.0A/SM712/PTC/FPC座及阻容 | 1 | 套 | 16.80 | 16.80 | 嘉立创商城基础库+扩展库散买 |
| A02 24VAC背板双层PCB | Ø70×1.6mm 2层FR4 1oz (halothermostat-backplate) | 1 | 片 | 6.00 | 6.00 | 嘉立创2层打样5片单片摊销 |
| J_HVAC 24VAC暖通6位接线座 | 3.5mm节距6P升降夹端子 (R/C/W/Y/G/OB 21×9.2mm) | 1 | 个 | 3.50 | 3.50 | 嘉立创商城 C8400 |
| K1–K4 四路低压光耦继电器 | Toshiba TLP222A 60V/500mA 2500Vrms Photo-MOS DIP-4 | 4 | 颗 | 6.20 | 24.80 | 嘉立创商城 C111145 (零机械噪音无触点) |
| 背板24VAC→5V电源与看门狗套件 | LMR16010PDDAR(60V 1A降压)/MB6S/SMBJ40CA/PTC/47uH/STM32G030F6P6/SP3485EN | 1 | 套 | 28.50 | 28.50 | 嘉立创商城 C139543/C529330/C8963 等 |
| 胶粘紧固与防坠耗材 | 光学胶/结构胶/绝缘套管/低头螺钉(头高≤2.3mm)/防坠绳 | 1 | 组 | 24.00 | 24.00 | 淘宝五金辅料单台摊销 |
| T01 可选86方饰板(选配) | 90×90×4mm 60mm横孔绝缘遮边饰板 | 1 | 件 | 20.00 | 20.00 | 选配项：适配国标86底盒 |
| T02 可选北美单联转接板(选配) | 78×120×4mm 83.34mm纵孔铝板(M4后攻丝) | 1 | 件 | 39.00 | 39.00 | 选配项：适配北美Single-Gang底盒 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 109 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 20 个嵌入式固件源码与测试文件
- `software/` — 23 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/model.glb`](hardware/3d-models/model.glb)
- [`hardware/3d-models/model.3mf`](hardware/3d-models/model.3mf)
- [`hardware/3d-models/prototype.3mf`](hardware/3d-models/prototype.3mf)
- [`hardware/pcb/backplate-hvac-pcb/gerbers/halothermostat-backplate-gerbers.zip`](hardware/pcb/backplate-hvac-pcb/gerbers/halothermostat-backplate-gerbers.zip)
- [`hardware/pcb/front-main-pcb/gerbers/halothermostat-front-gerbers.zip`](hardware/pcb/front-main-pcb/gerbers/halothermostat-front-gerbers.zip)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![desktop-dark.png](docs/images/desktop-dark.png)
![desktop-dark.png](docs/images/desktop-dark.png)
![desktop-light-en.png](docs/images/desktop-light-en.png)
![desktop-light-en.png](docs/images/desktop-light-en.png)
![hero.jpg](docs/images/hero.jpg)
![hero.jpg](docs/images/hero.jpg)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
