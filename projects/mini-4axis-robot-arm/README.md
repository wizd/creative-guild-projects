# #04 K04 迷你四轴桌面机械臂 / K04 Mini 4-Axis Desktop Robot Arm

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![K04 Mini 4-Axis Desktop Robot Arm](docs/images/01_reach.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/01_reach.png" alt="3D 模型与成品视图（Reach）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Reach）</sub> | <img src="docs/images/02_clamp.png" alt="局部细节与结构特写（Clamp）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Clamp）</sub> |


### 组装与结构图解

![工程质检与多视图总览（Qa Sheet）](docs/images/qa_sheet.png)

*工程质检与多视图总览（Qa Sheet）*
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：180 mm 标称臂展、底盘外径 124 mm 的四轴桌面开源机械臂，4 只 SG90 舵机驱动回转/肩/肘/腕滚转，附 21 件水密 STL 与完整零件清单。
- **English**：4-axis desktop robotic arm (180 mm nominal reach, 124 mm base) driven by 4× SG90 micro servos, with 21 watertight printable STLs and Blender source.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 3D 打印 / 3D Print (`3d-print`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥29 (4×SG90 + M3 + PLA) |
| 当前状态 / Status | 完整交付 (21 件 STL + Blender 源码 + 清单) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | qty | unit | est_cost_cny | notes |
| --- | --- | --- | --- | --- |
| SG90 9g 微型舵机 / Micro Servo | 4 | pcs | 16 | 底座回转/肩/肘/腕四轴 |
| M3 螺丝组 / M3 Screw Kit (M3×12×4, M3×14×8, M3×16×8) | 1 | kit | 5 | 机身与夹爪紧固 |
| PLA 3D 打印耗材 / Filament (21 件) | 1 | set | 8 | 见 hardware/3d-models/STL/ |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 25 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 3 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/STL/P01_BallastPan.stl`](hardware/3d-models/STL/P01_BallastPan.stl)
- [`hardware/3d-models/STL/P02_BlueBelt.stl`](hardware/3d-models/STL/P02_BlueBelt.stl)
- [`hardware/3d-models/STL/P03_AzimuthDeck.stl`](hardware/3d-models/STL/P03_AzimuthDeck.stl)
- [`hardware/3d-models/STL/P04_ThrustRing.stl`](hardware/3d-models/STL/P04_ThrustRing.stl)
- [`hardware/3d-models/STL/P05_Turntable.stl`](hardware/3d-models/STL/P05_Turntable.stl)
- [`hardware/3d-models/STL/P06_ShoulderPod.stl`](hardware/3d-models/STL/P06_ShoulderPod.stl)
- [`hardware/3d-models/STL/P07_DriveBezel_J2.stl`](hardware/3d-models/STL/P07_DriveBezel_J2.stl)
- [`hardware/3d-models/STL/P08_DriveBezel_J3.stl`](hardware/3d-models/STL/P08_DriveBezel_J3.stl)
- [`hardware/3d-models/STL/P09_Idler_J2.stl`](hardware/3d-models/STL/P09_Idler_J2.stl)
- [`hardware/3d-models/STL/P10_Idler_J3.stl`](hardware/3d-models/STL/P10_Idler_J3.stl)
- [`hardware/3d-models/STL/P11_Link_Drive.stl`](hardware/3d-models/STL/P11_Link_Drive.stl)
- [`hardware/3d-models/STL/P12_Link_Free.stl`](hardware/3d-models/STL/P12_Link_Free.stl)
- [`hardware/3d-models/STL/P13_Standoff.stl`](hardware/3d-models/STL/P13_Standoff.stl)
- [`hardware/3d-models/STL/P14_Standoff.stl`](hardware/3d-models/STL/P14_Standoff.stl)
- [`hardware/3d-models/STL/P15_Forearm.stl`](hardware/3d-models/STL/P15_Forearm.stl)
- [`hardware/3d-models/STL/P16_RollCuff.stl`](hardware/3d-models/STL/P16_RollCuff.stl)
- [`hardware/3d-models/STL/P17_SlottedPalm.stl`](hardware/3d-models/STL/P17_SlottedPalm.stl)
- [`hardware/3d-models/STL/P18_Finger_A.stl`](hardware/3d-models/STL/P18_Finger_A.stl)
- … 以及其余 5 个零件/工程文件（请浏览 `hardware/` 目录）

## 预览图集 / Gallery

![01_reach.png](docs/images/01_reach.png)
![02_clamp.png](docs/images/02_clamp.png)
![qa_sheet.png](docs/images/qa_sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
