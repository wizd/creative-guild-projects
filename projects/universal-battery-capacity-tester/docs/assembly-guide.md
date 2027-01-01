# CellCheck Pro — 四通道万能电池内阻与容量测试仪
# CellCheck Pro: 4-Channel Smart AA/AAA/18650/21700 Battery Capacity & DC-IR Analyzer

> **Creative Guild (创客公会 · https://guild.vcorp.ai) Batch 3 #67**  
> Slug: `universal-battery-capacity-tester` · Category: `electronics` · License: **MIT**

---

## 中文说明

### 1. 设计灵感与项目定位
灵感源自亚马逊与沃尔玛常年热销的万能数字 LCD 电池测试仪与 18650 容量分析仪品类痛点：市面廉价测试仪往往只能测开路电压（虚电严重，无法识别内阻老化），而多通道专业容量仪又缺乏 PC 曲线对比与批量分级标签打印能力。

**CellCheck Pro** 是一套 **100% 独立原创、MIT 开源** 的桌面级 4 通道全化学类型电池体检仪，将低成本开源硬件（单台 DIY 物料成本约 **¥90**）、高精度 16-bit 采样、两步脉冲直流内阻（DC-IR）算法、恒流电子负载、3D 打印 15° 倾斜测试底座与零安装浏览器 WebSerial 分析面板整合为完整方案。

### 2. 核心亮点
- **4 通道独立测试，全主流圆柱电池兼容**：同时测试 AA / AAA（1.2V NiMH、1.5V 碱性）及 18650 / 21700（3.7V Li-ion、3.2V LiFePO4）。
- **16-bit 高精度电压采样 + 可调恒流负载**：ESP32-C3 主控 + ADS1115 16-bit ADC（0.1875 mV/LSB）+ 4 路独立运放（LM324）+ IRLZ44N MOSFET + 1Ω 5W 功率电阻，每路 `0.1A–1.0A` 闭环恒流放电。
- **三重硬件安全防护**：4 路独立有源防反接电路（LM393 + AO3400，低至 0.8V 镍氢电池亦可导通，反接完全关断）+ 4 路 10kΩ NTC 实时测温（≥65°C 立即断载并满速散热）+ 5V USB-C SELV 安全特低电压供电。
- **智能算法与自动健康分级**：自动识别 4 种电池化学类型、两步脉冲法精准测量直流内阻（mΩ）、梯形积分计算真实容量（mAh）与能量（Wh），自动评定 **A / B / C / 报废（SCRAP）** 四级健康度。
- **开箱即用的浏览器面板（`software/cellcheck-web/`）**：支持 Chrome/Edge WebSerial 实时采集控制与**离线 4 槽物理模拟放电演示模式**，提供色盲安全 4 通道电压-容量/能量/时间对比曲线、批量打印电池健康分级贴纸与 JSON/CSV 完整数据导出。

### 3. 技术参数规格
| 参数项 | 规格指标 |
| :--- | :--- |
| PCB 尺寸与层数 | `118.0 mm × 76.0 mm`，2 层 FR-4，1.6 mm 板厚，1 oz 铜厚 |
| 主控芯片 | ESP32-C3-MINI-1（RISC-V 160 MHz，原生 USB-Serial/JTAG） |
| 电压采样精度 | ADS1115 16-bit ADC，±6.144V 量程，0.1875 mV/LSB |
| 放电通道与电流 | 4 路独立恒流电子负载，单路 `0.10 A – 1.00 A` 可调（步进 50 mA） |
| 支持化学类型与截止电压 | NiMH 1.2V (0.90V) / 碱性 1.5V (0.90V) / LiFePO4 3.2V (2.50V) / Li-ion 3.7V (3.00V) |
| DC-IR 内阻测量 | 两步脉冲法（`0.10A -> 0.50A`，150ms 稳态中值滤波），分辨率 `0.5 mΩ` |
| 安全保护 | 4 路有源防反接、4 路 NTC 过温断载（65°C 阈值 / 50°C 迟滞恢复）、3 拍欠压防抖 |
| 供电与交互 | USB-C 5V/3A（SELV）、1.3" SH1106 OLED 屏、4 颗通道状态 LED、5V 4010 温控风扇 |
| 桌面底座 | 15° 人体工学倾斜 3D 打印底座（`130×92×46 mm`，STL + GLB） |

### 4. 仓库目录结构
```text
.
├── LICENSE                        # 标准 MIT 开源协议
├── README.md                      # 中英双语项目说明
├── BOM.csv                        # 完整散买物料清单（CNY）
├── SPEC.md                        # 完整硬件/固件/软件工程规格书
├── hardware/
│   ├── kicad/                     # KiCad 8/9 原理图 (.kicad_sch)、PCB (.kicad_pcb) 与工程 (.kicad_pro)
│   ├── fab/gerber/                # 嘉立创可直接下单的 RS-274X Gerber + Excellon 钻孔包
│   ├── fab/jlcpcb/                # 嘉立创 SMT BOM (bom_jlcpcb.csv) 与坐标文件 (cpl_jlcpcb.csv)
│   ├── enclosure/                 # 15° 倾斜桌面底座 3D 模型 (.stl & .glb)
│   └── scripts/                   # 硬件一致性校验与 3D 底座参数化生成脚本
├── firmware/                      # ESP-IDF v5.x C/C++ 固件源码与宿主机 C++17 单元测试
└── software/cellcheck-web/        # TypeScript + Vite WebSerial 与离线 4 槽模拟放电分析面板
```

### 5. 快速上手与组装指南
1. **PCB 打样与贴片**：上传 `hardware/fab/gerber/cellcheck-pro-gerber.zip` 至嘉立创打样，可选上传 `hardware/fab/jlcpcb/bom_jlcpcb.csv` 与 `cpl_jlcpcb.csv` 进行基础库贴片，手工焊接 `1Ω 5W` 功率电阻、`IRLZ44N`、OLED 屏与电池弹簧座。
2. **打印桌面底座**：使用 `hardware/enclosure/cellcheck-pro-dock.stl`（建议 PLA+ 或 PETG，0.2 mm 层高，20% 填充，无需支撑），压入 4 颗 M3×5 热熔螺母，装入 4010 5V 风扇并锁紧 PCB。
3. **烧录 ESP-IDF 固件**：
   ```bash
   cd firmware
   idf.py set-target esp32c3
   idf.py build flash monitor
   ```
   宿主机直接运行核心算法单元测试（无需硬件）：
   ```bash
   make -C firmware/tests test
   ```
4. **启动浏览器分析面板**：
   ```bash
   cd software/cellcheck-web
   pnpm install
   pnpm dev
   ```
   打开浏览器即可直接体验 **离线 4 槽模拟放电演示模式**，或使用 USB-C 连接硬件点击 **连接 WebSerial** 实时采集。

### 6. 安全注意事项（必读）
- **SELV 安全供电**：仅使用合规 5V/2A–3A USB-C 电源供电，严禁接入高于 5.5V 的外部电源。
- **发热防护**：4 通道满载 1A 放电时，`1Ω 5W` 功率电阻与 `IRLZ44N` 表面温升显著，**必须安装 4010 散热风扇**，测试期间切勿徒手触摸功率电阻与 MOSFET 散热区。
- **锂电池安全**：严禁对破皮、鼓包、漏液或开路电压低于 `2.5V` 的受损 18650/21700 锂电池进行大电流放电测试；本设备为**纯放电测试仪，不含充电电路**。
- **原创与开源声明**：本项目仅借鉴消费电子热销品类方向与用户痛点，所有原理图、PCB、3D 结构、固件与前端代码均为 100% 独立原创 MIT 开源作品，不含任何第三方商标或专有外观。

---

## English Documentation

### 1. Overview & Motivation
Inspired by the everyday utility of Amazon & Walmart best-selling universal digital battery testers and 18650 capacity analyzers, **CellCheck Pro** is a **100% original, MIT-licensed open-source** 4-channel smart battery analyzer designed for home labs and electronics benches (~$12.5 USD DIY BOM).

Unlike simple voltage-only testers that miss high-IR "zombie" cells, CellCheck Pro combines **16-bit ADC voltage sensing**, **two-step pulse DC internal resistance (DC-IR)** measurement, **4 independent 0.1A–1.0A constant-current electronic loads**, **hardware reverse-polarity & NTC thermal shutdown**, a **3D-printable 15° ergonomic desktop dock**, and a **zero-install WebSerial browser dashboard** with offline 4-slot discharge simulation and printable grading stickers.

### 2. Key Features
- **Universal 4-Channel Compatibility**: Tests AA/AAA (1.2V NiMH, 1.5V Alkaline) and 18650/21700 (3.7V Li-ion, 3.2V LiFePO4) simultaneously.
- **Precision Analog Front-End**: ESP32-C3 + ADS1115 16-bit ADC (`0.1875 mV/LSB`) + 4× closed-loop op-amp CC loads (`LM324 + IRLZ44N + 1Ω 5W` wirewound sense resistors).
- **Hardware-First Protection**: 4× active reverse-polarity gates (`LM393 + AO3400A`, operable down to 0.8V NiMH cells), 4× `10kΩ B3950` NTC thermal sensors (`65°C` trip / `50°C` hysteresis), 5V USB-C SELV supply, and PWM-controlled 4010 cooling fan.
- **Smart ESP-IDF C++ Firmware**: Auto-chemistry detection, two-step pulse DC-IR (`mΩ`), trapezoidal `mAh` / `Wh` discharge integration, 3-tick debounced cutoff FSM, and automated **A / B / C / SCRAP** health grading with full host-compiled C++17 unit test coverage.
- **Interactive Web Dashboard (`software/cellcheck-web/`)**: Live WebSerial (115200 baud NDJSON) + **offline 4-slot simulated discharge demo**, colorblind-safe discharge curves (`Voltage` vs `mAh` / `Wh` / `Time`), printable adhesive battery grade labels, and one-click JSON/CSV export.

### 3. Quick Start
- **Firmware unit tests (host `g++`)**:
  ```bash
  make -C firmware/tests test
  ```
- **Web Dashboard**:
  ```bash
  cd software/cellcheck-web
  pnpm install
  pnpm test
  pnpm dev
  ```
- **Fabrication**: Order the 118×76 mm 2-layer PCB directly using `hardware/fab/gerber/cellcheck-pro-gerber.zip` and JLCPCB SMT files in `hardware/fab/jlcpcb/`, and 3D-print `hardware/enclosure/cellcheck-pro-dock.stl` in PLA+ or PETG.

### 4. Safety & License
- Powered strictly via **5V USB-C SELV** (discharge-only analyzer; no charging circuit).
- Always run with the 5V 4010 fan installed; power resistors and MOSFETs become hot during 1A discharge. Never discharge swollen, damaged, or leaking Li-ion cells.
- Released under the **MIT License** (`Copyright (c) 2026 Creative Guild Contributors`).
