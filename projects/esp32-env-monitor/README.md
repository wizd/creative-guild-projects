# #16 ESP32 环境监测仪 / ESP32 Environmental Monitor

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![ESP32 Environmental Monitor](docs/images/pcb-top.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/envmon__3d_top.png" alt="PCB 3D PCBA 正面渲染（60×45mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（60×45mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/envmon__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（60×45mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（60×45mm · 2层）</sub> |
| <img src="docs/images/pcb-bottom.png" alt="PCB 2D 背面图（Pcb Bottom）" width="420" /><br/><code>2D 背面</code> <sub>PCB 2D 背面图（Pcb Bottom）</sub> | <img src="docs/images/pcb-top.png" alt="PCB 2D 正面 / 布局图（Pcb Top）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Top）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/dashboard-desktop-dark.png" alt="桌面端深色界面（Dashboard Desktop Dark）" width="420" /><br/><code>Desktop</code> <sub>桌面端深色界面（Dashboard Desktop Dark）</sub> | <img src="docs/images/dashboard-desktop-light.png" alt="桌面端浅色界面（Dashboard Desktop Light）" width="420" /><br/><code>Desktop</code> <sub>桌面端浅色界面（Dashboard Desktop Light）</sub> |
| <img src="docs/images/dashboard-mobile.png" alt="移动端界面预览（Dashboard Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Dashboard Mobile）</sub> | <img src="docs/images/dashboard.png" alt="软件与控制台界面（Dashboard）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Dashboard）</sub> |
| <img src="docs/images/oled-pages.png" alt="OLED 机身屏显界面（Oled Pages）" width="420" /><br/><code>OLED</code> <sub>OLED 机身屏显界面（Oled Pages）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：基于 ESP32-S3-MINI-1 的全能桌面环境监测仪（EnvMon v1.0）：板载 BME280 温湿度气压、BH1750 光照、PMS5003 PM2.5 接口与 OLED 显示，内置零依赖实时曲线 Web 仪表盘，通过 QEMU 28 项全链路实测。
- **English**：ESP32-S3-MINI-1 desktop environmental monitor (EnvMon v1.0) integrating BME280, BH1750, PMS5003 particulate header, OLED display, and zero-dependency real-time web dashboard with JLCPCB Gerber/BOM/CPL production files.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥85 (ESP32-S3 + BME280 + PMS5003 + BH1750 + OLED + PCB) |
| 当前状态 / Status | 完整交付 (ESP-IDF v5.5 固件 + KiCad 7 双层 PCB + 嘉立创 Gerber/BOM/CPL + 离线 Web 仪表盘) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| Comment | Designator | Footprint | LCSC Part # |
| --- | --- | --- | --- |
| CL21A106KAYNNNE | C1 | C_0805_2012Metric | C15850 |
| CL21A226MAQNNNE | C2,C4,C11 | C_0805_2012Metric | C45783 |
| CC0603KRX7R9BB104 | C3,C5,C7,C8,C9,C12,C16 | C_0603_1608Metric | C14663 |
| CL10A105KB8NNNC | C6,C10 | C_0603_1608Metric | C15849 |
| 0603B103K500NT | C13,C14,C15 | C_0603_1608Metric | C57112 |
| KT-0603G | D1 | LED_0603_1608Metric | C12624 |
| KT-0603R | D2 | LED_0603_1608Metric | C2286 |
| 1206L110THYR | F1 | Fuse_1206_3216Metric | C126818 |
| TYPE-C-31-M-12 | J1 | USB_C_Receptacle_HRO_TYPE-C-31-M-12 | C165948 |
| A1251WR-S-8P-LCP | J2 | CJT_A1251WR-S-8P_1x08_P1.25mm_Horizontal | C225117 |
| 0603WAF5101T5E | R1,R2 | R_0603_1608Metric | C23186 |
| 0603WAF1002T5E | R3,R4,R11,R12,R13 | R_0603_1608Metric | C25804 |
| 0603WAF4701T5E | R5,R6 | R_0603_1608Metric | C23162 |
| 0603WAF1001T5E | R7,R8,R9,R14,R15 | R_0603_1608Metric | C21190 |
| TS-1187A-B-A-B | SW1,SW2 | SW_Push_1P1T_XKB_TS-1187A | C318884 |
| ESP32-S3-MINI-1-N8 | U1 | ESP32-S3-MINI-1 | C2913206 |
| AMS1117-3.3 | U2 | SOT-223-3_TabPin2 | C6186 |
| BME280 | U3 | Bosch_LGA-8_2.5x2.5mm_P0.65mm_ClockwisePinNumbering | C92489 |
| USBLC6-2SC6 | U4 | SOT-23-6 | C7519 |
| BH1750FVI-TR | U5 | ROHM_WSOF6I_1.6x3.0mm_P0.5mm | C78960 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 22 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 75 个嵌入式固件源码与测试文件
- `software/` — 3 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 7 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/pcb/envmon.kicad_pcb`](hardware/pcb/envmon.kicad_pcb)
- [`hardware/pcb/envmon.kicad_sch`](hardware/pcb/envmon.kicad_sch)
- [`hardware/pcb/fab/envmon_gerber.zip`](hardware/pcb/fab/envmon_gerber.zip)
- [`hardware/pcb/fab/envmon_schematic.pdf`](hardware/pcb/fab/envmon_schematic.pdf)
- [`hardware/pcb/tools/gen_fab.py`](hardware/pcb/tools/gen_fab.py)
- [`hardware/pcb/tools/gen_pcb.py`](hardware/pcb/tools/gen_pcb.py)
- [`hardware/pcb/tools/gen_schematic.py`](hardware/pcb/tools/gen_schematic.py)
- [`hardware/pcb/tools/ksch.py`](hardware/pcb/tools/ksch.py)
- [`hardware/pcb/tools/sexpr.py`](hardware/pcb/tools/sexpr.py)

## 预览图集 / Gallery

![dashboard-desktop-dark.png](docs/images/dashboard-desktop-dark.png)
![dashboard-desktop-light.png](docs/images/dashboard-desktop-light.png)
![dashboard-mobile.png](docs/images/dashboard-mobile.png)
![dashboard.png](docs/images/dashboard.png)
![oled-pages.png](docs/images/oled-pages.png)
![pcb-bottom.png](docs/images/pcb-bottom.png)
![pcb-top.png](docs/images/pcb-top.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
