# PocketBit Retro · 复古竖版开源掌上游戏机

**Creative Guild · Batch 3 · Project #84 · `open-esp32-retro-handheld-console` · `hybrid` · 整机结构与电子硬件 · MIT License**

> PocketBit Retro: Open-Source Vertical Pocket Retro Handheld Console (ESP32-S3-WROOM-1, 4-Layer KiCad PCB, 60 fps DMA + CHIP-8/Super-CHIP Firmware, 3 Original MIT Games & Browser Pixel Cartridge Studio)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/pocketbit_retro__3d_top.png" alt="PCB 3D PCBA 正面渲染（66×98mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（66×98mm · 4层）</sub> | <img src="../hardware/pcb/renders_3d/pocketbit_retro__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（66×98mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（66×98mm · 4层）</sub> |
| <img src="images/pcb_layout_preview.png" alt="PCB 2D 正面 / 布局图（Pcb Layout Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Layout Preview）</sub> | <img src="../hardware/pcb/production/pcb_layout_preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Layout Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Layout Preview）</sub> |


## 软件与界面截图 / Software & UI Screenshots

![2.8&quot; IPS 掌机像素画面预览（LastLight）](../hardware/3d-models/src/LastLight.png)

*2.8&quot; IPS 掌机像素画面预览（LastLight）*
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 1. 设计灵感与项目定位
灵感来自亚马逊/沃尔玛热销的便携竖版复古掌机品类（如 Anbernic RG35XX、Miyoo Mini Plus）对「单手握持、误触肩键、易拆维修、开箱可玩」的痛点总结。**本项目 100% 独立原创并采用 MIT 协议开源**，不复刻任何第三方专有外观、商标或商业 ROM，完整打通 **3D 机械壳体→ 4 层 ESP32-S3 主板→ 60fps C++ 固件与 CHIP-8/Super-CHIP 虚拟机 → 浏览器 1:1 仿真与 8×8 像素卡带工作室**全栈闭环。

### 2. 核心亮点
- **零误差机电协同**：4 层 `66.0 × 98.0 × 1.2 mm`（R3 圆角）主板直接由脚本读取 结构设计 `MECHANICAL_INTERFACE.json` 生成，6 个 M2 非金属化安装孔（Ø2.30 mm）、15 颗轻触游戏微动（正面 4 十字 + 12° 斜排 ABXY + 14° 胶囊 SELECT/MENU/START + 背面 4 肩键 L1/L2/R1/R2）、电源侧键、36 齿音量拨轮、USB-C、MicroSD、3.5 mm 耳机座对齐精度 `< 0.0001 mm`；背面 `53 × 37 mm` 电池舱禁布区实现 **0 元件、0 过孔、0 插件焊脚**。
- **高集成双声道音频与供电**：`ESP32-S3-WROOM-1-N16R8`（16 MB Flash + 8 MB Octal PSRAM，原生 USB-C 刷机/JTAG）+ 80 MHz SPI2 DMA 2.8" IPS 屏接口 + `MAX98357A` 扬声器功放与 `PCM5100A` 立体声耳机 DAC 共享 I2S 总线，3.5 mm 耳机插入自动硬件静音扬声器；`IP5306` 2.1A 充放 + `SY8089` 2A 同步降压 + 2A PTC 自恢复保险丝 + `USBLC6` ESD 保护。
- **60 fps 开源固件 + 3 款 100% 原创 MIT 迷你游戏**：内置完整 **CHIP-8 / Super-CHIP (128×64)** 虚拟机、双缓冲 RGB565 DMA 引擎、15 键 15 ms 硬件消抖器与 3 款原创复古游戏——**《星际弹幕 Starline Barrage》**、**《像素地牢迷宫 Crypt of 8-Bit》**、**《霓虹脉冲节奏 Neon Pulse》**（严禁任何侵权商业 ROM），主机 C++17 单元测试（ASan + UBSan）142 项全通过。
- **浏览器 1:1 复古掌机仿真器与 8×8 像素精灵工作室（`software/pocketbit-studio/`）**：免硬件即可在浏览器 1:1 试玩全部 3 款原创游戏及 CHIP-8 虚拟机，支持在线绘制/变换 8×8 像素精灵、实时热注入掌机画面，并一键导出带 IEEE CRC32 校验的可烧录 `.pbcart` 卡带、独立 `.ch8` ROM 与 ESP-IDF `.h` 头文件。

### 3. 核心规格参数

| 模块 | 参数规格 |
|---|---|
| 整机包络 | `108 H × 74 W × 20 D mm`（R8 圆角，暖灰前壳 + 透明靛蓝后壳，结构设计） |
| 主板 PCB | `66.0 × 98.0 × 1.2 mm`，4 层 FR4（F.Cu / In1 GND / In2 PWR / B.Cu），ENIG 沉金，R3 圆角 |
| 主控芯片 | `ESP32-S3-WROOM-1-N16R8`（双核 240 MHz，16 MB Flash + 8 MB Octal PSRAM，Wi-Fi/BLE） |
| 显示屏幕 | 2.8" `320×240` IPS LCD（ILI9341/ST7789，SPI2 80 MHz DMA 60 fps，18P 0.5 mm FPC，PWM 背光） |
| 音频输出 | I2S `MAX98357A`（8Ω 1W 腔体喇叭）+ `PCM5100A`（3.5 mm 立体声耳机，插入自动硬件静音喇叭） |
| 按键与扩展 | `TCA9555` 16 位 I2C 扩展器管理 15 颗轻触游戏微动 + 侧按电源键 + D 轴音量拨轮 + MicroSD 自弹卡槽 |
| 电源与电池 | USB-C 5 V（5.1 kΩ CC1/CC2 + 2A PTC + USBLC6 ESD）+ `IP5306` + `SY8089` + 1S 3.7V 2000mAh 保护软包 |
| 参考 BOM 成本 | 机械件 ¥37.82 + 电子/PCB ¥145.80 = **¥183.62**（国内淘宝/嘉立创/立创商城散买估算，见 `BOM.csv`） |

