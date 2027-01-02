# WattMeter PD — 开源 USB-C PD 3.1 (140W / 28V·5A) 在线功率计与 E-Marker 线缆检测仪

**WattMeter PD: Open-Source Inline USB-C PD 3.1 (28V/5A 140W) Power Meter, Ripple Oscilloscope & E-Marker Cable Tester**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Creative Guild](https://img.shields.io/badge/Creative%20Guild-Batch%203%20%2366-199e70.svg)](https://guild.vcorp.ai)
[![Hardware](https://img.shields.io/badge/KiCad-8%2F9%204--Layer%202oz-3987e5.svg)](./hardware/kicad/)
[![Firmware](https://img.shields.io/badge/ESP--IDF-ESP32--C3%20C%2B%2B17-d95926.svg)](./firmware/)

---

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="assembly/assembly_00_exploded_master.png" alt="00 总装爆炸图、01–07 零件与 R1 放大（Gerber/结构 HOLD）" width="420" /><br/><code>爆炸图</code> <sub>00 总装爆炸图、01–07 零件与 R1 放大（Gerber/结构 HOLD）</sub> | <img src="assembly/assembly_step_01_pcb_ports.png" alt="01 主板、J1/J2 槽口与 37.0×21.6 孔位干配（背面 J3 复核）" width="420" /><br/><code>Step 01</code> <sub>01 主板、J1/J2 槽口与 37.0×21.6 孔位干配（背面 J3 复核）</sub> |
| <img src="assembly/assembly_step_02_oled_buttons.png" alt="02 1.14&quot; IPS 屏 J4 8P FPC 与 SW1 侧向三向键" width="420" /><br/><code>Step 02</code> <sub>02 1.14&quot; IPS 屏 J4 8P FPC 与 SW1 侧向三向键</sub> | <img src="assembly/assembly_step_03_cover_screws.png" alt="03 视窗干合与紧固结构停检（M2×6 叠层 HOLD）" width="420" /><br/><code>Step 03</code> <sub>03 视窗干合与紧固结构停检（M2×6 叠层 HOLD）</sub> |
| <img src="assembly/assembly_step_04_qc_sheet.png" alt="04 三向正交尺寸（62×32×12.6 / 总长 69 mm）与首件质检卡" width="420" /><br/><code>Step 04</code> <sub>04 三向正交尺寸（62×32×12.6 / 总长 69 mm）与首件质检卡</sub> |   |
<!-- ASSEMBLY_VISUALS_END -->

## 1. 设计灵感与原创声明 / Design Inspiration & Originality

- **中文说明**：本项目为 **创客公会（Creative Guild · https://guild.vcorp.ai）Batch 3 #66** 开源样例工程（`slug: usbc-pd-power-meter-tester`，分类：`electronics`）。品类方向受亚马逊热销 USB-C 快充功率测试仪与高功率多口 GaN 快充生态（如 Anker Prime 快充配件与在线 USB-C 功率/线缆检测仪用户痛点）启发，面向电子极客、硬件开发者与维修工程师，解决「虚标 100W/240W 线缆难以分辨、PD 3.1 EPR 28V 握手黑盒、充电头纹波与线损压降不可视」三大痛点。**本项目 100% 为独立原创 MIT 开源设计**——全部原理图、4 层 PCB 布局、3D 透明窗外壳几何、ESP-IDF 固件与 WebSerial 波形分析台均从零原创编写，不包含任何第三方商标、Logo 或受版权保护的专有外观。
- **English Overview**: Inspired by the popular inline USB-C PD power & cable tester category, **WattMeter PD** is a 100% original, MIT-licensed open-source hardware + firmware + browser workbench designed for makers, embedded engineers, and repair technicians. It measures bidirectional **5–28 V / 5 A (140 W EPR)** power with 20-bit resolution, sniffs **USB-PD 3.0 SPR / PD 3.1 EPR** contracts & **SOP' Cable E-Marker** chips, calculates live cable loop resistance (`mΩ`), and streams **100 Hz** binary telemetry to a zero-install WebSerial browser oscilloscope (with built-in offline fast-charge demo curves).

---

## 2. 核心亮点 / Key Features

1. **58 × 28 mm 紧凑直通 4 层大电流硬件（KiCad 8/9）**
   - **2 oz 外层铜厚 + 4.0 mm 宽 VBUS 铺铜 + 双层 16 过孔并联**：支持持续 28 V / 5 A (140 W EPR) 双向直通，满载 5 A 采样电阻功耗仅 `0.25 W`（选用 `10 mΩ ±0.5% 2W 2512` 低温漂锰铜合金电阻，8 倍热降额）。
   - **TI INA228 20-bit 双向功率计芯片（85 V 共模耐压）**：电压分辨率 `195.3125 µV/LSB`，电流分辨率 `31.25 µA/LSB`（±16.384 A 量程），四线开尔文采样（Kelvin Sense）。
   - **onsemi FUSB302B USB-PD 协议物理层**：高阻被动监听 CC1/CC2 300 kbps BMC 报文，支持 VCONN 供电主动读取线缆 SOP' E-Marker 芯片（3A/5A、20V/28V/36V/48V EPR 240W、USB4 速率）。
   - **ESP32-C3-MINI-1 + 1.14" IPS 彩屏 + 重力自动翻转 + 3 向拨轮**：板载 `QMA7981`（兼容 `LIS3DH`）实现插反自动 180° 翻转画面与拨轮方向；底部 `J3` 辅助 USB-C 支持 PC 独立供电实现 **零分流（0 mA 自身耗电）精密测量** 与 100 Hz WebSerial 遥测。
   - **EPR 级过压与静电防护**：VBUS 两侧配置 `SMBJ33CA`（33 V 双向 600 W TVS），宽压 `MP2451`（3.3–36 V 输入）降压至 3.3 V，CC 通道配置 24 V 耐压低容 ESD 保护器件。
2. **ESP-IDF C++17 实时固件（`firmware/`）**
   - 实时解算电压/双向电流/功率/64 点滑窗纹波峰峰值（`mVpp`）/梯形积分电量（`mWh` / `mAh`）与线缆阻抗（`mΩ`）。
   - 完整解析 PD 3.0 Fixed/PPS 与 PD 3.1 EPR Fixed/AVS PDO、SOP' E-Marker VDO，并通过 48 字节 `CRC-16/CCITT-FALSE` 二进制帧 100 Hz 输出。
   - 内置主机端 C++17 `CTest` 单元测试套件（6 组核心算法与协议测试 100% 通过）。
3. **浏览器功率波形与 PD 协议分析台（`software/wattmeter-ui/`）**
   - 支持 **WebSerial API** 直连硬件实时采样，同时内置 **离线快充曲线演示模式**（4 组真实工况：PD 3.1 140W EPR 阶梯升压、PD 3.0 PPS 65W 温控降功率、高阻 285 mΩ 劣质 3A 线缆故障告警、双向反向放电 -64W）。
   - 采用色盲安全、经 `validate_palette.js` 校验的单轴同步多泳道示波器（V / I / W + 可选纹波泳道，杜绝双 Y 轴误导），配备同步十字光标、无障碍数据表视图、深浅双主题与 **一键导出 CSV**。

---

## 3. 技术参数规格 / Technical Specifications

| 参数 / Parameter | 规格 / Specification |
| :--- | :--- |
| 测量电压范围 / Bus Voltage Range | `4.5 V – 28.0 V`（USB-PD 3.1 EPR 标称；INA228 共模耐压 85 V，板载 Buck/TVS 耐压 33–36 V） |
| 测量电流范围 / Current Range | `±5.0 A` 持续（双向 `FWD` / `REV` 自动识别；INA228 采样量程 `±16.384 A`） |
| 持续功率 / Continuous Power | 最高 `140 W`（28 V × 5 A EPR） |
| 采样分辨率 / ADC Resolution | 20-bit Delta-Sigma：`195.3 µV/LSB`（电压）、`31.25 µA/LSB`（电流） |
| 采样电阻 / Shunt Resistor | `10.0 mΩ ±0.5%`, 2 W 2512 锰铜合金，±50 ppm/°C，四线 Kelvin 走线 |
| 协议解码 / Protocol Decode | USB-PD 2.0 / 3.0 SPR (Fixed, PPS) + PD 3.1 EPR (28 V Fixed, AVS 15–28 V) + SOP' E-Marker |
| 屏幕与交互 / Display & UI | 1.14" 135×240 ST7789V IPS 彩屏 + 3 向侧按拨轮 + 180° 重力自动翻转 |
| 通讯与上位机 / PC Telemetry | `J3` 辅助 USB-C（Native USB-Serial-JTAG），100 Hz 48 字节二进制帧 + CRC16，WebSerial 浏览器分析台 |
| 尺寸 / Dimensions | PCB：`58.0 × 28.0 × 1.6 mm`（4 层 2 oz 沉金）；整机外壳：`62.0 × 32.0 × 12.6 mm` |
| 单套 DIY 物料参考成本 / Est. BOM | 约 `¥90.49 CNY`（含 4 层 2 oz PCB、全套芯片、IPS 屏与 3D 透明窗外壳；详见 `BOM.csv`） |

---

## 4. 仓库目录结构 / Repository Layout

```text
.
├── LICENSE                          # 标准 MIT License (Copyright 2026 Creative Guild Contributors)
├── README.md                        # 本中英双语说明文档
├── BOM.csv                          # 国内散买级真实物料清单 (含单价/小计/采购渠道)
├── SPEC.md                          # 硬件引脚、48B 二进制协议与测试验证契约
├── hardware/
│   ├── kicad/                       # KiCad 8/9 工程 (.kicad_pro / .kicad_sch / .kicad_pcb) + 校验脚本
│   ├── fab/                         # 嘉立创生产包: 13 层 Gerber+钻孔 ZIP、jlcpcb-bom.csv、jlcpcb-cpl.csv
│   └── enclosure/                   # 3D 水密透明窗外壳 (.stl 上下壳+镜片, .glb 多材质装配体)
├── firmware/
│   ├── components/wattmeter_core/   # 可移植 C++17 核心库 (INA228 数学、PD 3.1/E-Marker 解析、100Hz 帧协议)
│   ├── main/                        # ESP-IDF v5.2+ ESP32-C3 完整固件与外设驱动
│   └── tests/                       # 主机端 CMake + CTest C++17 单元测试套件
└── software/
    └── wattmeter-ui/                # Vite + React + TypeScript 浏览器波形分析台 (WebSerial + 离线演示)
```

---

## 5. 快速上手与组装指南 / Quick Start & Assembly

### 5.1 PCB 打样与 SMT 贴片 / PCB Fabrication
1. 将 `hardware/fab/wattmeter-pd-gerbers.zip` 上传至嘉立创（JLCPCB）：选择 **4 层板、1.6 mm 板厚、JLC04161H-7628 层压、2 oz 外层铜厚、沉金（ENIG）**。
2. 如需 SMT 贴片，直接导入 `hardware/fab/jlcpcb-bom.csv` 与 `hardware/fab/jlcpcb-cpl.csv`（均已映射立创编号）。
3. 本地使用 KiCad 8/9 打开 `hardware/kicad/wattmeter-pd.kicad_pro` 可直接复核原理图与 PCB，并运行：
   ```bash
   kicad-cli sch erc hardware/kicad/wattmeter-pd.kicad_sch
   kicad-cli pcb drc hardware/kicad/wattmeter-pd.kicad_pcb
   ```

### 5.2 3D 外壳打印与总装 / 3D Enclosure & Assembly
1. 使用 FDM（PLA+/PETG，0.16 mm 层高）或光固化树脂打印 `hardware/enclosure/wattmeter-pd-bottom.stl` 与 `wattmeter-pd-top.stl`。
2. 激光切割 `28.4 × 16.8 × 1.2 mm` 透明亚克力/PC 保护片（或打印参考件 `wattmeter-pd-window.stl`），嵌入上壳透明视窗凹槽并点微量 UV 胶固定。
3. 将焊接好 1.14" IPS 排线的 PCB 放入下壳 4 个定位台，对齐左端 USB-C 公头（J1）、右端母座（J2）、底部辅助 USB-C（J3）与顶部 3 向拨轮（SW1），合上上壳并用 4 颗 `M2×6` 螺丝锁紧。

### 5.3 固件编译与单元测试 / Firmware Build & Tests
```bash
# 1) 主机端运行 C++17 核心采样/PD 协议/二进制帧单元测试 (无需安装 ESP-IDF)
cmake -S firmware -B /tmp/wattmeter-fw-build
cmake --build /tmp/wattmeter-fw-build
ctest --test-dir /tmp/wattmeter-fw-build --output-on-failure

# 2) 烧录至 ESP32-C3 硬件 (需本机安装 ESP-IDF v5.2+)
cd firmware
idf.py set-target esp32c3
idf.py build flash monitor
```

### 5.4 启动浏览器功率波形分析台 / Browser Workbench
```bash
cd software/wattmeter-ui
pnpm install
pnpm run dev        # 打开 http://127.0.0.1:4173 (支持离线快充演示 & Chrome/Edge WebSerial 直连)
pnpm run test       # 运行协议/PDO/线阻/CSV 单元测试
pnpm run build      # 生成可部署静态站点 dist/
```

---

## 6. 安全注意事项 / Safety & Electrical Compliance

> **重要电气安全提示 / Electrical Safety Notice**
- 本设备仅用于 **SELV 安全特低电压直流 USB-C 电路（≤ 28 V DC / ≤ 5 A）** 测量；**严禁**接入市电、高于 30 V DC 的工业电源或 36 V / 48 V EPR 档位（当前 `SMBJ33CA` 双向 TVS 钳位起始点高于 33 V，MP2451 降压芯片极限耐压 36 V）。
- 持续 100–140 W（5 A）大电流测试时，USB-C 插针与采样电阻会产生温升，请保持外壳通风、避免使用接触松动或阻值 > 200 mΩ 的劣质线缆长时间满载测试。
- 使用 `J3` 辅助 USB-C 口连接电脑时，请注意被测充电器应为符合安规的隔离型开关电源（严禁接入非隔离可调电源导致 USB 共地短路）。

---

## 7. 开源许可 / License

本项目全部硬件设计、3D 模型、固件源码、上位机界面与文档均采用 **MIT License** 开源发布，详见 [LICENSE](./LICENSE)。  
Copyright © 2026 Creative Guild Contributors.
