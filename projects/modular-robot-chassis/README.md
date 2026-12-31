# #32 R150 模块化机器人底盘 / R150 Modular Dual-Layer Robot Chassis & Controller

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![R150 Modular Dual-Layer Robot Chassis & Controller](docs/images/R150.png)

## 项目简介 / Overview

- **中文**：R150 模块化双层差速机器人完整开发平台：Ø150 mm M3 孔阵双层 3D 打印底盘 + 88×68 mm KiCad 8 双层电机驱动与传感器扩展板（双路编码器 PID、超声波避障、红外巡线、18650 供电）+ ESP-IDF 5.x Web 遥控固件。
- **English**：R150 modular Ø150 mm dual-deck differential robot platform combining CadQuery 3D-printed chassis parts, an 88×68 mm KiCad 8 motor/sensor controller PCB (JLCPCB Gerbers), and ESP-IDF 5.x PID + web-joystick firmware.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥145 (Ø150mm 双层底盘 ¥35 + ESP32 电机驱动板与 N20 编码器电机套件) |
| 当前状态 / Status | 完整交付 (CadQuery Ø150mm 双层底盘 + ESP-IDF PID/遥控固件 + KiCad 8 电机板 + Gerber) |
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

- `hardware/` — 73 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 45 个嵌入式固件源码与测试文件
- `software/` — 2 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程报告](docs/firmware-pcb-guide.md) 及 8 张高清渲染/图解图片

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
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![R150.png](docs/images/R150.png)
![interior.png](docs/images/interior.png)
![phase2-pcb_layout.png](docs/images/phase2-pcb_layout.png)
![phase2-r150_fit_overlay.png](docs/images/phase2-r150_fit_overlay.png)
![phase2-schematic_overview.png](docs/images/phase2-schematic_overview.png)
![phase2-web_panel_desktop.png](docs/images/phase2-web_panel_desktop.png)
![sheet.png](docs/images/sheet.png)
![underbody.png](docs/images/underbody.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
