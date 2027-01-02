# #33 磁吸模块化桌面坞站系统（GridDock） / GridDock: Magnetic Modular Desk Rail & Accessory Dock

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![GridDock: Magnetic Modular Desk Rail & Accessory Dock](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/hero.png" alt="整机外观主视觉渲染" width="420" /><br/><code>主视图</code> <sub>整机外观主视觉渲染</sub> | <img src="docs/images/detail.png" alt="局部细节与结构特写（Detail）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Detail）</sub> |
| <img src="docs/images/rail.png" alt="3D 模型与成品视图（Rail）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Rail）</sub> | <img src="docs/images/travel.png" alt="3D 模型与成品视图（Travel）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Travel）</sub> |
| <img src="docs/images/underside.png" alt="3D 模型与成品视图（Underside）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Underside）</sub> |   |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/exploded.png" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：模块化磁吸桌面导轨与配件坞站系统：5 条燕尾滑轨支持常用模块前拉 15 mm 与垂直秒换，兼容手机无线充支架、手表充电座、笔筒与卡槽模块，含 19 mm 短轨公差试件与四盘 3MF 打印配置。
- **English**：Magnetic modular desk rail and accessory dock featuring five dovetail slide-out tracks (15 mm forward pull) with quick-lift magnetic modules for phone charger, watch dock, pen cup, and card tray, plus a 19 mm tolerance fit-test piece and 4 pre-arranged 3MF plates.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 3D 打印 / 3D Print (`3d-print`) |
| 难度 / Difficulty | ★★☆☆☆ (2/5) |
| 估算成本 / Est. Cost | ¥130 |
| 当前状态 / Status | 完整交付 (CadQuery 参数化磁吸桌面导轨系统 + 4 盘 3MF + 16 件 STL/STEP + 装配 GLB) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 深蓝 PLA | 1.75 mm 普通 PLA 含余量 | 180 | g | 0.055 | 9.90 | 淘宝国产 1 kg 线材约 55 元按用量折算 |
| 橙色 PLA | 1.75 mm 普通 PLA 含余量 | 130 | g | 0.055 | 7.15 | 淘宝国产 1 kg 线材按用量折算 |
| 米白 PLA | 1.75 mm 普通 PLA 含余量 | 80 | g | 0.055 | 4.40 | 淘宝国产 1 kg 线材按用量折算 |
| 青绿 PLA | 1.75 mm 普通 PLA 含余量 | 95 | g | 0.055 | 5.23 | 淘宝国产 1 kg 线材按用量折算 |
| 钕铁硼圆片 | Ø6×2 mm N42 镀镍 轴向充磁 | 70 | 片 | 0.30 | 21.00 | 淘宝或1688小包装预算价 轨20 滑座30 上件20 |
| 硅胶脚垫 | Ø8×2 mm 圆形背胶 | 4 | 粒 | 0.15 | 0.60 | 淘宝透明自粘防滑粒拆包折算 |
| 双组分环氧胶 | 常温固化 约 10 g 套装 | 1 | 套 | 6.00 | 6.00 | 淘宝五金小包装 只粘磁铁和选定的固定榫 |
| 薄型双面胶 | 耐热可移除胶条 约 0.2 mm | 1 | 份 | 1.50 | 1.50 | 淘宝胶带分装 固定外购盘边缘 |
| 可选手机充电盘 | 自带线有磁吸保持力 Ø56 mm 厚约 5 至 6 mm | 1 | 个 | 45.00 | 45.00 | 国内零售兼容配件估价 可复用自有件 请实测尺寸和发热 |
| 可选手表充电盘 | 自带线 Ø28 mm 厚约 5 至 6 mm | 1 | 个 | 29.00 | 29.00 | 国内零售兼容配件估价 须与手表协议匹配 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 58 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 7 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/plates/01_navy.3mf`](hardware/3d-models/plates/01_navy.3mf)
- [`hardware/3d-models/plates/02_apricot.3mf`](hardware/3d-models/plates/02_apricot.3mf)
- [`hardware/3d-models/plates/03_linen.3mf`](hardware/3d-models/plates/03_linen.3mf)
- [`hardware/3d-models/plates/04_lagoon.3mf`](hardware/3d-models/plates/04_lagoon.3mf)
- [`hardware/3d-models/test/test.3mf`](hardware/3d-models/test/test.3mf)
- [`hardware/3d-models/watch/J_riser.3mf`](hardware/3d-models/watch/J_riser.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/parts/A_rail.step`](hardware/3d-models/parts/A_rail.step)
- [`hardware/3d-models/parts/B1_slide.step`](hardware/3d-models/parts/B1_slide.step)
- [`hardware/3d-models/parts/B2_slide.step`](hardware/3d-models/parts/B2_slide.step)
- [`hardware/3d-models/parts/B3_slide.step`](hardware/3d-models/parts/B3_slide.step)
- [`hardware/3d-models/parts/B4_slide.step`](hardware/3d-models/parts/B4_slide.step)
- [`hardware/3d-models/parts/B5_slide.step`](hardware/3d-models/parts/B5_slide.step)
- [`hardware/3d-models/parts/C_cradle.step`](hardware/3d-models/parts/C_cradle.step)

## 预览图集 / Gallery

![detail.png](docs/images/detail.png)
![exploded.png](docs/images/exploded.png)
![hero.png](docs/images/hero.png)
![rail.png](docs/images/rail.png)
![sheet.png](docs/images/sheet.png)
![travel.png](docs/images/travel.png)
![underside.png](docs/images/underside.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
