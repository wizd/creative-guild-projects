# MorseDot · 翻片莫尔斯电码桌面提示器
# MorseDot: Kinetic Mechanical Flip-Dot & Morse Code Desk Notifier

**Creative Guild · Batch 2 · #57 · `kinetic-morse-flipdot-notifier` · `hybrid` · Phase 2 (`P2-A`)**  
License: [MIT](LICENSE) · Copyright 2026 Creative Guild Contributors

![MorseDot Product Hero](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/morsedot__3d_top.png" alt="PCB 3D PCBA 正面渲染（175×36mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（175×36mm · 2层）</sub> | <img src="../hardware/pcb/renders_3d/morsedot__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（175×36mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（175×36mm · 2层）</sub> |
| <img src="../hardware/pcb/production/pcb_preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Preview）</sub> |   |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 1. 设计灵感与原创声明
MorseDot 是一款桌面级机械翻片与莫尔斯电码提示器。它借鉴了机械翻片时钟与电报提示器这一海外众筹品类思路（如 2026 Kickstarter 翻片莫尔斯时钟品类），采用 **7 枚双面 Ø18 mm 机械圆片**（正面明黄/亮橙、背面哑黑）配合微舵机实现清脆温柔的物理“咔嗒”提醒。

> **100% 独立原创合规声明**：本项目所有 3D 结构（Phase 1）、KiCad 硬件原理图与 PCB 布线、ESP-IDF C++17 固件、本地 Webhook 引擎、浏览器控制模拟器与全部文档均为独立原创设计，按 MIT 协议完全开源，与任何商业众筹品牌或第三方商标无任何隶属或授权关系。

### 2. 核心亮点
- **100% 精确对齐 Phase 1 机械舱体**：双层 `175.0 × 36.0 × 1.6 mm`（R1 圆角）PCB 严格依据 Phase 1 `MECHANICAL_INTERFACE.json` 生成，4 颗 M2.5 NPTH 固定孔（`166 × 28 mm`，双面 Ø7.5 mm 禁布区）、后置直立 USB-C（`u=139.5, v=18`）、MUTE 静音键（`u=47.5, v=18`）、TEST 测试键（`u=29.5, v=18`）以及内侧 7 路 2.54 mm 舵机排针（`u=162.5..12.5, v=10`）对齐误差 **0.000 mm**。
- **独立 5V 大电流舵机供电轨 + 防跌压复位设计**：
  - USB-C 5V/3A（双 `5.1 kΩ` CC 下拉 + `3A` PTC 保险丝 + `SMBJ5.0A` TVS + `USBLC6-2SC6` ESD）。
  - **电源隔离**：`SS34` 肖特基二极管 + `100 µF` 保持电容隔离 `AP2112K-3.3` 逻辑 LDO，彻底杜绝舵机启停瞬间电压跌落导致 ESP32-C3 掉电重启。
  - **可控高侧舵机总闸**：`GPIO4` 驱动 `2N7002 + AO3401A` P-MOSFET（含软启动 RC 网络）与 `2 × 470 µF / 10V` 低 ESR 电解电容 + 每路 `10 µF` 就近退耦；静音、待机或夜间免打扰时自动切断 `+5V_SERVO` 并拉高 PCA9685 `OE#`，零舵机底噪与零待机发热。
- **ESP-IDF C++17 四模式固件与本地 Webhook API**：
  1. **莫尔斯电码时间播报（`morse_clock`）**：按 ITU 标准 1:3:1:3:7 节奏将当前 `HH:MM` 翻片播报（5–25 WPM 可调）。
  2. **7 点进度条 / 番茄钟（`progress_bar`）**：将 0–100% 构建进度或 25/5 分钟番茄钟周期映射到 7 枚翻片。
  3. **极简 HTTP Webhook 通知（`webhook`）**：内置 `/api/webhook/github` 与 `/api/webhook/generic`，支持 GitHub Actions CI 成功/失败、新邮件、股票涨跌及自定义规则触发特定莫尔斯序列与翻片锁存。
  4. **夜间自动免打扰（`night_dnd`）**：支持跨午夜时段（如 `22:00–08:00`），自动将全部 7 片翻回哑黑面（180°）、切断舵机 5V 供电轨并关闭压电提示音。
  - 内置 **错峰防浪涌调度器**（默认同时仅 1 路舵机动作，错峰间隔 140 ms），将峰值电流稳定控制在 USB-C 安全预算内。
- **浏览器 3D 翻片控制台与模拟器（`software/morsedot-web/`）**：Node.js 22 + TypeScript 构建，还原 Phase 1 炭黑七孔面板与实时 3D 翻片动画，支持直接点击单点测试、莫尔斯实时预览发送、番茄钟、GitHub/通用 Webhook 规则增删与一键模拟，并通过 Playwright 无头 Chromium 全流程 E2E 验收。

### 3. 技术参数规格

| 项目 | 规格参数 |
| :--- | :--- |
| 整机尺寸（Phase 1） | 196 宽 × 56 高 × 48 深 mm（含 1.6 mm 脚垫） |
| 翻片单元 | 7 × Ø18 × 2 mm（轴距 25 mm，颜色序 `黄 黄 橙 黄 橙 橙 黄`，对应示例 `UP` `..- .--.`） |
| 控制器 PCB（Phase 2） | 175 × 36 × 1.6 mm 2 层 FR4，哑黑阻焊，4 × M2.5 NPTH（166 × 28 mm） |
| 主控与驱动 | ESP32-C3-MINI-1-N4（原生 USB-JTAG）+ PCA9685PW（I2C `0x40`，50 Hz 12-bit PWM） |
| 舵机与供电 | 7 × GH-S37D 级 3.7g 180° 微舵机，USB-C 5V/2A–3A 供电，错峰峰值 < 400 mA |
| 交互接口 | 后置 USB-C、MUTE 静音键（GPIO2）、TEST 测试键（GPIO3）、可选内部无源压电蜂鸣器（GPIO8） |
| 整机 BOM 估算 | 机械结构 ¥135.66 + 电子 PCB ¥42.45 = **¥178.11**（含成品 5V/3A 电源套装约 **¥196.11**） |

### 4. 快速开始（硬件 / 固件 / 浏览器模拟器）

#### A. 生产制板与 SMT（嘉立创）
- Gerber 与钻孔压缩包：`hardware/production/morsedot-gerber.zip`（直接上传嘉立创打样，板厚 1.6 mm、2 层、哑黑阻焊）。
- 贴片 BOM / 坐标：`hardware/production/jlcpcb/bom_jlcpcb.csv` 与 `cpl_jlcpcb.csv`（全部 SMD 器件位于顶层 `F.Cu`，支持单面经济型 SMT；7 组舵机排针、2 颗 470 µF 电解电容、2 个轻触开关与可选蜂鸣器手工直插焊接）。
- 舵机排针线序（内侧 `B.Cu`，面对排针从左至右）：`Pin 1 = GND（棕/黑）`，`Pin 2 = +5V_SERVO（红，居中防反插）`，`Pin 3 = PWM_CHn（橙/黄）`。

#### B. 固件编译与主机端单元测试
```bash
# 1. 运行主机端 C++17 核心逻辑单元测试（莫尔斯编码 / 优先级调度 / 错峰限流 / DND / Webhook 解析）
cmake -S firmware/test_host -B /tmp/morsedot-fw-build
cmake --build /tmp/morsedot-fw-build
ctest --test-dir /tmp/morsedot-fw-build --output-on-failure --verbose

# 2. 在已安装 ESP-IDF 5.x 的电脑上编译并经 USB-C 原生口烧录到 ESP32-C3
cd firmware
idf.py set-target esp32c3
idf.py build flash monitor
```

#### C. 启动浏览器翻片模拟器与 Webhook 控制台
```bash
cd software/morsedot-web
pnpm install
pnpm run build
pnpm start
# 浏览器打开 http://127.0.0.1:3757
```

触发本地 Webhook 示例：
```bash
# 模拟 GitHub Actions 构建失败（触发 SOS 与高优翻片）
curl -X POST http://127.0.0.1:3757/api/webhook/github \
  -H "Content-Type: application/json" \
  -d '{"action":"completed","workflow_run":{"name":"CI","conclusion":"failure"}}'

# 模拟股票上涨提醒（触发 UP）
curl -X POST http://127.0.0.1:3757/api/webhook/generic \
  -H "Content-Type: application/json" \
  -d '{"event":"stock_up","priority":"high"}'
```

---

## English Documentation

### 1. Concept & Originality Statement
**MorseDot** is a tactile seven-cell kinetic flip-dot and Morse code desk notifier. Inspired by the category of mechanical flip-dot clocks and desktop telegraph indicators (such as 2026 kinetic Morse flip-dot crowdfunding concepts), it rotates seven double-sided Ø18 mm discs (matte charcoal reverse, bright yellow/orange front faces) via micro servos for gentle ambient physical notifications.

> **100% Independent Original Design**: All 3D mechanical CAD (Phase 1), KiCad 8/9 schematics and PCB layout, ESP-IDF C++17 firmware, local Webhook engine, TypeScript web simulator, and documentation in this repository are independently authored from scratch under the MIT License, with zero affiliation to any third-party brand or commercial campaign.

### 2. Key Highlights
- **Exact Phase 1 Mechanical Alignment**: 2-layer `175.0 × 36.0 × 1.6 mm` (`R1.0` corners) PCB generated directly from `docs/MECHANICAL_INTERFACE.json` with **0.000 mm** alignment error across all 4 M2.5 NPTH mounting bosses (`166 × 28 mm`, `Ø7.5 mm` dual-side keepouts), rear vertical USB-C, `MUTE`/`TEST` tactile buttons, and 7 interior `1×3` servo headers.
- **Brownout-Immune Split 5V Power Rail**:
  - USB-C 5V/3A sink (`5.1 kΩ` CC1/CC2) + `3A` PTC polyfuse + `SMBJ5.0A` TVS + `USBLC6-2SC6` USB ESD protection.
  - `SS34` Schottky diode + `100 µF` holdup capacitor isolate the `AP2112K-3.3` logic LDO from servo inrush droop.
  - High-side P-MOSFET (`AO3401A` driven by `GPIO4`/`2N7002`) + soft-start RC + `2 × 470 µF / 10V` low-ESR bulk caps + `7 × 10 µF` per-channel ceramic decoupling. Automatically powers down the servo rail when muted, idle, or in Night DND.
- **4-Mode ESP-IDF C++17 Firmware & Local Webhook API**:
  1. `morse_clock` — broadcasts local `HH:MM` in ITU Morse Code (5–25 WPM).
  2. `progress_bar` — maps 0–100% build/task progress or 25/5 min Pomodoro cycles across the 7 discs.
  3. `webhook` — local HTTP endpoints (`/api/webhook/github`, `/api/webhook/generic`) turning GitHub Actions CI results, emails, and stock alerts into customizable Morse & flip sequences.
  4. `night_dnd` — overnight wrap-around schedule (e.g. `22:00–08:00`) that parks all 7 discs matte-black (`180°`), disables the 5V servo rail, and silences the piezo buzzer.
  - Built-in **staggered servo scheduler** limits concurrent actuations (default 1 at a time, 140 ms stagger) to keep peak current under `400 mA`.
- **Browser 3D Flip-Dot Simulator & Webhook Studio (`software/morsedot-web/`)**: Node.js 22 + TypeScript server & interactive faceplate UI with full API parity, live SSE telemetry, custom rule CRUD, one-click webhook testing, and Playwright E2E verification.

### 3. Build, Test & Deploy

```bash
# Hardware generation & independent ERC/DRC/alignment verification
python3 hardware/kicad/generate_hardware.py
python3 hardware/scripts/verify_hardware.py

# Firmware host-side C++17 unit tests (CMake + CTest)
cmake -S firmware/test_host -B /tmp/morsedot-fw-build
cmake --build /tmp/morsedot-fw-build
ctest --test-dir /tmp/morsedot-fw-build --output-on-failure --verbose

# Web control console & 7-dot simulator (Node.js 22 / pnpm)
cd software/morsedot-web
pnpm install && pnpm run build && pnpm test
pnpm start   # http://127.0.0.1:3757
```

### 4. License
Released under the [MIT License](LICENSE). Copyright 2026 Creative Guild Contributors.