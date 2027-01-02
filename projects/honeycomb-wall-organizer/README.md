# #05 Hive 60 蜂巢储物墙挂 / Hive 60 Modular Honeycomb Wall Organizer

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![Hive 60 Modular Honeycomb Wall Organizer](docs/images/hive60.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/fit.png" alt="3D 模型与成品视图（Fit）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Fit）</sub> | <img src="docs/images/hive60.png" alt="3D 模型与成品视图（Hive60）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Hive60）</sub> |
| <img src="docs/images/single.png" alt="3D 模型与成品视图（Single）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Single）</sub> |   |


### 组装与结构图解

![多视角与结构工程表（Sheet）](docs/images/sheet.png)

*多视角与结构工程表（Sheet）*
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：对边净距 60 mm、深 52 mm 的六面互锁燕尾蜂巢储物模块（CadQuery 参数化），含单格/双格/三格一体分格版、2g 试配件与 A4 墙面定位纸样。
- **English**：Parametric CadQuery 60 mm hexagonal wall-mount organizer modules (1/2/3 compartments) with 6-sided interlocking dovetails, 2g fit coupon, and A4 mounting template.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 3D 打印 / 3D Print (`3d-print`) |
| 难度 / Difficulty | ★☆☆☆☆ (1/5) |
| 估算成本 / Est. Cost | ¥2.5 / 格 (三联 ~¥7.2) |
| 当前状态 / Status | 完整交付 (1/2/3 格模块 + 试片 + A4 打孔纸样) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | qty | unit | est_cost_cny | notes |
| --- | --- | --- | --- | --- |
| PLA 耗材 — 单格模块 cell_1 (~41.0g) | 1 | pcs | 2.05 | 主壁 2mm，免支撑 |
| PLA 耗材 — 双格模块 cell_2 (~48.6g) | 1 | pcs | 2.43 | 一体分格 |
| PLA 耗材 — 三格模块 cell_3 (~53.7g) | 1 | pcs | 2.68 | 一体三分格 |
| 墙面安装螺钉/无痕钉 / Wall Screws | 3 | pcs | 1.00 | 配 mounting_A4.pdf 定位 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 27 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 4 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/cad_source.py`](hardware/3d-models/cad_source.py)
- [`hardware/3d-models/fit/fit_a.step`](hardware/3d-models/fit/fit_a.step)
- [`hardware/3d-models/fit/fit_a.stl`](hardware/3d-models/fit/fit_a.stl)
- [`hardware/3d-models/fit/fit_b.step`](hardware/3d-models/fit/fit_b.step)
- [`hardware/3d-models/fit/fit_b.stl`](hardware/3d-models/fit/fit_b.stl)
- [`hardware/3d-models/fit/test.3mf`](hardware/3d-models/fit/test.3mf)
- [`hardware/3d-models/mounting_A4.pdf`](hardware/3d-models/mounting_A4.pdf)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/parts/cell_1.step`](hardware/3d-models/parts/cell_1.step)
- [`hardware/3d-models/parts/cell_1.stl`](hardware/3d-models/parts/cell_1.stl)
- [`hardware/3d-models/parts/cell_2.step`](hardware/3d-models/parts/cell_2.step)
- [`hardware/3d-models/parts/cell_2.stl`](hardware/3d-models/parts/cell_2.stl)
- [`hardware/3d-models/parts/cell_3.step`](hardware/3d-models/parts/cell_3.step)
- [`hardware/3d-models/parts/cell_3.stl`](hardware/3d-models/parts/cell_3.stl)
- [`hardware/3d-models/single/cell_1.3mf`](hardware/3d-models/single/cell_1.3mf)
- [`hardware/3d-models/single/cell_1.step`](hardware/3d-models/single/cell_1.step)
- [`hardware/3d-models/single/cell_1.stl`](hardware/3d-models/single/cell_1.stl)
- … 以及其余 3 个零件/工程文件（请浏览 `hardware/` 目录）

## 预览图集 / Gallery

![fit.png](docs/images/fit.png)
![hive60.png](docs/images/hive60.png)
![sheet.png](docs/images/sheet.png)
![single.png](docs/images/single.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
