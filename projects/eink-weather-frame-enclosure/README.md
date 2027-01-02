# #22 晨光 296 电子墨水天气屏 / Daybreak 296 E-Ink Weather Display Frame

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![Daybreak 296 E-Ink Weather Display Frame](docs/images/desktop.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/rear.png" alt="背面与接口视图" width="420" /><br/><code>背面</code> <sub>背面与接口视图</sub> | <img src="docs/images/layout.png" alt="3D 模型与成品视图（Layout）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Layout）</sub> |
| <img src="docs/images/phase2-04_weather_offline_cache.png" alt="3D 模型与成品视图（Weather Offline Cache）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Weather Offline Cache）</sub> |   |


### 组装与结构图解

![多视角与结构工程表（Sheet）](docs/images/sheet.png)

*多视角与结构工程表（Sheet）*


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/desktop.png" alt="软件与控制台界面（Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Desktop）</sub> | <img src="docs/images/phase2-01_weather_zh_shanghai.png" alt="硬件屏显界面实测（Weather Zh Shanghai）" width="420" /><br/><code>Hardware</code> <sub>硬件屏显界面实测（Weather Zh Shanghai）</sub> |
| <img src="docs/images/phase2-02_weather_zh_low_batt.png" alt="硬件屏显界面实测（Weather Zh Low Batt）" width="420" /><br/><code>Hardware</code> <sub>硬件屏显界面实测（Weather Zh Low Batt）</sub> | <img src="docs/images/phase2-03_weather_en_owm.png" alt="硬件屏显界面实测（Weather En Owm）" width="420" /><br/><code>Hardware</code> <sub>硬件屏显界面实测（Weather En Owm）</sub> |
| <img src="docs/images/raw-panel_renders_sheet.png" alt="软件与控制台界面（Raw Panel Renders Sheet）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Raw Panel Renders Sheet）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：晨光 296 超低功耗桌面电子墨水天气相框：适配 2.9 寸 296×128 黑白红三色墨水屏的参数化立式相框，内置 ESP32-C3 深度休眠固件、自研中英文像素字库、三色天气像素图标与 Captive Portal 配网页面。
- **English**：Daybreak 296 ultra-low-power 2.9" tri-color e-paper weather frame combining a parametric 3D-printed desk frame with ESP32-C3 deep-sleep firmware, bilingual pixel fonts, custom tri-color weather icons, and captive-portal setup.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥95 (3D 打印相框 ¥5 + 2.9寸三色墨水屏 + ESP32-C3 + 锂电) |
| 当前状态 / Status | 完整交付 (CadQuery 桌立相框壳体 + ESP32-C3 固件 + 中英像素字库 + 三色天气图标) |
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
- `firmware/` — 32 个嵌入式固件源码与测试文件
- `software/` — 46 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程报告](docs/firmware-pcb-guide.md) 及 9 张高清渲染/图解图片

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
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![desktop.png](docs/images/desktop.png)
![layout.png](docs/images/layout.png)
![phase2-01_weather_zh_shanghai.png](docs/images/phase2-01_weather_zh_shanghai.png)
![phase2-02_weather_zh_low_batt.png](docs/images/phase2-02_weather_zh_low_batt.png)
![phase2-03_weather_en_owm.png](docs/images/phase2-03_weather_en_owm.png)
![phase2-04_weather_offline_cache.png](docs/images/phase2-04_weather_offline_cache.png)
![raw-panel_renders_sheet.png](docs/images/raw-panel_renders_sheet.png)
![rear.png](docs/images/rear.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
