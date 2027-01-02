# #50 纯机械手拨翻页计数牌（SplitFlap Counter） / SplitFlap Counter: 3-Digit Mechanical Split-Flap Desk Counter

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![SplitFlap Counter: 3-Digit Mechanical Split-Flap Desk Counter](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/hero.jpg" alt="整机外观主视觉渲染" width="420" /><br/><code>主视图</code> <sub>整机外观主视觉渲染</sub> | <img src="docs/images/open.png" alt="内部结构透视与开盖视图" width="420" /><br/><code>内部结构</code> <sub>内部结构透视与开盖视图</sub> |
| <img src="docs/images/drum.png" alt="3D 模型与成品视图（Drum）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Drum）</sub> | <img src="docs/images/zero.png" alt="3D 模型与成品视图（Zero）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Zero）</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/exploded.png" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="docs/images/guide_01.png" alt="装配指引图（Guide 01）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Guide 01）</sub> |
| <img src="docs/images/guide_02.png" alt="装配指引图（Guide 02）" width="420" /><br/><code>Step 02</code> <sub>装配指引图（Guide 02）</sub> | <img src="docs/images/guide_03.png" alt="装配指引图（Guide 03）" width="420" /><br/><code>Step 03</code> <sub>装配指引图（Guide 03）</sub> |
| <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 04</code> <sub>多视角与结构工程表（Sheet）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：SPLIT / 03 三位纯机械手拨翻页计数牌（165 × 78 × 92 mm）：三只滚筒搭载 30 张双面凹字卡，纯 3D 打印 PETG 弹片棘轮与两组五槽轮/16:32 齿轮实现 000–999 机械十进制进位，无需金属轴、弹簧、螺钉或电池。
- **English**：SPLIT / 03 3-digit pure-mechanical split-flap desk counter (165 × 78 × 92 mm) carrying 30 double-sided recessed flap cards with 3D-printed PETG ratchet pawls and dual Geneva-slot carry trains for 000–999 counting—zero metal fasteners, springs, or batteries.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 机械结构 / Mechanical (`mechanical`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥39 |
| 当前状态 / Status | 完整交付 (CadQuery 三位纯机械翻页计数牌 + 55 件水密 STL/STEP + 4 盘 A1 3MF + 刻膜 SVG + 装配 GLB) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 暖砂色 PLA | 1.75 mm 上罩 | 180 | g | 0.055 | 9.90 | 国内零售 55 元每千克折用量含余量 |
| 炭黑 PLA | 1.75 mm 字卡及深色底盖定位轮托架 | 180 | g | 0.050 | 9.00 | 国内零售 50 元每千克折用量 可同色合打 |
| 深青 PLA | 1.75 mm 前框 | 40 | g | 0.055 | 2.20 | 国内零售 55 元每千克折用量 |
| 灰绿 PLA | 1.75 mm 主轴隔套大齿轮及进位销 | 35 | g | 0.055 | 1.93 | 国内零售 55 元每千克折用量 可用炭黑余料 |
| 橙色 PLA | 1.75 mm 个位棘轮和两组复合轮 | 16 | g | 0.055 | 0.88 | 国内零售 55 元每千克折用量 可用余料 |
| 橙色 PETG | 1.75 mm 三弹片与拨臂按帽止销 | 10 | g | 0.060 | 0.60 | 国内零售 60 元每千克折用量 |
| 塑料用双组分胶 | 小包装约 10 g 慢固型 先试 PLA 与 PETG 的粘合 | 1 | 套 | 6.80 | 6.80 | 国内五金散买估价 只固定静止接头 |
| 象牙白丙烯漆笔 | 约 1 mm 笔尖 用于填字和标线 | 1 | 支 | 4.50 | 4.50 | 国内文具散买估价 贴膜或多色打印可省 |
| 橙色丙烯漆笔 | 约 1 mm 笔尖 三角指示及边缘点色 | 1 | 支 | 3.50 | 3.50 | 可选装饰 国内文具散买估价 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 136 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 9 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/plates/01_shell.3mf`](hardware/3d-models/plates/01_shell.3mf)
- [`hardware/3d-models/plates/02_drums.3mf`](hardware/3d-models/plates/02_drums.3mf)
- [`hardware/3d-models/plates/03_cards.3mf`](hardware/3d-models/plates/03_cards.3mf)
- [`hardware/3d-models/plates/04_PETG.3mf`](hardware/3d-models/plates/04_PETG.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/parts/fascia.step`](hardware/3d-models/parts/fascia.step)
- [`hardware/3d-models/parts/floor.step`](hardware/3d-models/parts/floor.step)
- [`hardware/3d-models/parts/H_click.step`](hardware/3d-models/parts/H_click.step)
- [`hardware/3d-models/parts/H_collar.step`](hardware/3d-models/parts/H_collar.step)
- [`hardware/3d-models/parts/H_index.step`](hardware/3d-models/parts/H_index.step)
- [`hardware/3d-models/parts/H_leaf_0.step`](hardware/3d-models/parts/H_leaf_0.step)
- [`hardware/3d-models/parts/H_leaf_1.step`](hardware/3d-models/parts/H_leaf_1.step)
- [`hardware/3d-models/parts/H_leaf_2.step`](hardware/3d-models/parts/H_leaf_2.step)
- [`hardware/3d-models/parts/H_leaf_3.step`](hardware/3d-models/parts/H_leaf_3.step)

## 预览图集 / Gallery

![drum.png](docs/images/drum.png)
![exploded.png](docs/images/exploded.png)
![guide_01.png](docs/images/guide_01.png)
![guide_02.png](docs/images/guide_02.png)
![guide_03.png](docs/images/guide_03.png)
![hero.jpg](docs/images/hero.jpg)
![open.png](docs/images/open.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
