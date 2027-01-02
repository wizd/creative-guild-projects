# #110 人体工学三视角平板与电子书靠枕支架（PillowTab Stand） / PillowTab Stand: Ergonomic 3-Angle Plush Tablet, Kindle & Switch Lap Pillow Stand

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![PillowTab Stand: Ergonomic 3-Angle Plush Tablet, Kindle & Switch Lap Pillow Stand](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 模型与成品视图（Left）](docs/images/left.jpg)

*3D 模型与成品视图（Left）*


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/assembly_guide.jpg" alt="装配指引图（Assembly Guide）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly Guide）</sub> | <img src="docs/images/qa_sheet.png" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 02</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |
| <img src="docs/images/seams.png" alt="内部机构与装配配合图（Seams）" width="420" /><br/><code>Step 03</code> <sub>内部机构与装配配合图（Seams）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：在床上阅读，设备容易顺着软枕下滑。到了桌边，又需要更直的靠面。PillowTab 从大众平板靠枕这一品类出发，用一只三棱软芯、六个贴缝软套和两根可移圆芯解决这两个问题。一根在屏幕下沿形成防滑挡唇，另一根垫起前方底面。两根装在同一条棱的相邻两面，其他四套压平。每次换档先拿走设备并清空侧袋。 这些是理想硬平面上的设计角度和支承轮廓，未计外突附件。外罩用 1.5 mm 水晶超柔，开口 260 mm。68° 工位左边是双松紧笔环，右边是两只开口朝上的弹力兜，提带在顶棱后侧。其他工位请压平提带并取出笔和袋中物品。目标覆盖 6 英寸电子书、11–13 英寸平板横放和掌机，实际适配取决于外壳、重心及散热孔位置。
- **English**：A soft cushion on a lap can let a reader slide, while a desk often calls for a steeper screen. This independent design takes inspiration from the category of lap supports. It uses a triangular prism with six sewn-on sleeves and two removable foam rods. The upper rod catches the lower bezel. The lower rod lifts the front of the base. Move both rods to the same corner before changing positions.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 毛绒打版 / Plush (`plush`) |
| 难度 / Difficulty | ★★☆☆☆ (2/5) |
| 估算成本 / Est. Cost | ¥82 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| V 水晶超柔 | 1.5 mm 短毛 260 g/m² 稳幅 160 cm 深青 | 0.50 | m | 26.00 | 13.00 | 共用｜淘宝布艺店半米剪样估价 需净幅至少 143 cm |
| K 防滑高弹针织 | 215 g/m² 双向弹 细硅点 海松绿 160 cm | 0.50 | m | 38.00 | 19.00 | 共用｜运动面料店小剪估价 短边方向可回复伸长至少 65% 净幅不足 159 cm 时改两排 |
| 隐形尼龙拉链 | 3 号 30 cm 含自锁头 配止口 实用 26 cm | 1 | 条 | 2.80 | 2.80 | 共用｜淘宝服装辅料店 反装软齿 |
| 涤棉织带 | 25 mm 橙色 实用 180 mm | 1 | m | 1.50 | 1.50 | 共用｜织带店按米购 |
| 扁松紧带 | 12 mm 橙色 实用 2 段各 40 mm | 1 | m | 1.20 | 1.20 | 共用｜辅料店小卷分剪 |
| 弹力滚边带 | 10 mm 对折橙色 包套口及袋口 实用约 0.65 m | 1 | m | 2.00 | 2.00 | 共用｜运动服滚条 伸长率与 K 匹配 |
| 涤纶缝线 | 40S/2 同色约 400 码 | 1 | 卷 | 3.00 | 3.00 | 共用｜缝纫店 另可用余线做撞色明线 |
| 补强衬 | 薄梭织布衬 100×200 mm 提手和笔环背衬 | 1 | 片 | 1.00 | 1.00 | 共用｜辅料店零剪或布头 |
| 圆形泡棉芯 | 闭孔柔性 EVA 圆条 约 20 mm 试装被覆外径 21 mm 取 236 mm 两段 | 1 | m | 5.00 | 5.00 | 共用｜国内泡棉条零切 需试压 回弹和硬度按实样选 |
| A 高回弹海绵 | 35 kg/m³ 开孔 PU 300×210×160 mm 毛坯 可切 276 mm 长三棱芯 | 1 | 块 | 18.00 | 18.00 | A 海绵版｜沙发海绵店零裁估价 自切 不含代工 |
| B 防绒里布 | 105 g/m² 160 cm 幅 低伸长 | 0.70 | m | 12.00 | 8.40 | B 棉版｜家纺里料店按分米剪样 |
| B 高弹填充棉 | 7D 三维中空卷曲聚酯填充棉 250 g 首装约 160 g | 1 | 包 | 7.50 | 7.50 | B 棉版｜家纺填充棉小包装 PP 棉为市场俗称 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 29 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/model.glb`](hardware/3d-models/model.glb)
- [`hardware/3d-models/variants/model_inflated.glb`](hardware/3d-models/variants/model_inflated.glb)
- [`hardware/3d-models/variants/source/pressure_mm.glb`](hardware/3d-models/variants/source/pressure_mm.glb)
- [`hardware/3d-models/patterns/patterns_a4_1to1.pdf`](hardware/3d-models/patterns/patterns_a4_1to1.pdf)
- [`hardware/3d-models/patterns/patterns_aama.dxf`](hardware/3d-models/patterns/patterns_aama.dxf)

## 预览图集 / Gallery

![assembly_guide.jpg](docs/images/assembly_guide.jpg)
![assembly_guide.jpg](docs/images/assembly_guide.jpg)
![qa_sheet.png](docs/images/qa_sheet.png)
![qa_sheet.png](docs/images/qa_sheet.png)
![left.jpg](docs/images/left.jpg)
![seams.png](docs/images/seams.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
