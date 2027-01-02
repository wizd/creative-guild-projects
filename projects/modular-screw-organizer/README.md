# #02 Guild 7050 模块化螺丝收纳盒 / Guild 7050 Modular Interlocking Screw Organizer

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![Guild 7050 Modular Interlocking Screw Organizer](docs/images/stack.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 模型与成品视图（Stack）](docs/images/stack.png)

*3D 模型与成品视图（Stack）*


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/fit-test_sheet.png" alt="内部机构与装配配合图（Fit Test Sheet）" width="420" /><br/><code>Step 01</code> <sub>内部机构与装配配合图（Fit Test Sheet）</sub> | <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 02</code> <sub>多视角与结构工程表（Sheet）</sub> |
| <img src="docs/images/variants_flip_sheet.png" alt="零件排布与下料工艺图（Variants Flip Sheet）" width="420" /><br/><code>Step 03</code> <sub>零件排布与下料工艺图（Variants Flip Sheet）</sub> | <img src="docs/images/variants_none_sheet.png" alt="零件排布与下料工艺图（Variants None Sheet）" width="420" /><br/><code>Step 04</code> <sub>零件排布与下料工艺图（Variants None Sheet）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：70×50×40 mm 模块化卡扣拼接收纳盒，含双格抽屉、四格翻盖、单格敞口三款，采用双燕尾滑键免五金拼装，经 422 次零干涉几何验证。
- **English**：70×50×40 mm stackable dovetail-key organizer in 3 variants (2-slot drawer, 4-slot flip-lid, open bin); hardware-free assembly verified across 422 clearance checks.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 3D 打印 / 3D Print (`3d-print`) |
| 难度 / Difficulty | ★☆☆☆☆ (1/5) |
| 估算成本 / Est. Cost | ¥3 / 盒 (PLA ~72g) |
| 当前状态 / Status | 完整交付 (抽屉/翻盖/敞口 3 款 + 试配件) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | qty | unit | est_cost_cny | notes |
| --- | --- | --- | --- | --- |
| PLA 耗材 — 抽屉版 / Drawer Variant (71.7g) | 1 | box | 2.87 | 含框架、抽屉、顶板与 3 枚燕尾键 |
| PLA 耗材 — 翻盖版 / Flip-Lid Variant (64.2g) | 1 | box | 2.57 | 另需 69mm 1.75mm 耗材作转轴 |
| PLA 耗材 — 敞口版 / Open Bin Variant (52.0g) | 1 | box | 2.08 | 单格敞口+3 枚滑键 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 53 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 5 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/cad_source.py`](hardware/3d-models/cad_source.py)
- [`hardware/3d-models/fit-test/assembly.glb`](hardware/3d-models/fit-test/assembly.glb)
- [`hardware/3d-models/fit-test/parts.3mf`](hardware/3d-models/fit-test/parts.3mf)
- [`hardware/3d-models/fit-test/parts/coupon_A.step`](hardware/3d-models/fit-test/parts/coupon_A.step)
- [`hardware/3d-models/fit-test/parts/coupon_A.stl`](hardware/3d-models/fit-test/parts/coupon_A.stl)
- [`hardware/3d-models/fit-test/parts/coupon_B.step`](hardware/3d-models/fit-test/parts/coupon_B.step)
- [`hardware/3d-models/fit-test/parts/coupon_B.stl`](hardware/3d-models/fit-test/parts/coupon_B.stl)
- [`hardware/3d-models/fit-test/parts/key.step`](hardware/3d-models/fit-test/parts/key.step)
- [`hardware/3d-models/fit-test/parts/key.stl`](hardware/3d-models/fit-test/parts/key.stl)
- [`hardware/3d-models/labels-A4.pdf`](hardware/3d-models/labels-A4.pdf)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/parts/deck.step`](hardware/3d-models/parts/deck.step)
- [`hardware/3d-models/parts/deck.stl`](hardware/3d-models/parts/deck.stl)
- [`hardware/3d-models/parts/drawer.step`](hardware/3d-models/parts/drawer.step)
- [`hardware/3d-models/parts/drawer.stl`](hardware/3d-models/parts/drawer.stl)
- [`hardware/3d-models/parts/frame.step`](hardware/3d-models/parts/frame.step)
- [`hardware/3d-models/parts/frame.stl`](hardware/3d-models/parts/frame.stl)
- … 以及其余 25 个零件/工程文件（请浏览 `hardware/` 目录）

## 预览图集 / Gallery

![variants_none_sheet.png](docs/images/variants_none_sheet.png)
![variants_flip_sheet.png](docs/images/variants_flip_sheet.png)
![sheet.png](docs/images/sheet.png)
![stack.png](docs/images/stack.png)
![fit-test_sheet.png](docs/images/fit-test_sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
