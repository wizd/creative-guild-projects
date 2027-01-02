# #23 GUILD 16 WiFi 像素时钟 / GUILD 16 WiFi 16x16 Pixel Clock

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![GUILD 16 WiFi 16x16 Pixel Clock](docs/images/desktop.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/rear_shell.png" alt="背面与接口视图" width="420" /><br/><code>背面</code> <sub>背面与接口视图</sub> | <img src="docs/images/diffuser_frame.png" alt="3D 模型与成品视图（Diffuser Frame）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Diffuser Frame）</sub> |


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

![电路原理图（Schematic Preview）](hardware/pcb/kicad/schematic_preview.svg)

*电路原理图（Schematic Preview）*


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/exploded.png" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet）</sub> |


### 软件与控制台界面

![软件与控制台界面（Desktop）](docs/images/desktop.png)

*软件与控制台界面（Desktop）*
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：GUILD 16 16×16 全彩像素时钟：CadQuery 精密防串光蜂巢格栅与柔光面板壳体，集成 ESP-IDF 5.x NTP 校时与动画引擎固件、离线 Web 控制面板、OTA 升级及 KiCad 8 控制器原理图与 LCSC BOM。
- **English**：GUILD 16 WiFi 16×16 RGB pixel clock uniting a 3D-printed anti-bleed honeycomb louver enclosure with ESP-IDF 5.x NTP/animation firmware, offline web control panel, OTA updates, and KiCad 8 controller schematic + LCSC BOM.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥115 (3D 打印蜂巢格栅壳体 ¥20 + 16×16 WS2812 矩阵 + ESP32 控制器) |
| 当前状态 / Status | 完整交付 (CadQuery 蜂巢防串光壳体 + ESP-IDF 5.x 固件 + KiCad 8 原理图 + Web 面板) |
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

- `hardware/` — 38 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 40 个嵌入式固件源码与测试文件
- `software/` — 3 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程报告](docs/firmware-pcb-guide.md) 及 5 张高清渲染/图解图片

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
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![desktop.png](docs/images/desktop.png)
![diffuser_frame.png](docs/images/diffuser_frame.png)
![exploded.png](docs/images/exploded.png)
![rear_shell.png](docs/images/rear_shell.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
