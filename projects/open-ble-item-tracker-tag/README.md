# #65 开源蓝牙防丢寻物标签（FindTag BLE） / FindTag BLE: Open-Source Low-Power BLE Item Tracker & Proximity Beacon

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![FindTag BLE: Open-Source Low-Power BLE Item Tracker & Proximity Beacon](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/scenes/scene_01_edc_desk.png" alt="日常 EDC 桌面场景" width="420" /><br/><code>场景预览</code> <sub>日常 EDC 桌面场景</sub> | <img src="docs/scenes/scene_02_travel_luggage.png" alt="差旅箱包挂接场景" width="420" /><br/><code>场景预览</code> <sub>差旅箱包挂接场景</sub> |
| <img src="docs/scenes/scene_03_closeup_pairing.png" alt="近距寻物与配对特写（界面示意）" width="420" /><br/><code>场景预览</code> <sub>近距寻物与配对特写（界面示意）</sub> | <img src="docs/images/thumb.jpg" alt="3D 成品外观主预览图" width="420" /><br/><code>外观主图</code> <sub>3D 成品外观主预览图</sub> |


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/findtag-ble__3d_top.png" alt="KiCad 原型板 3D PCBA 正面预览（findtag-ble · 嘉立创正式布线待完成）" width="420" /><br/><code>3D 正面</code> <sub>KiCad 原型板 3D PCBA 正面预览（findtag-ble · 嘉立创正式布线待完成）</sub> | <img src="hardware/pcb/renders_3d/findtag-ble__3d_bottom.png" alt="KiCad 原型板 3D PCBA 背面预览（findtag-ble · 嘉立创正式布线待完成）" width="420" /><br/><code>3D 背面</code> <sub>KiCad 原型板 3D PCBA 背面预览（findtag-ble · 嘉立创正式布线待完成）</sub> |
| <img src="eda_lceda_revA/SCH_page1.png" alt="Rev A 嘉立创 EDA Pro 原生原理图（0-ERC 已验真）" width="420" /><br/><code>原理图</code> <sub>Rev A 嘉立创 EDA Pro 原生原理图（0-ERC 已验真）</sub> | <img src="eda_lceda_revA/SCH_reading.svg" alt="Rev A 原理图矢量阅读版（SVG）" width="420" /><br/><code>原理图</code> <sub>Rev A 原理图矢量阅读版（SVG）</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/assembly/assembly_00_exploded_master.png" alt="00 总装爆炸图与 01–08 零件索引" width="420" /><br/><code>爆炸图</code> <sub>00 总装爆炸图与 01–08 零件索引</sub> | <img src="docs/assembly/assembly_step_01_pcb_battery.png" alt="01 空板定位、板背 J1 烧录与 CR2032 极性（H1 停检）" width="420" /><br/><code>Step 01</code> <sub>01 空板定位、板背 J1 烧录与 CR2032 极性（H1 停检）</sub> |
| <img src="docs/assembly/assembly_step_02_button_seal.png" alt="02 键帽偏心对位与止口余深核查（H2 停检）" width="420" /><br/><code>Step 02</code> <sub>02 键帽偏心对位与止口余深核查（H2 停检）</sub> | <img src="docs/assembly/assembly_step_03_shell_snap.png" alt="03 对角扣合试装与挂环穿接（H3 停检 · 无螺钉）" width="420" /><br/><code>Step 03</code> <sub>03 对角扣合试装与挂环穿接（H3 停检 · 无螺钉）</sub> |
| <img src="docs/assembly/assembly_step_04_qc_sheet.png" alt="04 三向正交尺寸基准与 H4 出厂质检卡" width="420" /><br/><code>Step 04</code> <sub>04 三向正交尺寸基准与 H4 出厂质检卡</sub> |   |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/desktop-radar-zh.png" alt="软件与控制台界面（Desktop Radar Zh）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Desktop Radar Zh）</sub> | <img src="docs/images/desktop-ring-lost.png" alt="软件与控制台界面（Desktop Ring Lost）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Desktop Ring Lost）</sub> |
| <img src="docs/images/mobile-radar.png" alt="移动端界面预览（Mobile Radar）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Mobile Radar）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：本项目灵感汲取自亚马逊/沃尔玛常年热销的个人蓝牙寻物标签品类（如 Apple AirTag、Tile Mate 所解决的钥匙/背包防丢与近场响铃寻物痛点），全部硬件原理图、Ø34mm 圆形 PCB、2.4GHz 倒 F 天线布局、3D 钥匙扣卡扣外壳、防追踪 MAC 轮换 C 固件与浏览器 WebBluetooth 寻物雷达均为 100% 独立原创 MIT 开源设计，不包含任何第三方商标、Logo、专有协议或受版权保护外观。
- **English**：Inspired by the everyday item-tracking use case popularized by top-selling BLE trackers (Apple AirTag / Tile Mate), FindTag BLE is a 100% original, MIT-licensed open-source hardware + firmware + WebBluetooth software reference design. No third-party trademarks, logos, proprietary networks, or copyrighted enclosures are copied.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥37 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| Nordic nRF52840-QIAA 主控芯片 | AQFN-73, BLE 5.3, ARM Cortex-M4F, 1MB Flash, LCSC C190794 | 1 | pcs | 19.80 | 19.80 | 立创商城/嘉立创 SMT 散片实价（批量可降至 ¥15） |
| 2层圆形 FR-4 PCB 主板 | Ø34.0mm, 1.0mm厚, 1oz铜, 沉金/无铅喷锡, 含板载2.4GHz IFA天线 | 1 | pcs | 4.00 | 4.00 | 嘉立创 5片打样约 ¥20 折合单片（新人可免费打样） |
| CR2032 贴片纽扣电池座 | BS-7 / Keystone 3003 兼容, 3.0V SMT 电池弹片座, LCSC C70377 | 1 | pcs | 0.85 | 0.85 | 立创商城/淘宝电子散买 |
| CR2032 3V 锂锰纽扣电池 | 松下/麦克赛尔 3.0V 225mAh 正品原装 | 1 | pcs | 2.20 | 2.20 | 淘宝/1688 散买单粒价 |
| 无源贴片压电蜂鸣器 MLT-8530 | 8.5×8.5×3.0mm, 4.0kHz 谐振, 升压驱动 ≥85dB@10cm, LCSC C94599 | 1 | pcs | 1.45 | 1.45 | 立创商城/淘宝 |
| 蜂鸣器升压电感 4.7mH | 1008/2520 贴片绕线电感, 配合三极管产生 12-16Vpp 压电激励, LCSC C408415 | 1 | pcs | 0.45 | 0.45 | 立创商城 |
| 蜂鸣器驱动三极管 MMBT3904 | SOT-23 NPN 开关三极管 (40V 200mA), LCSC C20526 | 1 | pcs | 0.08 | 0.08 | 嘉立创基础库 |
| 防反接 P-MOSFET SI2301 | SOT-23 P-Channel (-20V -2.3A, 零二极管压降), LCSC C10487 | 1 | pcs | 0.18 | 0.18 | 嘉立创基础库 |
| 32MHz 高精度射频晶振 | SMD 2016 4-Pin, ±10ppm, 12pF, LCSC C2838502 | 1 | pcs | 0.65 | 0.65 | 立创商城 |
| 32.768kHz 低功耗 RTC 晶振 | SMD 3215 2-Pin, ±20ppm, 12.5pF, LCSC C32346 | 1 | pcs | 0.55 | 0.55 | 嘉立创基础库 |
| 超薄微动轻触按键 TS-1187A | 5.1×5.1×1.5mm SMT 寻手机/重置微动开关, LCSC C318884 | 1 | pcs | 0.22 | 0.22 | 嘉立创基础库 |
| 状态微光贴片 LED | 0603 冰蓝/青白高光效低电流 LED, LCSC C72041 | 1 | pcs | 0.06 | 0.06 | 嘉立创基础库 |
| DC-DC 与 RF 匹配电感组 | 10µH (0603 C76850) + 15nH (0402 C27129) + 3.3nH (0402 C27119) | 3 | pcs | 0.20 | 0.60 | 立创商城 RF/DC-DC 高频电感 |
| 贴片阻容套料 | 0402/0603/0805 MLCC 电容×13 (含 47µF 脉冲储能电容与 C0G RF 电容) + 电阻×5 | 18 | pcs | 0.08 | 1.44 | 嘉立创基础库整套散件估算 |
| 3D 打印卡扣钥匙扣外壳 | Ø38.6×7.6mm 上下双壳+按键帽 (PLA+/PETG/尼龙 SLA, 约 4.1 cm³ 耗材) | 1 | set | 3.50 | 3.50 | 家用 FDM 耗材约 ¥0.8 或淘宝/三维猴 SLA 树脂代打约 ¥3.5 |
| 不锈钢钥匙扣环 | Ø22mm 304 不锈钢开口钥匙环（穿 Ø4.8mm 外壳挂孔） | 1 | pcs | 0.50 | 0.50 | 淘宝/1688 配件 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 25 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 14 个嵌入式固件源码与测试文件
- `software/` — 20 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/enclosure/findtag-enclosure.glb`](hardware/3d-models/enclosure/findtag-enclosure.glb)
- [`hardware/3d-models/findtag-enclosure.glb`](hardware/3d-models/findtag-enclosure.glb)
- [`software/findtag-web/public/models/findtag-enclosure.glb`](software/findtag-web/public/models/findtag-enclosure.glb)
- [`hardware/pcb/production/findtag-ble-gerber.zip`](hardware/pcb/production/findtag-ble-gerber.zip)

## 预览图集 / Gallery

![desktop-radar-zh.png](docs/images/desktop-radar-zh.png)
![desktop-radar-zh.png](docs/images/desktop-radar-zh.png)
![desktop-ring-lost.png](docs/images/desktop-ring-lost.png)
![desktop-ring-lost.png](docs/images/desktop-ring-lost.png)
![mobile-radar.png](docs/images/mobile-radar.png)
![mobile-radar.png](docs/images/mobile-radar.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
