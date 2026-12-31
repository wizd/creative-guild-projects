# #26 小爪 500mL 宠物自动喂食器壳体 / GuildFeeder 500 mL Automatic Pet Feeder Enclosure

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![GuildFeeder 500 mL Automatic Pet Feeder Enclosure](docs/images/cover.png)

## 项目简介 / Overview

- **中文**：160×104×206 mm、500 mL 料斗容积的宠物干粮自动喂食器壳体，SG90 驱动水平计量门片 + 可拆清洗滑道与 Ø90 mm 碗位，7 件独立 PETG 打印件。
- **English**：500 mL dry-food pet feeder mechanical enclosure (7 printable PETG parts) with SG90 horizontal dosing gate, removable washable chute, and Ø90 mm bowl seat.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥15 (PETG 耗材 ~376g) |
| 当前状态 / Status | Phase 1 壳体完成 (7 件 PETG 机械件 + 3 盘分色 3MF) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | qty | unit | est_cost_cny | notes |
| --- | --- | --- | --- | --- |
| PETG 耗材 (7 件壳体与料斗机械件, ~376g) | 1 | set | 15.02 | 分 3 盘 A1 热床 3MF；接触粮食请配合规内衬 |
| SG90 舵机 + ESP32 开发板 + Ø90mm 浅碗 (另配) | 1 | kit | 35.00 | Phase 2 电子与碗具 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 33 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 4 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/cad_source.py`](hardware/3d-models/cad_source.py)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/parts/base.3mf`](hardware/3d-models/parts/base.3mf)
- [`hardware/3d-models/parts/base.step`](hardware/3d-models/parts/base.step)
- [`hardware/3d-models/parts/base.stl`](hardware/3d-models/parts/base.stl)
- [`hardware/3d-models/parts/bowl_seat.3mf`](hardware/3d-models/parts/bowl_seat.3mf)
- [`hardware/3d-models/parts/bowl_seat.step`](hardware/3d-models/parts/bowl_seat.step)
- [`hardware/3d-models/parts/bowl_seat.stl`](hardware/3d-models/parts/bowl_seat.stl)
- [`hardware/3d-models/parts/chute.3mf`](hardware/3d-models/parts/chute.3mf)
- [`hardware/3d-models/parts/chute.step`](hardware/3d-models/parts/chute.step)
- [`hardware/3d-models/parts/chute.stl`](hardware/3d-models/parts/chute.stl)
- [`hardware/3d-models/parts/collar.3mf`](hardware/3d-models/parts/collar.3mf)
- [`hardware/3d-models/parts/collar.step`](hardware/3d-models/parts/collar.step)
- [`hardware/3d-models/parts/collar.stl`](hardware/3d-models/parts/collar.stl)
- [`hardware/3d-models/parts/hopper.3mf`](hardware/3d-models/parts/hopper.3mf)
- [`hardware/3d-models/parts/hopper.step`](hardware/3d-models/parts/hopper.step)
- … 以及其余 11 个零件/工程文件（请浏览 `hardware/` 目录）

## 预览图集 / Gallery

![cover.png](docs/images/cover.png)
![details.png](docs/images/details.png)
![gate.png](docs/images/gate.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
