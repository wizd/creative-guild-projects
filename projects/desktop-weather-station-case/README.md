# #01 Atmos 参数化桌面气象站外壳 / Atmos Parametric Desktop Weather Station Case

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![Atmos Parametric Desktop Weather Station Case](docs/images/exterior.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/exterior.png" alt="3D 模型与成品视图（Exterior）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Exterior）</sub> | <img src="docs/images/inside.png" alt="内部结构透视与开盖视图" width="420" /><br/><code>内部结构</code> <sub>内部结构透视与开盖视图</sub> |


### 组装与结构图解

![多视角与结构工程表（Sheet）](docs/images/sheet.png)

*多视角与结构工程表（Sheet）*
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：120×80×45 mm CadQuery 全参数化立式双壳，适配 ESP32-S3 + BME280 + BH1750 + 1.3寸 SH1106 OLED + 18650 电池仓，0 错误 0 警告、0 mm³ 干涉。
- **English**：120×80×45 mm parametric CadQuery two-piece enclosure for ESP32-S3, BME280, BH1750, 1.3" OLED, and 18650 battery; 0 CAD errors, 0 mm³ interference.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 3D 打印 / 3D Print (`3d-print`) |
| 难度 / Difficulty | ★★☆☆☆ (2/5) |
| 估算成本 / Est. Cost | ¥45 (整机参考) / ~¥5 (耗材) |
| 当前状态 / Status | 完整交付 (CAD + 3D 打印件 + A4 纸样) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | qty | unit | est_cost_cny | notes |
| --- | --- | --- | --- | --- |
| ESP32-S3-MINI-1 开发板 / DevKit | 1 | pcs | 15 | 主控板 / Main MCU board |
| BME280 温湿度气压传感器 / Temp-Humidity-Pressure Sensor | 1 | pcs | 8 | 顶部通风格栅下方 |
| BH1750 光照传感器 / Ambient Light Sensor | 1 | pcs | 5 | 顶部右侧采光孔 |
| 1.3" SH1106 OLED 显示屏 / Display (35×18mm) | 1 | pcs | 12 | 正面视窗 |
| PLA/PETG 3D 打印耗材 / Filament (~97g) | 1 | set | 5 | 前后壳一体打印 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 16 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 3 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/FIT-A4.pdf`](hardware/3d-models/FIT-A4.pdf)
- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/cad_source.py`](hardware/3d-models/cad_source.py)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/parts/weather_station_case_bottom.3mf`](hardware/3d-models/parts/weather_station_case_bottom.3mf)
- [`hardware/3d-models/parts/weather_station_case_bottom.step`](hardware/3d-models/parts/weather_station_case_bottom.step)
- [`hardware/3d-models/parts/weather_station_case_bottom.stl`](hardware/3d-models/parts/weather_station_case_bottom.stl)
- [`hardware/3d-models/parts/weather_station_case_top.3mf`](hardware/3d-models/parts/weather_station_case_top.3mf)
- [`hardware/3d-models/parts/weather_station_case_top.step`](hardware/3d-models/parts/weather_station_case_top.step)
- [`hardware/3d-models/parts/weather_station_case_top.stl`](hardware/3d-models/parts/weather_station_case_top.stl)

## 预览图集 / Gallery

![exterior.png](docs/images/exterior.png)
![inside.png](docs/images/inside.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
