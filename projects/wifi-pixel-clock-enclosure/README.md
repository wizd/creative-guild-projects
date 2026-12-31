# #23 GUILD 16 WiFi 像素时钟壳体（16×16 LED 矩阵） / GUILD 16 WiFi Pixel Clock Enclosure (16×16 Matrix)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![GUILD 16 WiFi Pixel Clock Enclosure (16×16 Matrix)](docs/images/desktop.png)

## 项目简介 / Overview

- **中文**：180×180×30 mm 可拆式 16×16 WS2812B 像素时钟机身，含 256 孔独立防串光遮光框、扩散片夹持前框、44 条散热通风槽及可拔 10° 桌脚/壁挂双模式。
- **English**：180×180×30 mm modular case for 160×160 mm 16×16 WS2812B matrix with 256-cell light baffle grid, diffuser bezel, 44 ventilation slots, and detachable 10° desk feet / wall mount.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥20 (壳体耗材 ~416g) |
| 当前状态 / Status | Phase 1 壳体完成 (256 孔遮光栅格 + 5 盘 3MF + 桌脚/壁挂) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | qty | unit | est_cost_cny | notes |
| --- | --- | --- | --- | --- |
| PLA 耗材 (6 件含 256 孔遮光框与桌脚, ~416g) | 1 | set | 18.00 | 5 盘独立 3MF 已排版 |
| M3×20 塑料自攻螺钉 + 绝缘泡棉胶带 | 4 | pcs | 2.00 | 锁紧前后壳 |
| 16×16 WS2812B 矩阵板 + ESP32 + 5V/3A 电源 (另配) | 1 | kit | 65.00 | 固件需限流保护 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 32 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 5 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/cad_source.py`](hardware/3d-models/cad_source.py)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/parts/diffuser.step`](hardware/3d-models/parts/diffuser.step)
- [`hardware/3d-models/parts/diffuser.stl`](hardware/3d-models/parts/diffuser.stl)
- [`hardware/3d-models/parts/diffuser_frame.step`](hardware/3d-models/parts/diffuser_frame.step)
- [`hardware/3d-models/parts/diffuser_frame.stl`](hardware/3d-models/parts/diffuser_frame.stl)
- [`hardware/3d-models/parts/front_frame.step`](hardware/3d-models/parts/front_frame.step)
- [`hardware/3d-models/parts/front_frame.stl`](hardware/3d-models/parts/front_frame.stl)
- [`hardware/3d-models/parts/rear_shell.step`](hardware/3d-models/parts/rear_shell.step)
- [`hardware/3d-models/parts/rear_shell.stl`](hardware/3d-models/parts/rear_shell.stl)
- [`hardware/3d-models/parts/stand_left.3mf`](hardware/3d-models/parts/stand_left.3mf)
- [`hardware/3d-models/parts/stand_left.step`](hardware/3d-models/parts/stand_left.step)
- [`hardware/3d-models/parts/stand_left.stl`](hardware/3d-models/parts/stand_left.stl)
- [`hardware/3d-models/parts/stand_right.3mf`](hardware/3d-models/parts/stand_right.3mf)
- [`hardware/3d-models/parts/stand_right.step`](hardware/3d-models/parts/stand_right.step)
- [`hardware/3d-models/parts/stand_right.stl`](hardware/3d-models/parts/stand_right.stl)
- [`hardware/3d-models/plates/01_front_frame.3mf`](hardware/3d-models/plates/01_front_frame.3mf)
- … 以及其余 7 个零件/工程文件（请浏览 `hardware/` 目录）

## 预览图集 / Gallery

![desktop.png](docs/images/desktop.png)
![diffuser_frame.png](docs/images/diffuser_frame.png)
![exploded.png](docs/images/exploded.png)
![rear_shell.png](docs/images/rear_shell.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
