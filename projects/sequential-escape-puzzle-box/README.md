# #48 七步机关密室解谜魔盒（ArcanaBox） / ArcanaBox: 7-Step Sequential Discovery Mechanical Puzzle Box

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![ArcanaBox: 7-Step Sequential Discovery Mechanical Puzzle Box](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![内部结构透视与开盖视图](docs/images/open.jpg)

*内部结构透视与开盖视图*


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/assembly-1.png" alt="装配指引图（Assembly 1）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly 1）</sub> | <img src="docs/images/assembly-2.png" alt="装配指引图（Assembly 2）" width="420" /><br/><code>Step 02</code> <sub>装配指引图（Assembly 2）</sub> |
| <img src="docs/images/section-1.png" alt="内部机构与装配配合图（Section 1）" width="420" /><br/><code>Step 03</code> <sub>内部机构与装配配合图（Section 1）</sub> | <img src="docs/images/section-2.png" alt="内部机构与装配配合图（Section 2）" width="420" /><br/><code>Step 04</code> <sub>内部机构与装配配合图（Section 2）</sub> |
| <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 05</code> <sub>多视角与结构工程表（Sheet）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：ArcanaBox 七步顺序探索纯机械解谜魔盒（95 mm 立方体，内置 161.5 mL 暗格）：无需磁铁、钢珠、弹簧或螺钉，通过 18 件打印件实现双折线导槽、弧槽凸轮、可取出机械钥匙与重力主闩七步连锁机关。
- **English**：ArcanaBox 7-step sequential discovery mechanical puzzle box (95 mm cube with 161.5 mL secret chamber) built from 18 3D-printed parts—no magnets, steel balls, springs, or screws—combining dual zigzag mazes, radial cam lock, extractable key, and gravity bolt.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 机械结构 / Mechanical (`mechanical`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥29 |
| 当前状态 / Status | 完整交付 (CadQuery 7 步顺序解谜魔盒 + 18 件水密 STL/STEP + 剖面装配 PDF + 解谜手册 + GLB) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| plinth 底座 | PLA 1.75 mm / 深蓝 / 87.05 g 实体等效 | 1 | 件 | 4.27 | 4.27 | 自打 板01 国内零售1 kg卷按49元估算 未含支撑电费运费 |
| cup 宝舱 | PLA 1.75 mm / 青绿 / 211.11 g 实体等效 | 1 | 件 | 10.34 | 10.34 | 自打 板02 国内零售1 kg卷按49元估算 未含支撑电费运费 |
| frame 锁架框 | PLA 1.75 mm / 深蓝 / 47.59 g 实体等效 | 1 | 件 | 2.33 | 2.33 | 自打 板01 国内零售1 kg卷按49元估算 未含支撑电费运费 |
| deck 封板 | PLA 1.75 mm / 青绿 / 45.34 g 实体等效 | 1 | 件 | 2.22 | 2.22 | 自打 板02 国内零售1 kg卷按49元估算 未含支撑电费运费 |
| mask 前罩 | PLA 1.75 mm / 深蓝 / 58.11 g 实体等效 | 1 | 件 | 2.85 | 2.85 | 自打 板01 国内零售1 kg卷按49元估算 未含支撑电费运费 |
| north 后轨 | PLA 1.75 mm / 深蓝 / 8.56 g 实体等效 | 1 | 件 | 0.42 | 0.42 | 自打 板01 国内零售1 kg卷按49元估算 未含支撑电费运费 |
| south 前轨 | PLA 1.75 mm / 深蓝 / 8.68 g 实体等效 | 1 | 件 | 0.43 | 0.43 | 自打 板01 国内零售1 kg卷按49元估算 未含支撑电费运费 |
| stop 左挡条 | PLA 1.75 mm / 深蓝 / 2.98 g 实体等效 | 1 | 件 | 0.15 | 0.15 | 自打 板01 国内零售1 kg卷按49元估算 未含支撑电费运费 |
| lid 滑盖 | PLA 1.75 mm / 青绿 / 45.87 g 实体等效 | 1 | 件 | 2.25 | 2.25 | 自打 板02 国内零售1 kg卷按49元估算 未含支撑电费运费 |
| dial 星盘轮毂 | PLA 1.75 mm / 暖金 / 12.39 g 实体等效 | 1 | 件 | 0.73 | 0.73 | 自打 板03 国内零售1 kg卷按59元估算 未含支撑电费运费 |
| cam 弧槽凸轮 | PLA 1.75 mm / 暖金 / 20.74 g 实体等效 | 1 | 件 | 1.22 | 1.22 | 自打 板03 国内零售1 kg卷按59元估算 未含支撑电费运费 |
| foot 偏心推片 | PLA 1.75 mm / 青绿 / 3.03 g 实体等效 | 1 | 件 | 0.15 | 0.15 | 自打 板02 国内零售1 kg卷按49元估算 未含支撑电费运费 |
| blade 迷宫长键 | PLA 1.75 mm / 暖金 / 6.12 g 实体等效 | 1 | 件 | 0.36 | 0.36 | 自打 板03 国内零售1 kg卷按59元估算 未含支撑电费运费 |
| key 机械钥匙 | PLA 1.75 mm / 暖金 / 1.22 g 实体等效 | 1 | 件 | 0.07 | 0.07 | 自打 板03 国内零售1 kg卷按59元估算 未含支撑电费运费 |
| fork 弹性双联叉架 | PLA 1.75 mm / 青绿 / 5.48 g 实体等效 | 1 | 件 | 0.27 | 0.27 | 自打 板02 国内零售1 kg卷按49元估算 未含支撑电费运费 |
| gravity 重力主闩 | PLA 1.75 mm / 暖金 / 0.82 g 实体等效 | 1 | 件 | 0.05 | 0.05 | 自打 板03 国内零售1 kg卷按59元估算 未含支撑电费运费 |
| tracery 前罩嵌饰 | PLA 1.75 mm / 暖金 / 2.66 g 实体等效 | 1 | 件 | 0.16 | 0.16 | 自打 板03 国内零售1 kg卷按59元估算 未含支撑电费运费 |
| rose 镂空盘面 | PLA 1.75 mm / 深蓝 / 4.25 g 实体等效 | 1 | 件 | 0.21 | 0.21 | 自打 板01 国内零售1 kg卷按49元估算 未含支撑电费运费 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 60 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/plates/01_midnight.3mf`](hardware/3d-models/plates/01_midnight.3mf)
- [`hardware/3d-models/plates/02_lagoon.3mf`](hardware/3d-models/plates/02_lagoon.3mf)
- [`hardware/3d-models/plates/03_brass.3mf`](hardware/3d-models/plates/03_brass.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/parts/blade.step`](hardware/3d-models/parts/blade.step)
- [`hardware/3d-models/parts/cam.step`](hardware/3d-models/parts/cam.step)
- [`hardware/3d-models/parts/cup.step`](hardware/3d-models/parts/cup.step)
- [`hardware/3d-models/parts/deck.step`](hardware/3d-models/parts/deck.step)
- [`hardware/3d-models/parts/dial.step`](hardware/3d-models/parts/dial.step)
- [`hardware/3d-models/parts/foot.step`](hardware/3d-models/parts/foot.step)
- [`hardware/3d-models/parts/fork.step`](hardware/3d-models/parts/fork.step)
- [`hardware/3d-models/parts/frame.step`](hardware/3d-models/parts/frame.step)
- [`hardware/3d-models/parts/gravity.step`](hardware/3d-models/parts/gravity.step)
- [`hardware/3d-models/parts/key.step`](hardware/3d-models/parts/key.step)

## 预览图集 / Gallery

![assembly-1.png](docs/images/assembly-1.png)
![assembly-2.png](docs/images/assembly-2.png)
![open.jpg](docs/images/open.jpg)
![section-1.png](docs/images/section-1.png)
![section-2.png](docs/images/section-2.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
