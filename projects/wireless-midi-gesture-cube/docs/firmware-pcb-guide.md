# PipoCube · 无线姿态感应音乐魔方控制器

**PipoCube: Wireless IMU Gesture & Motion MIDI/OSC Controller**  
Creative Guild（创客公会）· Batch 2 · #59 · `wireless-midi-gesture-cube` · `hybrid` · **MIT Open-Source**

![PipoCube Product Render](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/pipocube__3d_top.png" alt="PCB 3D PCBA 正面渲染（42×42mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（42×42mm · 4层）</sub> | <img src="../hardware/pcb/renders_3d/pipocube__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（42×42mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（42×42mm · 4层）</sub> |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 设计灵感与核心亮点

PipoCube 是一款掌心尺寸（54 × 54 × 24 mm）的开源无线动作与压感音乐控制器，可在手腕绑带、乐器机身与 1/4″-20 支架之间快速切换。本项目在品类思路上参考了海外众筹生态中的便携无线 MIDI/OSC 姿态控制器，全部几何结构、4 层硬件 PCB、嵌入式固件、浏览器 3D 工作室与文档均为 **100% 独立原创 MIT 开源设计**。

- **精准对齐 Phase 1 机械接口的 42 × 42 mm 4 层 PCB**：搭载 `ESP32-S3-MINI-1-N8` + 旋转中心布置的 `ICM-42688-P` 6 轴低噪声 IMU + 圆形 FSR 压感分压 ADC 通道 + 底部四向侧射 `SK6812-SIDE-A` 环形灯（直对 Z10–12 雾透导光环）+ `MCP73831` 锂电充放与电源路径管理 + USB-C 16P 母座（前端伸出 0.40 mm 精准对准开口）。底面 30 × 35 mm 电池投影区严格零元件、零过孔焊脚凸起。
- **200 Hz 低延迟无线多协议固件（ESP-IDF C/C++）**：内置 `pipo_core` 硬件无关 DSP 引擎（Madgwick / Mahony 6 轴四元数姿态融合、重力扣除摇晃能量与甩动检测、FSR 迟滞音符触发、死区与 Linear / Exponential / S-Curve / Stepped 曲线映射），同步输出 **Apple BLE-MIDI 1.0**、**USB-MIDI 4 字节 CIN** 与 **Wi-Fi UDP OSC 1.0**（直连 Ableton Live / TouchDesigner / VCV Rack）。核心算法已通过原生 C++17 54 项单元测试。
- **免真机体验浏览器 3D 工作室（`software/pipo-studio/`）**：内置实时 3D 八边形魔方姿态可视化（可鼠标拖动俯仰/横滚/偏航、支持 4 套手势自动演示与橙色压感帽形变）、SVG 死区与曲线映射编辑器、4 音色 **WebAudio 演示合成器**（无需物理硬件即可在浏览器实时演奏滤波扫频/颤音/声像/共鸣），以及实时 BLE-MIDI / USB-MIDI / OSC 十六进制报文监控与 JSON 预设导入导出。
- **真实低成本 DIY 物料清单**：全机（3D 打印结构 + 紧固件绑带 + 4 层沉金 PCB + ESP32-S3 + ICM-42688-P + FSR + 500 mAh 保护锂电）按国内淘宝 / 立创商城 / 嘉立创散买估算合计约 **¥103.41**（机械 ¥14.20 + 电子 ¥89.21）。

### 核心参数规格

| 模块 | 参数与规格 |
| :--- | :--- |
| 整机尺寸与外壳（Phase 1） | 54 × 54 × 24 mm 圆角八边形 PETG + 雾透导光环 + 35 × 35 mm 橙色 TPU 85A 软帽 |
| 主板与接口对齐（Phase 2） | 42.0 × 42.0 × 1.6 mm 4 层沉金 FR4（R1.0 倒角），4 × Ø2.4 mm 固定孔（36 × 36 mm，Ø5.6 mm 净区） |
| 主控与无线 | `ESP32-S3-MINI-1-N8`（240 MHz 双核，8 MB Flash，BLE 5.0 + Wi-Fi 2.4 GHz + 原生 USB-OTG） |
| 姿态与压感传感器 | `ICM-42688-P`（SPI 12 MHz，200 Hz ODR，±8g / ±1000 dps）+ Ø18 mm 圆形 FSR（12-bit ADC1） |
| 电源与灯光 | 1S 500 mAh 保护型锂电（≤30 × 35 × 5 mm）+ `MCP73831`（~256 mA）+ `ME6211` 3.3 V + 4 × 侧射 RGB LED |
| 协议输出 | BLE-MIDI (`03B80E5A-...`) · USB-MIDI (TinyUSB) · Wi-Fi UDP OSC 1.0 (`:9000` `/pipo/*`) |

### 快速开始与复现指南

1. **硬件打板与贴片（`hardware/`）**：
   - 使用 KiCad 8/9 打开 `hardware/kicad/pipocube.kicad_pro` 审阅原理图与 4 层布线，并在下单前用本地 KiCad 再次运行原生 ERC/DRC 终检。
   - 直接上传 `hardware/gerber/pipocube-gerber.zip`、`hardware/jlcpcb/bom_jlcpcb.csv` 与 `hardware/jlcpcb/cpl_jlcpcb.csv` 至嘉立创（4 层 1.6 mm 沉金哑黑）。
   - 重新生成并校验硬件对齐：`python3 hardware/scripts/generate_hardware.py && python3 hardware/scripts/verify_pcb.py`。
2. **固件单元测试与 ESP32-S3 烧录（`firmware/`）**：
   - 主机 C++17 核心算法自测（无需 ESP-IDF）：
     ```bash
     cmake -S firmware/tests -B build_fw_tests && cmake --build build_fw_tests -j
     ctest --test-dir build_fw_tests --output-on-failure
     ```
   - 安装 ESP-IDF v5.2+ 后编译烧录至 ESP32-S3：
     ```bash
     cd firmware && idf.py set-target esp32s3 && idf.py build flash monitor
     ```
3. **运行浏览器 3D 姿态映射工作室（`software/pipo-studio/`）**：
   ```bash
   cd software/pipo-studio
   pnpm install
   pnpm dev          # 访问 http://127.0.0.1:5173
   pnpm test         # 运行 Vitest 单元测试
   pnpm build        # 生成静态部署包 dist/
   pnpm test:e2e     # 运行 Playwright 无头浏览器 E2E 验收
   ```
4. **整机组装提示**：按 Phase 1 `MECHANICAL_INTERFACE.json` 顺序先装 1/4″-20 薄螺母与隔板，放入经实测厚度的 500 mAh 保护电芯（严禁挤压）；放入雾透导光环与焊接好底部 4 颗侧射 LED 的主板，4 × M2×6 固板；FSR 柔性尾经 `+Y` 槽穿入接至 `J2`，合盖对角锁紧 4 × M2×14 螺丝。

---

## English Documentation

### Overview & Key Highlights

PipoCube is a palm-sized (54 × 54 × 24 mm) open-source wireless motion and force-sensing MIDI/OSC controller designed to move seamlessly between a wrist strap, musical instrument, and 1/4″-20 stand. Inspired in product category by portable wireless IMU MIDI/OSC controllers on Crowd Supply, every mechanical part, 4-layer KiCad PCB, ESP-IDF firmware module, browser 3D studio, and document in this repository is a **100% independent, original MIT-licensed design**.

- **Phase 1-Aligned 42 × 42 mm 4-Layer KiCad 8/9 PCB (`hardware/`)**: Built around `ESP32-S3-MINI-1-N8`, center-mounted `ICM-42688-P` 6-axis IMU, conditioned FSR voltage divider ADC channel, 4 bottom-mounted side-emitting `SK6812-SIDE-A` RGB LEDs aligned to the Z10–12 translucent halo, `MCP73831` 1S LiPo charger with MOSFET/Schottky power-path load sharing, and SMD USB-C (`X = -3.6 mm`, `0.40 mm` front overhang). The underside `30 × 35 mm` battery footprint maintains a strict zero-component / zero-THT keepout. Includes RS-274X Gerbers, Excellon drills, JLCPCB BOM/CPL, and an automated ERC/DRC & mechanical interface verifier.
- **200 Hz Low-Latency ESP-IDF C/C++ Firmware (`firmware/`)**: Features hardware-agnostic `pipo_core` (Madgwick & Mahony 6-axis quaternion AHRS, gravity-removed shake envelope & flick impulse detection, FSR hysteresis note velocity, deadzone & Linear/Exponential/S-Curve/Stepped axis mapping, Apple BLE-MIDI 1.0 packetizer, USB-MIDI 4-byte CIN codec, and OSC 1.0 UDP message/bundle encoder) verified by 54 native host C++17 unit assertions, plus ESP-IDF v5.x drivers for Ableton Live, TouchDesigner, and VCV Rack.
- **Zero-Hardware Browser 3D Studio & WebAudio Synth (`software/pipo-studio/`)**: Interactive 3D PipoCube viewport (pointer drag for Pitch/Roll/Yaw + live RGB halo & pad depression + 4 gesture presets), SVG deadzone & transfer curve editor, built-in 4-patch WebAudio polyphonic synthesizer with live oscilloscope, BLE-MIDI / USB-MIDI / WiFi-OSC hex packet monitor, and JSON mapping preset import/export. Verified with Vitest + Playwright E2E.
- **Transparent DIY BOM (`BOM.csv`)**: Full mechanical + electronic cost totals **¥103.41 CNY (~$14.5 USD)** using real LCSC / Taobao / JLCPCB small-batch pricing.

### Repository Layout

```text
├── LICENSE                        # Standard MIT License (Copyright 2026 Creative Guild Contributors)
├── README.md                      # Bilingual project guide (ZH / EN)
├── SPEC.md                        # System architecture, pinout & verification matrix
├── BOM.csv                        # Unified Phase 1 mechanical + Phase 2 electronic BOM
├── mechanical/
│   └── MECHANICAL_INTERFACE.json  # Phase 1 mechanical interface contract (v1.0.0)
├── hardware/
│   ├── kicad/                     # KiCad 8/9 project, schematic, 4-layer PCB
│   ├── gerber/                    # RS-274X Gerbers + Excellon drills + pipocube-gerber.zip
│   ├── jlcpcb/                    # JLCPCB SMT BOM & CPL CSVs with LCSC part numbers
│   ├── previews/                  # Top, bottom & Phase 1 mechanical alignment SVGs
│   └── scripts/                   # Deterministic generator & independent ERC/DRC verifier
├── firmware/
│   ├── components/pipo_core/      # Hardware-agnostic C++17 AHRS, gesture, mapper, MIDI/OSC codecs
│   ├── main/                      # ESP-IDF v5.x drivers & 200Hz FreeRTOS main loop
│   └── tests/                     # Native host C++17 unit test suite (CMake + CTest)
└── software/
    └── pipo-studio/               # React + TypeScript + Vite 3D studio & WebAudio demo synth
```

### Open-Source License & Originality Statement

Copyright © 2026 Creative Guild Contributors. Released under the [MIT License](LICENSE). All schematics, PCB layouts, firmware source code, browser studio code, mechanical interfaces, and documentation are independently authored original works with no third-party trademarks, logos, or proprietary schematics copied.