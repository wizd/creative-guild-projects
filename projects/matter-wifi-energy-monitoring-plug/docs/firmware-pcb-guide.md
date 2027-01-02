# SmartPlug Meter · 04

**自托管多路 DC / USB-PD 电量计量智能排插（结构设计 机械壳体 + 硬件与固件 硬件/固件/自托管能耗平台）**  
**SmartPlug Meter: Self-Hosted Multi-Channel USB-PD/DC Energy Monitoring Smart Strip (Full-Stack Open Hardware & Software)**

Creative Guild · Batch 3 · #89 · `matter-wifi-energy-monitoring-plug` · `online-service` · [MIT License](LICENSE)

![SmartPlug Meter 04](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/smartplug_meter__3d_top.png" alt="PCB 3D PCBA 正面渲染（144×46mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（144×46mm · 4层）</sub> | <img src="../hardware/pcb/renders_3d/smartplug_meter__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（144×46mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（144×46mm · 4层）</sub> |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/dashboard-desktop-dark.png" alt="桌面端深色界面（Dashboard Desktop Dark）" width="420" /><br/><code>Desktop</code> <sub>桌面端深色界面（Dashboard Desktop Dark）</sub> | <img src="images/dashboard-desktop-light.png" alt="桌面端浅色界面（Dashboard Desktop Light）" width="420" /><br/><code>Desktop</code> <sub>桌面端浅色界面（Dashboard Desktop Light）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 1. 设计灵感与核心亮点

受 Amazon / Walmart 热销智能计量插座（如 TP-Link Kasa / Tapo Energy Monitoring Plugs）的使用场景启发，**SmartPlug Meter · 04** 是 **100% 独立原创 MIT 开源**的桌面低压直流 / USB-PD 四路独立计量排插与自托管能耗平台：

- **4 路独立计量与物理同轴控制**：左侧 0.96 英寸 OLED 实时显示总功耗，右侧 4 枚带双色导光圈的浮动按键与正面 `PD 01`、`PD 02`（USB-C PD）、`DC 03`、`DC 04`（5.5×2.1 mm）输出口一一对齐。
- **KiCad 8/9 4 层电源硬件（100% 对齐 结构设计 `144×46 mm` 机械契约）**：
  - `ESP32-C3-MINI-1` 主控 + 2 颗 `INA3221`（I2C `0x40`/`0x41`，覆盖 4 路输出 + 总输入 + 3.3V 轨）+ `10 mΩ 1% 2512` 开尔文分流采样；
  - 4 路**背靠背低内阻 N-MOSFET（`BSC032N04LS` 3.2 mΩ）** 高边开关 + `LM5069` 独立软启动与过流瞬断保护；
  - `DC_IN`（5.5×2.5）与 `PD_IN`（USB-C + `CH224K`）双路采用 `LM74700-Q1` 理想二极管硬件互锁、防反接与 6A 熔断/TVS 保护；
  - 附完整 4 层 RS-274X Gerber、Excellon 钻孔、嘉立创 SMT `BOM/CPL` 生产包及自动 ERC/DRC/机械对齐校验脚本（0 错误）。
- **ESP-IDF C/C++ 嵌入式固件（`firmware/esp32c3-smartplug/`）**：
  - 100 Hz 梯形积分高精度电量统计（Wh / 日清零 / 峰值追踪）；
  - **硬件+软件过流瞬断保护（OCP 锁定）**、SELV 过欠压保护（4.5–25.5V）、NTC 过温关断；
  - **待机自动断电节能**：功率 `< 0.5 W` 持续 10 分钟（600 s）自动切断输出并记录事件，有负载波动自动复位计时；
  - **离线本地定时计划表**：基于片上 RTC/SNTP，断网也能准时执行周一至周日分时段通断；
  - **MQTT / Home Assistant 自动发现**（21 个自动发现实体）与本地 REST API；核心引擎已通过原生 C++17 `ctest` 单元测试。
- **自托管全栈能耗看板与规则引擎（`software/smartplug-server/`）**：
  - **Node.js 22 + TypeScript + SQLite（WAL）+ Docker Compose**，零外部运行依赖，开箱即用；
  - 4 通道实时开关与功率/电压/电流卡片（1 Hz SSE 实时推送）、**分时电价（TOU 峰/平/谷）电费估算**、**日（24h）/ 周（7d）/ 月（30d）堆叠柱状能耗报表**（支持图表/数据表切换、CVD 色盲安全明暗双主题与中英切换）；
  - 内置 4 台桌面设备（工作站笔记本、4K 便携屏、软路由/NAS、待机台灯）实时演示模拟器，支持 Cron 定时规则 CRUD、功率阈值告警与自动断电规则。

### 2. 核心参数规格

| 项目 | 规格 |
|---|---|
| 机械外形 | 156 × 58 × 32 mm（4° 倾角），PCB 尺寸 144.0 × 46.0 × 1.6 mm（4 层 FR4） |
| 供电边界（严格 SELV） | 外部隔离 5–24 V DC（5.5×2.5 中心正，目标上限 5 A）或合规协商 USB-C PD 受电，**严禁接入市电** |
| 输出通道 | OUT1/OUT2：USB-C PD 3.0（SW3518S 独立调压）；OUT3/OUT4：DC 5.5×2.1 mm 开关直通 |
| 计量与开关 | 双 INA3221（10 mΩ 1% 采样）+ 4 组背靠背 3.2 mΩ N-MOSFET + LM5069 OCP/软启动 |
| 整机散买成本（BOM） | 机械壳体约 ¥23.10 + 电子/PCB 物料约 ¥172.45，合计约 **¥195.55 CNY**（详见 [BOM.csv](BOM.csv)） |

### 3. 快速开始（硬件 / 固件 / 自托管服务）

#### A. 运行自托管能耗 Web 应用（含实时 4 设备演示数据）

```bash
cd software/smartplug-server
# 方式 1：本地 Node.js 22 直接运行（无需安装重型依赖）
npx tsc
PORT=3089 HOST=127.0.0.1 node --no-warnings=ExperimentalWarning dist/server.js
# 浏览器打开 http://127.0.0.1:3089

# 方式 2：Docker Compose 一键部署（可选 --profile mqtt 启动本地 Mosquitto 连接真机）
docker compose up -d --build
# 带 MQTT Broker：docker compose --profile mqtt up -d --build
```

#### B. 运行固件核心单元测试与烧录 ESP32-C3

```bash
# 本机 C++17 单元测试（功率积分、待机自动断电、过流瞬断、离线定时、HA MQTT 发现）
cmake -S firmware/esp32c3-smartplug/tests -B /tmp/fw-build
cmake --build /tmp/fw-build
ctest --test-dir /tmp/fw-build --output-on-failure

# 在安装有 ESP-IDF v5.x 的主机上编译烧录至 ESP32-C3
cd firmware/esp32c3-smartplug
idf.py set-target esp32c3
idf.py build flash monitor
```

#### C. 硬件 KiCad 文件核验与嘉立创打板

```bash
# 重新生成并校验 ERC / DRC / 结构设计 机械接口 100% 对齐
python3 hardware/kicad/generate_hardware.py
python3 hardware/kicad/verify_hardware.py
```

生产打板文件位于 `hardware/kicad/gerbers/smartplug_meter_gerbers.zip`、`hardware/kicad/fab/bom_jlcpcb.csv` 与 `hardware/kicad/fab/cpl_jlcpcb.csv`。（建议下单前在本地 KiCad 8/9 GUI 中打开 `smartplug_meter.kicad_pro` 做最终肉眼复核与原生 DRC 签核。）

### 4. 安全注意事项

- **仅限安全特低电压（SELV 5–24 V DC）**：本设计**绝对禁止接入 110V/220V 交流市电**，仅使用带安规认证的外部隔离电源适配器或合规 USB-C PD 电源。
- **双输入不可同时并联强制灌电**：硬件已设计 `LM74700-Q1` 理想二极管与 6A 熔断器互锁，但仍建议单次仅接一路输入；大电流连续使用前须实测板卡温升、线材载流及外壳阻燃（通电样机建议采用 PETG 或阻燃 ABS-FR 打印壳体，勿使用普通 PLA 长期满载运行）。

---

## English Documentation

### 1. Overview & Highlights

Inspired by best-selling smart energy plugs on Amazon and Walmart, **SmartPlug Meter · 04** is a **100% original, MIT-licensed** open-hardware + self-hosted software platform for metering and automating four low-voltage desktop DC & USB-PD devices:

- **KiCad 8/9 4-Layer Hardware (`hardware/kicad/`)**: Exact `144.0 × 46.0 × 1.6 mm` alignment to 结构设计 `MECHANICAL_INTERFACE.json`. Features `ESP32-C3-MINI-1`, dual `INA3221` (`0x40`/`0x41`) with `10 mΩ 1%` Kelvin shunts, four back-to-back `3.2 mΩ` N-MOSFET high-side switches (`BSC032N04LS`) with `LM5069` soft-start & OCP, dual `LM74700-Q1` ideal-diode input interlock (`DC_IN` 5.5×2.5 + `PD_IN` USB-C `CH224K`), dual `SW3518S` USB-C PD 3.0 source channels, plus RS-274X Gerbers, Excellon drill files, JLCPCB BOM/CPL, and automated ERC/DRC/mechanical alignment verification (`0` errors).
- **ESP-IDF v5.x C/C++ Firmware (`firmware/esp32c3-smartplug/`)**: Trapezoidal Wh energy integrator, instantaneous OCP trip with latched lockout, SELV OVP/UVP & NTC thermal cutoff, **Standby Auto-Cutoff** (`<0.5 W` continuously for 10 minutes), **offline RTC/SNTP local schedules**, Home Assistant MQTT Auto-Discovery (21 entities), and local REST API — backed by a native C++17 `ctest` unit test suite.
- **Self-Hosted Web Dashboard (`software/smartplug-server/`)**: Zero-dependency Node.js 22 + TypeScript + SQLite (WAL) + Docker Compose web application with 4-channel live control & 1 Hz SSE telemetry, Time-of-Use (Peak/Shoulder/Valley) electricity cost estimation, interactive Day/Week/Month stacked bar & live power charts (validated OKLab CVD-safe light/dark themes + accessible table view), Cron schedule CRUD, power threshold alert rules with optional auto-cutoff, and a built-in 4-device live simulator.

### 2. Quick Start

```bash
# 1. Start the self-hosted energy dashboard locally (Node.js 22+)
cd software/smartplug-server
npx tsc
PORT=3089 HOST=127.0.0.1 node --no-warnings=ExperimentalWarning dist/server.js

# Or deploy via Docker Compose (add --profile mqtt for local Mosquitto broker)
docker compose up -d --build

# 2. Run firmware core unit tests (C++17 / CMake / CTest)
cmake -S firmware/esp32c3-smartplug/tests -B /tmp/fw-build
cmake --build /tmp/fw-build && ctest --test-dir /tmp/fw-build --output-on-failure

# 3. Verify hardware ERC / DRC / mechanical alignment
python3 hardware/kicad/verify_hardware.py
```

### 3. Electrical Safety & License

- **Isolated SELV 5–24 V DC Only**: Never connect AC mains. Verify thermal rise, cable current ratings, and flame-retardant enclosure materials (PETG / FR-ABS) prior to continuous high-load operation.
- **Originality & License**: All hardware schematics/PCB layouts, firmware, web software, mechanical geometry, and documentation are 100% original work released under the [MIT License](LICENSE). No third-party trademarks, logos, or proprietary designs are included.

Copyright (c) 2026 Creative Guild Contributors
