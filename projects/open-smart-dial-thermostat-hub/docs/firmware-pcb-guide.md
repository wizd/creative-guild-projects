# HaloThermostat — 开源旋钮圆形屏智能温控器 & 舒适度中枢
# HaloThermostat: Open-Source Rotary-Bezel Smart Wall Thermostat & Comfort Hub

> **Creative Guild · Batch 3 · Sample #91** · Slug: `open-smart-dial-thermostat-hub` · Category: `online-service` · Rev B (整机结构与电子硬件 Full Stack) · **MIT License**

![HaloThermostat Installed View](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/halothermostat-backplate__3d_top.png" alt="背板 Backplate (Ø70mm · 2层) 3D PCBA 正面预览（HOLD 原型）" width="420" /><br/><code>3D 正面</code> <sub>背板 Backplate (Ø70mm · 2层) 3D PCBA 正面预览（HOLD 原型）</sub> | <img src="../hardware/pcb/renders_3d/halothermostat-backplate__3d_bottom.png" alt="背板 Backplate (Ø70mm · 2层) 3D PCBA 背面预览（HOLD 原型）" width="420" /><br/><code>3D 背面</code> <sub>背板 Backplate (Ø70mm · 2层) 3D PCBA 背面预览（HOLD 原型）</sub> |
| <img src="../hardware/pcb/renders_3d/halothermostat-front__3d_top.png" alt="前板 Front (Ø72mm · 4层) 3D PCBA 正面预览（HOLD 原型）" width="420" /><br/><code>3D 正面</code> <sub>前板 Front (Ø72mm · 4层) 3D PCBA 正面预览（HOLD 原型）</sub> | <img src="../hardware/pcb/renders_3d/halothermostat-front__3d_bottom.png" alt="前板 Front (Ø72mm · 4层) 3D PCBA 背面预览（HOLD 原型）" width="420" /><br/><code>3D 背面</code> <sub>前板 Front (Ø72mm · 4层) 3D PCBA 背面预览（HOLD 原型）</sub> |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/desktop-dark.png" alt="桌面端深色界面（Desktop Dark）" width="420" /><br/><code>Desktop</code> <sub>桌面端深色界面（Desktop Dark）</sub> | <img src="images/desktop-light-en.png" alt="桌面端浅色界面（Desktop Light En）" width="420" /><br/><code>Desktop</code> <sub>桌面端浅色界面（Desktop Light En）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 1. 设计灵感与核心亮点

本项目汲取沃尔玛 / 亚马逊热销智能壁挂温控器（Google Nest / Ecobee 品类方向）的用户痛点，以 **100% 独立原创 MIT 开源工程** 完整交付从 3D 外壳接口、KiCad 8/9 双板 24VAC 光耦暖通硬件、ESP-IDF C/C++ 防短循环固件到自托管全栈舒适度与节能调度 Web 平台的端到端方案：

1. **安全低压双板隔离架构（严禁直连市电）**：
   - **墙面 24VAC 光耦背板（`hardware/backplate-hvac-pcb/`）**：仅接入北美/中央空调标准 **24VAC Class-2 安全低压控制线（R/C/W/Y/G/O-B）**，内置 500mA PTC + 40V TVS + 600V 整流桥 + `LMR16010PDDAR`（60V/1A）降压至限流 `+5V_SELV`；4 路 `TLP222A`（60V/500mA，2500 Vrms 隔离）Photo-MOS 无触点光耦继电器；板载 `STM32G030F6P6` 看门狗在前面板磁吸拔出超过 3 秒时自动全关继电器，**磁吸快拆针脚不走 24VAC**。
   - **Ø72 mm 圆形前面板（`hardware/front-main-pcb/`）**：100% 对齐 结构设计 `MECHANICAL_INTERFACE.json`（Ø72.0 mm 外形、4× Ø4.9 mm 背柱净空、2.54 mm 四针磁吸座精确 0.000 mm 对齐、`VCNL4040` 对齐 6 点钟 `(0, -32.0 mm)` 红外窗、`SHT41` 独立热隔离槽与 `B07` 探头排线口、2.1" 480×480 圆屏 `+Y` 排线口，同时兼容 结构设计 96 极霍尔读头与 硬件与固件 `AS5600` 磁编码器）。
2. **ESP-IDF C++17 暖通控温核心固件（`firmware/halothermostat-fw/`）**：
   - **PID + 滞回防频启控温**：强制执行 **压缩机最小 5 分钟（300 秒）停机防短循环保护**、3 分钟最小开机时间、60 秒停机余风扫吹与 `W`（制热）/`Y`（制冷）硬件互锁。
   - **7 天分时段节能日程 + 离家 Eco 模式**：支持跨午夜衔接、临时温度保持（Hold）与 Eco 上下限覆盖。
   - **SHT41 自发热补偿 + 多房间加权融合**：按屏幕背光与射频负载自动扣除主板自发热温漂，融合多个副探头（支持有人 1.5× 加权与 300 秒离线剔除）。
   - **Home Assistant MQTT 自动发现**：原生输出标准 `homeassistant/climate/.../config` 发现载荷与状态 JSON。
3. **自托管全栈舒适度与节能日程平台（`software/halothermostat-web/`）**：
   - **Node.js 22 + TypeScript + 内置 SQLite (`node:sqlite`) + SSE 实时推送 + Docker Compose**。
   - 拟物香槟直纹旋钮圆形表盘（支持鼠标拖动、滚轮、键盘方向键与 ±0.5°C 步进）、4 路 24VAC 光耦继电器实时状态与 5 分钟防短循环演示、7 天可视化温度节能日程编辑器、24 小时温湿度与暖通启停时长单坐标轴节能图表（OKLab CVD 色盲友好校验 + 无障碍数据表切换）、多房间副探头融合模拟器，支持深色/浅色与中/英双语切换。

### 2. 核心技术参数

| 模块 | 关键规格 |
| :--- | :--- |
| 整机机械外形 | Ø86.0 × 28.0 mm（含磁吸背板），144 道直纹香槟铝外环，Ø54 mm 通光孔，36 周向风道槽 |
| 前面板 PCB (`C01_PCB_72`) | Ø72.0 × 1.6 mm 4 层 FR4 · `ESP32-S3-MINI-1-N4R2` · 2.1" 480×480 IPS · `AS5600`/双霍尔 · `SHT41` · `VCNL4040` |
| 暖通背板 PCB (`A02`) | Ø70.0 × 1.6 mm 2 层 FR4 · 24VAC→5V SELV (`LMR16010`) · 4× `TLP222A` Photo-MOS · `STM32G030` 断联看门狗 |
| 压缩机防短循环保护 | 停机锁定 ≥ 300 s（5 分钟），最小运行 ≥ 180 s，风机余风 60 s，W/Y 互锁 |
| 自托管 Web 平台 | Node 22 + TypeScript + SQLite + Docker Compose（可选 Mosquitto MQTT Profile） |
| 整机物料参考成本（BOM） | 基础整机 31 项（含壳体+双板+屏+传感）实算合计 **¥871.90**；可选 T01/T02 墙面饰板另计 ¥20.00 / ¥39.00 |

### 3. 快速上手与复现

#### A. 硬件 KiCad 8/9 验证与打样文件
```bash
python3 hardware/scripts/generate_and_verify_kicad.py
# 输出：hardware/*/gerbers/*-gerbers.zip 及 hardware/*/fabrication/*-{bom,cpl}-jlcpcb.csv
# 注意：投板前请用桌面 KiCad 8/9 打开 .kicad_pro 复核官方 kicad-cli sch erc / pcb drc 并重新铺铜
```

#### B. 固件主机单元测试 & ESP32-S3 编译
```bash
# 1) 在 Linux/macOS 主机运行 C++17 控温与防短循环单元测试
cmake -S firmware/halothermostat-fw/test_host -B /tmp/halo-fw-build
cmake --build /tmp/halo-fw-build
ctest --test-dir /tmp/halo-fw-build --output-on-failure

# 2) 使用 ESP-IDF v5.2+ 烧录至 ESP32-S3
cd firmware/halothermostat-fw && idf.py set-target esp32s3 && idf.py build flash monitor
```

#### C. 自托管 Web 平台运行（本地或 Docker Compose）
```bash
cd software/halothermostat-web
npm run build
PORT=8080 DB_PATH=/tmp/halothermostat.sqlite npm start
# 或使用 Docker Compose 一键部署：
docker compose up -d --build
# 含本地 Mosquitto MQTT Broker：
docker compose --profile mqtt up -d --build
```

### 4. 电气安全注意事项（务必遵守）

- **严禁直连市电（120VAC / 230VAC）**：本背板仅面向 **24VAC Class-2 安全低压暖通控制回路（≤ 30VAC RMS，单路 ≤ 0.5A）**。严禁接入市电、电热膜/踢脚线高压负载或未隔离锅炉强电端子。
- **断电接线与隔离核验**：接线与拆装前务必切断暖通变压器 24VAC 电源；打样实板通电前需使用限流电源与万用表核验 `GND/+5V_SELV` 极性及光耦初级/次级隔离耐压。
- **磁吸安全**：背板 N52 磁钢须可靠胶固，远离儿童及心脏起搏器等磁敏感植入设备。

---

## English Documentation

### 1. Overview & Key Highlights

Inspired by the popular smart rotary wall thermostat category (Google Nest / Ecobee pain points — blind nighttime adjustment, self-heating sensor bias, and rewiring hassle), **HaloThermostat** is a **100% original MIT-licensed full-stack open-source hardware & software reference**:

- **Dual-Board Safe 24VAC SELV KiCad 8/9 Hardware (`hardware/`)**:
  - **Front Main PCB (`C01_PCB_72`, Ø72.0 mm 4-Layer FR4)**: Mechanically locked to 结构设计 `MECHANICAL_INTERFACE.json` (`0.000 mm` alignment on Ø72 mm outline, 4× rear adhesive post keepouts, 4-pin 2.54 mm dock receptacle, 6-o'clock `VCNL4040` IR proximity window at `(0, -32.0 mm)`, thermally slotted `SHT41` temp/RH sensor island, `+Y` 2.1" 480×480 round IPS FPC exit, plus dual rotary support for both 结构设计 96-pole quadrature Hall and 硬件与固件 `AS5600` magnetic encoder).
  - **Wall-Dock 24VAC HVAC Opto-Relay Backplate (`A02`, Ø70.0 mm 2-Layer FR4)**: Strict 24VAC Class-2 low-voltage HVAC terminals (`R/C/W/Y/G/OB` fitting inside the 结构设计 `22 × 12 mm` rear cutout), 60V-rated `LMR16010PDDAR` buck converter producing regulated `+5V_SELV`, 4× silent `TLP222A` photo-MOS opto-relays (2500 Vrms isolation), and an `STM32G030F6P6` failsafe watchdog that automatically turns all relays OFF within 3 seconds if the magnetic front head is removed. **Zero 24VAC crosses the magnetic quick-release pins.**
- **ESP-IDF C/C++ Firmware (`firmware/halothermostat-fw/`)**:
  - PID + hysteresis thermostat engine with mandatory **5-minute (300 s) compressor short-cycle protection**, 3-minute minimum compressor on-time, 60-second blower fan post-purge, and hard `W`/`Y` mutual exclusion interlock.
  - 7-day multi-period energy scheduler, Away/Eco override, SHT41 backlight/radio self-heating compensation, weighted multi-room fusion with 1.5× occupancy boost, RS-485 CRC-16 dock framing, and Home Assistant MQTT Auto-Discovery JSON.
  - Host-compiled C++17 unit test suite (`ctest`) verified at 100% pass.
- **Self-Hosted Comfort & Energy Web Hub (`software/halothermostat-web/`)**:
  - Node.js 22 + TypeScript + built-in SQLite (`node:sqlite`) + SSE + Docker Compose.
  - Interactive skeuomorphic fluted champagne rotary dial, live 24VAC opto-relay & compressor guard telemetry, 7-day visual schedule editor, 24-hour single-axis climate & HVAC runtime charts (CVD-validated light/dark palettes + table view), and multi-room satellite probe fusion simulator — verified with unit/API tests and headless Chromium Playwright E2E tests.

### 2. Safety & Open-Source License

- **24VAC Low-Voltage HVAC ONLY**: Never connect to 120VAC / 230VAC mains or line-voltage heaters. Always disconnect 24VAC transformer power before wiring and verify isolation on a current-limited bench before wall installation.
- **License**: Released under the [MIT License](LICENSE) (`Copyright 2026 Creative Guild Contributors`). All schematics, PCB geometry, firmware, web code, styling, and documentation are 100% original open-source work with no third-party trademarks or proprietary designs.
