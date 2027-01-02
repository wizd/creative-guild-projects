# #09 迷你恐龙娃衣套装 / 20cm Mini Dino Doll Outfit Set

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![20cm Mini Dino Doll Outfit Set](docs/images/tryon.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![展开与使用形态（Tryon）](docs/images/tryon.png)

*展开与使用形态（Tryon）*


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/assembly_guide.png" alt="装配指引图（Assembly Guide）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly Guide）</sub> | <img src="docs/images/sewing_steps.png" alt="分步缝制工艺图" width="420" /><br/><code>Step 02</code> <sub>分步缝制工艺图</sub> |
| <img src="docs/images/qa_sheet.png" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 03</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：专为 20 cm 棉花娃娃设计的薄荷绿连帽恐龙连体衣，含帽顶三枚与背部两枚蜂蜜黄软刺及轻填弯尾；共 7 种工业纸样 24 片，附 A4 1:1 校准打印稿、DXF-AAMA 与激光裁切 PLT。
- **English**：Mint-green hooded dinosaur onesie engineered for 20 cm cotton dolls with five honey-yellow dorsal spikes and stuffed tail; 7 industrial pattern blocks (24 pieces) in A4 1:1 PDF, DXF-AAMA R12, HPGL PLT, SVG, and 3D draped GLB.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 毛绒打版 / Plush (`plush`) |
| 难度 / Difficulty | ★★☆☆☆ (2/5) |
| 估算成本 / Est. Cost | ¥12 (短绒面料 + 魔术贴与辅料) |
| 当前状态 / Status | 完整交付 (1:1 A4 PDF + DXF-AAMA R12 + HPGL PLT + SVG + 3D 试穿 GLB) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| 编号 | 名称 | 材料或规格 | 数量 | 单位 | 单片包框宽mm | 单片包框长mm | 合计裁剪面积cm² | 裁法或用法 | 分摊估价CNY |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 前身 | 薄荷绿短绒 230 g/m² | 2 | 片 | 67.66 | 69.42 | 82.63 | 镜裁一对，上襟与下襟各一 | 0.81 |
| B | 后身 | 薄荷绿短绒 230 g/m² | 2 | 片 | 56.66 | 69.18 | 71.97 | 镜裁一对，背中夹两刺 | 0.70 |
| C | 袖片 | 薄荷绿短绒 230 g/m² | 2 | 片 | 74.44 | 59.0 | 84.93 | 镜裁一对，单口向前 | 0.83 |
| D | 裤片 | 薄荷绿短绒 230 g/m² | 4 | 片 | 67.98 | 57.0 | 132.83 | 镜裁两对，前后各一对 | 1.30 |
| E | 帽侧 | 薄荷绿短绒 230 g/m² | 2 | 片 | 148.42 | 129.81 | 318.39 | 镜裁一对，帽中夹三刺 | 3.11 |
| F | 尾片 | 薄荷绿短绒 230 g/m² | 2 | 片 | 38.32 | 73.32 | 46.4 | 镜裁一对，轻填 | 0.45 |
| G | 软刺 | 蜂蜜黄短绒 180 g/m² | 10 | 片 | 41.1 | 28.25 | 70.45 | 五对，薄短绒，底边不车死 | 1.60 |
| H | 软魔术贴 | 8 × 14 mm 钩毛配套 | 2 | 组 |  |  |  | 各面用长28 mm，另留修边量 | 1.20 |
| I | 填充 | 中空涤纶棉 | 1 | g |  |  |  | 备料量，尾根平留 8 mm | 0.40 |
| J | 缝线 | 细涤纶线 40S/2 | 18 | m |  |  |  | 含锁边及试缝预留 | 1.10 |
| K | 薄衬 | 薄针织衬 9 × 44 mm | 2 | 条 |  |  |  | 门襟局部稳定，余料裁 | 0.50 |
| 总计 | 单套材料估算 |  |  |  |  |  |  | 含主布和配色小料分摊，不含工时运费 | 12.00 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 17 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 4 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/draped.glb`](hardware/3d-models/draped.glb)
- [`hardware/3d-models/patterns/honey_cut.plt`](hardware/3d-models/patterns/honey_cut.plt)
- [`hardware/3d-models/patterns/mint_cut.plt`](hardware/3d-models/patterns/mint_cut.plt)
- [`hardware/3d-models/patterns/patterns.plt`](hardware/3d-models/patterns/patterns.plt)
- [`hardware/3d-models/patterns/patterns_a4_1to1.pdf`](hardware/3d-models/patterns/patterns_a4_1to1.pdf)
- [`hardware/3d-models/patterns/patterns_aama.dxf`](hardware/3d-models/patterns/patterns_aama.dxf)
- [`hardware/3d-models/source/dino.py`](hardware/3d-models/source/dino.py)
- [`hardware/3d-models/source/verify.py`](hardware/3d-models/source/verify.py)

## 预览图集 / Gallery

![assembly_guide.png](docs/images/assembly_guide.png)
![qa_sheet.png](docs/images/qa_sheet.png)
![sewing_steps.png](docs/images/sewing_steps.png)
![tryon.png](docs/images/tryon.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
