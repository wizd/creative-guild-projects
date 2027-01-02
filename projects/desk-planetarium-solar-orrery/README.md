# #47 手摇日地月三球仪精密行星齿轮模型（HelioOrrery） / HelioOrrery: Hand-Crank Sun-Earth-Moon Mechanical Orrery

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![HelioOrrery: Hand-Crank Sun-Earth-Moon Mechanical Orrery](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/hero.jpg" alt="整机外观主视觉渲染" width="420" /><br/><code>主视图</code> <sub>整机外观主视觉渲染</sub> | <img src="docs/images/dial.jpg" alt="局部细节与结构特写（Dial）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Dial）</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/exploded.jpg" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="docs/images/assembly.jpg" alt="装配指引图（Assembly）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly）</sub> |
| <img src="docs/images/contact.jpg" alt="工程质检与多视图总览（Contact）" width="420" /><br/><code>Step 02</code> <sub>工程质检与多视图总览（Contact）</sub> | <img src="docs/images/earth_gores.png" alt="零件排布与下料工艺图（Earth Gores）" width="420" /><br/><code>Step 03</code> <sub>零件排布与下料工艺图（Earth Gores）</sub> |
| <img src="docs/images/qa_sheet.png" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 04</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：手摇日地月三球仪精密行星齿轮模型：透过深蓝黄道刻度盘可见 112 齿年轮，单手柄同步驱动太阳自转、地球公转与月球绕地独立旋转，纯机械无电路（仅需 1 颗 608ZZ 轴承与 M3 螺钉），含 66 件分件 STL 与装配图。
- **English**：Hand-crank Sun-Earth-Moon mechanical planetarium orrery featuring a visible 112-tooth annual gear ring, ecliptic pointer, synchronized Earth orbit and independent Moon arm, zero electronics (1x 608ZZ bearing + M3 fasteners), 66 part STLs, and animated GLB.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 机械结构 / Mechanical (`mechanical`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥73 |
| 当前状态 / Status | 完整交付 (Blender 66 件精密行星齿轮三球仪 + 公差试块 STL + 地球分瓣图 + 动态 GLB) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| PLA+ structural | 1.75 mm plain low-warp PLA+ for foundation gears journals carrier and coupon | 0.390 | kg | 57.00 | 22.23 | 国内耗材零售按千克折算 含试片和支撑估量 轮齿不建议木粉或丝绸料 |
| PLA decorative | 1.75 mm for three globes meridian trim and dial | 0.135 | kg | 68.00 | 9.18 | 国内耗材零售折用 可与结构料共用并上色 |
| TPU | 95A 1.75 mm for part 42 solid printed D3.5 incl retries | 0.010 | kg | 108.00 | 1.08 | 国内耗材零售折用 单根成品约1克 |
| H1 bearing | 608ZZ 8 x 22 x 7 mm | 1 | pc | 3.50 | 3.50 | 五金散买 低阻双铁盖 避免高阻密封圈 |
| H20-H24 screws | M3 x 25 low socket cap head OD<=5.6 height<=2.5 mm | 5 | pc | 0.28 | 1.40 | 五金散买 钢制或黄铜色 螺距0.5 mm |
| Bonding compound | slow set two-part epoxy 10 g | 1 | kit | 6.50 | 6.50 | 五金胶粘剂小包装 粘接静止硬件及复合轮 |
| Flexible adhesive | TPU compatible polyurethane adhesive 10 mL | 1 | tube | 6.00 | 6.00 | 软轴接头用 先用废料做粘接试验 |
| Dry lubricant | plastic compatible PTFE dry film small tube | 1 | pc | 5.00 | 5.00 | 五金模型店 仅薄涂滑动面 |
| Finish set | optional acrylic brass walnut navy amber ivory and red sample colours | 1 | set | 14.00 | 14.00 | 模型颜料小套装 选配 避开齿面与轴颈 |
| Globe decal | optional A4 waterslide sheet with colour print | 1 | sheet | 4.00 | 4.00 | 本地数码快印 选配 使用earth_gores.png |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 96 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 7 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/model.glb`](hardware/3d-models/model.glb)
- [`hardware/3d-models/plates/01_plinth.3mf`](hardware/3d-models/plates/01_plinth.3mf)
- [`hardware/3d-models/plates/02_crank.3mf`](hardware/3d-models/plates/02_crank.3mf)
- [`hardware/3d-models/plates/03_annual.3mf`](hardware/3d-models/plates/03_annual.3mf)
- [`hardware/3d-models/plates/04_ecliptic.3mf`](hardware/3d-models/plates/04_ecliptic.3mf)
- [`hardware/3d-models/plates/05_train.3mf`](hardware/3d-models/plates/05_train.3mf)
- [`hardware/3d-models/plates/06_sun.3mf`](hardware/3d-models/plates/06_sun.3mf)
- [`hardware/3d-models/plates/07_TPU.3mf`](hardware/3d-models/plates/07_TPU.3mf)
- [`hardware/3d-models/plates/08_coupon.3mf`](hardware/3d-models/plates/08_coupon.3mf)
- [`hardware/3d-models/fit_test.stl`](hardware/3d-models/fit_test.stl)
- [`hardware/3d-models/stl/01_Foundation.stl`](hardware/3d-models/stl/01_Foundation.stl)
- [`hardware/3d-models/stl/02_Kingpost.stl`](hardware/3d-models/stl/02_Kingpost.stl)
- [`hardware/3d-models/stl/03_Annual_thrust.stl`](hardware/3d-models/stl/03_Annual_thrust.stl)
- [`hardware/3d-models/stl/04_Drive_spindle.stl`](hardware/3d-models/stl/04_Drive_spindle.stl)
- [`hardware/3d-models/stl/05_Year_112.stl`](hardware/3d-models/stl/05_Year_112.stl)
- [`hardware/3d-models/stl/06_Input_28.stl`](hardware/3d-models/stl/06_Input_28.stl)

## 预览图集 / Gallery

![assembly.jpg](docs/images/assembly.jpg)
![contact.jpg](docs/images/contact.jpg)
![dial.jpg](docs/images/dial.jpg)
![earth_gores.png](docs/images/earth_gores.png)
![exploded.jpg](docs/images/exploded.jpg)
![hero.jpg](docs/images/hero.jpg)
![qa_sheet.png](docs/images/qa_sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
