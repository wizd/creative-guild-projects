# #24 FUSE 03 迷你赛博朋克可动外甲 / FUSE 03 Articulated Mini Cyberpunk Mecha

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![FUSE 03 Articulated Mini Cyberpunk Mecha](docs/images/FUSE-03.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/bays.png" alt="3D 模型与成品视图（Bays）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Bays）</sub> | <img src="docs/images/FUSE-03.png" alt="3D 模型与成品视图（FUSE 03）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（FUSE 03）</sub> |
| <img src="docs/images/modules.png" alt="3D 模型与成品视图（Modules）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Modules）</sub> |   |


### 组装与结构图解

![多视角与结构工程表（Sheet）](docs/images/sheet.png)

*多视角与结构工程表（Sheet）*
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：高 151 mm 的 27 件水密赛博朋克桌面机甲（CadQuery 参数化）：双肩支持 2 只 SG90 舵机摆动与双眼 LED，另有 6 处 Ø3 销轴可动关节，附纯展示与电动双配置 3MF。
- **English**：151 mm tall 27-part watertight articulated cyberpunk mecha in CadQuery; dual SG90 servo shoulders, LED eyes, and 6 manual Ø3 pin joints with both static display and powered 3MF plates.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥24 (2×SG90 + 双 LED + PLA) |
| 当前状态 / Status | 完整交付 (27 件水密零件 + 舵机动效/静态展示双版本) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | qty | unit | est_cost_cny | notes |
| --- | --- | --- | --- | --- |
| SG90 微型舵机 (配双臂舵盘) / Micro Servo | 2 | pcs | 8 | 双肩摆动驱动 |
| Ø5 mm 有边 LED 灯珠 / 5mm Flanged LED | 2 | pcs | 1 | 双眼发光 |
| PLA 3D 打印耗材 (27 件水密外甲) | 1 | set | 15 | 静态版 parts.3mf / 电动版 powered.3mf |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 95 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 4 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/cad_source.py`](hardware/3d-models/cad_source.py)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/parts/N_boot.3mf`](hardware/3d-models/parts/N_boot.3mf)
- [`hardware/3d-models/parts/N_boot.step`](hardware/3d-models/parts/N_boot.step)
- [`hardware/3d-models/parts/N_boot.stl`](hardware/3d-models/parts/N_boot.stl)
- [`hardware/3d-models/parts/N_claw.3mf`](hardware/3d-models/parts/N_claw.3mf)
- [`hardware/3d-models/parts/N_claw.step`](hardware/3d-models/parts/N_claw.step)
- [`hardware/3d-models/parts/N_claw.stl`](hardware/3d-models/parts/N_claw.stl)
- [`hardware/3d-models/parts/N_dummy_drive.3mf`](hardware/3d-models/parts/N_dummy_drive.3mf)
- [`hardware/3d-models/parts/N_dummy_drive.step`](hardware/3d-models/parts/N_dummy_drive.step)
- [`hardware/3d-models/parts/N_dummy_drive.stl`](hardware/3d-models/parts/N_dummy_drive.stl)
- [`hardware/3d-models/parts/N_dummy_eye.3mf`](hardware/3d-models/parts/N_dummy_eye.3mf)
- [`hardware/3d-models/parts/N_dummy_eye.step`](hardware/3d-models/parts/N_dummy_eye.step)
- [`hardware/3d-models/parts/N_dummy_eye.stl`](hardware/3d-models/parts/N_dummy_eye.stl)
- [`hardware/3d-models/parts/N_gauntlet.3mf`](hardware/3d-models/parts/N_gauntlet.3mf)
- [`hardware/3d-models/parts/N_gauntlet.step`](hardware/3d-models/parts/N_gauntlet.step)
- … 以及其余 70 个零件/工程文件（请浏览 `hardware/` 目录）

## 预览图集 / Gallery

![FUSE-03.png](docs/images/FUSE-03.png)
![bays.png](docs/images/bays.png)
![modules.png](docs/images/modules.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
