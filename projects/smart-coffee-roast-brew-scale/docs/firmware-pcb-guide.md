# BrewFlow — 联网手冲咖啡流速称与云端风味日志

**BrewFlow: Connected Pour-Over Coffee Flow Scale & Brew Journal**  
Creative Guild · Batch 2 / #63 · Slug: `smart-coffee-roast-brew-scale` · Category: `online-service` · License: MIT

![BrewFlow Product Cover](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/brewflow_main__3d_top.png" alt="PCB 3D PCBA 正面渲染（70×45mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（70×45mm · 2层）</sub> | <img src="../hardware/pcb/renders_3d/brewflow_main__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（70×45mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（70×45mm · 2层）</sub> |
| <img src="images/software-pcb-overview.png" alt="PCB 2D 正面 / 布局图（Software Pcb Overview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Software Pcb Overview）</sub> |   |


## 软件与界面截图 / Software & UI Screenshots

![软件界面与硬件总览（Software + PCB Overview）](images/software-pcb-overview.png)

*软件界面与硬件总览（Software + PCB Overview）*
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 1. 设计灵感与项目定位
BrewFlow 借鉴海外众筹平台智能手冲咖啡流速称与咖啡师遥测应用的品类思路，100% 独立原创设计并采用 MIT 协议完全开源。项目分为两大协同阶段：
- **Phase 1（机械结构，已完成并挂载校验）**：`132 × 132 × 21 mm` 防滴溅波纹硅胶套盘 + 铝合金承载盘 + 25° 烟色 PC 斜面操作台 + `1 kg` 平行梁传感器装配契约（`MECHANICAL_INTERFACE.json`）。
- **Phase 2（本交付包：KiCad 硬件 + ESP-IDF 固件 + 自托管风味日志平台）**：严格对齐 Phase 1 `70.0 × 45.0 × 1.6 mm` 主板尺寸与全部定位孔/开孔，形成从 80 Hz 称重传感到浏览器实时曲线分析的完整开源闭环。

### 2. 核心亮点
1. **高抗噪 80 Hz 称重硬件（`hardware/kicad/`）**：
   - 精准对齐 `MECHANICAL_INTERFACE.json`：`70.0 × 45.0 × 1.6 mm`、4 颗 Ø2.3 mm M2 定位孔（左下原点 `(3.5, 3.5) / (3.5, 41.5) / (66.5, 3.5) / (66.5, 41.5)`）、单面 `F.Cu` 贴片（顶高 ≤ 4.5 mm < 8.0 mm 预算，底高 0 mm）、右侧 `J_USB` 严格对准 `local_y = 20.9 mm` 外壳 USB-C 开孔、后缘 `15.0 × 6.5 mm` 天线净空区避开铝盘屏蔽。
   - **模拟/数字隔离**：独立 `RT9013-33GB` 低噪模拟 LDO + `S8550` 稳压桥式激励（~2.75 V）+ 差分 RC 抗混叠滤波 + `JP1` 3 焊盘跳线默认 **80 SPS 高速模式** + `NT1` 0 Ω 单点星形 `AGND/DGND` 地桥。
   - **完整外设**：ESP32-C3-MINI-1（BLE 5.0 + WiFi + 原生 USB-JTAG）、30-Pin 0.5 mm 裸屏 OLED FPC 座与电荷泵电路、双路 `TTP223` 电容触控（左 TIMER / 右 TARE）、`TP4056` + `AO3401A` 锂电边充边用电源路径与 1% 分压电量 ADC。
   - 交付 KiCad 8/9 源码、RS-274X Gerber + Excellon 钻孔打包、嘉立创 BOM/CPL 与离线 ERC/DRC/机械对齐校验脚本（0 错误）。
2. **高刷遥测固件（`firmware/brewflow-fw/`）**：
   - ESP-IDF v5.x C++17 模块化设计，核心算法库 `brewflow_core` 与硬件解耦并经宿主机 CTest **28/28 单元测试 100% 通过**。
   - **0.1 g 稳定算法**：5 点移动中值滤波（剔除 HX711 EMI 尖峰）+ 自适应一维卡尔曼滤波（静态低噪、注水高响应）+ 0.1 g 迟滞死区防跳字 + ±0.08 g 自动归零吸附。
   - **实时流速与自动计时状态机**：80 Hz 滑窗最小二乘（OLS）斜率微分输出 `g/s` 实时流速；`IDLE → ARMED → POURING → PAUSED / FINISHED` 自动识别首滴注水回溯计时、提起分享壶自动停表锁定最终液重。
   - **双无线协议**：兼容开源咖啡 App 的 BLE GATT 服务（`0xFFF0` / `0xFFF4` 20 字节 XOR 校验帧 / `0xFFF5` 去皮计时指令）+ WiFi WebSocket `/ws` 10 Hz JSON 实时推流。
3. **自托管手冲风味日志 Web 服务（`software/brewflow-app/`）**：
   - Node.js 22 + TypeScript + 内置 `node:sqlite`（WAL 模式零本地编译依赖）+ WebSocket `/ws` + React 19 + Docker Compose。
   - **实时手冲看板**：总重（g）、实时流速（g/s）、计时器与自动粉水比（1:X.X）；上下分离同步单轴 SVG 曲线（总重曲线 + 闷蒸/分段目标虚线引导，独立流速曲线 + 悬停十字准星 + 无障碍数据表格切换）；内置一键 **Tetsu Kasuya 4:6 / James Hoffmann V60 / Osmotic Flow** 物理模拟器，支持实时倍速回放与一键生成完整曲线。
   - **咖啡豆库存管理**：完整增删改查、烘焙度/处理法/余量进度条，保存冲煮日志时自动扣减对应豆袋粉重。
   - **风味雷达与历史对比**：6 维感官风味雷达评分（酸度/甜感/醇厚度/干净度/余韵/平衡度，自动换算 SCA 制式综合分），支持勾选最多 3 次历史冲煮进行重量曲线、流速曲线与风味雷达同屏对比。

### 3. 核心参数与成本估算

| 维度 | 规格指标 |
| :--- | :--- |
| 整机与主板尺寸 | 整机 `132 × 132 × 21 mm`；主板 `70.0 × 45.0 × 1.6 mm`（4×Ø2.3 mm M2 孔） |
| 传感与精度 | 1 kg 平行梁 + HX711 80 Hz 高速模式；显示分辨率 `0.1 g`，流速分辨率 `0.1 g/s` |
| 主控与连接 | ESP32-C3-MINI-1（RISC-V 160 MHz），BLE 5.0 GATT (`0xFFF0`) + WiFi WebSocket (`/ws`) |
| 供电与续航 | 1S 3.7 V 1000 mAh 保护软包 LiPo，USB-C 500 mA 边充边用电源路径，1% 电阻分压电量检测 |
| Web 平台栈 | Node.js 22 / TypeScript / `node:sqlite` / `ws` / React 19 / Vite / Docker Compose |
| 整机散买 BOM 成本 | **¥283.40**（Phase 1 机械+传感器+屏+电池 ¥224.90 + Phase 2 主板与器件 ¥58.50，详见 `BOM.csv`） |

### 4. 快速启动与复现指南

#### A. 启动自托管风味日志平台（本地或 Docker）
```bash
# 方式 1：Docker Compose 一键自托管
cd software/brewflow-app
docker compose up -d --build
# 浏览器打开 http://127.0.0.1:3000

# 方式 2：Node.js 22 + pnpm 本地运行
cd software/brewflow-app
pnpm install
pnpm run build
PORT=3000 pnpm start
```

#### B. 运行固件核心算法单元测试 & 烧录 ESP32-C3
```bash
# 宿主机运行 C++17 滤波/流速/自动计时/BLE/WS 单元测试
cmake -S firmware/brewflow-fw/tests -B /tmp/bf-fw-build
cmake --build /tmp/bf-fw-build
ctest --test-dir /tmp/bf-fw-build --output-on-failure -V

# 在 ESP-IDF v5.2+ 环境交叉编译并烧录 ESP32-C3
cd firmware/brewflow-fw
idf.py set-target esp32c3 && idf.py build && idf.py -p /dev/ttyACM0 flash monitor
```

#### C. 核验 KiCad 8/9 硬件与打样下单
```bash
# 离线校验 KiCad S-Expr、ERC/DRC 与 Phase 1 机械接口对齐
python3 hardware/kicad/scripts/verify_kicad.py

# 投板前在安装 KiCad 8/9 的主机复核原生 ERC/DRC
kicad-cli sch erc --exit-code-violations hardware/kicad/brewflow_main.kicad_sch
kicad-cli pcb drc --exit-code-violations hardware/kicad/brewflow_main.kicad_pcb
```
嘉立创打样与贴片文件位于 `hardware/kicad/production/`：`brewflow_main_gerbers.zip`、`jlcpcb_bom.csv`、`jlcpcb_cpl.csv`。

---

## English Overview

### 1. Inspiration & Scope
**BrewFlow** is a 100% original, MIT-licensed open-source pour-over coffee flow-rate scale and self-hosted flavor journal inspired by modern connected barista telemetry workflows.
- **Phase 1 (Mechanical Enclosure)**: `132 × 132 × 21 mm` body, cast 40A silicone ripple cover over CNC 6061-T6 carrier, 25° smoked PC fascia, and `MECHANICAL_INTERFACE.json` contract.
- **Phase 2 (This Release — Electronics + Firmware + Self-Hosted Web App)**:
  1. **KiCad 8/9 Mainboard (`hardware/kicad/`)**: Exact `70.0 × 45.0 × 1.6 mm` alignment with Phase 1 bosses, USB-C wall opening (`local_y = 20.9 mm`), and rear RF keepout; ESP32-C3-MINI-1, HX711 with 80 Hz jumper (`JP1`), dedicated `RT9013-33GB` analog LDO + `S8550` regulated bridge excitation + single-point `AGND/DGND` star tie (`NT1`), 30-pin bare SSD1306 OLED FPC, dual `TTP223` touch channels, `TP4056` + `AO3401A` power-path LiPo charger, and JLCPCB Gerbers/BOM/CPL.
  2. **ESP-IDF v5.x C/C++ Firmware (`firmware/brewflow-fw/`)**: Portable `brewflow_core` DSP engine (5-point moving median + adaptive 1D Kalman 0.1g filter, 80 Hz OLS linear-regression flow differentiator, auto-pour timer FSM with lift-off auto-stop, open-scale `0xFFF0` BLE GATT codec, and WiFi WebSocket `/ws` JSON streamer) verified by 28 native C++17 unit tests.
  3. **Self-Hosted Brew Journal (`software/brewflow-app/`)**: Node.js 22 + TypeScript + `node:sqlite` + WebSocket + React 19 + Docker Compose. Includes real-time synchronized single-axis Weight (g) & Flow Rate (g/s) charts with bloom/stage guide lines, auto brew ratio, one-click classic **4:6 / Hoffmann V60 / Osmotic Flow** simulator, specialty bean inventory with auto-deduction, custom recipe library, 6-axis sensory flavor radar scoring, and up-to-3 historical brew overlay comparisons — verified end-to-end with Playwright Chromium in light/dark desktop and mobile viewports.

### 2. Quick Start
```bash
# Self-hosted web platform (Docker Compose)
cd software/brewflow-app && docker compose up -d --build

# Or run natively with Node.js 22 + pnpm
cd software/brewflow-app && pnpm install && pnpm run build && pnpm start

# Firmware core unit tests (Linux/macOS CMake + C++17)
cmake -S firmware/brewflow-fw/tests -B /tmp/bf-fw-build && cmake --build /tmp/bf-fw-build && ctest --test-dir /tmp/bf-fw-build -V

# Hardware mechanical/ERC/DRC offline verifier
python3 hardware/kicad/scripts/verify_kicad.py
```

### 3. Originality & License
All schematics, PCB layouts, firmware source code, web application code, and documentation are 100% independently authored for Creative Guild with zero third-party logos or proprietary designs. Released under the [MIT License](LICENSE).

Copyright 2026 Creative Guild Contributors