# #20 青芽 80 智能植物养护器 / Sprout 80 Smart Plant Watering & Care Station

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![Sprout 80 Smart Plant Watering & Care Station](docs/images/overview.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/overview.png" alt="3D 模型与成品视图（Overview）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Overview）</sub> | <img src="docs/images/lower_base.png" alt="局部细节与结构特写（Lower Base）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Lower Base）</sub> |
| <img src="docs/images/tank_lid.png" alt="3D 模型与成品视图（Tank Lid）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Tank Lid）</sub> | <img src="docs/images/upper_cover.png" alt="3D 模型与成品视图（Upper Cover）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Upper Cover）</sub> |


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/sprout80_esp32c3__3d_top.png" alt="PCB 3D PCBA 正面渲染（76.2×55.88mm · 1层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（76.2×55.88mm · 1层）</sub> | <img src="hardware/pcb/renders_3d/sprout80_esp32c3__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（76.2×55.88mm · 1层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（76.2×55.88mm · 1层）</sub> |
| <img src="hardware/pcb/schematic/preview/pcb_single_layer.svg" alt="电路原理图（Pcb Single Layer）" width="420" /><br/><code>原理图</code> <sub>电路原理图（Pcb Single Layer）</sub> | <img src="hardware/pcb/schematic/preview/schematic.svg" alt="电路原理图（Schematic）" width="420" /><br/><code>原理图</code> <sub>电路原理图（Schematic）</sub> |


### 组装与结构图解

![多视角与结构工程表（Sheet）](docs/images/sheet.png)

*多视角与结构工程表（Sheet）*


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="docs/images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：100×100×120 mm 干湿分离智能花盆养护站：上盖盆托 + 200 mL 潜水泵水箱 + 硅胶密封垫 DXF，集成 ESP32-C3 自动浇水固件（89/89 单元测试通过）、KiCad 7 单层洞洞板电路与 mDNS 内置 Web 监控台。
- **English**：Complete dry/wet partitioned smart plant care station (100×100×120 mm, 200 mL reservoir) combining CadQuery 3D-printed enclosure, gasket DXF, ESP32-C3 auto-watering firmware, KiCad 7 schematic/PCB, and embedded web dashboard.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥50 (3D 打印壳体 ¥10 + ESP32-C3/OLED/泵与传感器约 ¥40) |
| 当前状态 / Status | 完整交付 (CadQuery 干湿分仓壳体 + ESP32-C3 固件 + KiCad 7 电路 + 内置 Web 配置台) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | qty | unit | est_cost_cny | notes |
| --- | --- | --- | --- | --- |
| PLA/PETG 3D 打印耗材 (~250g, 3 件) | 1 | set | 10.00 | 上盖盆托、干湿下座、水箱内盖 |
| M3×12 塑料自攻螺钉 + 密封垫圈 | 6 | pcs | 2.00 | 锁紧壳体 |
| 硅胶密封垫片 / Silicone Gasket (附 DXF) | 1 | pcs | 3.00 | templates/gasket.dxf |
| ESP32-C3 + OLED + 微型潜水泵 (Phase 2 电子件) | 1 | kit | 35.00 | 另配电子套件 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 33 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 24 个嵌入式固件源码与测试文件
- `software/` — 4 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程报告](docs/firmware-pcb-guide.md) 及 5 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/cad_source.py`](hardware/3d-models/cad_source.py)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/parts/lower_base.3mf`](hardware/3d-models/parts/lower_base.3mf)
- [`hardware/3d-models/parts/lower_base.step`](hardware/3d-models/parts/lower_base.step)
- [`hardware/3d-models/parts/lower_base.stl`](hardware/3d-models/parts/lower_base.stl)
- [`hardware/3d-models/parts/tank_lid.3mf`](hardware/3d-models/parts/tank_lid.3mf)
- [`hardware/3d-models/parts/tank_lid.step`](hardware/3d-models/parts/tank_lid.step)
- [`hardware/3d-models/parts/tank_lid.stl`](hardware/3d-models/parts/tank_lid.stl)
- [`hardware/3d-models/parts/upper_cover.3mf`](hardware/3d-models/parts/upper_cover.3mf)
- [`hardware/3d-models/parts/upper_cover.step`](hardware/3d-models/parts/upper_cover.step)
- [`hardware/3d-models/parts/upper_cover.stl`](hardware/3d-models/parts/upper_cover.stl)
- [`hardware/3d-models/src/pack.py`](hardware/3d-models/src/pack.py)
- [`hardware/3d-models/src/validate.py`](hardware/3d-models/src/validate.py)
- [`hardware/3d-models/templates/gasket.dxf`](hardware/3d-models/templates/gasket.dxf)
- [`hardware/3d-models/templates/windows.dxf`](hardware/3d-models/templates/windows.dxf)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![lower_base.png](docs/images/lower_base.png)
![overview.png](docs/images/overview.png)
![sheet.png](docs/images/sheet.png)
![tank_lid.png](docs/images/tank_lid.png)
![upper_cover.png](docs/images/upper_cover.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
