# #08 潮汐八爪 双面情绪翻转章鱼毛绒 / Mood Tide Reversible Octopus Plush Pattern

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![Mood Tide Reversible Octopus Plush Pattern](docs/images/moods.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 模型与成品视图（Moods）](docs/images/moods.png)

*3D 模型与成品视图（Moods）*


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/assembly_guide.png" alt="装配指引图（Assembly Guide）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly Guide）</sub> | <img src="docs/images/qa_sheet.png" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 02</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：高约 15 cm 的双面可翻转情绪章鱼（12 片裁片、7 mm 统一缝份），粉/紫双色共用八足，含 DXF-AAMA、PLT、1:1 A4 纸格及双面表情刺绣矢量图。
- **English**：15 cm reversible mood octopus plush pattern (12 pieces, 7 mm seam allowance) sharing 8 tentacles across dual moods, with DXF-AAMA, PLT, 1:1 A4 PDF, and embroidery SVGs.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 毛绒打版 / Plush (`plush`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥15 (双色超柔 + 40g 棉) |
| 当前状态 / Status | 完整交付 (DXF-AAMA + PLT + 1:1 A4 PDF + 绣花 SVG) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| ﻿项 | 物料或工序 | 规格或部位 | 每只数量 | 单位 | 假设单价（元） | 金额（元） |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 樱粉水晶超柔 | P01–06 / 1.6 m / 260 g/m² | 0.22 | m | 17 | 3.74 |
| 2 | 深紫水晶超柔 | P07–12 / 1.6 m / 260 g/m² | 0.22 | m | 17 | 3.74 |
| 3 | 7D 三维中空 PP 棉 | 两壳夹层薄铺 | 24 | g | 0.02 | 0.48 |
| 4 | 7D 三维中空 PP 棉 | 八足各 2 g | 16 | g | 0.02 | 0.32 |
| 5 | 绣花及辅料 | 两面含绣线、衬、膜与机时 | 2 | 面 | 0.65 | 1.30 |
| 6 | 缝线及零耗 | 涤纶线、标记等 | 1 | 份 | 0.42 | 0.42 |
| 7 | 加工 | 裁剪、车缝、装棉、藏针、整理，批量假设 | 12 | 分钟 | 0.4 | 4.80 |
| 8 | 简包装 | 小袋 | 1 | 只 | 0.2 | 0.20 |
|  | 目标合计 | 未税，未计寄送、起订、打样、检测及版费 |  |  |  | 15.00 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 31 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 3 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/model_inflated.glb`](hardware/3d-models/model_inflated.glb)
- [`hardware/3d-models/patterns/A_pink.dxf`](hardware/3d-models/patterns/A_pink.dxf)
- [`hardware/3d-models/patterns/A_pink.plt`](hardware/3d-models/patterns/A_pink.plt)
- [`hardware/3d-models/patterns/B_violet.dxf`](hardware/3d-models/patterns/B_violet.dxf)
- [`hardware/3d-models/patterns/patterns.plt`](hardware/3d-models/patterns/patterns.plt)
- [`hardware/3d-models/patterns/patterns_a4_1to1.pdf`](hardware/3d-models/patterns/patterns_a4_1to1.pdf)
- [`hardware/3d-models/patterns/patterns_aama.dxf`](hardware/3d-models/patterns/patterns_aama.dxf)
- [`hardware/3d-models/scene.blend`](hardware/3d-models/scene.blend)
- [`hardware/3d-models/source/build.py`](hardware/3d-models/source/build.py)
- [`hardware/3d-models/source/extras.py`](hardware/3d-models/source/extras.py)
- [`hardware/3d-models/source/finish.py`](hardware/3d-models/source/finish.py)
- [`hardware/3d-models/source/prepare.py`](hardware/3d-models/source/prepare.py)
- [`hardware/3d-models/source/review.py`](hardware/3d-models/source/review.py)
- [`hardware/3d-models/source/sheets.py`](hardware/3d-models/source/sheets.py)
- [`hardware/3d-models/source/shell.py`](hardware/3d-models/source/shell.py)
- [`hardware/3d-models/source/studio.py`](hardware/3d-models/source/studio.py)

## 预览图集 / Gallery

![assembly_guide.png](docs/images/assembly_guide.png)
![moods.png](docs/images/moods.png)
![qa_sheet.png](docs/images/qa_sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
