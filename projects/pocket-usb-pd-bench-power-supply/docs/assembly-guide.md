# MiniPSU — 口袋 USB-PD 数控可调实验电源 (1.2–20 V / 0–3 A CV·CC)
# MiniPSU — Pocket USB-PD Programmable Lab Power Supply (1.2–20 V / 0–3 A CV·CC)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Category](https://img.shields.io/badge/Category-Electronics-199e70.svg)](#)
[![Slug](https://img.shields.io/badge/Creative%20Guild-%2354%20pocket--usb--pd--bench--power--supply-3987e5.svg)](https://guild.vcorp.ai)

> **原创开源声明 / Originality Statement**：本项目属于创客公会（Creative Guild · `https://guild.vcorp.ai`）Batch 2 开源样例项目 `#54`。设计仅借鉴海外众筹口袋 USB-PD 实验电源（如 Crowd Supply Ampisu 等）的品类方向与工程师交互思路；全部原理图、4 层 PCB 布局、外壳 3D CAD、ESP-IDF C++ 固件、浏览器 WebSerial 仪表盘与文档均为 **100% 独立原创 MIT 开源设计**，不含任何第三方受版权保护的设计、商标或专有代码。

---

## 一、核心亮点 / Key Highlights

- **信用卡尺寸 4 层功率主板（86 × 54 mm）**：采用嘉立创 JLC04161H-7628 4 层叠层（`F.Cu` 信号/大电流走线、`In1.Cu` 完整地平面、`In2.Cu` VBUS/3.3V 电源平面、`B.Cu` 散热铜皮与 28 颗热过孔阵列），功率主干走线宽 2.0–2.6 mm（满足 IPC-2221 3A 连续 / 5A 峰值温升 <15 °C 裕量）。
- **宽压同步升降压 + 16-bit 精密采样**：USB-C PD 3.0 诱骗（CH224K，预留 FUSB302B I2C 封装位）+ TPS55288 4 开关同步升降压（1.20–20.00 V / 0.05–3.00 A I2C 可编程）+ INA226 16-bit 高边采样（10 mΩ 1% 2512 金属箔分流电阻，1.25 mV / 0.25 mA 分辨率）+ 双背靠背 AON6354 N-MOS 输出防反灌负载开关。
- **工程级安全交互**：1.47" 172×320 IPS 彩屏 + EC11 编码旋钮 + **独立物理红色 `OUTPUT ON/OFF` 急停键** + 4mm 红黑安全香蕉头与 XT30PW-M 双输出接口。
- **ESP-IDF C++20 固件与保护状态机**：支持恒压（CV）/ 恒流（CC）自动切换、追踪式与硬限值过压（OVP）/ 过流（OCP）/ 过温（OTP 80 °C 切断、65 °C 迟滞恢复）/ 欠压（UVLO）/ 防反灌（<-50 mA）与零延迟物理急停锁存；内置 5 组常用档位（3.3V / 5V / 9V / 12V / 19V）、梯形积分 mAh/Wh 能量计与 50 Hz USB-CDC 遥测流。
- **零安装浏览器实时功率波形仪表盘（`software/web-plotter/`）**：基于 TypeScript + Vite 构建，支持 **WebSerial API** 直连 MiniPSU（115200 bps）与 **内置离线物理演示模式**（动态阶跃负载、CC 限流折返、锂电 CC/CV 充电曲线、OVP/OCP 故障注入测试），提供电压/电流/功率三独立单轴同步波形、悬停十字准星、表格视图、一键预设下发与 CSV 导出。
- **配套可制造外壳（`.stl` / `.glb`）**：90 × 58 × 22 mm 上下两件式保护壳 + 滚花铝合金/打印旋钮帽 + 红色急停键帽（4 个独立 STL 均通过数学级 2-流形水密校验，0 破边、0 非流形边），以及 10 部件多材质 `minipsu-enclosure-assembly.glb` 整机模型。

---

## 二、核心参数规格 / Technical Specifications

| 参数 / Parameter | 规格 / Specification |
| :--- | :--- |
| 输入接口 / Input | USB-C PD 3.0 (5 V / 9 V / 12 V / 15 V / 20 V, 最高 65 W) |
| 输出电压 / Output Voltage | 1.20 V – 20.00 V（I2C 编程步进，支持升降压全覆盖） |
| 输出限流 / Current Limit | 0.05 A – 3.00 A（CV/CC 自动平滑切换） |
| 最大连续输出功率 / Max Power | 60 W（20 V PD 输入下；板温 >75 °C 建议加强对流） |
| 测量精度 / Metering | INA226 16-bit（总线电压 1.25 mV/LSB，电流 0.25 mA/LSB） |
| 保护功能 / Protections | OVP / OCP / OTP (80 °C) / UVLO (4.5 V) / 反灌保护 / 物理急停锁存 |
| 5 组预设档位 / Presets | P1: 3.3V/1.5A · P2: 5.0V/2.0A · P3: 9.0V/2.0A · P4: 12.0V/3.0A · P5: 19.0V/3.0A |
| 遥测接口 / Telemetry | ESP32-C3 原生 USB-CDC / WebSerial @ 115200 bps, 50 Hz JSONL |
| 主板尺寸 / PCB Size | 86.0 × 54.0 × 1.6 mm（4 层 FR4 沉金，28 颗热过孔） |
| 整机尺寸 / Enclosure | 90.0 × 58.0 × 22.0 mm（支持 PETG/ABS 3D 打印或 CNC 6061 铝合金） |
| 散买物料成本 / Est. BOM | ¥117.90（含 4 层板折算、全部 19 项元器件与 3D 打印外壳，见 `BOM.csv`） |

---

## 三、仓库结构 / Repository Structure

```text
.
├── LICENSE                         # MIT License (Copyright 2026 Creative Guild Contributors)
├── README.md                       # Bilingual project documentation
├── SPEC.md                         # Full architecture, pinmap, and WebSerial protocol contract
├── BOM.csv                         # Complete single-unit prototype BOM with CNY pricing
├── hardware/
│   ├── kicad/
│   │   ├── minipsu.kicad_pro       # KiCad 8/9 4-layer project & net classes
│   │   ├── minipsu.kicad_sch       # Complete schematic
│   │   ├── minipsu.kicad_pcb       # 86x54mm 4-layer routed PCB with thermal vias
│   │   └── production/             # 10 RS-274X Gerbers, 2 Excellon Drills, JLCPCB BOM & CPL
│   ├── enclosure/                  # Watertight STLs (top, bottom, knob, button) + GLB assembly
│   ├── scripts/
│   │   ├── generate_minipsu_hw.py  # Deterministic parametric hardware & CAD generator
│   │   └── verify_hardware.py      # Independent ERC/DRC/Gerber/2-manifold STL/GLB verifier
│   └── verification-report.json    # Automated hardware QA report
├── firmware/                       # ESP-IDF v5.x C++20 firmware (ESP32-C3) + native host tests
│   ├── CMakeLists.txt
│   ├── sdkconfig.defaults
│   ├── main/                       # Protection FSM, TPS55288/INA226 codecs, EnergyMeter, HAL
│   └── tests/                      # Native C++20 host unit test suite (92 assertions)
└── software/
    └── web-plotter/                # Node.js 22 / TypeScript / Vite WebSerial 50Hz Dashboard
```

---

## 四、快速上手与组装指南 / Quick Start & Assembly

### 1. 硬件打样与验证 / Hardware Fabrication & Verification

```bash
# 运行自动化硬件 ERC/DRC/Gerber/水密 3D 模型检验
python3 hardware/scripts/verify_hardware.py
```

- 将 `hardware/kicad/production/` 下的 10 个 Gerber 与 2 个钻孔文件打包为 `.zip`，上传嘉立创选择 **4 层板、1.6mm、JLC04161H-7628 叠层、哑光黑沉金**；如需贴片（SMT），直接导入 `minipsu-jlcpcb-bom.csv` 与 `minipsu-jlcpcb-cpl.csv`。
- **投板前建议**：本仓库 KiCad 工程由参数化脚本生成并通过独立几何/电气脚本 0 错误检验；在正式投板前，请在本机 KiCad 8/9 中执行一次官方复核：
  ```bash
  kicad-cli sch erc hardware/kicad/minipsu.kicad_sch
  kicad-cli pcb drc hardware/kicad/minipsu.kicad_pcb
  ```
- **外壳打印与组装**：使用 PETG 或 ABS（0.2 mm 层高、3 层壁厚、25% 填充）打印 `hardware/enclosure/` 下 4 个 STL 部件（或导出至 CNC 加工 6061 铝合金）。将 1.5 mm 导热硅胶垫贴在 TPS55288 与底壳之间，用 4 颗 M2.5×12 mm 沉头螺丝穿过四角固定即可。

### 2. 固件测试与烧录 / Firmware Host Tests & ESP-IDF Flash

```bash
# 1) 在任意 Linux/macOS/Windows 主机运行完整 C++20 保护状态机与协议单元测试（92 项断言）
cmake -S firmware/tests -B firmware/tests/build
cmake --build firmware/tests/build
ctest --test-dir firmware/tests/build --output-on-failure

# 2) 使用 ESP-IDF v5.x 编译并烧录至 ESP32-C3（需本机安装 ESP-IDF 工具链）
cd firmware
idf.py set-target esp32c3
idf.py build flash monitor
```

### 3. 启动浏览器实时功率波形仪表盘 / Run Web Plotter Dashboard

```bash
cd software/web-plotter
pnpm install
pnpm run check   # TypeScript 类型检查 + 协议/仿真单元测试 + Vite 生产构建
pnpm run dev     # 打开 http://127.0.0.1:4173 （默认自动进入 50Hz 离线演示模式）
```

使用 Chrome/Edge 连接真实 MiniPSU 硬件时，点击右上角 **Connect WebSerial** 选择 ESP32-C3 USB-CDC 串口（115200 bps）即可切换至实时硬件 50 Hz 遥测与双向程控。

---

## 五、开源协议 / License

本项目采用 [MIT License](LICENSE) 开源（`Copyright (c) 2026 Creative Guild Contributors`），欢迎自由复刻、修改与商用，保留版权声明即可。