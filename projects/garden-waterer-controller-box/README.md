# #28 GROW 02 远程花园浇水器 / GROW 02 Remote 4-Zone Smart Garden Irrigator

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![GROW 02 Remote 4-Zone Smart Garden Irrigator](docs/images/base.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/hero.png" alt="整机外观主视觉渲染" width="420" /><br/><code>主视图</code> <sub>整机外观主视觉渲染</sub> | <img src="docs/images/base.png" alt="局部细节与结构特写（Base）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Base）</sub> |
| <img src="docs/images/din_clip.png" alt="3D 模型与成品视图（Din Clip）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Din Clip）</sub> | <img src="docs/images/tray.png" alt="3D 模型与成品视图（Tray）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Tray）</sub> |


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/kicad/preview_grow02_controller.svg" alt="PCB 2D 正面 / 布局图（Preview Grow02 Controller）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Preview Grow02 Controller）</sub> | <img src="hardware/pcb/kicad/preview_sheet_mcu_power.svg" alt="PCB 2D 正面 / 布局图（Preview Sheet Mcu Power）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Preview Sheet Mcu Power）</sub> |
| <img src="hardware/pcb/kicad/preview_sheet_valve_driver.svg" alt="PCB 2D 正面 / 布局图（Preview Sheet Valve Driver）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Preview Sheet Valve Driver）</sub> |   |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/plan.png" alt="内部机构与装配配合图（Plan）" width="420" /><br/><code>Step 01</code> <sub>内部机构与装配配合图（Plan）</sub> | <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 02</code> <sub>多视角与结构工程表（Sheet）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="docs/images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：GROW 02 远程多路花园自动浇水系统：120×80×50 mm IP54 DIN 导轨透明盖防水控制盒，搭配 ESP-IDF 智能灌溉策略/土壤湿度联动/历史日志固件、双板 KiCad 8 分层原理图（MCU 电源 + 阀门驱动）及离线 Web 控制页。
- **English**：GROW 02 remote smart garden irrigation controller uniting an IP54 DIN-rail 3D-printed enclosure with ESP-IDF multi-zone soil-moisture irrigation firmware, hierarchical KiCad 8 schematics, and embedded web dashboard.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 联网服务 / Online Service (`online-service`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥120 (IP54 DIN 导轨盒 ¥10 + ESP32 + 电磁阀驱动 + 土壤湿度传感器) |
| 当前状态 / Status | 完整交付 (IP54 DIN 导轨壳体 + ESP-IDF 多路灌溉固件 + KiCad 8 分层原理图 + Web 面板) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | qty | unit | est_cost_cny | notes |
| --- | --- | --- | --- | --- |
| PETG 耗材 (底壳/观察盖/TH35 导轨夹, ~174g) | 1 | set | 10.08 | 亦附 clear_lid.dxf 供 4mm 亚克力切割 |
| PG7 防水接头 ×3 + 密封圈 + 螺钉 (另配) | 1 | set | 12.00 | 12V DC / USB-C / 3×PG7 接口 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 32 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 41 个嵌入式固件源码与测试文件
- `software/` — 2 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程报告](docs/firmware-pcb-guide.md) 及 6 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/cad_source.py`](hardware/3d-models/cad_source.py)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/parts/base.3mf`](hardware/3d-models/parts/base.3mf)
- [`hardware/3d-models/parts/base.step`](hardware/3d-models/parts/base.step)
- [`hardware/3d-models/parts/base.stl`](hardware/3d-models/parts/base.stl)
- [`hardware/3d-models/parts/clear_lid.3mf`](hardware/3d-models/parts/clear_lid.3mf)
- [`hardware/3d-models/parts/clear_lid.dxf`](hardware/3d-models/parts/clear_lid.dxf)
- [`hardware/3d-models/parts/clear_lid.step`](hardware/3d-models/parts/clear_lid.step)
- [`hardware/3d-models/parts/clear_lid.stl`](hardware/3d-models/parts/clear_lid.stl)
- [`hardware/3d-models/parts/din_clip.3mf`](hardware/3d-models/parts/din_clip.3mf)
- [`hardware/3d-models/parts/din_clip.step`](hardware/3d-models/parts/din_clip.step)
- [`hardware/3d-models/parts/din_clip.stl`](hardware/3d-models/parts/din_clip.stl)
- [`hardware/3d-models/src/export_local.py`](hardware/3d-models/src/export_local.py)
- [`hardware/3d-models/src/package.py`](hardware/3d-models/src/package.py)
- [`hardware/3d-models/src/verify.py`](hardware/3d-models/src/verify.py)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![base.png](docs/images/base.png)
![din_clip.png](docs/images/din_clip.png)
![hero.png](docs/images/hero.png)
![plan.png](docs/images/plan.png)
![sheet.png](docs/images/sheet.png)
![tray.png](docs/images/tray.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
