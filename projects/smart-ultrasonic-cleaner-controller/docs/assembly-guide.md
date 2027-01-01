# CleanTimer Ultra — 智能除气定时超声波清洗机控制模组
**CleanTimer Ultra: Smart Degas/Sweep Digital Ultrasonic Cleaner Controller**

> **创客公会（Creative Guild · [guild.vcorp.ai](https://guild.vcorp.ai)）开源硬件样例项目 #79**
> - **Slug**: `smart-ultrasonic-cleaner-controller` · **分类 / Category**: `electronics`
> - **开源协议 / License**: MIT License (`Copyright (c) 2026 Creative Guild Contributors`)
> - **原创声明 / Originality**: 灵感源自海外亚马逊/沃尔玛热销数字超声波清洗机品类方向与创客痛点（眼镜首饰/PCB 助焊剂/3D 打印树脂清洗），所有电路原理图、PCB 版图、3D 外壳几何、ESP-IDF 固件及 Web 工艺管理台均为 **100% 独立原创 MIT 开源设计**，不含任何第三方受版权保护商标或外观。

---

## 1. 设计灵感与核心痛点解决 / Design Motivation & Highlights

市售入门级超声波清洗机常存在三大痛点：① 仅支持粗放机械定时，缺少**脉冲除气（Degas）**模式，导致清洗槽内形成驻波盲区与微气泡屏障，PCB 芯片底部助焊剂与喷嘴深孔难以洗净；② 温控粗放或无干烧保护，易损坏光学镀膜、引发 SLA 酒精洗液隐患或烧毁换能器；③ 高低压混装在廉价单面板上，DIY 改装风险高。

**CleanTimer Ultra** 采用「**SELV 5V 低压智能控制面板 + 100% 物理光耦隔离驱动外置成品 SSR**」架构，让创客与实验室安全、低成本地将任意不锈钢超声清洗槽升级为专业级智能除气恒温清洗系统：

- **100% 物理电气隔离硬件（KiCad 8/9 · 96×48mm）**：整块控制板仅跑 5V/3.3V 安全特低电压（SELV），通过 2 路 `TLP185 / PC817C`（3750 Vrms 隔离耐压）与 **6.6 mm 净空爬电隔离带 + 3 段 Edge.Cuts 空气铣槽**严格隔离外置成品直流触发固态继电器（3–32 VDC 控制回路），**高压市电绝不进入控制面板**。
- **ESP32-C3 + 完整传感与人机交互**：集成 `1.3" SH1106/SSD1306 I2C OLED` 倒计时与水温屏、防水型 `EC11` 旋转编码器、蜂鸣提示器、`DS18B20` 防水探头（兼容 `NTC 10kΩ`）、以及常闭失效安全型**液位干烧浮球开关**。
- **ESP-IDF 专业工艺固件（5 套内置工艺 + 双重硬互锁）**：
  1. **眼镜 / 光学镜片温和洗（3 min）**：连续温和超声，关闭加热保护镜片镀膜；
  2. **PCB 助焊剂脉冲除气（5 min · 40°C）**：**通 3s / 停 1s（75% 占空比）**脉冲除气，消除驻波盲区；
  3. **金属表带 / 3D 打印喷嘴温控洗（8 min · 45°C）**：4s/1s 扫频脉冲 + 离散抗饱和 PID 恒温；
  4. **SLA 光固化树脂后处理（6 min）**：5s/2s 柔和脉冲保护薄壁支撑，遵循 IPA 防燃安全规范默认锁定无加热（水洗树脂限温 ≤ 40°C）；
  5. **首饰 / 精密五金两段深洗（10 min · 50°C）**：前 2 分钟 3s/1s 深度除气，后 8 分钟 5s/1s 高能恒温清洗。
  - **强制安全互锁**：槽体水温 `≥ 60.0°C` 零延迟强制切断双路 SSR 并锁死（降温 `< 55.0°C` 且人工确认后方可解锁）；浮球干烧（断线即触发）防误触 300ms 消抖后立即断电锁定。
- **20° 防溅水斜面前控制面板 3D 外壳（`.stl` / `.glb`）**：顶部集成防溅滴水檐、OLED 透明亚克力视窗框、硅胶防溅密封槽与铝合金滚花旋钮帽，12 个子几何体全部通过严格半边流形水密校验（0 边界边、0 非流形边）。
- **浏览器清洗工艺管理台与实时仿真器（`software/cleantimer-ui/`）**：基于 TypeScript + React + Vite，支持可视化调整除气占空比与方波预览、新建/导出 ESP32-C3 JSON 配方包、1×/10×/30× 实时 PID 与 OLED 镜像仿真、一键干烧/60°C 超温互锁演练及清洗台账 CSV 导出。

---

## 2. 技术规格 / Technical Specifications

| Parameter / 参数 | Specification / 规格 |
| :--- | :--- |
| **Control MCU / 主控芯片** | ESP32-C3-MINI-1-N4 (RISC-V 160 MHz, 4 MB Flash, Wi-Fi/BLE 5.0, USB-Serial/JTAG) |
| **Board Size / PCB 尺寸** | `96.0 × 48.0 mm`, 2-Layer FR-4 1.6 mm, 4× M3 mounting holes |
| **Logic Power / 控制供电** | 5V DC via USB-C (500 mA PTC polyfuse + SMBJ5.0A TVS + ME6211C33 3.3V LDO) |
| **Isolated SSR Outputs / 隔离输出** | 2× 3750 Vrms Optocoupler (`U3` Ultrasonic, `U4` Heater) → 5.08 mm pluggable terminal blocks (`J6`, `J7`), **≥ 6.6 mm creepage + milled air-gap slots** |
| **Temperature Probe / 测温探头** | Waterproof Stainless `DS18B20` (GPIO1 1-Wire) + optional `NTC 10kΩ` (GPIO0 ADC) |
| **Dry-Run Sensor / 干烧保护** | Fail-safe Active-LOW Float Switch (GPIO2, open-circuit / dry = immediate fault lockout) |
| **Display & Input / 显示与旋钮** | 1.3" 128×64 I2C OLED (`SH1106/SSD1306`) + Waterproof EC11 Rotary Encoder + 5V Buzzer |
| **Thermal Safety / 热安全上限** | PID Setpoint ceiling `≤ 58.0°C`; Hard Cutoff Lockout `≥ 60.0°C` (manual reset `< 55.0°C`) |
| **Enclosure / 防溅外壳** | `108 × 62 × 48.5 mm` 20° slanted PETG/ABS housing (`cleantimer-front-panel.stl` / `.glb`) |
| **Estimated Single-Unit BOM / 散买成本** | **¥123.35 CNY**（含嘉立创打样、ESP32-C3、外置双路成品 SSR、探头、浮球与 3D 打印外壳） |

---

## 3. 仓库目录结构 / Repository Layout

```text
.
├── LICENSE                          # Standard MIT License
├── README.md                        # Bilingual project documentation (this file)
├── BOM.csv                          # Complete retail BOM in CNY (Taobao/JLCPCB/1688)
├── SPEC.md                          # Architecture, pinout, safety & test contract
├── hardware/
│   ├── kicad/                       # KiCad 8/9 project (.kicad_pro/.kicad_sch/.kicad_pcb) & verifier
│   ├── manufacturing/               # RS-274X Gerbers, Excellon Drills, Gerber ZIP, JLCPCB BOM & CPL
│   └── enclosure/                   # Parametric watertight 3D STL/GLB & mesh audit specs
├── firmware/
│   ├── CMakeLists.txt               # ESP-IDF v5.x root project
│   ├── main/                        # C11 FSM, 5 profiles, Degas engine, PID heater, safety interlock, OLED UI
│   └── tests/                       # Native host C11 unit test suite (cmake + ctest)
└── software/
    └── cleantimer-ui/               # TypeScript + React + Vite Recipe Studio, Simulator & Playwright E2E
```

---

## 4. 快速上手与组装指南 / Quick Start & Assembly Guide

### 4.1 PCB 制板与贴片 / PCB Fabrication & Assembly
1. 将 `hardware/manufacturing/gerbers/cleantimer-ultra-gerbers.zip` 上传至嘉立创（JLCPCB），选择 2 层 FR-4 1.6 mm 板厚（注意开启槽孔/铣槽加工）。
2. 如需 SMT 贴片，直接导入 `hardware/manufacturing/jlcpcb-bom.csv` 与 `hardware/manufacturing/jlcpcb-cpl.csv`（均已匹配立创商城 LCSC 料号）。
3. 手工焊接插件连接器（`J2` OLED、`J3–J5` 传感器端子、`J6–J7` 5.08mm 隔离输出端子、`SW1` 防水编码器、`BZ1` 蜂鸣器）。
4. 本地校验工程完整性：
   ```bash
   python3 hardware/kicad/scripts/verify_kicad.py
   ```

### 4.2 3D 外壳打印与防水装配 / 3D Enclosure Printing
1. 使用 PETG 或 ABS（建议 0.20 mm 层高、4 层壁厚、25% 填充）打印 `hardware/enclosure/cleantimer-front-panel.stl`。
2. 在底盖与 OLED 视窗槽嵌入 2 mm 硅胶防水条；使用 4× M3×8 不锈钢螺丝固定 PCB。

### 4.3 固件编译与单元测试 / Firmware Build & Unit Tests
- **运行本机 C11 单元测试（状态机、除气脉冲、PID 温控、60°C/干烧安全互锁）**：
  ```bash
  cd firmware/tests
  cmake -B build -S . && cmake --build build && ctest --test-dir build --output-on-failure
  ```
- **编译并烧录至 ESP32-C3（需本地安装 ESP-IDF v5.x）**：
  ```bash
  cd firmware
  idf.py set-target esp32c3
  idf.py build flash monitor
  ```

### 4.4 启动浏览器清洗工艺管理台 / Launch Web Recipe Studio
```bash
cd software/cleantimer-ui
pnpm install
pnpm test        # Run Vitest domain & simulator unit tests
pnpm dev         # Open http://127.0.0.1:4173
```

---

## 5. 电气与化学品安全注意事项 / Critical Safety Warnings

> **WARNING / 安全红线（请务必遵守）**：
> 1. **严禁将 110V/220V 市电直接接入本控制板！** `J6` 与 `J7` 仅用于驱动外置具有 UL/CE 认证的**低压直流触发型固态继电器（3–32 VDC Input SSR）**，高压换能器驱动板与加热片必须独立安装在带可靠保护接地（PE）的金属机壳/隔离盒内。
> 2. **易燃清洗剂（IPA/乙醇/丙酮）严禁直接倒入开放式加热超声槽！** 清洗 SLA 光固化树脂件时，请务必采用**密封耐溶剂玻璃瓶/PP 内杯 + 外槽纯水间接水浴法**，并保持本固件默认锁定的「无加热模式」。
> 3. **禁止空槽干烧运行**：首次通电前请测试液位浮球开关逻辑（缺水断开必须立即触发 `DRY_RUN_FLOAT` 锁定且双路 SSR 断电）。

---

## 6. 开源协议 / License

本项目采用标准 **MIT License** 开源，完整条款见 [LICENSE](./LICENSE)。欢迎创客公会社区自由复刻、改进与二次开发。
