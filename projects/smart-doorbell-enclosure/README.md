# #27 ESP32-CAM 智能门铃壁挂壳体 / ESP32-CAM Smart Doorbell Wall-Mount Enclosure

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![ESP32-CAM Smart Doorbell Wall-Mount Enclosure](docs/images/finish.png)

## 项目简介 / Overview

- **中文**：90×60×30 mm 三件式壁挂智能门铃外壳（IPX3 设计目标），集成 OV2640 镜头窗、五道喇叭音孔、Ø30 mm 透光大按钮、隔离盲腔挂孔与底部向下 USB-C 口。
- **English**：90×60×30 mm 3-piece wall-mount doorbell case (IPX3 design target) for ESP32-CAM with OV2640 lens window, speaker grille, Ø30 mm illuminated button, and A4 gasket template.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★☆☆☆ (2/5) |
| 估算成本 / Est. Cost | ¥8 (壳体耗材 ~73g) |
| 当前状态 / Status | Phase 1 壳体完成 (三件式壁挂 + 透光按钮 + A4 密封纸样) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | qty | unit | est_cost_cny | notes |
| --- | --- | --- | --- | --- |
| PETG/ASA 耗材 (前壳/后壳/透光按钮盖, ~73g) | 1 | set | 8.01 | 0 错误 0 警告水密三件 |
| M3×18 沉头自攻螺钉 + 0.5mm 硅胶泡棉密封条 | 1 | set | 3.00 | 附 template.pdf 与 masks.svg |
| ESP32-CAM + 按钮微动 + 小喇叭 (另配) | 1 | kit | 40.00 | Phase 2 电子件 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 19 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 3 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/cad_source.py`](hardware/3d-models/cad_source.py)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/parts/button_cap.3mf`](hardware/3d-models/parts/button_cap.3mf)
- [`hardware/3d-models/parts/button_cap.step`](hardware/3d-models/parts/button_cap.step)
- [`hardware/3d-models/parts/button_cap.stl`](hardware/3d-models/parts/button_cap.stl)
- [`hardware/3d-models/parts/front_shell.3mf`](hardware/3d-models/parts/front_shell.3mf)
- [`hardware/3d-models/parts/front_shell.step`](hardware/3d-models/parts/front_shell.step)
- [`hardware/3d-models/parts/front_shell.stl`](hardware/3d-models/parts/front_shell.stl)
- [`hardware/3d-models/parts/rear_shell.3mf`](hardware/3d-models/parts/rear_shell.3mf)
- [`hardware/3d-models/parts/rear_shell.step`](hardware/3d-models/parts/rear_shell.step)
- [`hardware/3d-models/parts/rear_shell.stl`](hardware/3d-models/parts/rear_shell.stl)
- [`hardware/3d-models/src/check_fit.py`](hardware/3d-models/src/check_fit.py)
- [`hardware/3d-models/template.pdf`](hardware/3d-models/template.pdf)

## 预览图集 / Gallery

![finish.png](docs/images/finish.png)
![inside.png](docs/images/inside.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
