# AirGauge Tire | 无线数显定压停机胎压表与充气控制器

**Creative Guild · Batch 3 · #88 · `hybrid` · 整机结构与电子硬件 Full Stack · MIT License**  
Project Slug: `digital-portable-tire-pressure-inflator-gauge`

![AirGauge Tire Hero Render](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/airgauge_tire__3d_top.png" alt="PCB 3D PCBA 正面渲染（52×78mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（52×78mm · 2层）</sub> | <img src="../hardware/pcb/renders_3d/airgauge_tire__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（52×78mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（52×78mm · 2层）</sub> |
| <img src="images/pcb-layout-preview.png" alt="PCB 2D 正面 / 布局图（Pcb Layout Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Layout Preview）</sub> | <img src="../hardware/pcb/airgauge_pcb/pcb_preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Preview）</sub> |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/airgauge-app-desktop-dark.png" alt="桌面端深色界面（Airgauge App Desktop Dark）" width="420" /><br/><code>Desktop</code> <sub>桌面端深色界面（Airgauge App Desktop Dark）</sub> | <img src="images/airgauge-app-desktop-light.png" alt="桌面端浅色界面（Airgauge App Desktop Light）" width="420" /><br/><code>Desktop</code> <sub>桌面端浅色界面（Airgauge App Desktop Light）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 1. 设计灵感与项目定位

**AirGauge Tire** 汲取 Amazon 与 Walmart 车载电子畅销品类（便携式数显定压充气泵与胎压表）的真实用户痛点——**夜间单手接管照明、戴手套盲操调压、低头直视斜角屏幕、消除微型气泵活塞脉动误停机、防止长时间空转过热烧泵，以及家庭多辆车/单车不同胎压快速切换**——以 **100% 独立原创 MIT 开源工程**实现从 3D 分舱外壳到 KiCad 8/9 硬件电路、ESP-IDF 定压自动停机固件及浏览器多车型预设与校准工作台的完整闭环。

> **原创与合规声明**：本项目仅借鉴品类方向与用户痛点，所有机械结构、PCB 电路、嵌入式代码、Web 应用与文档均为 100% 独立原创 MIT 开源作品，不含任何第三方商标、Logo 或专有外观。

### 2. 核心亮点

- **1:1 机械-电子精准对齐（52.0 × 78.0 × 1.6 mm）**：严格锁定 结构设计 `MECHANICAL_INTERFACE.json` 与 `pcb_layout.dxf`——4 颗 Ø2.9 mm NPTH 固定孔 `(4,4)(4,74)(48,4)(48,74)` 与 4 颗 2.5 mm 贴片轻触开关 `(11.7,37.4)(40.3,37.4)(11.7,16.8)(40.3,16.8)` 零偏差对齐；大电流接口朝向隔板过线口，气压传感器对齐顶部 M10×1 穿板气嘴。
- **30A 工业级泵驱 + 双重安全保护（KiCad 8/9）**：
  - 主控 **ESP32-C3-MINI-1-N4**（RISC-V Wi-Fi / BLE 5.0 + 原生 USB-C）；
  - **XGZP6847A 0–1000 kPa (0–145 PSI)** 高精度气压传感器 + **ADS1115 16 位 I2C ADC** + 泄压校准电磁阀通道；
  - **EL817S 光耦隔离 + TC4427AEUA 1.5A 门极驱动 + IRL3803S 30V/140A (6mΩ) N-MOSFET + MBRB1045CT 续流肖特基 + RC 吸收回路**，2 oz 厚铜 3.0 mm 大电流走线；
  - **3S 锂电双重欠压保护**：硬件 `LM393 + TL431` 9.3V 比较器直接拉低门极驱动 + 固件 9.6V 软切断 / 9.9V 低电告警 + 25A 贴片陶瓷熔断器与 SMBJ15A 浪涌保护。
- **高精度抗脉动定压自动停机固件（ESP-IDF C11）**：
  - **PSI / BAR / kPa / kg/cm²** 四单位无损换算；
  - **5 组一键预设**：轿车 `36 PSI` / SUV `38 PSI` / 公路自行车 `85 PSI` / 山地车 `40 PSI` / 篮球 `8 PSI`，外加最多 11 组自定义车型档案；
  - **7 点中值 + 自适应 EMA 滤波**：强力抑制微型活塞气泵的高频脉冲尖峰与管路背压；
  - **定压滞回（±0.5 PSI）+ 静压回稳复检 + 10 分钟（600s）防过热强制停机（含 120s 冷却锁）+ 135 PSI 过压硬切断 + 传感器断线保护**。
- **浏览器多车型胎压档案与精度校准面板（`software/airgauge-app/`）**：
  - 管理家庭轿车/EV/单车前后轴胎压预设，支持 JSON 同步载荷导出；
  - **零点大气归零 + 两点标准胎压表增益校准**工作台，实时量化校准前后误差；
  - **离线物理充气升压与自动停机模拟器**（含 3S UVLO 与 10 分钟超时演练），支持 Light/Dark 双主题交互式 SVG 曲线（十字准星悬停提示、目标线、WCAG 无障碍数据表切换）与历史记录 CSV 导出。

### 3. 核心参数规格

| 项目 | 规格参数 |
| :--- | :--- |
| 整机外廓 | 136.0 × 78.0 × 46.0 mm（ASA/耐热硬壳 + TPU 护角握片，双舱隔离） |
| 控制板尺寸 | 52.0 × 78.0 × 1.6 mm，2 层 FR4，2 oz (70 µm) 厚铜，ENIG 沉金 |
| 主控与无线 | ESP32-C3-MINI-1-N4（160 MHz RISC-V，4 MB Flash，BLE 5.0 / Wi-Fi / USB-C） |
| 测压范围与传感 | 0–1000 kPa（0–145 PSI），XGZP6847A + ADS1115 16-bit I2C ADC + 冗余 ADC1 |
| 显示与交互 | 1.54" 240×240 ST7789 TFT（12° 倾斜防眩）+ 4 键（`−` / `+` / `M` / `⏻`）+ 应急白光 LED（常亮/爆闪/SOS） |
| 气泵驱动级 | IRL3803S（30V 140A 6mΩ）+ EL817S 光耦 + TC4427A 驱动 + MBRB1045CT 续流 + RC Snubber |
| 电源与保护 | 3S1P 18650（11.1V 标称 / 12.6V 上限 SELV），25A 熔断、9.3V 硬件 UVLO、9.6V 软切断、600s 过热保护 |
| 参考 BOM 成本 | 机械耗材 ¥43.02 + 气路/泵/电池/屏 ¥268.00 + 硬件与固件 电子 PCB/器件 ¥99.80 = **¥410.82**（选配 NPT 转接头 +¥12.00） |

### 4. 快速开始与使用指南

```bash
# 1. 验证硬件几何对齐、网表连通性、间距规则与嘉立创 Gerber/BOM/CPL
python3 hardware/scripts/verify_hardware.py
# 若本机已安装 KiCad 8/9 CLI，可执行官方 ERC/DRC：
bash hardware/scripts/run_kicad_cli.sh

# 2. 编译并运行固件核心 C11 单元测试（单位换算 / 5 组预设 / 两点校准 / 脉动滤波 / 定压自动停机 / 10 分钟过热 / 3S 欠压）
cmake -S firmware/airgauge-fw/tests -B build-fw-tests
cmake --build build-fw-tests
ctest --test-dir build-fw-tests --output-on-failure

# 3. 使用 ESP-IDF v5.x 编译烧录到 ESP32-C3 硬件
cd firmware/airgauge-fw && idf.py set-target esp32c3 && idf.py build flash monitor

# 4. 启动浏览器多车型胎压预设与高精度校准面板（Node.js 22+）
cd software/airgauge-app
pnpm build && pnpm test
pnpm start   # 访问 http://127.0.0.1:4173
```

### 5. 电气与压力安全注意事项

1. **安全特低电压（SELV）与过流保护**：仅使用带独立保护板与温感（NTC）的合规成品 3S1P 18650 电池组（上限 12.6V），严禁无保护电芯直连；电池端近端串联 25A 熔断器（`F1`）并使用足够截面积硅胶线束。
2. **塑料外壳严禁承压**：所有高压气路（气泵出口、三通、止回阀、传感器气嘴、独立机械泄压阀、M10×1 金属穿板快接）必须采用额定耐压金属/耐温气动件，不可用 3D 打印螺纹直接承压。
3. **热管理与工作周期**：微型直流气泵连续高背压运行温升极高，固件已强制限制单次最长 10 分钟运行 + 2 分钟强制冷却；实装测试前务必在开放台架验证泵体与 IRL3803S 温升，不可遮挡底部/背部散热格栅，勿在暴晒车厢内长期存放锂电池。
4. **胎压安全**：务必以车辆 B 柱/油箱盖原厂铭牌标称冷态胎压为准；首次实车使用前，必须使用标准胎压表完成零点与两点精度校准并在台架验证定压停机动作。

---

## English Documentation

### 1. Design Inspiration & Scope

**AirGauge Tire** addresses the top everyday usability gaps of portable digital tire inflators (inspired by the Amazon & Walmart Auto Electronics category): night-time illumination, glove-friendly controls, tilted readability, compressor piston-pulsation false shutoffs, continuous-duty thermal burnout, and managing multiple household vehicles/bicycles. Every mechanical part, schematic, PCB layout, embedded firmware module, web tool, and document is a **100% original MIT open-source design** with zero third-party trademarks or proprietary industrial designs.

### 2. Architecture & Highlights

- **Exact 结构设计 Mechanical Lock (`52.0 × 78.0 × 1.6 mm`)**: 4× Ø2.9 mm NPTH mounting holes at `(4,4), (4,74), (48,4), (48,74)` and 4× 2.5 mm SMD tactile switches at `(11.7,37.4), (40.3,37.4), (11.7,16.8), (40.3,16.8)` match `mechanical/MECHANICAL_INTERFACE.json` and `pcb_layout.dxf` with `0.000 mm` deviation.
- **KiCad 8/9 Hardware (`hardware/airgauge_pcb/`)**:
  - `ESP32-C3-MINI-1-N4` (Wi-Fi/BLE 5.0 + native USB-C) + `XGZP6847A` 0–1000 kPa (0–145 PSI) gauge sensor + `ADS1115` 16-bit I2C ADC + relief/calibration bleed channel (`J5`/`Q2`).
  - **30A Pump Stage**: `EL817S` optocoupler → `TC4427AEUA` 1.5A gate driver → `IRL3803S` (30V 140A, 6 mΩ) + `MBRB1045CT` Schottky freewheeling diode + RC snubber on 2 oz copper (`3.0 mm` high-current traces).
  - **Dual 3S UVLO & Protection**: `LM393` + `TL431` hardware 9.3V gate-drive lockout + firmware 9.6V cutoff + `25A` SMD ceramic fuse + `SMBJ15A` TVS + emergency white LED PWM driver (`Q3`).
  - Includes RS-274X Gerbers + Excellon drills (`manufacturing/airgauge_tire_gerbers.zip`) and JLCPCB SMT `jlcpcb_bom.csv` / `jlcpcb_cpl.csv`.
- **ESP-IDF Firmware (`firmware/airgauge-fw/`)**:
  - Exact 4-unit conversion (`PSI` / `BAR` / `kPa` / `kg/cm²`), 5 factory presets (`Sedan 36 PSI`, `SUV 38 PSI`, `Road Bike 85 PSI`, `MTB 40 PSI`, `Basketball 8 PSI`) + custom slots.
  - 7-tap median + adaptive EMA filter suppresses piston pulsation spikes; hysteresis deadband (`±0.5 PSI`), static hose-backpressure settle check, **10-minute (600s) overheat timeout** with 120s cooldown lockout, 3S UVLO, 135 PSI overpressure cap, and sensor-fault fail-safe.
  - Host-verifiable C11 core library (`components/airgauge_core/`) passing 7/7 strict `-Wall -Wextra -Werror -pedantic` unit test suites.
- **Browser Companion Workbench (`software/airgauge-app/`)**:
  - Zero-dependency TypeScript SPA featuring multi-vehicle preset management, zero-point & 2-point pressure calibration, firmware JSON sync export, and an offline physics inflation curve simulator (light/dark validated palette, crosshair tooltip, WCAG Table View, CSV export).

### 3. Quick Start

```bash
# Verify hardware mechanical & manufacturing integrity
python3 hardware/scripts/verify_hardware.py

# Run native firmware C11 unit tests
cmake -S firmware/airgauge-fw/tests -B build-fw-tests && cmake --build build-fw-tests && ctest --test-dir build-fw-tests --output-on-failure

# Build, test, and serve the companion web app
cd software/airgauge-app && pnpm build && pnpm test && pnpm start
```

### 4. License

Released under the [MIT License](LICENSE) — `Copyright (c) 2026 Creative Guild Contributors`.
