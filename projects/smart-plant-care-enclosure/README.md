# #20 青芽 80 智能植物养护器壳体 / Sprout 80 Smart Plant Care Enclosure

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![Sprout 80 Smart Plant Care Enclosure](docs/images/overview.png)

## 项目简介 / Overview

- **中文**：100×100×120 mm 干湿分离智能花盆底座壳体：前仓放 ESP32-C3 + OLED，后仓为 200 mL 潜水泵水箱，附硅胶密封垫与视窗激光切割 DXF/SVG，0 几何错误。
- **English**：100×100×120 mm dry/wet partitioned smart planter base (ESP32-C3 + OLED front bay, 200 mL pump reservoir rear bay) with gasket DXF/SVG templates; 0 CAD errors.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥10 (壳体耗材) / 完整版待 Phase2 固件 |
| 当前状态 / Status | Phase 1 壳体完成 (CadQuery 干湿分仓 + 200mL 水箱 + 密封垫 DXF) |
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

- `hardware/` — 23 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 5 张高清渲染/图解图片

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

## 预览图集 / Gallery

![lower_base.png](docs/images/lower_base.png)
![overview.png](docs/images/overview.png)
![sheet.png](docs/images/sheet.png)
![tank_lid.png](docs/images/tank_lid.png)
![upper_cover.png](docs/images/upper_cover.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
