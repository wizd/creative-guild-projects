# #26 小爪 宠物自动喂食器 / GuildFeeder Smart Automatic Pet Feeder

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![GuildFeeder Smart Automatic Pet Feeder](docs/images/cover.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/cover.png" alt="3D 模型与成品视图（Cover）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Cover）</sub> | <img src="docs/images/details.png" alt="局部细节与结构特写（Details）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Details）</sub> |
| <img src="docs/images/gate.png" alt="3D 模型与成品视图（Gate）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Gate）</sub> |   |


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

![电路原理图（Guild Feeder Schematic）](hardware/pcb/kicad/guild_feeder_schematic.svg)

*电路原理图（Guild Feeder Schematic）*


### 组装与结构图解

![多视角与结构工程表（Sheet）](docs/images/sheet.png)

*多视角与结构工程表（Sheet）*


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="docs/images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：小爪 500 mL 联网智能宠物自动喂食器：防卡粮斜坡粮仓与舵机闸门 3D 打印结构，配合 ESP-IDF 5.x 定时喂食/红外落粮防堵检测/NVS 日志固件、嵌入式 Web 控制面板及 KiCad 8 原理图与 Node.js 模拟器。
- **English**：GuildFeeder 500 mL connected automatic pet feeder pairing a jam-resistant 3D-printed hopper and servo gate with ESP-IDF 5.x scheduled feeding & IR drop-detection firmware, web console, KiCad 8 schematic, and Node.js simulator.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 联网服务 / Online Service (`online-service`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥80 (500 mL 3D 打印粮仓壳体 ¥15 + ESP32 + 舵机 + 红外落粮检测) |
| 当前状态 / Status | 完整交付 (CadQuery 500mL 粮仓壳体 + ESP-IDF 5.x 固件 + KiCad 8 原理图 + Web 调度台) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | qty | unit | est_cost_cny | notes |
| --- | --- | --- | --- | --- |
| PETG 耗材 (7 件壳体与料斗机械件, ~376g) | 1 | set | 15.02 | 分 3 盘 A1 热床 3MF；接触粮食请配合规内衬 |
| SG90 舵机 + ESP32 开发板 + Ø90mm 浅碗 (另配) | 1 | kit | 35.00 | Phase 2 电子与碗具 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 42 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 53 个嵌入式固件源码与测试文件
- `software/` — 5 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程报告](docs/firmware-pcb-guide.md) 及 4 张高清渲染/图解图片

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
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![cover.png](docs/images/cover.png)
![details.png](docs/images/details.png)
![gate.png](docs/images/gate.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
