# PocketSynth — 口袋级开源 4 轨步进音序器与复音电子合成器
# PocketSynth: Open-Source 4-Track Pocket Groovebox & Polyphonic MIDI Synth

[![License: MIT](https://img.shields.io/badge/License-MIT-28e7c5.svg)](./LICENSE)
[![Creative Guild](https://img.shields.io/badge/Creative%20Guild-Batch%202%20%2352-ff5a36.svg)](https://guild.vcorp.ai)
[![Hardware: KiCad 8](https://img.shields.io/badge/Hardware-KiCad%208%2F9-3b82f6.svg)](./hardware/kicad)
[![Firmware: ESP-IDF C11](https://img.shields.io/badge/Firmware-ESP32--S3%20DSP-ffad33.svg)](./firmware)

> **统一项目标识 / Slug**: `pocket-midi-groovebox-synth` · **分类 / Category**: `electronics`  
> **设计灵感 / Category Inspiration**: 汲取海外众筹爆款 Wee Noise Makers PGB-1 与 Tiliqua 的口袋级开源合成器品类思路；全部电路拓扑、PCB 布局、3D 外壳结构、嵌入式 C DSP 引擎、SysEx 协议与 Web 编曲工作台均为 **100% 独立原创 MIT 开源设计**。  
> *Inspired by the open-source pocket synthesizer category (e.g., Wee Noise Makers PGB-1 & Tiliqua). All schematics, PCB layout, 3D CAD geometry, C11 DSP firmware, SysEx v1 wire protocol, and WebAudio/WebMIDI Patch Studio are 100% original MIT-licensed creations.*

---

## 核心亮点 / Key Highlights

- **掌机级 125 × 72 mm 双层 PCB（KiCad 8/9）**：集成 **ESP32-S3-WROOM-1-N16R8** + **PCM5102A** I2S 立体声 DAC + **MAX97220** 无电容直驱耳放 + **1.3" SH1106 I2C OLED** + 16 颗步进轻触键（配 16 颗状态 LED）+ 4 颗功能键 + 2 颗实时滤波/共鸣旋钮 + USB-C（供电/原生 USB-MIDI）+ TP4056 锂电充放与电源路径管理。
- **全套可生产文件 + 3D 外壳**：附带 RS-274X Gerber、Excellon 钻孔文件、嘉立创 SMT BOM/CPL，以及精确匹配 PCB 坐标的水密 3D 打印 `.stl` 与带 PBR 材质的 `pocketsynth-assembly.glb` 模型。
- **4 轨 16 步进实时 DSP 固件（ESP-IDF C11）**：
  - **Track 1（Drums）**：6 声部模拟建模鼓机（Kick / Snare / Closed Hat / Open Hat / Clap / Rimshot），无需版权采样包。
  - **Track 2（FM Bass）**：2-OP 谐波 FM 贝斯，内置调制深度包络、ADSR 与 2x 过采样 Chamberlin SVF 低通滤波器。
  - **Track 3（Poly Lead）**：4 复音抗混叠 PolyBLEP 锯齿/方波主音，支持双振荡器微失谐与滤波包络。
  - **Track 4（4-Voice Chords）**：4 声部立体声声像扩展和弦引擎（Maj7 / Min7 / Dom7 / Sus4 / Min9 / Power5）。
  - 支持 **60–200 BPM**、**0–75% 摇摆度（Swing）**、主总线 DC 阻塞与 `tanh` 软限幅（实测渲染 8.24 秒 4 小节节拍 `.wav` **0 削波、无爆音**）。
- **浏览器 Patch Studio（`software/patch-studio/`）**：纯 TypeScript 零第三方运行时依赖，基于 WebAudio API 实时试听 4 轨 16 步进编排，实时 OLED 示波器模拟，支持导出/导入 `.json` 与与 C 固件 **310 字节逐字节一致** 的 `.syx` MIDI SysEx 音色包，并支持 WebMIDI 直发硬件。
- **亲民开源成本**：国内嘉立创 + 立创商城 + 淘宝散买单台 BOM 总成本约 **¥116.89**（详阅 [`BOM.csv`](./BOM.csv)）。

---

## 规格参数 / Technical Specifications

| 项目 / Parameter | 规格 / Specification |
| :--- | :--- |
| **主控 MCU** | ESP32-S3-WROOM-1-N16R8（双核 240 MHz，16 MB Flash，8 MB Octal PSRAM，原生 USB-FS） |
| **音频 DAC & 耳放** | TI PCM5102APWR（I2S 44.1 kHz 立体声）+ ADI MAX97220AETE+（DirectDrive 3.5 mm TRS 耳机输出） |
| **显示屏** | 1.3" SH1106/SSD1306 128×64 单色 OLED（I2C 400 kHz, `0x3C`） |
| **交互控制** | 16 颗步进轻触键 + 16 颗 0603 LED（双 74HC595 级联）+ 4 颗功能键（PLAY/TRK/SHIFT/PAT）+ 2 颗 10 kΩ 实时旋钮（Cutoff/Reso） |
| **供电与接口** | USB-C（5V 充电 + USB-MIDI）+ 1000 mAh 3.7V Li-Po（TP4056 + AO3401A 电源路径 + ME6211 3.3V LDO） |
| **PCB / 整机尺寸** | PCB `125.0 × 72.0 × 1.6 mm`；含外壳 `129.0 × 76.0 × 14.5 mm`（不含旋钮高度） |
| **音序器引擎** | 4 轨 × 16 步进，BPM 60–200，Swing 0–75%，支持步进重音（Accent）、门限（Gate）与 6 种和弦类型 |
| **音色同步协议** | 310 字节 7-bit MIDI SysEx v1（`F0 7D 50 53 01 01 ... <XOR> F7`）与 JSON Schema v1 |

---

## 仓库结构 / Repository Structure

```text
.
├── LICENSE                         # MIT License (Copyright 2026 Creative Guild Contributors)
├── README.md                       # Bilingual overview & build guide
├── SPEC.md                         # Full hardware pinout, DSP spec, SysEx protocol & test matrix
├── BOM.csv                         # Single-unit China retail BOM (~¥116.89 CNY)
├── hardware/
│   ├── kicad/                      # KiCad 8/9 schematic, PCB (125x72mm) & project
│   ├── manufacturing/              # RS-274X Gerbers, Excellon drill, gerbers.zip, JLCPCB BOM/CPL
│   ├── enclosure/                  # 3D printable STLs (top/bottom/keycaps) + PBR pocketsynth-assembly.glb
│   └── scripts/                    # Reproducible EDA, ERC/DRC verification & 3D CAD scripts
├── firmware/
│   ├── main/                       # ESP-IDF v5.x C11 DSP engine, sequencer, SysEx, OLED UI & HW drivers
│   └── host_test/                  # Host C11 unit tests, WAV renderer & pocketsynth_demo.wav
└── software/
    └── patch-studio/               # Zero-dependency TypeScript WebAudio + WebMIDI studio & Playwright E2E
```

---

## 快速上手与构建指南 / Quick Start & Build Guide

### 1. 运行主机端 C DSP 单元测试并渲染演示节拍 `.wav`
```bash
make -C firmware/host_test test
# 生成并自动验收 firmware/host_test/pocketsynth_demo.wav 与 test_report.json
```

### 2. 启动浏览器 Patch Studio（WebAudio + WebMIDI）
```bash
cd software/patch-studio
tsc -p tsconfig.json
node --test tests/sysex.test.mjs   # 验证与 C 固件 reference_demo.syx 逐字节一致
node scripts/serve.mjs             # 打开 http://127.0.0.1:4173 实时试听与导出 .json/.syx
```

### 3. 硬件打板与 3D 外壳组装 / PCB Fabrication & Assembly
1. 将 `hardware/manufacturing/pocketsynth-gerbers.zip` 上传至嘉立创（JLCPCB）选择 2 层板、`1.6 mm` 哑光黑阻焊；如需 SMT 贴片，直接导入 `jlcpcb-bom.csv` 与 `jlcpcb-cpl.csv`。（投板前建议在 KiCad 8/9 中执行一次原生 `kicad-cli sch erc` 与 `kicad-cli pcb drc` 复核。）
2. 使用 FDM（0.2 mm 层高，PLA+/PETG）或光固化打印 `hardware/enclosure/` 下的 `pocketsynth-bottom-case.stl`、`pocketsynth-top-plate.stl` 与 `pocketsynth-keycap-set.stl`。
3. 焊接 1.3" OLED 排针、RK09K 电位器与 3.5 mm 耳机座，接入 603450 1000 mAh 锂电池，放入底壳并以 4 颗 M2.5×6 mm 螺丝锁紧上面板。
4. 在安装 ESP-IDF v5.x 的环境中烧录固件：
   ```bash
   cd firmware
   idf.py set-target esp32s3
   idf.py build flash monitor
   ```

---

## 开源与原创声明 / License & Originality

本项目采用 **MIT License** 开源（Copyright © 2026 Creative Guild Contributors）。所有原理图、PCB、3D 模型、嵌入式 DSP 代码、SysEx 协议与前端工作台均为独立原创实现，未包含任何第三方专有固件、商业采样、商标或受版权保护的外观几何。