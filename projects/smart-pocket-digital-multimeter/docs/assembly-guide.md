# PocketMeter DMM — 口袋智能自动量程低压数字万用表

> **Creative Guild 创客公会 · Open-Source Hardware & Software Sample Project #72**
> Slug: `smart-pocket-digital-multimeter` · Category: `electronics` · License: **MIT**

> ⚠️ **CRITICAL SAFETY NOTICE / 重要安全声明（SELV ONLY）**
> 本仪表为 **安全特低电压（SELV）** 创客调试工具，**严格限额 0–36V DC / 25Vrms AC、最大 2A（PTC 自恢复保险丝限流）**。
> **严禁接入市电（110V / 220V / 240V AC）或任何高压/高能电池直连短路场景！**
> This instrument is strictly rated for **Safety Extra-Low Voltage (SELV) 0–36 V DC / 25 Vrms AC max, 2 A PTC-fused max**. **NEVER connect to AC mains (110 V / 220 V / 240 V).**

---

## 1. 设计灵感与原创声明 / Inspiration & Originality

- **品类灵感 / Category Inspiration**：汲取亚马逊与沃尔玛工具类畅销自动量程万用表（AstroAI / Klein Tools auto-ranging DMMs）的品类方向与创客核心痛点——传统台式/便携表笨重、无电脑实时趋势记录、弱电调试（树莓派/Arduino/ESP32）缺乏低电压高分辨率与安全限流保护。
- **100% 独立原创 MIT 开源 / 100% Original MIT Design**：本项目所有电路原理图、108×52 mm PCB 版图、防滑人体工学外壳 3D 几何结构（STL/GLB）、ESP-IDF 固件及浏览器大屏记录仪代码均为 100% 独立原创 MIT 开源工程，不包含任何第三方商标、Logo 或受版权保护的专有外观。

---

## 2. 核心亮点 / Key Features

1. **精密安全低压硬件（KiCad 8 · 108×52 mm 双层板）**：
   - **主控与无线**：`ESP32-C3-MINI-1-N4`（RISC-V 160 MHz、BLE 5.0、原生 USB-Serial/JTAG）
   - **16-bit 差分采集**：`ADS1115IDGSR`（860 SPS、I2C、差分 AIN0–AIN1 采集电压/电阻/二极管，AIN2 采集电流）
   - **精密 0.1% 自动量程分压网络**：`TMUX1204` 低漏电模拟开关自动切换 `0–3.3V`（1:1 直通）与 `0–36V`（12:1 精密 0.1% 薄膜电阻分压）+ `SMBJ36A` TVS + `BAT54S` 钳位保护
   - **恒流/比例式电阻与二极管级**：`REF3030` 3.000 V 基准 + `MCP6002` 缓冲 + `TMUX1204` 切换 0.1% 参考电阻（1 Ω – 1 MΩ 测量 & 1 mA 二极管正向压降 Vf）
   - **高速通断蜂鸣器**：4 kHz 贴片蜂鸣器（`MLT-7525` + `2N7002`），实测算法响应 `< 20 ms`（50 Ω 吸合 / 55 Ω 释放滞回）
   - **0–2A 安全电流档**：`MF-MSMF200/24` 2 A 自恢复 PTC + `0.100 Ω 1% 1W` 开尔文检流电阻 + `INA180A1`（20 V/V）
   - **频率 / PWM 占空比保护口**：10 kΩ 限流 + `BAT54S` 钳位 + `SN74LVC1G17` 施密特整形输入（1 Hz – 100 kHz）
   - **单手交互与供电**：1.47" 172×320 `ST7789` IPS 高亮彩屏 + 3 颗单手按键（`HOLD` / `MODE` / `RANGE`）+ 3 颗 4 mm 安全护套表笔插孔 + USB-C（`TP4056` + `DW01A/FS8205A` + 1000 mAh 锂电）
2. **防滑口袋便携外壳（Manifold3D 水密参数化 CAD）**：
   - 上壳、下壳、3 颗分色按键帽与安全橙防滑 TPU 护套（`.stl` 可直接 3D 打印，`.glb` 含多材质 3D 装配预览），全部通过 100% 水密流形校验。
3. **ESP-IDF C/C++17 测量固件（`firmware/`）**：
   - 电压/电阻/电流多档滞回自动量程防抖、`< 20 ms` 通断判定、低电压真有效值（True-RMS / AC-RMS / 峰值 / 波峰因数）滑动统计、`HOLD` / `REL Δ`、SELV >36 V / >2 A 硬锁告警、每档增益/偏置校准表，以及 WebSerial / BLE NDJSON 实时推流。
4. **浏览器智能大屏记录仪（`software/pocketmeter-web/`）**：
   - 零安装打开即用，支持 **WebSerial 115200 实时双向控制** + **9 种离线模拟测试信号预设**（MCU 3.3V 压降、3.3V↔12V 自动量程、12Vrms AC、1 kHz PWM、通断蜂鸣、4.7 kΩ 电阻、硅二极管、0–2A USB-C 负载瞬变、>36V SELV 安全演练）。
   - 大字号主读数、单 Y 轴无障碍色盲安全实时折线图（明/暗主题 + 数据表视图）、高低阈值语音/声音告警与 RFC 4180 CSV 一键导出。

---

## 3. 技术规格 / Specifications

