# BiasSync TV · 屏幕色彩同步 RGBIC 氛围背光灯控系统

**Screen-Synced RGBIC Monitor & TV Ambient Backlight Kit (Complete Open Hardware + Firmware + Web Studio)**  
Creative Guild · Batch 3 · Project #82 · `ambient-rgbic-tv-monitor-backlight` · Category: `hybrid` · **MIT License** · v1.0.0

![BiasSync TV 产品主图 / Product Hero](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/biassync_tv__3d_top.png" alt="PCB 3D PCBA 正面渲染（74×44mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（74×44mm · 2层）</sub> | <img src="../hardware/pcb/renders_3d/biassync_tv__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（74×44mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（74×44mm · 2层）</sub> |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 1. 设计灵感与核心痛点
本项目汲取 Amazon 与 Walmart 畅销智能氛围灯品类（如屏幕色彩同步 TV 背光与 RGBIC 氛围灯带）的用户痛点与使用场景，以 **100% 独立原创 MIT 开源架构** 完成从 3D 快拆结构、74×44 mm 双层 PCB、ESP32-S3 RMT DMA 零抖动固件到浏览器实时取色仿真控制台的全链路工程设计：

- **检修不费劲**：结构设计 设计的双燕尾快拆背板让主控盒可一键滑出，免拆电视即可换线/刷机；45° 倾斜灯槽将光漫反射到墙面，消除灯珠亮斑。
- **双路大电流、零闪烁硬件底座**：基于 `ESP32-S3-MINI-1-N8` 与 `SN74AHCT125DR` 3.3V→5V 高速电平转换，双独立通道驱动高达 **300 颗 SK6812 RGBW / WS2812B** 灯珠；板载 **5V 5A 自恢复过流保险丝（PPTC）+ SMBJ5.0A TVS 浪涌抑制 + PMOS 防反接 + 双通道独立 2.0A PPTC + 1000µF 卧式退耦大电容 + USB VBUS 肖特基防回灌隔离**，并集成 **INMP441 I2S 音乐律动麦克风** 与对准顶盖光窗的 **VEML7700 环境光 / IRM-H638T 红外接收头**。
- **60fps+ 零抖动同步与无电脑独立运行**：ESP-IDF v5.x C/C++ 固件采用硬件 **RMT TX DMA** 消除 Wi-Fi/USB 中断时序抖动；支持 **Hyperion / Adalight 高速串口**（1 Mbps 60fps+）、**UDP DDP (`:4048`)** 与 **E1.31 sACN (`:5568`)** 局域网同步，并在断连或无电脑时自动切换至 **12 种内置 RGBIC 模式**（含 **6500K D65 护眼偏置白光** 与 3 种 INMP441 音乐律动模式）。
- **所见即所得 Web 控制台（BiasSync Studio）**：WLED 风格跨平台 Web 控制台支持四边灯珠数自由配置、模拟电影画面边缘实时采样并渲染虚拟显示器 45° 墙面溢光效果、自定义 RGBIC 渐变分段、Gamma 2.2 色彩校准与软件电流限流安全监控，支持 Chrome/Edge WebSerial 直连发包。

### 2. 核心参数规格

| 模块 | 规格与接口 |
|---|---|
| 机械与板框（严格对齐 结构设计） | 主控盒 `84 × 54 × 24 mm`，PCB `74.0 × 44.0 × 1.6 mm`（2 层 FR4 1 oz），4×Ø3.0 mm 非金属化孔 `(±33, ±18)` + Ø8.0 mm 双面禁布区 |
| 主控与电平转换 | `ESP32-S3-MINI-1-N8`（240 MHz 双核 / 8 MB Flash / 原生 USB-C / RMT DMA / I2S）+ `SN74AHCT125DR` 3.3V→5V 高速电平转换 + 330 Ω 串阻 |
| 驱动能力 | 双通道独立输出（CH_A / CH_B，外置锁扣 JST-SM 3P 尾线），最高 **300 颗 SK6812 RGBW 或 WS2812B** @ 60 fps+ |
| 电源与多层安全防护 | 5V SELV DC5521 输入（推荐 5V 4A 认证电源）；硬件 5A 主 PPTC + SMBJ5.0A TVS + AON7403 防反接 + 双路 2.0A PPTC + 1000µF 退耦大电容 + SS54 USB 防回灌；固件默认 3.2A 总限流 / 1.35A 单路限流（最高可设 4.0A） |
| 音频与光学传感 | `INMP441` I2S 24-bit 数字 MEMS 麦克风 + `VEML7700` I2C 环境光传感器 + `IRM-H638T` 38 kHz 红外接收头（对准顶盖 `(23, 0)` 光窗，限高 ≤8.6 mm） |
| 同步协议与独立模式 | USB-CDC Hyperion/Adalight、UDP DDP (`:4048`)、E1.31 sACN (`:5568`)；12 种内置无电脑模式（含 D65 6500K 护眼偏置与音乐频谱） |
| 预估散买总成本 | 完整套件约 **¥227.73**（含 3D 结构耗材 + 2 m 120 珠灯带 + 认证 5V 4A 电源 + PCB 5 片打样 + 全部电子料 + 可选桌面灯柱，见 [BOM.csv](BOM.csv)） |

### 3. 目录结构与快速上手

```text
├── hardware/kicad/                 # KiCad 8/9 原理图/PCB、Gerber/Excellon ZIP、嘉立创 BOM/CPL 与校验脚本
├── firmware/biassync-esp32/        # ESP-IDF v5.2+ RMT DMA 固件 + Host C++17 CTest 单元测试
├── software/biassync-studio/       # Node.js 22 / TypeScript / Vite WLED 风格取色仿真 Web 控制台
├── MECHANICAL_INTERFACE.json       # 结构设计 机械尺寸与开孔契约真源
├── BOM.csv                         # 合并机械 + 电子 + 桌面选配完整物料清单
└── SPEC.md                         # 系统架构、引脚定义与验证矩阵
```

#### ① 硬件制板与校验
```bash
cd hardware/kicad
python3 scripts/verify_pcb_hardware.py    # 几何/禁布区/限高/网表/Gerber/BOM-CPL 14 项静态校验
# 在安装有 KiCad 8/9 的机器上可进一步运行官方最终 ERC/DRC：
make kicad-check
```
直接上传 `hardware/kicad/production/biassync_tv_gerbers_jlcpcb.zip`、`jlcpcb_bom.csv` 与 `jlcpcb_cpl.csv` 至嘉立创即可下单打样与 SMT 贴片。

#### ② 固件核心测试与真机烧录
```bash
# 1. 在任意 Linux/macOS/Windows C++17 环境运行核心协议与色彩校准单元测试
cmake -S firmware/biassync-esp32/test_host -B firmware/biassync-esp32/test_host/build
cmake --build firmware/biassync-esp32/test_host/build
ctest --test-dir firmware/biassync-esp32/test_host/build --output-on-failure

# 2. 在 ESP-IDF v5.2+ 环境编译并烧录至 ESP32-S3-MINI-1
cd firmware/biassync-esp32
idf.py set-target esp32s3
idf.py build flash monitor
```

#### ③ 运行 BiasSync Studio Web 控制台
```bash
cd software/biassync-studio
pnpm install
pnpm test        # 运行核心取色/协议/限流单元测试
pnpm run dev     # 打开 http://127.0.0.1:4173 体验实时屏幕取色仿真与控制台
```

### 4. 安全注意事项与合规声明
- **严格遵循 5V SELV 安全特低电压规范**：仅使用通过 3C/UL/CE 认证的隔离稳压 **5V 4A** 适配器，严禁将任何市电高压带入 3D 打印外壳内，严禁从显示器/电脑 USB 口直接驱动灯带大电流。
- **双重限流保护**：硬件板载 5A 总自恢复保险丝与双路 2.0A 自恢复保险丝，固件默认开启 3.2A 总预算 / 1.35A 单路预算软件限流（匹配 结构设计 JST-SM 尾线安全余量）。首次通电请先核对每路 `+5V / DATA / GND` 线序并用低亮度测试温升。
- **原创与开源声明**：本项目仅借鉴智能电视氛围灯品类的用户痛点与功能方向，全部电路原理图、PCB 布局、C/C++ 固件、TypeScript Web 应用与文档均为 **100% 独立原创设计**，依据 [MIT License](LICENSE) 开源发布，不含任何第三方专有固件、商标或受版权保护资产。

---

## English Documentation

### 1. Overview & Key Highlights
Inspired by the popular screen-synced ambient TV backlighting category on Amazon & Walmart, **BiasSync TV** is a **100% original, MIT-licensed open-source hardware, firmware, and web software stack** engineered to drop straight into the 结构设计 3D-printed quick-release enclosure (`84 × 54 × 24 mm`, PCB bay `74 × 44 × 1.6 mm`):

- **KiCad 8/9 74×44 mm PCB (`hardware/kicad/`)**: `ESP32-S3-MINI-1-N8` MCU + `SN74AHCT125DR` 3.3V→5V dual-channel level shifter (up to **300 SK6812 RGBW / WS2812B LEDs**) + **5V 5A resettable PPTC & SMBJ5.0A TVS** + `AON7403` PMOS reverse-polarity protection + dual `2.0A` channel PPTCs + `1000µF/10V` horizontal low-profile bulk capacitor + `SS54` USB VBUS anti-backfeed isolation + `INMP441` I2S MEMS mic + `VEML7700` ambient light sensor & `IRM-H638T` 38 kHz IR receiver aligned under the `+Z` optical window `(23, 0)`. Includes RS-274X Gerbers, Excellon drill files, and JLCPCB SMT BOM/CPL.
- **Zero-Jitter RMT DMA Firmware (`firmware/biassync-esp32/`)**: ESP-IDF v5.x C/C++ firmware driving dual independent RMT TX DMA channels at ≥60 fps. Supports **Hyperion / Adalight** high-speed USB-CDC serial, **UDP DDP (`:4048`)**, **E1.31 sACN (`:5568`)**, **12 built-in PC-free RGBIC modes** (including D65 **6500K eye-care bias lighting** and 3 INMP441 music-reactive modes), Gamma 2.2 LUT calibration, and real-time dual-channel software current limiting. Core engine is host-tested via C++17 CTest.
- **BiasSync Studio Web Console (`software/biassync-studio/`)**: WLED-inspired TypeScript/Vite console with configurable 4-edge LED counts, real-time procedural cinema edge sampling (plus optional `getDisplayMedia` screen capture), realistic 45° wall ambient-bleed rendering, custom RGBIC gradient segment editor, live power/current safety telemetry, Adalight/DDP frame inspector, WebSerial output, and interactive 74×44 mm PCB pinout overlay.

### 2. Quick Start
1. **Verify Hardware Pack**: `python3 hardware/kicad/scripts/verify_pcb_hardware.py` (and `make kicad-check` on a workstation with KiCad 8/9 `kicad-cli`).
2. **Run Firmware Core Unit Tests**: `cmake -S firmware/biassync-esp32/test_host -B firmware/biassync-esp32/test_host/build && cmake --build firmware/biassync-esp32/test_host/build && ctest --test-dir firmware/biassync-esp32/test_host/build --output-on-failure`.
3. **Flash ESP32-S3**: `cd firmware/biassync-esp32 && idf.py set-target esp32s3 && idf.py build flash monitor`.
4. **Launch Web Studio**: `cd software/biassync-studio && pnpm install && pnpm test && pnpm run dev`.

### 3. Safety & License
Use only a certified isolated **5 V / 4 A SELV** DC 5.5×2.1 center-positive power adapter. Verify `+5V / DATA / GND` continuity on both JST-SM pigtails before applying power, never hot-plug LED strips, and keep the controller ventilation slots unobstructed. Released under the [MIT License](LICENSE) — Copyright © 2026 Creative Guild Contributors.
