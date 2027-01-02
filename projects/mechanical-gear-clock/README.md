# #03 六轴机械齿轮摆钟机构 / 6-Axis Mechanical Gear Pendulum Clock

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![6-Axis Mechanical Gear Pendulum Clock](docs/images/01_front.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/01_front.png" alt="正面外观视图" width="420" /><br/><code>正面</code> <sub>正面外观视图</sub> | <img src="docs/images/02_anchor_45.png" alt="3D 模型与成品视图（Anchor 45）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Anchor 45）</sub> |
| <img src="docs/images/03_mesh_pairs.png" alt="3D 模型与成品视图（Mesh Pairs）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Mesh Pairs）</sub> |   |


### 组装与结构图解

![工程质检与多视图总览（Qa Sheet）](docs/images/qa_sheet.png)

*工程质检与多视图总览（Qa Sheet）*
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：200×150×62 mm 六轴齿轮摆钟开源原型（Blender 5.3），完整渐开线轮系速比与擒纵结构，提供全部 36 件独立打印 STL 与 1:1 A4 钻孔定位纸样。
- **English**：200×150×62 mm 6-axis mechanical pendulum clock prototype built in Blender 5.3 with verified gear ratios, 36 printable STLs, and 1:1 A4 drill template.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 3D 打印 / 3D Print (`3d-print`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥10 (PLA + 钢轴参考) |
| 当前状态 / Status | 完整交付 (Blender 源码 + 36 件 STL + 1:1 钻孔图) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | qty | unit | est_cost_cny | notes |
| --- | --- | --- | --- | --- |
| PLA 打印件 (35 件齿轮/结构/轴套, ~96.4g) | 1 | set | 4.82 | 见 hardware/3d-models/STL/ |
| Ø3 mm 不锈钢光轴 / Stainless Steel Shafts (总长 ~277mm) | 6 | pcs | 3.00 | 六轴主传动轴 |
| 木质背板 / Walnut Backplate (可选木工或打印 S01) | 1 | pcs | 2.18 | 附 1:1 A4 钻孔纸样 Drill_1to1_A4.pdf |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 42 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 4 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/Drill_1to1_A4.pdf`](hardware/3d-models/Drill_1to1_A4.pdf)
- [`hardware/3d-models/STL/gears/G00_Escape_A_42T.stl`](hardware/3d-models/STL/gears/G00_Escape_A_42T.stl)
- [`hardware/3d-models/STL/gears/G01_Pinion_A_10T.stl`](hardware/3d-models/STL/gears/G01_Pinion_A_10T.stl)
- [`hardware/3d-models/STL/gears/G02_First_B_50T.stl`](hardware/3d-models/STL/gears/G02_First_B_50T.stl)
- [`hardware/3d-models/STL/gears/G03_Pinion_B_10T.stl`](hardware/3d-models/STL/gears/G03_Pinion_B_10T.stl)
- [`hardware/3d-models/STL/gears/G04_Second_C_52T.stl`](hardware/3d-models/STL/gears/G04_Second_C_52T.stl)
- [`hardware/3d-models/STL/gears/G05_Pinion_C_10T.stl`](hardware/3d-models/STL/gears/G05_Pinion_C_10T.stl)
- [`hardware/3d-models/STL/gears/G06_MinuteBarrel_D_52T.stl`](hardware/3d-models/STL/gears/G06_MinuteBarrel_D_52T.stl)
- [`hardware/3d-models/STL/gears/G07_Pinion_D_12T.stl`](hardware/3d-models/STL/gears/G07_Pinion_D_12T.stl)
- [`hardware/3d-models/STL/gears/G08_Reduction_E_36T.stl`](hardware/3d-models/STL/gears/G08_Reduction_E_36T.stl)
- [`hardware/3d-models/STL/gears/G09_Pinion_E_10T.stl`](hardware/3d-models/STL/gears/G09_Pinion_E_10T.stl)
- [`hardware/3d-models/STL/gears/G10_Hour_D_40T.stl`](hardware/3d-models/STL/gears/G10_Hour_D_40T.stl)
- [`hardware/3d-models/STL/structure/H01_Hour.stl`](hardware/3d-models/STL/structure/H01_Hour.stl)
- [`hardware/3d-models/STL/structure/H02_Minute.stl`](hardware/3d-models/STL/structure/H02_Minute.stl)
- [`hardware/3d-models/STL/structure/H03_Chapter_ring.stl`](hardware/3d-models/STL/structure/H03_Chapter_ring.stl)
- [`hardware/3d-models/STL/structure/H05_Column_1.stl`](hardware/3d-models/STL/structure/H05_Column_1.stl)
- [`hardware/3d-models/STL/structure/H05_Column_2.stl`](hardware/3d-models/STL/structure/H05_Column_2.stl)
- [`hardware/3d-models/STL/structure/H05_Column_3.stl`](hardware/3d-models/STL/structure/H05_Column_3.stl)
- … 以及其余 21 个零件/工程文件（请浏览 `hardware/` 目录）

## 预览图集 / Gallery

![01_front.png](docs/images/01_front.png)
![02_anchor_45.png](docs/images/02_anchor_45.png)
![03_mesh_pairs.png](docs/images/03_mesh_pairs.png)
![qa_sheet.png](docs/images/qa_sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
