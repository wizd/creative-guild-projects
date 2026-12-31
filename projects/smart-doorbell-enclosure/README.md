# #27 ESP32-CAM 智能门铃 / ESP32-CAM Smart Video Doorbell

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![ESP32-CAM Smart Video Doorbell](docs/images/finish.png)

## 项目简介 / Overview

- **中文**：开源 ESP32-CAM 智能可视门铃：带遮雨檐与门铃按键的 3D 打印壁挂壳体，完整集成 ESP-IDF 5.x MJPEG 实时视频流、WebSocket 双向语音对讲、SD 卡抓拍、消息推送、KiCad 8 原理图及移动端 Web 面板。
- **English**：Open-source ESP32-CAM smart video doorbell combining a rain-shielded 3D-printed wall enclosure with ESP-IDF 5.x MJPEG live streaming, WebSocket two-way audio intercom, SD snapshots, KiCad 8 schematic, and responsive web panel.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 联网服务 / Online Service (`online-service`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥90 (防雨壁挂壳体 ¥8 + ESP32-CAM + 双向音频与通知系统) |
| 当前状态 / Status | 完整交付 (CadQuery 防雨壁挂壳体 + ESP-IDF 5.x 视频对讲固件 + KiCad 8 原理图 + Web 面板) |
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

- `hardware/` — 27 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 34 个嵌入式固件源码与测试文件
- `software/` — 10 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程报告](docs/firmware-pcb-guide.md) 及 3 张高清渲染/图解图片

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
- [`hardware/pcb/kicad/guild-doorbell.kicad_sch`](hardware/pcb/kicad/guild-doorbell.kicad_sch)
- [`hardware/pcb/scripts/generate_kicad_sch.py`](hardware/pcb/scripts/generate_kicad_sch.py)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![finish.png](docs/images/finish.png)
![inside.png](docs/images/inside.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
