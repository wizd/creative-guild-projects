# SpinDrive Mini — 智能定扭力电动精密螺丝刀驱动套件
### Torque-Limiting Smart Electric Precision Screwdriver Controller (`smart-electric-precision-screwdriver-ctrl`)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Open Hardware](https://img.shields.io/badge/Hardware-KiCad%208%20%7C%20STL%2FGLB-orange.svg)](#2-硬件架构与规格--hardware-architecture--specs)
[![Firmware](https://img.shields.io/badge/Firmware-C%2B%2B17%20RP2040-0ea5e9.svg)](#3-固件核心特性--firmware-features)
[![WebSerial](https://img.shields.io/badge/Calibrator-TypeScript%20WebSerial-22c55e.svg)](#4-浏览器校准与统计工具--browser-calibrator)

---

## 1. 设计灵感与项目定位 | Design Inspiration & Scope

**中文说明**：
本项目为 **创客公会（Creative Guild · https://guild.vcorp.ai）Batch 3 开源样例项目 #75**。品类方向与核心痛点汲取自亚马逊维修工具热销爆款 **Fanttik E1 Max** 与 **Xiaomi Wowstick** 等笔式电动精密螺丝刀——传统入门款电动螺丝刀往往缺乏真实电流闭环扭力控制，在拆装手机主板（M1.2–M1.4）或笔记本铜柱时极易打滑滑丝，且厂商固件封闭、无法自定义各档扭力或查看拧紧曲线。

**SpinDrive Mini** 是一款 **100% 独立原创、MIT 开源** 的可编程定扭力电动精密螺丝刀全栈驱动套件，适配标准 **4mm（H4）精密批头**、**N20 全金属减速电机** 与 **14500 圆柱锂电池**：
- 📐 **105.0 × 14.5 mm 细长笔身 KiCad 8 主板**：RP2040 + DRV8837C（1.8A H 桥）+ `0.10Ω` 高端采样电阻 & INA180A1（20V/V）实时电流闭环 + 3 颗前置 3000K 无影暖白环灯 + 双侧正反转微动开关 + USB-C 14500 锂电充放与 DW01A/FS8205A 硬件保护；
- 🧊 **六棱防滚人体工学握柄与磁吸批头尾盖**：水密流形验证 0 错误的 `.stl` 与多材质 PBR `.glb` 3D 装配模型；
- ⚙️ **C++17 实时定扭力固件**：软启动防打滑、中值-3 + EMA 双级滤波、3 档电子定扭力（0.05 / 0.15 / 0.30 N·m）堵转自动主动刹车 + 反向松泄脉冲、CRC32 断电记忆、电量 LED 指示与 USB-CDC 扭力曲线遥测；
- 🌐 **浏览器校准与使用统计工作台（`software/spindrive-cal/`）**：支持 WebSerial 直连调节 3 档堵转电流阈值、实时示波器查看拧紧电流波形与累计拧螺丝计数，内置零硬件依赖的离线物理模拟测试模式。

**English Summary**:
Inspired by the cordless precision screwdriver category (e.g., Fanttik E1 Max and Xiaomi Wowstick) and real repair-bench pain points (stripped M1.4 smartphone screws, closed firmware, non-tunable torque), **SpinDrive Mini** is a **100% original, MIT-licensed** open-source programmable torque-limiting screwdriver platform built for standard **4 mm (H4)** precision bits, an **N20 metal-gear DC motor**, and a single protected **14500 Li-Ion** cell.

---

## 2. 硬件架构与参数规格 | Hardware Architecture & Specs

| 参数项 / Specification | 指标 / Value |
| :--- | :--- |
| **主板尺寸 / PCB Dimensions** | `105.0 × 14.5 mm`（双层 FR-4，1.0 mm 板厚，0.8 mm 四角倒角） |
| **主控芯片 / MCU** | `RP2040`（双核 Cortex-M0+ 133 MHz，外置 2 MB `W25Q16` QSPI Flash，USB-CDC） |
| **电机驱动 / Motor Driver** | `DRV8837C`（1.8 A 峰值低内阻 H 桥，25 kHz PWM，支持主动短接刹车） |
| **电流检测 / Current Sensing** | 高端 `0.10 Ω 1% 0.5W` 采样电阻 + `INA180A1`（20 V/V -> `2.00 V/A`）+ `1kΩ/10nF` 抗混叠滤波 |
| **3 档电子定扭力 / Torque Tiers** | **T1**: `0.05 N·m`（默认 `250 mA`，手机/眼镜） · **T2**: `0.15 N·m`（默认 `650 mA`，笔电/无人机） · **T3**: `0.30 N·m`（默认 `1250 mA`，家电/机箱） |
| **硬件硬过流保护 / Hard OC** | `1650 mA`（2 ms 内无视启动消隐立即关断，防电机堵死短路） |
| **供电与充电 / Power & BMS** | 5 V USB-C（`TP4056` 限流 `500 mA`）+ `DW01A + FS8205A` 过充/过放/过流保护 + 14500 3.7 V 800 mAh |
| **照明与交互 / Lighting & UI** | 前端 3× `3000K` 无影暖白 LED（AO3400A PWM 驱动，10s 自动熄灭）+ FWD/REV 双侧微动 + Mode 切换键 + 3 颗档位/电量 LED |
| **机械外壳 / Enclosure** | 六棱防滚握柄（长 138 mm，对边 16.4 mm）+ 磁吸 H4 批头尾盖（`hardware/cad/*.stl` & `spindrive_assembly.glb`） |
| **单套 DIY 成本 / DIY BOM** | 约 **¥69.50 CNY**（见 [`BOM.csv`](./BOM.csv) 与 [`hardware/kicad/fab/jlcpcb_bom.csv`](./hardware/kicad/fab/jlcpcb_bom.csv)） |

### 目录结构 | Repository Layout
- `hardware/kicad/` — KiCad 8 原理图、105×14.5 mm PCB、`fab/spindrive_mini_gerbers.zip`、`fab/jlcpcb_bom.csv`、`fab/jlcpcb_cpl.csv` 与核验报告
- `hardware/cad/` — `spindrive_hex_handle_body.stl`、`spindrive_magnetic_tailcap.stl`、`spindrive_assembly.glb` 与水密质检报告
- `firmware/` — C++17 核心定扭力状态机、RP2040 Pico SDK HAL、宿主机 CTest 单元测试（849 条断言）与仿真 CLI
- `software/spindrive-cal/` — TypeScript 浏览器校准与示波器统计工具（WebSerial + 离线物理模拟模式）

---

## 3. 固件核心特性与编译验证 | Firmware Features & Build

核心控制周期为 **1 kHz（1 ms 确定性节拍）**：
1. **软启动防打滑（Soft-Start）**：PWM 在 `80 ms` 内由 `25% -> 100%` 线性斜坡爬升，并叠加 `60 ms` 启动涌流消隐窗口，防止批头在微螺丝槽内瞬间打滑或误触发堵转。
2. **双级实时电流滤波（Median-3 + EMA）**：先以 3 点中值滤波彻底滤除有刷电机换向器瞬态火花尖峰，再经 IIR 指数平滑滤波送入堵转判定。
3. **堵转主动刹车 + 反向松泄脉冲（Brake + Reverse Relief）**：电流持续超过当前档位阈值 `25 ms` 后，DRV8837C 执行 `40 ms` 主动短接刹车（`IN1=1, IN2=1`）刹停转子惯性，随后施加 `22 ms @ 35% PWM` 反向微脉冲释放弹性拧紧应力，防止批头卡死在螺丝槽内，并自锁至松开按键。
4. **安全互锁与电池保护**：同时按下正反转立即停机；VBAT `< 3.15 V` 触发欠压锁定（回升至 `3.35 V` 迟滞恢复）；配置与累计拧螺丝计数经 IEEE 802.3 CRC32 校验持久化。

```bash
# 运行宿主机 C++17 单元测试与命令行扭力曲线仿真
cmake -S firmware -B firmware/build
cmake --build firmware/build -j
ctest --test-dir firmware/build --output-on-failure
./firmware/build/spindrive_sim 2

# 交叉编译 RP2040 .uf2 固件（需本机配置 PICO_SDK_PATH）
cmake -S firmware -B firmware/build-rp2040 -DSPINDIVE_TARGET_RP2040=ON
cmake --build firmware/build-rp2040 -j
```

---

## 4. 浏览器校准与使用统计工具 | Browser Calibrator (`software/spindrive-cal/`)

```bash
cd software/spindrive-cal
pnpm run typecheck
pnpm run build
pnpm run test
pnpm run serve
# 浏览器打开 http://127.0.0.1:4173
```

- **离线物理模拟模式（开箱即用）**：无需连接实物，即可切换 3 档扭力、自定义 150–1550 mA 堵转阈值、选择 M1.4 手机主板 / M2.0 笔电 / M2.5 机箱 / 死锁过流等负载场景，实时观察软启动、滤波、刹车+松泄波形及拧螺丝计数统计，并支持 CSV/JSON 导出。
- **WebSerial 实物联调**：使用 Chrome / Edge 点击 `Connect WebSerial`（115200 8N1），与 RP2040 USB-CDC 实时收发 `GET_CONFIG` / `SET_THRESH` / `SET_LEVEL` / `GET_STATS` / `STREAM ON` NDJSON 指令。

---

## 5. 组装与使用指南 | Assembly & Quick Start

1. **PCB 打样与贴片**：直接将 `hardware/kicad/fab/spindrive_mini_gerbers.zip`、`jlcpcb_bom.csv`、`jlcpcb_cpl.csv` 上传至嘉立创（板厚选 **1.0 mm**、表面工艺喷锡/沉金）。
2. **外壳 3D 打印**：使用 PETG / ABS 以 `0.16 mm` 层高、3 层壁厚、前端朝下竖直打印 `spindrive_hex_handle_body.stl` 与 `spindrive_magnetic_tailcap.stl`（无需内部支撑）；在尾盖凹槽压入 `Ø6×2 mm` N52 强磁。
3. **焊接装配**：
   - 将 N20 减速电机（3.7 V / 150 RPM）装入前端 D 形止转腔并焊接至主板 `M1` 焊盘，装入 3mm→H4 4mm 磁吸批头联轴器；
   - 按极性焊接 14500 电池弹簧片至 `BT1`（`B+` / `B-`），**务必确认正负极无反接**；
   - 通过 USB-C 按住 `BOOTSEL` 刷入 `.uf2` 固件，插入 14500 电池后扣合磁吸尾盖。
4. **日常操作**：短按 `MODE` 键循环切换 T1 / T2 / T3 三档扭力（1~3 颗冰蓝 LED 指示）；长按 `MODE` 键 `0.6 s` 独立开关前端 3 颗无影暖白照明灯；按住 `FWD` / `REV` 双侧微动开始拧紧或拆卸，到达设定扭力自动刹停松泄。

---

## 6. 安全注意事项与开源声明 | Safety & License

- **安全特低电压（SELV）规范**：本设备全程工作在 ≤ 5 V 安全特低电压范围；请务必使用带正负极标识的合格 14500 3.7 V 锂离子电芯，严禁使用非标高压快充头直接短接电池或倒装电池。
- **限流与防火**：板载 TP4056 充电电流硬限流为 `500 mA`（适配 800 mAh 14500 约 0.62C），配合 DW01A + FS8205A 二重硬件保护与软件 `1650 mA / 2 ms` 硬过流切断；切勿在无人看管或易燃物覆盖环境下长时间大负荷堵转测试。
- **100% 原创与 MIT 开源协议**：本项目仅借鉴电动精密螺丝刀品类方向与用户痛点，全部电路原理图、PCB、3D 几何模型、C++17 固件、TypeScript 校准工具与文档均为 100% 独立原创，不包含任何第三方商标或专有外观，遵循 [`LICENSE`](./LICENSE)（MIT License, Copyright 2026 Creative Guild Contributors）开源发布。
