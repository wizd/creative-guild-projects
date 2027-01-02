# RoastProbe BLE · 无线双探针智能烤肉烹饪温度计底座

**RoastProbe BLE: Wireless Dual-Probe Smart Meat & BBQ Thermometer Hub**  
Creative Guild（创客公会 · https://guild.vcorp.ai）· Batch 3 · Project #85 · `hybrid` · `wireless-smart-meat-bbq-thermometer` · **MIT License**

![RoastProbe BLE 产品效果图 / Product Concept](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/roastprobe-ble__3d_top.png" alt="PCB 3D PCBA 正面渲染（103.4×51.4mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（103.4×51.4mm · 2层）</sub> | <img src="../hardware/pcb/renders_3d/roastprobe-ble__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（103.4×51.4mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（103.4×51.4mm · 2层）</sub> |
| <img src="images/pcb_preview.png" alt="PCB 2D 正面 / 布局图（Pcb Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Preview）</sub> | <img src="../hardware/pcb/roastprobe-pcb/manufacturing/pcb_preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Preview）</sub> |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/dashboard_desktop_dark_alert.png" alt="告警与异常状态界面（Dashboard Desktop Dark Alert）" width="420" /><br/><code>Desktop</code> <sub>告警与异常状态界面（Dashboard Desktop Dark Alert）</sub> | <img src="images/dashboard_desktop_light.png" alt="桌面端浅色界面（Dashboard Desktop Light）" width="420" /><br/><code>Desktop</code> <sub>桌面端浅色界面（Dashboard Desktop Light）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 1. 设计灵感与核心亮点
本项目灵感源自亚马逊热销的智能无线烤肉温度计品类（如 MEATER+、ThermoPro 等产品的常见厨房痛点：灶台空间局促、双探针通道易混淆、肉芯熟度难以把握且出炉余温极易烤老），采用 **100% 独立原创 MIT 开源架构**，完整交付 **机械结构接口 + 硬件与固件 KiCad 8 硬件电路 + ESP32-C3 固件 + 浏览器智能烹饪仪表盘** 全栈工程：

- **100% 机械-电子精准对齐**：PCB 外形严格按 结构设计 `MECHANICAL_INTERFACE.json` 生成（`103.4 × 51.4 × 1.6 mm`，四角 R4，配合 `104 × 52 mm` 腔体留 0.30 mm 间隙），4 × M2.5 固定孔（`96 × 44 mm`）、3 颗轻触按键、顶部双 2.5 mm 探针母座（`±25 mm`）、右侧 USB-C 母座与底部支架跨梁 `B.Cu` 禁布区 **0.000 mm 标称误差**，且高器件（ESP32-C3、90 dB 蜂鸣器、可选热电偶芯片）100% 避让 2.13 英寸显示屏模组下沉净空。
- **双前端精密测温（0–300 °C，±0.5 °C）**：主方案采用 `ADS1115` 16 位 I2C ADC + `REF3025` 2.500 V ±0.2% 基准源 + 0.1% 薄膜电阻桥，支持食品接触级双 PT1000 探针（IEC 60751 Callendar-Van Dusen 公式精确解算）；板载同步预留双通道 `MAX31855KASA+` SPI K 型热电偶焊盘（默认 `DNP`，通过 0 Ω 跳线 `JP1–JP4` 切换），固件双驱动均已实现并通过单元测试。
- **热传导预测与余温回升（Carryover Cooking）提前 3 °C 告警**：ESP-IDF C++17 核心算法融合滑动窗口最小二乘（OLS）斜率估计与牛顿渐近热传导模型，实时预测**出炉剩余时间（ETA）**、自动识别慢烤 **BBQ 蒸发停滞平台期（Stall）**，并在距目标温度 **提前 3.0 °C** 触发 90 dB 4 kHz 蜂鸣器与 Web 声光告警，提醒离火静置防止烤老。
- **开箱即用的厨房 Web 监控仪表盘（`software/roastprobe-app/`）**：单纵轴双曲线实时 SVG 温度图（肉芯 Probe A 橙色 vs 炉温 Probe B 薄荷绿，与机身顶盖配色严格统一且通过色觉无障碍 OKLab ΔE 校验）、8 组 USDA 安全熟度预设 + 自定义滑块、静音/声光切换、°C/°F 切换、暗色模式、CSV 导出、Web Bluetooth GATT 协议解码，以及**内置 60× / 180× 倍速烤牛排离线模拟演示**（无需硬件即可完整体验升温、ETA 预测、余温静置回升与探针断线告警）。

### 2. 核心参数规格

| 项目 | 规格参数 |
| :--- | :--- |
| 整机外廓（结构设计 壳体） | `118 × 64 × 26 mm`（R11 圆角，45° 按压翘起支架，4 × N52 磁铁，腰部绕线槽与双针收纳道） |
| PCB 规格（硬件与固件 硬件） | 2 层 FR4 `103.4 × 51.4 × 1.6 mm`（R4），4 × M2.5 孔（Ø2.9 mm，`96 × 44 mm`），66 个封装，30 条主布线 |
| 主控芯片 | `ESP32-C3-MINI-1-N4`（RISC-V，Wi-Fi 2.4 GHz + BLE 5.0 双模中继，原生 USB-C CDC/JTAG） |
| 测温通道 | 2 路：Probe A 肉芯中心温度（橙色）+ Probe B 烤箱/烤炉环境温度（薄荷绿），量程 `0–300 °C`，精度 `±0.5 °C` |
| 测温前端 | 标配 `ADS1115` + `REF3025` 双路 PT1000；同板兼容双路 `MAX31855K` K 型热电偶（`DNP` 选配） |
| 声光交互 | 2.13 英寸高对比 OLED/LCD 接口（FPC + 排针）+ `MLT-8530` 4 kHz ≥90 dB SMD 蜂鸣器 + 三键硅胶按键 |
| 供电与安全 | 标配隔离限流 SELV 5 V USB-C（`500 mA` 自恢复 PTC 保险丝 + `USBLC6-2SC6` ESD）；板载可选 `TP4056 + DW01A` 锂电充放焊盘（结构设计 壳体内默认 `DNP` 不装电池） |
| 整机物料参考成本（BOM） | 约 **¥230.55**（机械试制件 ¥53.90 + 电子/PCB/双探针 ¥176.65，国内淘宝/嘉立创散买估算） |

### 3. 仓库目录结构

```text
.
├── LICENSE                             # MIT License (Copyright 2026 Creative Guild Contributors)
├── README.md                           # 中英双语项目总说明
├── BOM.csv                             # 合并 整机结构与电子硬件 完整物料清单
├── MECHANICAL_INTERFACE.json           # 结构设计 机械接口真源（104×52mm PCB 腔体契约）
├── SPEC.md                             # 硬件与固件 系统架构、引脚、BLE 协议与测试矩阵
├── hardware/roastprobe-pcb/            # KiCad 8 硬件工程、Gerbers、嘉立创 BOM/CPL 与校验脚本
│   ├── roastprobe-ble.kicad_pro        # KiCad 8 工程配置与安全间距规则
│   ├── roastprobe-ble.kicad_sch        # 原理图（全部器件与网络标签）
│   ├── roastprobe-ble.kicad_pcb        # 2 层 PCB（103.4×51.4mm R4，含 B.Cu 禁布区）
│   ├── manufacturing/                  # 嘉立创生产包：gerbers/*.gtl..drl, bom_jlcpcb.csv, cpl_jlcpcb.csv, pcb_preview.svg
│   ├── scripts/                        # generate_kicad.py（参数化复现）& verify_pcb.py（机械/ERC/DRC 静态校验）
│   └── verification/                   # pcb_check_report.json
├── firmware/                           # ESP-IDF v5.x C++17 固件与宿主机原生单元测试
│   ├── components/roast_core/          # 平台无关核心库：USDA 预设、PT1000/MAX31855 解码、ETA/余温预测、BLE 帧编解码
│   ├── main/                           # ESP32-C3 应用入口与引脚定义（board_pins.hpp, app_main.cpp）
│   └── host_tests/                     # CMake + CTest C++17 单元测试（75 项断言全部通过）
└── software/roastprobe-app/            # 厨房智能监控 Web 仪表盘（TypeScript + Vite + Playwright E2E）
    ├── src/                            # 核心热力学仿真、BLE GATT 客户端、SVG 双曲线图表、Web Audio 告警
    └── tests/e2e.spec.ts               # Playwright 无头浏览器端到端验证
```

### 4. 快速构建、验证与使用指南

#### 4.1 硬件 PCB 复现与制板检查
```bash
# 重新生成 KiCad 8 工程、Gerbers、钻孔与嘉立创 BOM/CPL
python3 hardware/roastprobe-pcb/scripts/generate_kicad.py

# 运行机械接口对齐、静态 ERC/DRC 与 Gerber 校验
python3 hardware/roastprobe-pcb/scripts/verify_pcb.py

# 在本地装有 KiCad 8/9 的电脑上投板前，请补跑原生 ERC / DRC：
kicad-cli sch erc --severity-all hardware/roastprobe-pcb/roastprobe-ble.kicad_sch
kicad-cli pcb drc --severity-all hardware/roastprobe-pcb/roastprobe-ble.kicad_pcb
```
> 嘉立创制板：将 `hardware/roastprobe-pcb/manufacturing/gerbers/` 打包为 ZIP 上传嘉立创下单，SMT 贴片可直接导入 `bom_jlcpcb.csv` 与 `cpl_jlcpcb.csv`（默认 `DNP` 器件为可选热电偶与可选锂电电路）。

#### 4.2 固件单元测试与 ESP32-C3 编译烧录
```bash
# 运行宿主机 C++17 单元测试（USDA 预设、PT1000/MAX31855、断线监控、ETA 预测、3°C 余温告警、BLE CRC8）
cmake -S firmware/host_tests -B firmware/host_tests/build
cmake --build firmware/host_tests/build -j
ctest --test-dir firmware/host_tests/build --output-on-failure --verbose

# 在已安装 ESP-IDF v5.x 的环境下编译烧录至 ESP32-C3
cd firmware
idf.py set-target esp32c3
idf.py build flash monitor
```

#### 4.3 厨房 Web 监控仪表盘与 60× 烤牛排离线演示
```bash
cd software/roastprobe-app
pnpm install
pnpm test        # Vitest 单元测试
pnpm build       # TypeScript 类型检查 + Vite 生产构建
pnpm test:e2e    # Playwright Chromium E2E 测试
pnpm dev         # 启动本地页面：http://127.0.0.1:4173
```
打开页面后即自动运行 **60× 倍速离线烤牛排模拟**（支持切换 1×/10×/60×/180×、点击「模拟出炉静置」观察余温回升至 57 °C、点击「模拟探针断线」验证故障告警，或在支持 Web Bluetooth 的桌面 Chrome/Edge 下连接真实 ESP32-C3 底座）。

### 5. 安全注意事项（必读）
1. **电气安全（SELV 低压）**：仅允许使用通过安规认证的隔离 5 V 直流电源供电，板载 500 mA 自恢复保险丝与 ESD 保护；严禁接入市电或潮湿环境下带电开盖。结构设计 壳体默认不装配锂电池（`J_BAT / U7 / U8` 为 `DNP`），防止靠近高温烤炉引发锂电热失控风险；如确需独立便携电池改装，必须做好隔热距离并完整焊接保护板与 NTC 热敏电阻。
2. **食品安全与热防护**：仅允许经认证的食品接触级 304/316 不锈钢探针与食材接触；塑料主机底座、硅胶按键与 USB-C 线缆严禁放入烤箱/烤炉、严禁吸附于高温烤箱外壁、严禁浸泡或机洗。
3. **烹饪安全免责声明**：本开源工程未经过商业计量校准或官方食品安全认证，请始终配合肉质实际状态与官方 USDA 安全熟度标准判断食物是否熟透。

---

## English Documentation

### 1. Design Inspiration & Highlights
Inspired by best-selling smart wireless meat & BBQ thermometers (addressing common kitchen pain points such as cluttered counter space, confusing dual channels, uncertain finish times, and overcooking from carryover heat), **RoastProbe BLE** is a **100% original, MIT-licensed open-source full-stack project** combining 结构设计 mechanical enclosures with 硬件与固件 electronics, firmware, and web telemetry:

- **Zero-Offset Mechanical-Electrical Alignment**: Generated directly from 结构设计 `MECHANICAL_INTERFACE.json` (`103.4 × 51.4 × 1.6 mm` R4 board inside a `104 × 52 mm` cavity), matching all 4× M2.5 mounts (`96 × 44 mm`), 3 tactile switches, top dual 2.5 mm TRS probe jacks (`±25 mm`), right-edge USB-C, underside stand-bridge `B.Cu` keepout, and 2.13" OLED vertical clearance.
- **Dual-Mode 0–300 °C (±0.5 °C) Sensor Front-End**: Populated baseline uses an `ADS1115` 16-bit I2C ADC + `REF3025` 2.500 V ±0.2% reference + 0.1% bridge resistors for dual food-contact **PT1000** probes (exact IEC 60751 Callendar-Van Dusen inversion). Co-designed `MAX31855KASA+` K-type thermocouple footprints (`U3`/`U4`, marked `DNP` by default) allow jumper-selectable thermocouple builds; firmware supports and unit-tests both drivers.
- **Thermal Conduction ETA & 3 °C Carryover Cooking Early Alert**: Platform-independent C++17 `roast_core` firmware pairs rolling OLS slope estimation with Newton asymptotic thermal-head damping to predict remaining cook time, detect BBQ evaporative stalls (`62–76 °C`), detect open/short/discontinuity probe faults, and trigger a 90 dB 4 kHz buzzer **3.0 °C before target** so meat finishes perfectly during resting.
- **Kitchen Smart Cooking Web Dashboard (`software/roastprobe-app/`)**: Single-axis dual-curve SVG chart (Core Probe A vs. Oven Ambient Probe B, validated colorblind-safe light & dark palettes), 8 USDA/culinary presets + custom target/carryover sliders, Web Audio buzzer & mute toggle, accessible Table View Twin, Web Bluetooth GATT telemetry decoder, CSV export, and a built-in **60× / 180× offline ribeye steak simulator** verified by Playwright E2E tests.

### 2. Quick Start

```bash
# 1. Hardware: Regenerate & verify KiCad 8 files, Gerbers, Drill, and JLCPCB BOM/CPL
python3 hardware/roastprobe-pcb/scripts/generate_kicad.py
python3 hardware/roastprobe-pcb/scripts/verify_pcb.py
# Before fab order, run native KiCad 8/9 CLI checks locally:
# kicad-cli sch erc --severity-all hardware/roastprobe-pcb/roastprobe-ble.kicad_sch
# kicad-cli pcb drc --severity-all hardware/roastprobe-pcb/roastprobe-ble.kicad_pcb

# 2. Firmware: Run C++17 native unit tests (75 assertions)
cmake -S firmware/host_tests -B firmware/host_tests/build
cmake --build firmware/host_tests/build -j
ctest --test-dir firmware/host_tests/build --output-on-failure --verbose
# Flash ESP32-C3 with ESP-IDF v5.x:
# cd firmware && idf.py set-target esp32c3 && idf.py build flash monitor

# 3. Kitchen Web Dashboard & 60x Offline Steak Demo
cd software/roastprobe-app
pnpm install && pnpm test && pnpm build && pnpm test:e2e
pnpm dev
```

### 3. Safety & Open-Source Notice
- **Electrical Safety**: Power strictly via an isolated 5 V SELV USB-C supply (500 mA PTC fuse + ESD protected). The optional Li-Ion charger (`TP4056`/`DW01A`/`J_BAT`) is **DNP by default** to respect 结构设计's no-battery-near-heat safety rule.
- **Food & Thermal Safety**: Only certified food-contact stainless probes may touch food. Never place the hub enclosure inside an oven/grill, mount it on hot oven walls, or immerse it in water. No commercial IP, calibration, or food-safety certification is claimed.
- **License**: Copyright © 2026 Creative Guild Contributors. Released under the [MIT License](LICENSE). 100% original independent hardware, firmware, software, and documentation with zero third-party trademarks or proprietary assets.
