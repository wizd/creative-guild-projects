# #31 物联网鱼缸控制器防水壳体（IP65 目标） / IoT Aquarium Controller Waterproof Enclosure (IP65 Target)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![IoT Aquarium Controller Waterproof Enclosure (IP65 Target)](docs/images/installed.png)

## 项目简介 / Overview

- **中文**：130×90×40 mm 鱼缸外侧低压控制器三件式防水壳体（IP65 设计目标），适配 80×60 mm 主板、前四后二共 6 个 PG7 接头、透明整盖与 Ø2.5 mm 端面密封圈，支持平放或吸盘挂载。
- **English**：130×90×40 mm 3-piece aquarium controller case (IP65 target) for 80×60 mm PCB with 6× PG7 glands, clear top lid, Ø2.5 mm face-seal O-ring, and desk or suction-cup tank mounting.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥12 (PETG + PC 净料估算) |
| 当前状态 / Status | Phase 1 壳体完成 (6×PG7 穿板孔 + Ø2.5mm 密封圈 + 吸盘壁挂) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | qty | unit | est_cost_cny | notes |
| --- | --- | --- | --- | --- |
| PETG 底壳 (~137g) + PC/亚克力透明盖 (~55g) | 1 | set | 11.96 | 亦附 lid.dxf 供激光切割 |
| Ø2.5 mm O 型密封圈 + 6×PG7 接头 + 吸盘/螺钉 (另配) | 1 | set | 15.00 | 实装建议成品无接头密封圈 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 20 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 4 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/cad_source.py`](hardware/3d-models/cad_source.py)
- [`hardware/3d-models/closed.step`](hardware/3d-models/closed.step)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/parts/base.3mf`](hardware/3d-models/parts/base.3mf)
- [`hardware/3d-models/parts/base.step`](hardware/3d-models/parts/base.step)
- [`hardware/3d-models/parts/base.stl`](hardware/3d-models/parts/base.stl)
- [`hardware/3d-models/parts/gasket.3mf`](hardware/3d-models/parts/gasket.3mf)
- [`hardware/3d-models/parts/gasket.step`](hardware/3d-models/parts/gasket.step)
- [`hardware/3d-models/parts/gasket.stl`](hardware/3d-models/parts/gasket.stl)
- [`hardware/3d-models/parts/lid.3mf`](hardware/3d-models/parts/lid.3mf)
- [`hardware/3d-models/parts/lid.dxf`](hardware/3d-models/parts/lid.dxf)
- [`hardware/3d-models/parts/lid.step`](hardware/3d-models/parts/lid.step)
- [`hardware/3d-models/parts/lid.stl`](hardware/3d-models/parts/lid.stl)
- [`hardware/3d-models/src/finish.py`](hardware/3d-models/src/finish.py)
- [`hardware/3d-models/src/studio.py`](hardware/3d-models/src/studio.py)

## 预览图集 / Gallery

![base.png](docs/images/base.png)
![installed.png](docs/images/installed.png)
![open.png](docs/images/open.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
