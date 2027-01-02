# #102 雕塑感护头梁头戴耳机与耳放收纳支架（Headphone Arch） / Headphone Arch: Contoured Headband-Saving Over-Ear Headphone & DAC Stand

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![Headphone Arch: Contoured Headband-Saving Over-Ear Headphone & DAC Stand](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/hero.jpg" alt="整机外观主视觉渲染" width="420" /><br/><code>主视图</code> <sub>整机外观主视觉渲染</sub> | <img src="docs/images/winding.jpg" alt="3D 模型与成品视图（Winding）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Winding）</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/assembly.jpg" alt="装配指引图（Assembly）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly）</sub> | <img src="docs/images/qa_sheet.png" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 02</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：从桌面耳机架常见的头梁局部受压、耳机线拖桌和小型解码器无处收纳三个问题出发，支架将承托面做成横向鼓起、前后微凹的鞍面。黑色双肋在中段扭转，左肋背面收进两只滑钩。底座前部用植绒片隔开设备和打印层纹，下面藏有可开启的配重仓。
- **English**：A narrow peg can concentrate pressure on a padded headband. This open design uses a transverse crown with a shallow front-to-back hollow and a compliant skin. A pair of twisting ribs conceals two sliding cable returns on the left. A felt-lined recess sits above a removable ballast compartment. The inspiration is the desktop audio accessory category and its everyday usability issues. Fit.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 3D 打印 / 3D Print (`3d-print`) |
| 难度 / Difficulty | ★★☆☆☆ (2/5) |
| 估算成本 / Est. Cost | ¥40 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 黑色 PETG | A01 B01 B02 D01 D02 / 1.75 mm 韧性料 | 0.26 | kg | 55.00 | 14.30 | 国内耗材零售 1 kg 卷按预留用量折算 |
| 胡桃木色 PETG | A02 C01 / 1.75 mm 无木粉 | 0.18 | kg | 65.00 | 11.70 | 国内耗材零售 1 kg 卷按预留用量折算 |
| 黑色 TPU | C02 / 1.75 mm 90A 至 95A | 0.02 | kg | 98.00 | 1.96 | 国内耗材零售按预留用量折算 |
| 背胶植绒布 | F01 / 含胶厚 1 mm 150 × 100 mm | 1 | 片 | 1.80 | 1.80 | 淘宝植绒贴小片自裁 |
| 黑色盘头机螺钉 | H01–H04 / M4 × 35 头径 ≤8.4 头高 ≤3.3 mm | 4 | 颗 | 0.35 | 1.40 | 国内五金散买 GB/T 818 同尺寸头型 |
| 黑色盘头机螺钉 | H05–H06 / M2.5 × 16 头径 ≤5.3 头高 ≤2.3 mm | 2 | 颗 | 0.18 | 0.36 | 国内五金散买 核对实测头高 |
| 黑色盘头机螺钉 | H07–H08 / M3 × 10 钝端头径 ≤6 mm | 2 | 颗 | 0.15 | 0.30 | 国内五金散买 滑动限位用 |
| 无铅钢珠 | 直径 2 至 3 mm / 备料 200 g | 0.20 | kg | 25.00 | 5.00 | 淘宝五金配重钢珠 按袋内实际空间减量 |
| 密封扁袋 | PE 热封后外形 ≤104 × 55 × 8 mm | 1 | 只 | 0.35 | 0.35 | 国内包装材料小袋或自裁封口 |
| 柔性转移胶 | 薄型 0.15 至 0.16 mm / 150 × 60 mm 适用于 TPU 与 PETG | 1 | 片 | 2.50 | 2.50 | 淘宝胶粘制品 先做小面积粘接试验 |
| 金色漆笔 | 可选 0.8 mm 细头 用于金色饰线和钩盖 | 1 | 支 | 5.50 | 5.50 | 国内美术用品 按整支计 |
| 木纹涂饰 | 可选 水性仿木纹修色剂 30 mL | 1 | 瓶 | 8.00 | 8.00 | 国内模型涂料 按小瓶计 先试底材 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 35 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/model.glb`](hardware/3d-models/model.glb)
- [`hardware/3d-models/print/01_Hull_and_hooks.3mf`](hardware/3d-models/print/01_Hull_and_hooks.3mf)
- [`hardware/3d-models/print/02_Walnut.3mf`](hardware/3d-models/print/02_Walnut.3mf)
- [`hardware/3d-models/print/03_Ribs.3mf`](hardware/3d-models/print/03_Ribs.3mf)

## 预览图集 / Gallery

![hero.jpg](docs/images/hero.jpg)
![hero.jpg](docs/images/hero.jpg)
![qa_sheet.png](docs/images/qa_sheet.png)
![qa_sheet.png](docs/images/qa_sheet.png)
![assembly.jpg](docs/images/assembly.jpg)
![winding.jpg](docs/images/winding.jpg)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
