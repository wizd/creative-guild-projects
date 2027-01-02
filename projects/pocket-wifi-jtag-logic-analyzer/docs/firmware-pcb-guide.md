# AirProbe · WiFi 无线调试器与浏览器逻辑分析仪

**AirProbe: Wireless WiFi JTAG/SWD Debugger & Browser Logic Analyzer**  
Creative Guild · Batch 2 · Open-Source Sample #62 · `pocket-wifi-jtag-logic-analyzer` · `online-service` · MIT License

![AirProbe Hardware & Browser Workbench](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/airprobe__3d_top.png" alt="PCB 3D PCBA 正面渲染（68×35mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（68×35mm · 4层）</sub> | <img src="../hardware/pcb/renders_3d/airprobe__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（68×35mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（68×35mm · 4层）</sub> |
| <img src="images/software-pcb-overview.png" alt="PCB 2D 正面 / 布局图（Software Pcb Overview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Software Pcb Overview）</sub> | <img src="../hardware/pcb/fab/pcb_bottom.svg" alt="PCB 2D 背面图（Pcb Bottom）" width="420" /><br/><code>2D 背面</code> <sub>PCB 2D 背面图（Pcb Bottom）</sub> |
| <img src="../hardware/pcb/fab/pcb_top.svg" alt="PCB 2D 正面 / 布局图（Pcb Top）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Top）</sub> |   |


## 软件与界面截图 / Software & UI Screenshots

![软件界面与硬件总览（Software + PCB Overview）](images/software-pcb-overview.png)

*软件界面与硬件总览（Software + PCB Overview）*
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 1. 项目简介与设计灵感
**AirProbe** 是一款把 **ESP32-S3 无线 JTAG/SWD 调试器**、**双路无线串口桥** 与 **8 通道浏览器逻辑分析仪** 集成进 `76 × 42 × 17 mm` 磁吸口袋壳体的全开源软硬件工程项目。
- **品类灵感参考**：受海外众筹产品 Crowd Supply ESP32JTAG（无线调试）与 Openterface Mini-KVM（零安装浏览器工作台）的品类方向启发；**所有机械结构、4 层电路原理图与 PCB、ESP32-S3 嵌入式固件、浏览器 Canvas 逻辑分析仪、协议解码器与文档均为 100% 独立原创 MIT 开源设计**，未复用任何第三方商标、Logo 或受版权保护的专有设计。
- **严格跨阶段对齐**：Phase 2 硬件 PCB（`68.0 × 35.0 × 1.6 mm`）严格读取并锁定 Phase 1 机械接口契约 `MECHANICAL_INTERFACE.json`（四颗 Ø3.0 mm 安装孔、前端 2×5 弯针 10 脚坐标、三枚导光柱 LED 中心、触发按帽中心、右侧 USB-C 窗与底部双磁铁禁布区 0.000 mm 精准对位）。

### 2. 核心亮点
1. **KiCad 8/9 四层沉金硬件（`hardware/`）**：
   - `ESP32-S3-MINI-1-N8`（240 MHz 双核 + 原生 USB-OTG + 8 位并行 LCD_CAM DMA），PCB 天线净空区四层全掏空且远离底部磁铁。
   - `TXS0108EPWR` 8 通道自动双向电平转换（支持 **1.8V–5.0V** 目标板电平自适应）+ 22 Ω 串联阻尼电阻 + 双颗 `SRV05-4` 低电容 TVS ESD 静电保护阵列（±15 kV 空气放电）+ `USBLC6-2SC6` USB 静电保护 + `500 mA` PPTC 自恢复保险丝 + `100k/100k` 目标板 VREF ADC 电压检测与硬件 `OE` 安全联锁。
   - 全贴片单面（`F.Cu`）布局，底部 `B.Cu` 无器件且触发开关 `SW1` 采用 SMD 6×6×7 mm，彻底避开 Phase 1 底部双 Ø10×2 mm 钕铁硼磁铁槽。
   - 完整交付 KiCad 8/9 工程（`.kicad_pro`/`.kicad_sch`/`.kicad_pcb`）、10 层 RS-274X Gerber + 2 份 Excellon 钻孔打包文件（`airprobe_gerbers.zip`）及嘉立创 SMT `jlcpcb_bom.csv` / `jlcpcb_cpl.csv`。
2. **ESP32-S3 ESP-IDF C/C++ 固件（`firmware/airprobe-fw/`）**：
   - **OpenOCD `remote_bitbang` TCP 桥（`:3333`）** + **CMSIS-DAP v2 over WiFi（`:3334`）**，支持 JTAG 与 ARM SWD（含 `0xE79E` 切换序列）。
   - **双路无线串口桥（`:4001` / `:4002`）**，支持环形缓冲与溢出计数。
   - **8 通道高速采样触发引擎**：基于 ESP32-S3 LCD_CAM 并行 8 位 DMA，支持上升沿/下降沿/双边沿/电平/多通道掩码触发、预触发环形缓冲、无损 RLE 压缩与带 IEEE 802.3 CRC32 校验的 `APWF` 二进制 WebSocket 推流。
   - 逻辑分析仪高阻输入与 SWD/JTAG 主动驱动模式实行**硬件 `OE` 互斥安全联锁**。
3. **浏览器逻辑分析与远程串口工作台（`software/airprobe-ui/`）**：
   - 零外部运行时依赖的 Node.js 22 + TypeScript + RFC 6455 WebSocket + HiDPI HTML5 Canvas 应用（含多阶段非 root `Dockerfile` 与 `docker-compose.yml`）。
   - 桌面级交互波形视图：滚轮锚点缩放、拖拽平移、**T1/T2 双游标实时测时与频率换算**、触发时刻线。
   - 内置 **I2C / UART / SPI 实时协议解码器**（波形内联彩色气泡 + 底部可过滤解码事件表 + 点击跳转到对应波形位置）。
   - 内置 **远程串口终端**（支持实时双向收发）与 **无线 JTAG/SWD 配置面板**（含可直接复制的 `openocd.cfg` 与 2×5 引脚速查图）。
   - 支持一键导出标准 **IEEE 1364 `.vcd`**（GTKWave 兼容）与 **sigrok / PulseView `.sr`** 波形文件，并**内置真实感多协议模拟信号发生器模式**，无硬件即可直接打开体验。

### 3. 核心参数与 2×5 接口定义

| 维度 | 规格 |
| :--- | :--- |
| 整机 / PCB 尺寸 | 外壳 `76 × 42 × 17 mm`（Phase 1） / 4 层 PCB `68 × 35 × 1.6 mm`（R1.0，四孔 Ø3.0 孔距 60×27 mm） |
| 主控与无线 | ESP32-S3-MINI-1-N8（240 MHz 双核，8 MB Flash，Wi-Fi 4 802.11 b/g/n，原生 USB-C） |
| 采样与电平 | 8 通道逻辑分析最高 20 MHz 采样；TXS0108E 支持 1.8V–5.0V 自动电平适配 + 全通道 TVS ESD |
| 调试与桥接协议 | OpenOCD `remote_bitbang` (`:3333`)、CMSIS-DAP v2 (`:3334`)、双路串口 (`:4001/:4002`)、WebSocket `APWF` (`:80/ws`) |
| 导出格式 | IEEE 1364 `.vcd`、sigrok / PulseView `.sr` |
| 单套散买物料成本 | 约 **¥40.37**（含 Phase 1 3D 打印外壳/磁铁/排线 + Phase 2 4层沉金 PCB 与全部电子器件，见 `BOM.csv`） |

正视前端 2×5 接口（键槽朝上，与 Phase 1 面板丝印完全一致）：

| 排位 | 第 1 列 | 第 2 列 | 第 3 列 | 第 4 列 | 第 5 列 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 上排 | `1` CH0 / SWDIO / TMS (GPIO4) | `3` CH2 / UART TX (GPIO6) | `5` CH4 / TDI / SPI CS# (GPIO8) | `7` CH6 / nRST / MOSI (GPIO10) | `9` GND |
| 下排 | `2` CH1 / SWCLK / TCK (GPIO5) | `4` CH3 / UART RX (GPIO7) | `6` CH5 / TDO / SCLK (GPIO9) | `8` CH7 / AUX / MISO (GPIO11) | `10` GND |

### 4. 快速上手（无硬件即可体验）

#### 启动浏览器逻辑分析仪（Node.js 22 或 Docker Compose）
```bash
# 方式 A：Node.js 22 本地运行（默认开启内置真实感多协议模拟器）
cd software/airprobe-ui
pnpm install
pnpm build
pnpm start
# 浏览器打开 http://127.0.0.1:8080

# 方式 B：Docker Compose 一键拉起
cd software/airprobe-ui
docker compose up --build -d
```

#### 运行全套自动化测试
```bash
# 1. 硬件 KiCad S-expr / ERC / DRC / 机械对位与 Gerber 校验
python3 hardware/scripts/verify_kicad.py

# 2. 固件核心引擎主机单元测试（GCC + ASan + UBSan）
make -C firmware/airprobe-fw/test_host test

# 3. 浏览器工作台单元测试（协议 / I2C / UART / SPI / VCD / SR）
pnpm --dir software/airprobe-ui test
```

#### 硬件打样与固件编译烧录（本地开发环境）
1. **PCB 打样**：直接上传 `hardware/fab/airprobe_gerbers.zip` 至嘉立创（4 层 FR4、1.6 mm、JLC04161H-7628），如需贴片一并上传 `hardware/fab/jlcpcb_bom.csv` 与 `hardware/fab/jlcpcb_cpl.csv`；建议先在本地 KiCad 8/9 中执行 `kicad-cli sch erc` 与 `kicad-cli pcb drc` 做投板前复核。
2. **固件编译**：在安装 ESP-IDF v5.3+ 的主机上进入 `firmware/airprobe-fw/` 执行 `idf.py set-target esp32s3 && idf.py build flash monitor`。
3. **整机装配**：按 Phase 1 `README.md` 粘接底托两片 Ø10×2 mm 磁铁 → 放入 4 层功能 PCB（前孔套定位销，底部无凸出焊脚）→ 装入导光柱与橙色按帽 → 垂直扣盖并拧紧底部两颗 M2.5×12 沉头螺钉。

---

## English Documentation

### 1. Overview & Originality
**AirProbe** is a pocket-sized, 100% open-source **Wireless WiFi JTAG/SWD Debugger, Dual UART Bridge, and 8-Channel Browser Logic Analyzer** designed to fit cleanly inside the Phase 1 `76 × 42 × 17 mm` magnetic 3D-printed enclosure.
- **Inspiration & Originality**: Inspired at the category level by Crowd Supply's ESP32JTAG wireless debugger and Openterface Mini-KVM's browser-first bench workflow. All mechanical CAD, 4-layer KiCad schematics & PCB layout, ESP32-S3 firmware, Canvas waveform viewer, protocol decoders, and documentation are **100% independently created under the MIT License**, with no third-party trademarks, logos, or proprietary assets.
- **Strict Mechanical Co-Design**: The `68.0 × 35.0 × 1.6 mm` 4-layer PCB is programmatically generated and verified to **0.000 mm** alignment against Phase 1 `MECHANICAL_INTERFACE.json` (4× Ø3.0 mm mounting holes, 10-pin right-angle header, 3× light-pipe LEDs, tactile trigger switch, +X overhanging USB-C window, antenna keepout, and bottom magnet keepouts).

### 2. Key Features
- **KiCad 8/9 4-Layer PCB (`hardware/`)**: ESP32-S3-MINI-1-N8, TXS0108EPWR 8-ch bidirectional auto-level shifter (1.8V–5.0V), dual SRV05-4 TVS ESD arrays on CH0–CH7, USBLC6-2SC6 USB ESD, 500 mA PPTC polyfuse, target VREF ADC monitor (`GPIO1`), single-sided top SMT assembly clearing bottom magnet pockets, complete RS-274X Gerbers + Excellon drills + JLCPCB BOM/CPL.
- **ESP-IDF C/C++ Firmware (`firmware/airprobe-fw/`)**: OpenOCD `remote_bitbang` TCP server (`:3333`), CMSIS-DAP v2 over WiFi (`:3334`), Dual UART Bridge (`:4001/:4002`), ESP32-S3 LCD_CAM 8-bit DMA trigger engine (rising/falling/any/level/pattern triggers, pre-trigger ring buffer, lossless RLE + CRC32 `APWF` binary WebSocket frames), and ASan/UBSan-verified host unit test suite.
- **Zero-Install Browser Workbench (`software/airprobe-ui/`)**: Node.js 22 + TypeScript + RFC 6455 WebSocket + HiDPI HTML5 Canvas logic analyzer with zoom/pan, dual T1/T2 timing cursors, real-time **I2C / UART / SPI protocol decoders**, interactive Remote Serial Terminal, OpenOCD/CMSIS-DAP panel, standard **`.vcd`** & **`.sr`** (PulseView/sigrok) export, Docker Compose support, and a built-in realistic **Signal Generator Simulator Mode** for instant hardware-free demos.

### 3. Quick Start (Simulator Demo Ready Out of the Box)
```bash
cd software/airprobe-ui
pnpm install && pnpm build && pnpm start
# Open http://127.0.0.1:8080 in any modern browser
# Or launch via Docker Compose:
docker compose up --build -d
```

### 4. License
Copyright (c) 2026 Creative Guild Contributors. Released under the [MIT License](LICENSE). Third-party product names are referenced solely for category inspiration and imply no endorsement.