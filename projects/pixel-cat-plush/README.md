# #07 橘子方猫 8-bit 像素毛绒玩具 / Tangerine Cat 8-Bit Pixel Plush Pattern

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![Tangerine Cat 8-Bit Pixel Plush Pattern](docs/images/front.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/front.png" alt="正面外观视图" width="420" /><br/><code>正面</code> <sub>正面外观视图</sub> | <img src="docs/images/back.png" alt="背面与接口视图" width="420" /><br/><code>背面</code> <sub>背面与接口视图</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/assembly_guide.png" alt="装配指引图（Assembly Guide）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly Guide）</sub> | <img src="docs/images/core_pressure.png" alt="多视角与结构工程表（Core Pressure）" width="420" /><br/><code>Step 02</code> <sub>多视角与结构工程表（Core Pressure）</sub> |
| <img src="docs/images/qa_sheet.png" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 03</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：约 20 cm 高的 8-bit 方块橘猫工业级毛绒纸格（17 片裁片），提供 DXF-AAMA、HPGL PLT、5 页 1:1 A4 PDF 与分步缝制图解，适合初学者。
- **English**：20 cm tall 8-bit pixel cat plush sewing pattern (17 pieces) with industrial DXF-AAMA, HPGL PLT, 5-page 1:1 A4 PDF, BOM, and step-by-step assembly guide.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 毛绒打版 / Plush (`plush`) |
| 难度 / Difficulty | ★★☆☆☆ (2/5) |
| 估算成本 / Est. Cost | ¥18 (面料 + PP 棉) |
| 当前状态 / Status | 完整交付 (DXF-AAMA + PLT + 1:1 A4 PDF + BOM) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| ﻿采购项 | 颜色及规格 | 部位 | 实裁片数 | 采购参考 | 单只裁片净耗或建议起填 | 参考金额（元） |
| --- | --- | --- | --- | --- | --- | --- |
| 短毛绒 | 橘色 1.5 mm 260 g/m² 幅宽 1.6 m | P01–P11 | 14 | 0.30 m | 39.60 g | 8 |
| 短毛绒 | 暖白 1.5 mm 260 g/m² 幅宽 1.6 m | P12 | 1 | 0.15 m | 1.55 g | 5 |
| 不织布 | 黑色 1.5 mm 220 g/m² | P13 | 2 | 至少 70 × 40 mm | 0.27 g | 2 |
| PP 棉 | 白色 7D 三维中空 | 全身 |  | 100 g | 80 g 起填，余量按需补 | 3 |
| 辅料 | 橘白涤纶线、黑白粉橘红绣线、衬纸与水溶膜 | 缝合与表情 |  | 各少量 | 按样耗另计 | 另计 |
| 主要材料小计 | 不含辅料、人工、运费及损耗 | 单只 | 17 |  |  | 18 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 36 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 5 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/design.glb`](hardware/3d-models/design.glb)
- [`hardware/3d-models/model_inflated.glb`](hardware/3d-models/model_inflated.glb)
- [`hardware/3d-models/patterns/cad_blocks.dxf`](hardware/3d-models/patterns/cad_blocks.dxf)
- [`hardware/3d-models/patterns/cut_only/black.dxf`](hardware/3d-models/patterns/cut_only/black.dxf)
- [`hardware/3d-models/patterns/cut_only/black.plt`](hardware/3d-models/patterns/cut_only/black.plt)
- [`hardware/3d-models/patterns/cut_only/orange.dxf`](hardware/3d-models/patterns/cut_only/orange.dxf)
- [`hardware/3d-models/patterns/cut_only/orange.plt`](hardware/3d-models/patterns/cut_only/orange.plt)
- [`hardware/3d-models/patterns/cut_only/white.dxf`](hardware/3d-models/patterns/cut_only/white.dxf)
- [`hardware/3d-models/patterns/cut_only/white.plt`](hardware/3d-models/patterns/cut_only/white.plt)
- [`hardware/3d-models/patterns/patterns.plt`](hardware/3d-models/patterns/patterns.plt)
- [`hardware/3d-models/patterns/patterns_a4_1to1.pdf`](hardware/3d-models/patterns/patterns_a4_1to1.pdf)
- [`hardware/3d-models/patterns/patterns_aama.dxf`](hardware/3d-models/patterns/patterns_aama.dxf)
- [`hardware/3d-models/scene.blend`](hardware/3d-models/scene.blend)
- [`hardware/3d-models/source/art.py`](hardware/3d-models/source/art.py)
- [`hardware/3d-models/source/core.py`](hardware/3d-models/source/core.py)
- [`hardware/3d-models/source/core_ABF.blend`](hardware/3d-models/source/core_ABF.blend)
- [`hardware/3d-models/source/export.py`](hardware/3d-models/source/export.py)
- [`hardware/3d-models/source/guide.py`](hardware/3d-models/source/guide.py)
- … 以及其余 4 个零件/工程文件（请浏览 `hardware/` 目录）

## 预览图集 / Gallery

![assembly_guide.png](docs/images/assembly_guide.png)
![back.png](docs/images/back.png)
![core_pressure.png](docs/images/core_pressure.png)
![front.png](docs/images/front.png)
![qa_sheet.png](docs/images/qa_sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
