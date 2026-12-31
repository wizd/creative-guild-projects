# #21 菌光 Myco 桌面空气质量指示灯壳体 / Myco Desktop Air Quality Lamp Enclosure

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![Myco Desktop Air Quality Lamp Enclosure](docs/images/product.png)

## 项目简介 / Overview

- **中文**：高 120 mm、直径 106 mm 的三件式蘑菇空气质量灯壳体，0.60 mm 均光半透明 PETG 灯罩 + 前置采样风道格栅，适配 ESP32-C3 SuperMini 与 12 颗灯环。
- **English**：120 mm tall mushroom air-quality lamp enclosure with 0.60 mm translucent PETG diffuser shade, front sensor intake vents, and internal deck for ESP32-C3 SuperMini + 12-LED ring.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★☆☆☆ (2/5) |
| 估算成本 / Est. Cost | ¥8 (壳体耗材+五金) |
| 当前状态 / Status | Phase 1 壳体完成 (0.6mm 半透明 PETG 蘑菇罩 + 底座) |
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
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 5 张高清渲染/图解图片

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

## 预览图集 / Gallery

![base.png](docs/images/base.png)
![deck.png](docs/images/deck.png)
![exploded.png](docs/images/exploded.png)
![product.png](docs/images/product.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
