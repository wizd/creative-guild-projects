# #31 物联网鱼缸控制器 / IoT Smart Aquarium Controller

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![IoT Smart Aquarium Controller](docs/images/base.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/open.png" alt="内部结构透视与开盖视图" width="420" /><br/><code>内部结构</code> <sub>内部结构透视与开盖视图</sub> | <img src="docs/images/base.png" alt="局部细节与结构特写（Base）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Base）</sub> |
| <img src="docs/images/installed.png" alt="展开与使用形态（Installed）" width="420" /><br/><code>使用态</code> <sub>展开与使用形态（Installed）</sub> |   |


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/aquarium_controller__3d_top.png" alt="PCB 3D PCBA 正面渲染（80×60mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（80×60mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/aquarium_controller__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（80×60mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（80×60mm · 2层）</sub> |
| <img src="hardware/pcb/docs/enclosure_fit.svg" alt="PCB 2D 正面 / 布局图（Enclosure Fit）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Enclosure Fit）</sub> | <img src="hardware/pcb/docs/pcb_top_bottom.svg" alt="PCB 2D 背面图（Pcb Top Bottom）" width="420" /><br/><code>2D 背面</code> <sub>PCB 2D 背面图（Pcb Top Bottom）</sub> |
| <img src="hardware/pcb/docs/schematic_block.svg" alt="电路原理图（Schematic Block）" width="420" /><br/><code>原理图</code> <sub>电路原理图（Schematic Block）</sub> |   |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/phase2-enclosure_fit.png" alt="内部机构与装配配合图（Enclosure Fit）" width="420" /><br/><code>Step 01</code> <sub>内部机构与装配配合图（Enclosure Fit）</sub> | <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 02</code> <sub>多视角与结构工程表（Sheet）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/phase2-dashboard_alarm_dark.png" alt="告警与异常状态界面（Dashboard Alarm Dark）" width="420" /><br/><code>Desktop</code> <sub>告警与异常状态界面（Dashboard Alarm Dark）</sub> | <img src="docs/images/phase2-dashboard_desktop.png" alt="软件与控制台界面（Dashboard Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Dashboard Desktop）</sub> |
| <img src="docs/images/phase2-dashboard_mobile.png" alt="移动端界面预览（Dashboard Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Dashboard Mobile）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：全栈物联网鱼缸智能控制器：130×90×40 mm IP65 透明整盖 O 型圈密封壳体，精准适配 80×60 mm KiCad 8 双层控制板（DS18B20 水温、pH 探头、定时光照与加热/过滤继电器保护），附 ESP-IDF 5.x 固件与嘉立创生产包。
- **English**：Full-stack IoT smart aquarium controller integrating a 130×90×40 mm IP65 gasketed enclosure with an 80×60 mm KiCad 8 2-layer PCB (DS18B20 temp, pH sensing, heater/light/filter control), ESP-IDF 5.x firmware, and JLCPCB Gerber/BOM/CPL.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥110 (IP65 密封壳体 ¥12 + 双层控制器 PCB/元器件 ¥55 + 探头与继电器) |
| 当前状态 / Status | 完整交付 (IP65 防水壳体 + ESP-IDF 5.x 固件 + KiCad 8 双层 PCB + 嘉立创 Gerber/BOM/CPL) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | qty | unit | est_cost_cny | notes |
| --- | --- | --- | --- | --- |
| PETG 底壳 (~137g) + PC/亚克力透明盖 (~55g) | 1 | set | 11.96 | 亦附 lid.dxf 供激光切割 |
| Ø2.5 mm O 型密封圈 + 6×PG7 接头 + 吸盘/螺钉 (另配) | 1 | set | 15.00 | 实装建议成品无接头密封圈 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 45 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 56 个嵌入式固件源码与测试文件
- `software/` — 2 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程报告](docs/firmware-pcb-guide.md) 及 8 张高清渲染/图解图片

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
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![base.png](docs/images/base.png)
![installed.png](docs/images/installed.png)
![open.png](docs/images/open.png)
![phase2-dashboard_alarm_dark.png](docs/images/phase2-dashboard_alarm_dark.png)
![phase2-dashboard_desktop.png](docs/images/phase2-dashboard_desktop.png)
![phase2-dashboard_mobile.png](docs/images/phase2-dashboard_mobile.png)
![phase2-enclosure_fit.png](docs/images/phase2-enclosure_fit.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
