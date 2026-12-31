# #22 晨光 296 电子墨水天气屏相框壳体 / Daybreak 296 E-Ink Weather Frame Enclosure

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![Daybreak 296 E-Ink Weather Frame Enclosure](docs/images/desktop.png)

## 项目简介 / Overview

- **中文**：适配 2.9 英寸 296×128 Waveshare 电子墨水屏的双版本相框壳体（带板模组 A 版 / 裸屏 B 版），含可拆 15° 桌架与壁挂钥匙孔，0 错误 0 警告。
- **English**：Dual-variant 2.9" (296×128) Waveshare E-Ink frame enclosure (Variant A module / Variant B raw panel) with removable 15° desk stand, wall keyhole, and 1:1 A4 alignment sheet.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★☆☆☆ (2/5) |
| 估算成本 / Est. Cost | ¥5 (壳体耗材 ~47g) |
| 当前状态 / Status | Phase 1 壳体完成 (模组 A 版 + 裸屏 B 版 + 1:1 对位纸样) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | qty | unit | est_cost_cny | notes |
| --- | --- | --- | --- | --- |
| PLA 耗材 — 前盖/后壳/15°桌架 (~47g) | 1 | set | 3.00 | A 版适配 12956 模组，B 版适配裸屏 |
| M2.5/M3 固定螺钉 / Screws | 4 | pcs | 2.00 | 固定后壳与桌架 |
| 2.9" Waveshare 墨水屏 + ESP32 主控 (另配) | 1 | kit | 85.00 | Phase 2 电子件 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 32 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 5 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/alignment-A4.pdf`](hardware/3d-models/alignment-A4.pdf)
- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/cad_source.py`](hardware/3d-models/cad_source.py)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/parts/front_cover.3mf`](hardware/3d-models/parts/front_cover.3mf)
- [`hardware/3d-models/parts/front_cover.step`](hardware/3d-models/parts/front_cover.step)
- [`hardware/3d-models/parts/front_cover.stl`](hardware/3d-models/parts/front_cover.stl)
- [`hardware/3d-models/parts/rear_shell.3mf`](hardware/3d-models/parts/rear_shell.3mf)
- [`hardware/3d-models/parts/rear_shell.step`](hardware/3d-models/parts/rear_shell.step)
- [`hardware/3d-models/parts/rear_shell.stl`](hardware/3d-models/parts/rear_shell.stl)
- [`hardware/3d-models/parts/stand.3mf`](hardware/3d-models/parts/stand.3mf)
- [`hardware/3d-models/parts/stand.step`](hardware/3d-models/parts/stand.step)
- [`hardware/3d-models/parts/stand.stl`](hardware/3d-models/parts/stand.stl)
- [`hardware/3d-models/raw-panel/assembly.glb`](hardware/3d-models/raw-panel/assembly.glb)
- [`hardware/3d-models/raw-panel/parts.3mf`](hardware/3d-models/raw-panel/parts.3mf)
- [`hardware/3d-models/raw-panel/parts/front_cover.3mf`](hardware/3d-models/raw-panel/parts/front_cover.3mf)
- [`hardware/3d-models/raw-panel/parts/front_cover.step`](hardware/3d-models/raw-panel/parts/front_cover.step)
- [`hardware/3d-models/raw-panel/parts/front_cover.stl`](hardware/3d-models/raw-panel/parts/front_cover.stl)
- … 以及其余 7 个零件/工程文件（请浏览 `hardware/` 目录）

## 预览图集 / Gallery

![desktop.png](docs/images/desktop.png)
![layout.png](docs/images/layout.png)
![rear.png](docs/images/rear.png)
![sheet.png](docs/images/sheet.png)
![raw-panel_renders_sheet.png](docs/images/raw-panel_renders_sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
