# #32 R150 模块化双层机器人底盘 / R150 Modular Two-Deck Robot Chassis

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![R150 Modular Two-Deck Robot Chassis](docs/images/R150.png)

## 项目简介 / Overview

- **中文**：双层模块化桌面小车机器人底盘，集成双 N20 减速电机座、Ø65 橡胶轮毂、万向轮座、双节 18650 电池仓及超声波/红外巡线多传感器扩展孔阵列。
- **English**：Modular two-deck desktop robot chassis with dual N20 gear-motor mounts, Ø65 mm wheel hubs, caster block, dual-18650 bay, and sonar/IR/line-tracking sensor mounting arrays.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 机械结构 / Mechanical (`mechanical`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥35 (双 N20 电机 + 轮 + 18650) |
| 当前状态 / Status | 完整交付 (双层扩展孔阵 + 12 件打印件 + A/B 双盘 3MF + A4 纸样) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | qty | unit | est_cost_cny | notes |
| --- | --- | --- | --- | --- |
| N20 减速电机 (Ø3 D 轴) / Gear Motor | 2 | pcs | 12 | 左右独立差速驱动 |
| Ø65 mm 橡胶轮 / Rubber Wheels | 2 | pcs | 8 | 配打印轮毂 hub_L / hub_R |
| 万向球轮 / Ball Caster (高 20mm) | 1 | pcs | 3 | 前/后支撑 |
| 18650 锂电池 + 双节绝缘盒 / 18650 Cells | 2 | pcs | 10 | 底层动力供电 |
| PLA 打印件 (12 件, ~246g) + M3×40 铜柱 ×4 | 1 | set | 12 | A/B 双盘 3MF 适配 256×256 热床 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 51 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 4 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/FIT_A4.pdf`](hardware/3d-models/FIT_A4.pdf)
- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/cad_source.py`](hardware/3d-models/cad_source.py)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/parts/caster_block.3mf`](hardware/3d-models/parts/caster_block.3mf)
- [`hardware/3d-models/parts/caster_block.step`](hardware/3d-models/parts/caster_block.step)
- [`hardware/3d-models/parts/caster_block.stl`](hardware/3d-models/parts/caster_block.stl)
- [`hardware/3d-models/parts/deck_lower.3mf`](hardware/3d-models/parts/deck_lower.3mf)
- [`hardware/3d-models/parts/deck_lower.step`](hardware/3d-models/parts/deck_lower.step)
- [`hardware/3d-models/parts/deck_lower.stl`](hardware/3d-models/parts/deck_lower.stl)
- [`hardware/3d-models/parts/deck_upper.3mf`](hardware/3d-models/parts/deck_upper.3mf)
- [`hardware/3d-models/parts/deck_upper.step`](hardware/3d-models/parts/deck_upper.step)
- [`hardware/3d-models/parts/deck_upper.stl`](hardware/3d-models/parts/deck_upper.stl)
- [`hardware/3d-models/parts/hub_L.3mf`](hardware/3d-models/parts/hub_L.3mf)
- [`hardware/3d-models/parts/hub_L.step`](hardware/3d-models/parts/hub_L.step)
- [`hardware/3d-models/parts/hub_L.stl`](hardware/3d-models/parts/hub_L.stl)
- [`hardware/3d-models/parts/hub_R.3mf`](hardware/3d-models/parts/hub_R.3mf)
- … 以及其余 28 个零件/工程文件（请浏览 `hardware/` 目录）

## 预览图集 / Gallery

![R150.png](docs/images/R150.png)
![interior.png](docs/images/interior.png)
![sheet.png](docs/images/sheet.png)
![underbody.png](docs/images/underbody.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
