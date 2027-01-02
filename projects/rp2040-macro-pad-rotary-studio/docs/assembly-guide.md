# MacroDeck — RP2040 12 键热插拔双旋钮宏键盘 / RP2040 12-Key Hot-Swap Dual-Encoder Macro Pad

> **创客公会（Creative Guild · https://guild.vcorp.ai）Batch 2 开源样例项目 #51**  
> 统一标识（Slug）：`rp2040-macro-pad-rotary-studio` · 分类：`electronics` · 协议：`MIT License`

![MacroDeck RP2040 Hero Preview](images/thumb.jpg)

---

## 中文说明（Chinese）

### 1. 设计灵感与原创声明
本项目汲取海外桌搭生产力宏键盘品类（如 Kickstarter FluxPad / SecondBrain VoicePad、Crowd Supply ANAVI Macro Pad 12）的人机交互思路——将**机械宏按键 + 双精密旋钮 + 独立层状态 OLED + 免驱动浏览器实时改键**融为一体，打造一台面向视频剪辑、软件开发、AI 提示词工作流与桌面媒体控制的全栈开源工程样板。

**100% 独立原创声明**：本项目的所有电路原理图、PCB 布局布线、3D 外壳与定位板几何、C11 嵌入式固件、64 字节 WebHID 协议及浏览器配置器代码均为完全独立原创设计，以 **MIT 协议** 开源，不包含任何第三方受版权保护的专有设计、商标或 Logo。

### 2. 核心亮点
- **全开源 KiCad 8/9 硬件工程 + 嘉立创生产包**：
  - 主控采用树莓派 **RP2040**（双核 Cortex-M0+）+ **W25Q16JVUXIQ 2MB QSPI Flash** + **12MHz 晶振**；
  - **USB-C 16-pin** 接口，配备 **USBLC6-2SC6** ESD 静电防护、500mA PTC 自恢复保险丝与 **ME6211C33M5G** 3.3V LDO；
  - **3×4 共 12 颗 Kailh MX 热插拔轴座**，每键独立 **1N4148W** 防鬼键二极管（全键无冲 NKRO）+ **SK6812MINI-E / WS2812B** 轴底反贴 RGB 背光；
  - **2 颗 EC11 带按压编码旋钮**（含上拉与 RC 滤波）+ **0.91" 128×32 I2C OLED** 状态屏；
  - 直接附带生产级 `macrodeck-gerbers.zip`、嘉立创 SMT `bom_jlcpcb.csv` 与 `cpl_jlcpcb.csv`，并附 Python 参数化生成的水密 2-流形定位板（1.5mm）与 6° 斜角底壳 `.stl`/`.glb` 及多材质装配预览模型 `macrodeck_assembly.glb`。
- **C11 高可靠固件（Pico SDK + TinyUSB + 主机单元测试）**：
  - 硬件无关纯 C11 核心库 `libmacrodeck_core` + RP2040 Pico SDK / TinyUSB 复合 HID 驱动；
  - 预置 **4 层工作流**：`L0 Video Edit`（剪辑时间线/刀片/缩放）、`L1 Code & Git`（命令面板/终端/Git 宏）、`L2 AI Studio`（8 组常用 AI 提示词快捷触发）、`L3 Media & Sys`（音量/亮度/播放/锁屏）；
  - 全部核心状态机（5ms 对称矩阵去抖与 NKRO、EC11 四步格雷码抗抖与长短按、64 字节 CRC-16 WebHID 协议、CRC-32 Flash 掉电保存、RGB 与 OLED 渲染）均在主机端通过 GCC `-Wall -Wextra -Werror -fsanitize=address,undefined` 自动化测试。
- **浏览器免驱 WebHID Studio（内置无需真机的虚拟模拟器）**：
  - 打开网页即可在 **虚拟模拟器模式** 下实时体验 12 键改键、双旋钮映射、实时 128×32 OLED 像素预览、6 种 RGB 灯效、16 槽位 AI 宏编辑、JSON 配置导入导出与 64 字节 WebHID 十六进制抓包；
  - 插入实机后在 Chrome / Edge 点击 **Connect WebHID** 即可免驱直连（VID `0x2E8A` / PID `0x4D44`）。

### 3. 核心规格参数

| 维度 | 参数规格 |
| :--- | :--- |
| 主控芯片 | RP2040（Dual-Core ARM Cortex-M0+ @ 133MHz）+ 2MB QSPI Flash |
| PCB 尺寸与工艺 | 104.0 × 88.0 × 1.6 mm，双层 FR-4 哑黑沉金/无铅喷锡，4mm 圆角 |
| 按键与灯效 | 3×4 共 12 颗 Kailh MX 热插拔轴座 + 1N4148W NKRO + 12× SK6812MINI-E RGB |
| 旋钮与屏幕 | 2× EC11（20 定位带按压）+ 0.91" 128×32 SSD1306 I2C OLED（地址 `0x3C`） |
| 通信与协议 | USB-C 2.0 复合 HID（Keyboard + Consumer + 64B Vendor WebHID `0xFF60/0x61`） |
| 外壳结构 | 1.5mm 极简定位板 + 6° 人体工学斜角底壳（M2.5 热熔螺母 ×4，水密 STL/GLB） |
| 单套散买 BOM 成本 | **¥108.21 CNY**（含 PCB 折算、全套元器件、轴体、键帽、3D 打印外壳与数据线，详见 `BOM.csv`） |

