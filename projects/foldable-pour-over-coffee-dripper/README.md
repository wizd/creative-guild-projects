# #34 便携折叠手冲咖啡滤杯支架（PocketBrew） / PocketBrew: Collapsible Travel Pour-Over Coffee Stand

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![PocketBrew: Collapsible Travel Pour-Over Coffee Stand](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/deployed.jpg" alt="展开与使用形态（Deployed）" width="420" /><br/><code>使用态</code> <sub>展开与使用形态（Deployed）</sub> | <img src="docs/images/folded.png" alt="折叠收纳形态" width="420" /><br/><code>收纳态</code> <sub>折叠收纳形态</sub> |
| <img src="docs/images/inside.jpg" alt="内部结构透视与开盖视图" width="420" /><br/><code>内部结构</code> <sub>内部结构透视与开盖视图</sub> | <img src="docs/images/accessories.jpg" alt="3D 模型与成品视图（Accessories）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Accessories）</sub> |
| <img src="docs/images/joint.jpg" alt="3D 模型与成品视图（Joint）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Joint）</sub> | <img src="docs/images/poses.jpg" alt="3D 模型与成品视图（Poses）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Poses）</sub> |


### 组装与结构图解

![多视角与结构工程表（Sheet）](docs/images/sheet.png)

*多视角与结构工程表（Sheet）*
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：便携折叠手冲咖啡滤杯支架：三条双段折叠支腿从环座旋出并收纳进倒置滤杯环内，扣上接盘即压薄为 20 mm 圆盘，另配保留原厂折线的扇形滤纸收纳盒，适合露营与差旅 EDC。
- **English**：Collapsible travel pour-over coffee stand whose three articulated legs fold flat inside the inverted dripper ring and close into a 20 mm-thick disc, paired with a fan-shaped filter paper case for ultralight camp and travel brewing.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 3D 打印 / 3D Print (`3d-print`) |
| 难度 / Difficulty | ★★☆☆☆ (2/5) |
| 估算成本 / Est. Cost | ¥84 |
| 当前状态 / Status | 完整交付 (CadQuery 折叠手冲滤杯支架 + 扇形滤纸盒 + 3MF/STL/STEP + 展开/收纳 GLB) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| PETG 打样耗材 | 1.75 mm 深松绿 盘与环及盒底 | 0.20 | kg | 62.00 | 12.40 | 淘宝国产 PETG 千克卷折算 含余量 仅干式试装 |
| PETG 打样耗材 | 1.75 mm 薄荷绿 上腿与盒盖 | 0.11 | kg | 62.00 | 6.82 | 淘宝同系列分色用量折算 |
| PETG 打样耗材 | 1.75 mm 橘色 下腿与量勺夹 | 0.03 | kg | 62.00 | 1.86 | 淘宝同系列分色用量折算 |
| 螺钉 | 304 不锈钢 M3×8 90°内六角沉头 头径不超过6.4 mm | 6 | 枚 | 0.28 | 1.68 | 淘宝紧固件散装单价 含头总长8 mm |
| 隔片 | 不锈钢精密调整垫 Ø3.2×6×0.4 mm | 6 | 片 | 0.35 | 2.10 | 淘宝调整垫片 每腿转轴和锁孔各一片 |
| 磁铁 | 轴向充磁 Ø6×2 mm 包覆后实测适配孔 高温等级N35SH或同等 | 12 | 枚 | 0.95 | 11.40 | 1688小批量折算 两处各三对 防腐层和耐温需验明 |
| 封装胶 | 适配PETG与磁铁镀层的双组份胶 约10 g | 1 | 组 | 10.80 | 10.80 | 淘宝小包装 非饮品接触侧 量产另核迁移与热稳定性 |
| 便携束带 | 宽15 mm 可调织带 闭合周长约270 mm | 1 | 根 | 3.50 | 3.50 | 淘宝理线束带 跨上下两面捆扎 防止折腿散落 |
| 外购锥形内胆 | 食品接触用304双层锥形滤网 锥角60° 上口约104 mm 无底托 | 1 | 件 | 29.80 | 29.80 | 淘宝手冲滤网参考预算 须核对锥面和滤纸型号 不计入主机收纳 |
| 锥形纸 | 01或02试配装 15张 | 15 | 张 | 0.22 | 3.30 | 淘宝100张装折算 以实际厚度与外形为准 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 44 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 9 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/folded.glb`](hardware/3d-models/folded.glb)
- [`hardware/3d-models/stand.glb`](hardware/3d-models/stand.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/plates/01_stand.3mf`](hardware/3d-models/plates/01_stand.3mf)
- [`hardware/3d-models/plates/02_folio.3mf`](hardware/3d-models/plates/02_folio.3mf)
- [`hardware/3d-models/plates/03_lid_and_clip.3mf`](hardware/3d-models/plates/03_lid_and_clip.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/folded.step`](hardware/3d-models/folded.step)
- [`hardware/3d-models/parts/basin.step`](hardware/3d-models/parts/basin.step)
- [`hardware/3d-models/parts/crown.step`](hardware/3d-models/parts/crown.step)
- [`hardware/3d-models/parts/dose_clip.step`](hardware/3d-models/parts/dose_clip.step)
- [`hardware/3d-models/parts/fan_lid.step`](hardware/3d-models/parts/fan_lid.step)
- [`hardware/3d-models/parts/folio.step`](hardware/3d-models/parts/folio.step)
- [`hardware/3d-models/parts/lower1.step`](hardware/3d-models/parts/lower1.step)
- [`hardware/3d-models/parts/lower2.step`](hardware/3d-models/parts/lower2.step)

## 预览图集 / Gallery

![accessories.jpg](docs/images/accessories.jpg)
![deployed.jpg](docs/images/deployed.jpg)
![folded.png](docs/images/folded.png)
![inside.jpg](docs/images/inside.jpg)
![joint.jpg](docs/images/joint.jpg)
![poses.jpg](docs/images/poses.jpg)
![sheet.png](docs/images/sheet.png)
![stowed.png](docs/images/stowed.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
