# #30 桌面机械凸轮自动机 / TIDE Desktop Cam Automata (Whale & Waves)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![TIDE Desktop Cam Automata (Whale & Waves)](docs/images/hero.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![整机外观主视觉渲染](docs/images/hero.png)

*整机外观主视觉渲染*


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/exploded.png" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="docs/images/assembly_key.jpg" alt="装配指引图（Assembly Key）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly Key）</sub> |
| <img src="docs/images/contact.jpg" alt="工程质检与多视图总览（Contact）" width="420" /><br/><code>Step 02</code> <sub>工程质检与多视图总览（Contact）</sub> | <img src="docs/images/mechanism.png" alt="内部机构与装配配合图（Mechanism）" width="420" /><br/><code>Step 03</code> <sub>内部机构与装配配合图（Mechanism）</sub> |
| <img src="docs/images/qa_sheet.png" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 04</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：「TIDE · 鲸鱼跃浪」纯机械手摇凸轮自动机：三片 120° 错相偏心轮驱动鲸鱼与左右海浪波浪起伏，开放底座完整展现传动链，零电机、零电池、零五金轴承，26 件全 3D 打印分件附 A00 公差试片。
- **English**：TIDE Whale & Waves hand-cranked desktop cam automata: three 120°-phased eccentric cams drive whale and wave followers purely by gravity with zero motors, batteries, or metal hardware; 26 watertight STLs, 3MF plates, animated GLB, and Blender source.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 机械结构 / Mechanical (`mechanical`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥12 (26 个纯 3D 打印 PLA 零件，约 200 g 耗材) |
| 当前状态 / Status | 完整交付 (26 件水密 STL + 3 盘 3MF + 带 6 秒循环动画 GLB + Blender 源文件) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| 编号 | 部件 | 数量 | 材料 | 主色建议 | 板号 | STL 文件 | X_mm | Y_mm | Z_mm | 多边形 | 三角面 | 实体_cm3 | 估算_g | 元_kg | 估算_元 | 备注 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A01 | 铭牌底座 | 1 | PLA | 藏青 | 1 | A01_Keel.stl | 174.0 | 67.72 | 12.4 | 1348 | 1902 | 120.641 | 55.66 | 60 | 3.340 |  |
| A02 | 左侧板 | 1 | PLA | 象牙白 | 1 | A02_Port.stl | 7.0 | 52.0 | 75.0 | 1809 | 2406 | 19.441 | 12.01 | 60 | 0.721 |  |
| A03 | 右侧板 | 1 | PLA | 象牙白 | 1 | A03_Starboard.stl | 7.0 | 52.0 | 75.0 | 1809 | 2406 | 19.441 | 12.01 | 60 | 0.721 |  |
| A04 | 导向甲板 | 1 | PLA | 象牙白 | 1 | A04_Guide_deck.stl | 166.0 | 58.0 | 16.0 | 867 | 1264 | 84.852 | 44.78 | 60 | 2.687 | 导向凸台朝上，检查盲孔桥接 |
| A05 | 固定前浪 | 1 | PLA | 深青 | 2 | A05_Whitecaps.stl | 158.0 | 4.8 | 27.55 | 2145 | 2856 | 9.484 | 7.35 | 60 | 0.441 |  |
| A06 | 落日背景 | 1 | PLA | 金黄 | 2 | A06_Sundown.stl | 62.0 | 4.65 | 88.0 | 1180 | 1548 | 16.207 | 11.64 | 60 | 0.698 |  |
| B01 | 六角主轴 | 1 | PLA | 藏青 | 3 | B01_Hex_spindle.stl | 184.6 | 11.55 | 10.0 | 14 | 20 | 15.987 | 11.69 | 60 | 0.701 | 平面贴板，加边防翘 |
| B02 | 左轴套 | 1 | PLA | 深青 | 3 | B02_Journal.stl | 10.3 | 24.0 | 24.0 | 594 | 792 | 1.877 | 1.77 | 60 | 0.106 |  |
| B03 | 右轴套 | 1 | PLA | 深青 | 3 | B03_Journal.stl | 10.3 | 24.0 | 24.0 | 594 | 792 | 1.877 | 1.77 | 60 | 0.106 |  |
| B04 | 左长隔套 | 1 | PLA | 海蓝 | 3 | B04_Long_spacer.stl | 33.0 | 15.0 | 15.0 | 576 | 768 | 1.973 | 2.15 | 60 | 0.129 |  |
| B05 | 左短隔套 | 1 | PLA | 海蓝 | 3 | B05_Short_spacer.stl | 22.0 | 15.0 | 15.0 | 576 | 768 | 1.315 | 1.44 | 60 | 0.086 |  |
| B06 | 右长隔套 | 1 | PLA | 海蓝 | 3 | B06_Long_spacer.stl | 33.0 | 15.0 | 15.0 | 576 | 768 | 1.973 | 2.15 | 60 | 0.129 |  |
| B07 | 右短隔套 | 1 | PLA | 海蓝 | 3 | B07_Short_spacer.stl | 22.0 | 15.0 | 15.0 | 576 | 768 | 1.315 | 1.44 | 60 | 0.086 |  |
| B08 | 左偏心轮 | 1 | PLA | 金黄 | 3 | B08_Eccentric.stl | 10.0 | 32.0 | 32.0 | 903 | 1194 | 6.258 | 4.9 | 60 | 0.294 | 从摇把端看，大孔朝4点 |
| B09 | 中偏心轮 | 1 | PLA | 金黄 | 3 | B09_Eccentric.stl | 10.0 | 32.0 | 32.0 | 908 | 1198 | 6.258 | 4.9 | 60 | 0.294 | 大孔朝12点 |
| B10 | 右偏心轮 | 1 | PLA | 金黄 | 3 | B10_Eccentric.stl | 10.0 | 32.0 | 32.0 | 895 | 1190 | 6.258 | 4.9 | 60 | 0.294 | 大孔朝8点 |
| B11 | 左端锁帽 | 1 | PLA | 橘红 | 3 | B11_Lock.stl | 7.0 | 20.0 | 20.0 | 306 | 408 | 1.554 | 1.37 | 60 | 0.082 |  |
| C01 | 摇臂 | 1 | PLA | 橘红 | 3 | C01_Crank.stl | 17.0 | 40.52 | 31.0 | 1190 | 1580 | 5.912 | 4.85 | 60 | 0.291 |  |
| C02 | 转动握把 | 1 | PLA | 金黄 | 3 | C02_Free_grip.stl | 24.0 | 15.8 | 15.8 | 1224 | 2112 | 3.444 | 2.84 | 60 | 0.170 |  |
| C03 | 握把限位销 | 1 | PLA | 藏青 | 3 | C03_Retaining_pin.stl | 36.2 | 11.8 | 11.8 | 572 | 764 | 1.647 | 1.4 | 60 | 0.084 | 根部点胶，握柄自由转动 |
| D01 | 左短推杆 | 1 | PLA | 橘红 | 3 | D01_Follower.stl | 8.0 | 22.0 | 60.0 | 20 | 28 | 4.288 | 3.46 | 60 | 0.208 |  |
| D02 | 中长推杆 | 1 | PLA | 橘红 | 3 | D02_Follower.stl | 8.0 | 22.0 | 70.0 | 20 | 28 | 4.928 | 3.96 | 60 | 0.238 |  |
| D03 | 右短推杆 | 1 | PLA | 橘红 | 3 | D03_Follower.stl | 8.0 | 22.0 | 60.0 | 20 | 28 | 4.288 | 3.46 | 60 | 0.208 |  |
| E01 | 左活动浪 | 1 | PLA | 青绿 | 2 | E01_Breaker.stl | 75.0 | 23.0 | 36.79 | 1654 | 2188 | 14.318 | 9.09 | 60 | 0.545 | 浮雕面向下，检查支撑 |

> 共 29 项，完整物料表见 [hardware/bom.csv](hardware/bom.csv)。

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 33 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/3MF/01_Frame.3mf`](hardware/3d-models/3MF/01_Frame.3mf)
- [`hardware/3d-models/3MF/02_Ocean.3mf`](hardware/3d-models/3MF/02_Ocean.3mf)
- [`hardware/3d-models/3MF/03_Drive.3mf`](hardware/3d-models/3MF/03_Drive.3mf)
- [`hardware/3d-models/A00_Fit_test.stl`](hardware/3d-models/A00_Fit_test.stl)
- [`hardware/3d-models/STL/A01_Keel.stl`](hardware/3d-models/STL/A01_Keel.stl)
- [`hardware/3d-models/STL/A02_Port.stl`](hardware/3d-models/STL/A02_Port.stl)
- [`hardware/3d-models/STL/A03_Starboard.stl`](hardware/3d-models/STL/A03_Starboard.stl)
- [`hardware/3d-models/STL/A04_Guide_deck.stl`](hardware/3d-models/STL/A04_Guide_deck.stl)
- [`hardware/3d-models/STL/A05_Whitecaps.stl`](hardware/3d-models/STL/A05_Whitecaps.stl)
- [`hardware/3d-models/STL/A06_Sundown.stl`](hardware/3d-models/STL/A06_Sundown.stl)
- [`hardware/3d-models/STL/B01_Hex_spindle.stl`](hardware/3d-models/STL/B01_Hex_spindle.stl)
- [`hardware/3d-models/STL/B02_Journal.stl`](hardware/3d-models/STL/B02_Journal.stl)
- [`hardware/3d-models/STL/B03_Journal.stl`](hardware/3d-models/STL/B03_Journal.stl)
- [`hardware/3d-models/STL/B04_Long_spacer.stl`](hardware/3d-models/STL/B04_Long_spacer.stl)
- [`hardware/3d-models/STL/B05_Short_spacer.stl`](hardware/3d-models/STL/B05_Short_spacer.stl)
- [`hardware/3d-models/STL/B06_Long_spacer.stl`](hardware/3d-models/STL/B06_Long_spacer.stl)

## 预览图集 / Gallery

![assembly_key.jpg](docs/images/assembly_key.jpg)
![contact.jpg](docs/images/contact.jpg)
![exploded.png](docs/images/exploded.png)
![hero.png](docs/images/hero.png)
![mechanism.png](docs/images/mechanism.png)
![qa_sheet.png](docs/images/qa_sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