### 4. 快速上手与组装指南
1. **PCB 打样与贴片**：在嘉立创上传 `hardware/manufacturing/macrodeck-gerbers.zip` 下单双层 1.6mm 哑黑板；如需 SMT 贴片，直接上传 `bom_jlcpcb.csv` 与 `cpl_jlcpcb.csv`（**建议先用本地 KiCad 8/9 打开 `hardware/kicad/macrodeck.kicad_pro` 复核一次原生 ERC/DRC**）。
2. **3D 打印外壳**：使用 PLA+/PETG（0.2mm 层高，20% 填充）打印 `hardware/enclosure/macrodeck_case_bottom.stl` 与 `macrodeck_plate.stl`，在 4 个角孔压入 M2.5 热熔铜螺母。
3. **焊接插件与组装**：焊接 2 颗 EC11 编码器与 0.91" OLED 排针 → 将 PCB 装入底壳并盖上定位板 → 旋入 4 颗 M2.5×6mm 螺丝 → 卡入 12 颗 MX 轴体与键帽 → 扣上铝合金旋钮帽。
4. **烧录固件**：按住背面 `SW_BOOT`（BOOTSEL）同时插入 USB-C，将 Pico SDK 编译出的 `macrodeck_firmware.uf2` 拖入 `RPI-RP2` U 盘即可。
5. **启动 WebHID 配置器**：
   ```bash
   cd software/web-configurator
   node scripts/build.mjs
   node scripts/serve.mjs
   # 浏览器访问 http://127.0.0.1:4173 即可体验虚拟模拟器或连接实机
   ```

---

## English Documentation

### 1. Inspiration & Originality
Inspired by desktop productivity macro controllers (Kickstarter FluxPad / SecondBrain VoicePad & Crowd Supply ANAVI Macro Pad 12), **MacroDeck** unifies a 3×4 hot-swap mechanical key matrix, dual push-button rotary encoders, a crisp 0.91" OLED layer display, and a driverless WebHID studio into one fully reproducible MIT open-source reference build.

**100% Independent Original Design**: All schematics, PCB layouts, 3D enclosure geometry, C11 firmware, 64-byte WebHID protocol, and browser configurator code are written from scratch under the MIT License with zero third-party trademarks or proprietary assets.

### 2. Repository Structure
```text
├── hardware/
│   ├── kicad/             # KiCad 8/9 project (macrodeck.kicad_pro/.kicad_sch/.kicad_pcb)
│   ├── manufacturing/     # macrodeck-gerbers.zip, bom_jlcpcb.csv, cpl_jlcpcb.csv, board_model.json
│   ├── enclosure/         # Watertight macrodeck_plate/case_bottom (.stl/.glb) & macrodeck_assembly.glb
│   └── scripts/           # Parametric EDA, 3D CAD generator & ERC/DRC/mesh verification scripts
├── firmware/
│   ├── include/           # board_pins.h, macrodeck_types.h, macrodeck_core.h
│   ├── src/               # Portable C11 core + Pico SDK / TinyUSB / PIO WS2812 target glue
│   ├── tests/             # Host C11 unit test suite (ASan/UBSan clean)
│   └── CMakeLists.txt     # Dual-mode CMake (Pico SDK cross-build OR host CTest)
├── software/
│   └── web-configurator/  # Dark industrial TypeScript WebHID SPA + Virtual Simulator + Node & Playwright tests
├── BOM.csv                # Single-unit realistic retail BOM (¥108.21 CNY total)
├── SPEC.md                # Unified hardware/firmware/WebHID engineering specification
└── LICENSE                # MIT License (Copyright 2026 Creative Guild Contributors)
```

### 3. Build & Verification Commands
```bash
# 1. Regenerate & verify Hardware (ERC/DRC/Gerber/BOM-CPL/Watertight STL & GLB)
python3 hardware/scripts/generate_hardware.py
python3 hardware/scripts/generate_enclosure.py
python3 hardware/scripts/verify_hardware.py --check-meshes

# 2. Build & run Firmware Host Unit Tests (CMake + ASan/UBSan)
cmake -S firmware -B /tmp/md-fw && cmake --build /tmp/md-fw && ctest --test-dir /tmp/md-fw --output-on-failure
# For RP2040 target .uf2: PICO_SDK_PATH=/path/to/pico-sdk cmake -S firmware -B build-rp2040 && cmake --build build-rp2040

# 3. Build, unit-test & launch Driverless WebHID Configurator
cd software/web-configurator
node scripts/build.mjs
node --test tests/protocol.test.mjs
node scripts/serve.mjs
```

### 4. Open-Source License
Released under the **MIT License** (`Copyright (c) 2026 Creative Guild Contributors`). See [LICENSE](./LICENSE) for details.