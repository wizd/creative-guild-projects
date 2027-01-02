# #86 口袋蓝牙无线热敏标签打印机（LabelSnap BT） / LabelSnap BT: Pocket Wireless Bluetooth Thermal Label & QR Maker

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![LabelSnap BT: Pocket Wireless Bluetooth Thermal Label & QR Maker](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![整机外观主视觉渲染](docs/images/hero.jpg)

*整机外观主视觉渲染*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/labelsnp_bt__3d_top.png" alt="PCB 3D PCBA 正面渲染（92×68mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（92×68mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/labelsnp_bt__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（92×68mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（92×68mm · 2层）</sub> |
| <img src="docs/images/pcb_layout_preview.png" alt="PCB 2D 正面 / 布局图（Pcb Layout Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Layout Preview）</sub> | <img src="hardware/pcb/manufacturing/pcb_layout_preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Layout Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Layout Preview）</sub> |


### 组装与结构图解

![工程质检与多视图总览（Qa Sheet）](docs/images/qa_sheet.jpg)

*工程质检与多视图总览（Qa Sheet）*


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="docs/images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：LabelSnap BT 面向电子创客、实验室、工作室与桌面收纳场景，解决市面便携热敏标签机（品类灵感参考 Phomemo D30/M110、Niimbot 与 Brother P-touch）常见的 专有加密耗材、必须装手机 App、宽幅与窄幅切换繁琐、1S 电池满行打印压降发虚 四大痛点。 本项目为 100% 独立原创 MIT 开源全栈硬件工程（机械结构 工业外观与机械结构 + 电子硬件 KiCad 硬件电路、ESP-IDF 热敏打印固件与浏览器零安装标签工作室），不依赖厂商私有 App 或加密标签芯片，支持市面通用 15–58 mm（外径 ≤ 40 mm）普通热敏纸与模切标签卷。
- **English**：LabelSnap BT is a 100% original, MIT-licensed open-source pocket wireless thermal label & QR maker inspired by the portable label-maker category (Phomemo D30/M110, Niimbot, Brother P-touch) while eliminating DRM label rolls, mandatory mobile apps, and single-cell brownout fading.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★★★ (5/5) |
| 估算成本 / Est. Cost | ¥262 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 上下壳 A01/A02 | PA12 尼龙烧结 素色样壳后喷涂 约41cm³ (106×84×44mm) | 1 | 套 | 58.00 | 58.00 | 国内3D打印服务单套估算 不含精喷 |
| 机构小件 C/D/R/U | 耐温树脂或尼龙 同批排版 含压辊座及导轨 不含光学和软料件 | 1 | 套 | 26.00 | 26.00 | 国内精细打印散件估算 按实际机芯复核D02 |
| 软料件 A03/E03/R04/U01/U07 | 绝缘阻燃托架 弹性锁片 硅胶圈与垫片 需分材 | 1 | 套 | 12.00 | 12.00 | 淘宝材料及小件打样分摊估算 |
| 光学件 C01/C04 | 烟色PC刻度片和透光环 | 1 | 套 | 8.00 | 8.00 | 淘宝透明树脂打样或PC加工估算 |
| 铰链销 H01 | 不锈钢 Ø2.30×68.52 mm 含端部防脱处理 | 1 | 根 | 2.50 | 2.50 | 淘宝光轴截短加工估算 |
| 纸卷轴 R02 | Ø5.60×90.64 mm 光轴 倒角 | 1 | 根 | 4.00 | 4.00 | 淘宝棒料切割估算 |
| 紧固件 E02 | M2.5×4 mm 低头内六角 牙距0.45 mm | 4 | 颗 | 0.20 | 0.80 | 国内五金散买估算 盲孔限深攻丝 |
| 压簧 D08 | 外径约3.62 mm 左右安装高度不同 按机芯夹持力配对 | 2 | 只 | 1.50 | 3.00 | 淘宝小压簧试配估算 |
| 撕纸齿条 C07 | 不锈钢0.5 mm 60 mm宽 40齿 去毛刺并固定 | 1 | 片 | 6.00 | 6.00 | 国内薄板激光切割估算 |
| 热敏机芯套件 D03–D06 | FTP-628MCL/PT48D 58mm热敏打印头+胶辊+步进电机+24P排线 | 1 | 套 | 48.00 | 48.00 | 国内通用热敏机芯预算 下单前核对具体后缀图纸 |
| 主板 PCB E01 | 双层FR4 1.2mm 92×68mm R4.3 带65×29mm卷纸铣空窗 1oz | 1 | 片 | 6.00 | 6.00 | 嘉立创打样单片摊销 (对应 labelsnp_bt_gerbers.zip) |
| 主控无线模组 U1 | ESP32-S3-MINI-1-N8 (BLE5.0+原生USB 8MB Flash LCSC C2913206) | 1 | 颗 | 14.50 | 14.50 | 立创商城/淘宝散买参考价 (贴装于B.Cu 天线净空) |
| 7.4V同步升压芯片 U4 | TPS61088RHLR (10A同步升压 VQFN-20 LCSC C87358) | 1 | 颗 | 6.80 | 6.80 | 立创商城散买参考价 (1S 3.7V升7.4V热敏供电) |
| 升压电感与储能电容 L1/C3/C4 | SPM5020 2.2uH/6.5A矮体电感(C206122)+2×220uF/16V钽电容(C134799) | 1 | 套 | 8.50 | 8.50 | 立创商城防压降大电流储能料组合 (限高≤2.0mm) |
| 开盖硬互锁开关 Q2/Q3/Q4 | AO4407A 30V/12A P-MOS(C13004)+2×2N7002(C8545) | 1 | 套 | 1.80 | 1.80 | 立创商城硬件开盖断热互锁开关 |
| 步进走纸驱动 U6 | DRV8833PWP 双H桥1.5A步进电机驱动(HTSSOP-16 LCSC C50506) | 1 | 颗 | 3.20 | 3.20 | 立创商城/淘宝散买参考价 |
| 锂电充放与ESD保护 U2/U3/Q1/F1/F2/D1 | TP4056(C16581)+DW01A(C351410)+FS8205A(C16052)+2A PTC+5A保险丝+USBLC6 | 1 | 套 | 4.20 | 4.20 | 立创商城1S充放过流过温与ESD保护套件 |
| 3.3V LDO与采样阻容 U5/R1-R20/C1-C12 | ME6211C33M5G(C82942)+0603/0805/1206阻容与1%分压/NTC采样电阻 | 1 | 套 | 4.50 | 4.50 | 嘉立创基础库贴片散料估算 |
| 板载连接器 J_TPH/J_MOTOR/J_UI/J_BAT/J_USBC | 24P 1.0mm FPC座(C2856800)+6P FPC×2+JST-GH/PH座+USB-C转接板 | 1 | 套 | 6.20 | 6.20 | 立创商城/淘宝接插件组合估算 |
| 按键与灯环组件 C05 | 轻触开关+环形Seafoam LED柔性小板+开盖微动开关 | 1 | 套 | 6.50 | 6.50 | 淘宝电子料小批分摊估算 |
| 锂电池 E04/E05 | 1S 18650 2000mAh 动力电芯(带焊片/绝缘环/10k NTC) | 1 | 节 | 17.00 | 17.00 | 正规电芯渠道估算 配独立PCM与温度保护 |
| 绝缘与装配辅料 | 青稞纸 高温绝缘膜 固定胶 软排线 防脱衬套 | 1 | 套 | 8.00 | 8.00 | 国内五金与电子耗材估算 |
| 热敏纸卷 R05/R06 | 外径≤40 mm 宽58 mm 连续热敏纸(芯孔适配Ø5.6轴) | 1 | 卷 | 2.00 | 2.00 | 国内办公耗材散买估算 |
| 模切标签卷 | 外径≤40 mm 宽50 mm 含底纸间隙热敏标签(芯孔按轴配套) | 1 | 卷 | 5.00 | 5.00 | 国内标签耗材零购估算 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 78 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 22 个嵌入式固件源码与测试文件
- `software/` — 23 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/model.glb`](hardware/3d-models/model.glb)
- [`hardware/3d-models/model.3mf`](hardware/3d-models/model.3mf)
- [`hardware/pcb/manufacturing/labelsnp_bt_gerbers.zip`](hardware/pcb/manufacturing/labelsnp_bt_gerbers.zip)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![hero.jpg](docs/images/hero.jpg)
![hero.jpg](docs/images/hero.jpg)
![pcb_layout_preview.png](docs/images/pcb_layout_preview.png)
![pcb_layout_preview.png](docs/images/pcb_layout_preview.png)
![qa_sheet.jpg](docs/images/qa_sheet.jpg)
![qa_sheet.jpg](docs/images/qa_sheet.jpg)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
