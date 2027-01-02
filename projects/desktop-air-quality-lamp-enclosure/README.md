# #21 菌光 Myco 桌面空气质量灯 / Myco Desktop Air Quality Ambient Lamp

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![Myco Desktop Air Quality Ambient Lamp](docs/images/base.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/product.png" alt="3D 模型与成品视图（Product）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Product）</sub> | <img src="docs/images/base.png" alt="局部细节与结构特写（Base）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Base）</sub> |
| <img src="docs/images/deck.png" alt="3D 模型与成品视图（Deck）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Deck）</sub> |   |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/exploded.png" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="docs/images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：菌光 Myco 桌面空气质量氛围灯：参数化 3D 打印柔光蘑菇灯罩与风道底座，配合 ESP32-C3 固件实时采集 PMS5003 PM2.5 数据、12 颗 WS2812B 呼吸渐变色温映射，支持 MQTT/Home Assistant 与零依赖 Web 仪表盘。
- **English**：Myco desktop air-quality ambient lamp pairing a parametric 3D-printed diffuser enclosure with ESP32-C3 firmware, PMS5003 PM2.5 sensing, 12× WS2812B AQI color feedback, MQTT/Home Assistant discovery, and embedded web dashboard.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥85 (3D 打印柔光灯罩 ¥8 + ESP32-C3 + PMS5003 + WS2812B 灯环) |
| 当前状态 / Status | 完整交付 (CadQuery 柔光蘑菇灯壳体 + ESP32-C3 固件 + MQTT/HA + 内置 Web 仪表盘) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | qty | unit | est_cost_cny | notes |
| --- | --- | --- | --- | --- |
| PLA 底座与灯盘 (~68g) + 半透明 PETG 灯罩 (~20g) | 1 | set | 6.60 | 主壳、灯盘、0.6mm 均光罩 |
| 小五金与硅胶防滑脚垫 / Fasteners & Feet | 1 | set | 1.32 | 含底面 4 处硅胶脚窝 |
| ESP32-C3 SuperMini + 12 LED 灯环 + 空气传感器 (另配) | 1 | kit | 40.00 | Phase 2 电子件 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 21 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 22 个嵌入式固件源码与测试文件
- `software/` — 7 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程报告](docs/firmware-pcb-guide.md) 及 5 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/base_set.3mf`](hardware/3d-models/base_set.3mf)
- [`hardware/3d-models/cad_source.py`](hardware/3d-models/cad_source.py)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/parts/base.3mf`](hardware/3d-models/parts/base.3mf)
- [`hardware/3d-models/parts/base.step`](hardware/3d-models/parts/base.step)
- [`hardware/3d-models/parts/base.stl`](hardware/3d-models/parts/base.stl)
- [`hardware/3d-models/parts/deck.3mf`](hardware/3d-models/parts/deck.3mf)
- [`hardware/3d-models/parts/deck.step`](hardware/3d-models/parts/deck.step)
- [`hardware/3d-models/parts/deck.stl`](hardware/3d-models/parts/deck.stl)
- [`hardware/3d-models/parts/shade.3mf`](hardware/3d-models/parts/shade.3mf)
- [`hardware/3d-models/parts/shade.step`](hardware/3d-models/parts/shade.step)
- [`hardware/3d-models/parts/shade.stl`](hardware/3d-models/parts/shade.stl)
- [`hardware/3d-models/src/check_fit.py`](hardware/3d-models/src/check_fit.py)
- [`hardware/3d-models/src/print_pack.py`](hardware/3d-models/src/print_pack.py)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![base.png](docs/images/base.png)
![deck.png](docs/images/deck.png)
![exploded.png](docs/images/exploded.png)
![product.png](docs/images/product.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