| Parameter / 参数 | Specification / 规格 |
| :--- | :--- |
| Safety Rating / 安全等级 | **SELV Only: 0–36 V DC / 25 Vrms AC Max, 2 A PTC Fused (NO MAINS AC)** |
| DC Voltage / 直流电压 | Auto-range `0–3.3 V` (0.125 mV/LSB) & `0–36.0 V` (1.5 mV/LSB), 0.1% divider |
| AC Voltage (True-RMS) | `0–25.0 Vrms` low-voltage waveform statistics (DC mean, AC-RMS, True-RMS, Vpp) |
| Resistance / 电阻 | `1 Ω – 1 MΩ` across 5 auto-ranges (`200 Ω / 2 kΩ / 20 kΩ / 200 kΩ / 1 MΩ`) |
| Continuity / 通断蜂鸣 | `< 50 Ω` on / `> 55 Ω` off hysteresis, `< 20 ms` detection latency, 4 kHz tone |
| Diode Test / 二极管 | `0–3.0 V` forward voltage drop (`Vf`), open/reverse `OL` indicator |
| DC Current / 直流电流 | `0–200 mA` & `0–2.00 A` auto-range (`0.100 Ω` shunt + `INA180A1` + 2 A PTC) |
| Freq / PWM Duty | `1 Hz – 100 kHz`, `0–100%` duty cycle, Schmitt-triggered protected input |
| Display & UI | 1.47" 172×320 IPS TFT (`ST7789V3`), 3 one-handed keys (`HOLD` / `MODE` / `RANGE`) |
| Connectivity | USB-C (500 mA charging + WebSerial 115200 NDJSON) & BLE 5.0 GATT Notify |
| PCB & Enclosure Size | PCB `108.0 × 52.0 × 1.6 mm` (2-layer); Housing w/ bumper `126.4 × 66.4 × 25.1 mm` |
| Est. DIY BOM Cost | ~¥102.75 CNY / unit (see `BOM.csv`) |

---

## 4. 目录结构 / Repository Layout

```text
├── LICENSE                              # Standard MIT License
├── README.md                            # Bilingual project guide (this file)
├── BOM.csv                              # Retail maker BOM (Taobao / LCSC / JLCPCB)
├── SPEC.md                              # System architecture & telemetry contract
├── hardware/
│   ├── kicad/                           # KiCad 8 project (.kicad_pro/.kicad_sch/.kicad_pcb)
│   ├── fabrication/                     # RS-274X Gerbers, Excellon .drl, zip, JLC BOM/CPL, ERC/DRC JSON
│   ├── enclosure/                       # Watertight .stl (top/bottom/buttons/bumper/assembly) & .glb
│   └── scripts/                         # Reproducible Python hardware, verifier, and CAD generators
├── firmware/
│   ├── CMakeLists.txt & sdkconfig.defaults   # ESP-IDF v5.x ESP32-C3 project
│   ├── main/                            # pocketmeter_core.hpp/.cpp, hardware_hal.hpp, main.cpp
│   └── host_tests/                      # Native C++17 CTest unit test suite (7 test suites)
└── software/
    └── pocketmeter-web/                 # TypeScript + Vite WebSerial & Offline Simulator Logger
```

---

## 5. 快速上手与复现 / Quickstart & Reproduction

### 5.1 PCB 打样与 3D 外壳打印 / Fabrication & 3D Printing
1. 将 `hardware/fabrication/pocketmeter-dmm-gerbers.zip`、`jlc_bom.csv`、`jlc_cpl.csv` 上传至嘉立创（JLCPCB）2 层板 1.6 mm 打样与 SMT 贴片；可在 KiCad 8/9 中打开 `hardware/kicad/pocketmeter-dmm.kicad_pro` 复查。
2. 3D 打印外壳：
   - `pocketmeter-top-shell.stl` & `pocketmeter-bottom-shell.stl`：PLA+ / PETG，0.2 mm 层高，3 圈外壁，20% 填充
   - `pocketmeter-buttons.stl`：PLA+ / PETG，0.16 mm 层高
   - `pocketmeter-bumper.stl`：推荐 95A TPU（安全橙），提供防滑减震保护
3. 组装：压入 4 颗 M2.5 热熔螺母 → 焊装 1.47" IPS 屏与 3 颗 4 mm 安全护套香蕉座 → 放入 603048 锂电池并接 JST-PH → 锁紧 4 颗 M2.5×12 螺丝 → 套入防滑护套。

### 5.2 固件编译与单元测试 / Firmware Build & Unit Tests
```bash
# 1) 在本机运行 C++17 核心测量算法与校准/滞回单元测试（无需 ESP-IDF）
cmake -S firmware/host_tests -B build-fw-tests
cmake --build build-fw-tests
ctest --test-dir build-fw-tests --output-on-failure

# 2) 在已安装 ESP-IDF v5.x 的环境下编译烧录至 ESP32-C3
cd firmware
idf.py set-target esp32c3
idf.py build flash monitor
```

### 5.3 浏览器大屏记录仪 / Web Telemetry Logger
```bash
cd software/pocketmeter-web
pnpm install
pnpm test        # 运行 Vitest 单元测试
pnpm build       # 构建生产静态产物 dist/
pnpm dev         # 启动本地服务 http://127.0.0.1:4173（默认开启离线模拟信号模式）
```

---

## 6. 开源协议 / License

本项目基于 **MIT License** 开源发布，详见 [LICENSE](./LICENSE)。
Copyright (c) 2026 Creative Guild Contributors.