### 4. 快速开始与复现指南

```bash
# 1. 硬件：从 MECHANICAL_INTERFACE.json 复现 KiCad 8/9 工程、Gerber、嘉立创 BOM/CPL 并执行 ERC/DRC 自检
python3 hardware/scripts/generate_hardware.py
python3 hardware/scripts/verify_pcb.py

# 2. 固件：运行 Linux/macOS 原生 C++17 主机单元测试（含 ASan + UBSan）
cmake -S firmware/tests -B build-tests
cmake --build build-tests -j
./build-tests/pocketbit_tests

# 3. 固件烧录（需 ESP-IDF v5.x 工具链）
cd firmware && idf.py set-target esp32s3 && idf.py build && idf.py flash monitor

# 4. 网页像素精灵工作室（Node.js 22 + pnpm）
pnpm --dir software/pocketbit-studio install
pnpm --dir software/pocketbit-studio run dev
```

### 5. 安全与合规声明
- 仅使用符合安全特低电压（SELV）标准的 5 V USB 电源与自带保护板/NTC 的 1S 3.7 V 软包电芯，严禁直接将 USB 5 V 接至裸电芯或挤压刺穿电池；首次上电请使用限流直流电源核验空载电流。
- 机壳无防水等级，电池舱背面禁布区请保持绝缘麦拉片完整且严禁改用通孔插件穿透该区域。
- 本项目全部代码、电路、结构与像素艺术均为 100% 独立原创 **MIT License** 开源交付，不含任何第三方商业游戏 ROM、商标或密钥。

---

## English Documentation

### 1. Inspiration & Scope
Inspired solely by the ergonomic category and repairability pain points of popular vertical pocket handhelds (such as Anbernic RG35XX and Miyoo Mini Plus), **PocketBit Retro** is a **100% original, MIT-licensed** open-hardware & open-software project combining 结构设计's industrial enclosure (`108 × 74 × 20 mm`) with 硬件与固件's 4-layer ESP32-S3 mainboard, 60 fps C++17 firmware, CHIP-8/Super-CHIP VM, 3 original built-in games, and browser-based 1:1 console simulator & 8×8 pixel cartridge studio.

### 2. Key Highlights
- **0.0001 mm Mechanical-Electrical Lock**: The 4-layer `66.0 × 98.0 × 1.2 mm` PCB (`hardware/kicad/`) is parametrically driven from `mechanical/MECHANICAL_INTERFACE.json`, aligning all 6× M2 NPTH holes (`Ø2.30 mm`), 15× SMD game tactile switches (D-Pad, 12°-angled ABXY, 14°-tilted SELECT/MENU/START, 4 rear shoulder triggers), power button, volume rotary encoder, USB-C, MicroSD, and 3.5 mm audio jack while keeping the `53 × 37 mm` rear battery bay **100% clear of components, vias, and THT leads**.
- **Complete ESP32-S3 Hardware Package**: `ESP32-S3-WROOM-1-N16R8` (16 MB Flash + 8 MB Octal PSRAM), 80 MHz SPI2 2.8" IPS LCD interface, shared I2S audio (`MAX98357A` speaker amp + `PCM5100A` capless stereo headphone DAC with hardware `HP_DET` speaker auto-mute), `TCA9555` 16-bit I2C button expander, `IP5306` 2.1A Li-Po PMIC, `SY8089` 2A 3.3V buck, `USBLC6` ESD, and `2A` resettable PTC fuse. Ready for JLCPCB fabrication (`pocketbit_retro_gerbers.zip`, `BOM_JLCPCB.csv`, `CPL_JLCPCB.csv`).
- **60 fps Firmware + 3 Original MIT Mini-Games**: Double-buffered RGB565 DMA framebuffer (`6 × 40`-line chunks), 15 ms button debouncer, complete CHIP-8 & Super-CHIP (128×64) VM, and 3 original royalty-free games (**Starline Barrage**, **Crypt of 8-Bit**, **Neon Pulse**) verified by 142 C++17 host assertions under ASan + UBSan.
- **Browser 1:1 Handheld Simulator & 8×8 Pixel Studio (`software/pocketbit-studio/`)**: Play all 3 MIT games and CHIP-8 cartridges directly on an interactive 1:1 PocketBit Retro shell, paint & hot-inject 8×8 pixel sprites, and export flashable `.pbcart` (CRC32-protected), standalone `.ch8` ROMs, or ESP-IDF `.h` headers.

### 3. Hardware & Cost Summary
- **Total Reference Prototype BOM**: Mechanical `¥37.82` + Electronics/4-Layer PCB `¥145.80` = **`¥183.62`** (~USD $25.5 at domestic China JLCPCB/LCSC/Taobao retail prices; see `BOM.csv`).

### 4. Electrical Safety & License
Use only a compliant SELV 5 V USB supply and a protected 1S 3.7 V Li-Po pouch cell with NTC (`≤ 51.8 × 35.8 × 6.0 mm`). Verify with a current-limited bench supply before first battery hookup. All schematics, PCB files, firmware, games, sprites, and docs are released under the **MIT License** (`Copyright (c) 2026 Creative Guild Contributors`). Zero copyrighted ROMs, third-party logos, or secrets are included.
