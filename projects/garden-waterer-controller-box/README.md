# #28 GROW 02 远程花园浇水器控制盒壳体 / GROW 02 Dual-Channel Garden Waterer Control Box

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![GROW 02 Dual-Channel Garden Waterer Control Box](docs/images/hero.png)

## 项目简介 / Overview

- **中文**：120×80×50 mm 双路户外低压浇水控制盒（IP54 电气舱设计目标），连续隔墙将水路快接开放排水区与干舱完全隔离，配透明观察盖 DXF 与 TH35 DIN 导轨夹。
- **English**：120×80×50 mm dual-zone garden irrigation controller enclosure (IP54 dry bay target) isolating open plumbing drainage from sealed electronics, with clear lid DXF and TH35 DIN rail clip.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥10 (PETG 耗材 ~174g) |
| 当前状态 / Status | Phase 1 壳体完成 (干湿隔墙 + 透明观察盖 DXF + TH35 导轨夹) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | qty | unit | est_cost_cny | notes |
| --- | --- | --- | --- | --- |
| PETG 耗材 (底壳/观察盖/TH35 导轨夹, ~174g) | 1 | set | 10.08 | 亦附 clear_lid.dxf 供 4mm 亚克力切割 |
| PG7 防水接头 ×3 + 密封圈 + 螺钉 (另配) | 1 | set | 12.00 | 12V DC / USB-C / 3×PG7 接口 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 21 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/cad_source.py`](hardware/3d-models/cad_source.py)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/parts/base.3mf`](hardware/3d-models/parts/base.3mf)
- [`hardware/3d-models/parts/base.step`](hardware/3d-models/parts/base.step)
- [`hardware/3d-models/parts/base.stl`](hardware/3d-models/parts/base.stl)
- [`hardware/3d-models/parts/clear_lid.3mf`](hardware/3d-models/parts/clear_lid.3mf)
- [`hardware/3d-models/parts/clear_lid.dxf`](hardware/3d-models/parts/clear_lid.dxf)
- [`hardware/3d-models/parts/clear_lid.step`](hardware/3d-models/parts/clear_lid.step)
- [`hardware/3d-models/parts/clear_lid.stl`](hardware/3d-models/parts/clear_lid.stl)
- [`hardware/3d-models/parts/din_clip.3mf`](hardware/3d-models/parts/din_clip.3mf)
- [`hardware/3d-models/parts/din_clip.step`](hardware/3d-models/parts/din_clip.step)
- [`hardware/3d-models/parts/din_clip.stl`](hardware/3d-models/parts/din_clip.stl)
- [`hardware/3d-models/src/export_local.py`](hardware/3d-models/src/export_local.py)
- [`hardware/3d-models/src/package.py`](hardware/3d-models/src/package.py)
- [`hardware/3d-models/src/verify.py`](hardware/3d-models/src/verify.py)

## 预览图集 / Gallery

![base.png](docs/images/base.png)
![din_clip.png](docs/images/din_clip.png)
![hero.png](docs/images/hero.png)
![plan.png](docs/images/plan.png)
![sheet.png](docs/images/sheet.png)
![tray.png](docs/images/tray.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
