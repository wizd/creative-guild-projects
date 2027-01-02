# VoiceCanvas · 语音生成 6 色水墨艺术画框

**VoiceCanvas: Voice-to-Art 6-Color E-Paper Smart Wall Canvas**  
Creative Guild · Batch 2 · #61 · `ai-voice-canvas-epaper-frame` · `online-service` · MIT License

![VoiceCanvas 画廊渲染主图](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/voicecanvas_main__3d_top.png" alt="PCB 3D PCBA 正面渲染（voicecanvas_main · 85×60mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（voicecanvas_main · 85×60mm · 4层）</sub> | <img src="../hardware/pcb/renders_3d/voicecanvas_main__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（voicecanvas_main · 85×60mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（voicecanvas_main · 85×60mm · 4层）</sub> |
| <img src="../hardware/pcb/renders_3d/voicecanvas_mic_subboard__3d_top.png" alt="PCB 3D PCBA 正面渲染（voicecanvas_mic_subboard · 14×5.2mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（voicecanvas_mic_subboard · 14×5.2mm · 2层）</sub> | <img src="../hardware/pcb/renders_3d/voicecanvas_mic_subboard__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（voicecanvas_mic_subboard · 14×5.2mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（voicecanvas_mic_subboard · 14×5.2mm · 2层）</sub> |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 设计灵感与原创声明
VoiceCanvas 受到海外众筹语音水墨画框品类（如 Kickstarter Fraimic Smart Canvas 语音生成电子纸画框）的交互启发，采用 **100% 独立原创的 MIT 开源全栈方案** 重新设计了从 **3D 打印画廊外壳（Phase 1）** 到 **KiCad 8/9 主控 PCB、ESP32-S3 超低功耗语音固件与自托管 AI 生图抖动服务（Phase 2）** 的完整闭环：按下画框底边隐藏的语音键说出一句话，画框即唤醒录音并上传至自托管服务器，经 AI 生图（或内置零 Key 离线艺术引擎）与专业 **Floyd-Steinberg 6 色 Spectra 6 电子墨水抖动算法** 打包为 192 KB 硬件位图，刷新 7.3 英寸彩色电子纸后自动进入约 19 µA 深度睡眠，单次充电即可待机数月。

### 核心亮点
1. **100% 机械对齐的 KiCad 8/9 硬件设计（`hardware/`）**：
   - `85.0 × 60.0 × 1.6 mm` 四层主控板（`F.Cu / In1 GND / In2 +3V3 / B.Cu`），四个 Ø2.9 mm 安装孔（`77 × 52 mm` 孔距、`R=3.5 mm` 禁布区）、右侧 `+2.0 mm` 悬出 USB-C、正面元件最大高度 `3.16 mm ≤ 3.3 mm`、背面全平 `0.0 mm ≤ 1.8 mm`，与 Phase 1 `MECHANICAL_INTERFACE.json` 零误差锁定；
   - 板载 `ESP32-S3-WROOM-1-N16R8`（16 MB Flash / 8 MB Octal PSRAM）、7.3" 24-pin 0.5 mm FPC 电子纸升压电路、MCP73831 500 mA 锂电充放管理 + Power-Path、XC6220B331MR（`Iq=8 µA` 1A LDO）、PCF8563T（`0.25 µA` 定时唤醒 RTC）、PMOS 电源门控，以及匹配 Phase 1 声学腔体的 `14.0 × 5.2 mm` INMP441 MEMS 麦克风子板；
   - 随附 RS-274X Gerber/Excellon 钻孔包与嘉立创 SMT `jlcpcb_bom.csv` / `jlcpcb_cpl.csv`（62 颗贴片器件 1:1 对齐）。
2. **自托管全栈画廊与 6 色抖动引擎（`software/voicecanvas-server/`）**：
   - **Node.js 22 + TypeScript + SQLite（内置 `node:sqlite`）+ React 19 + Docker Compose**，开箱零外部数据库依赖；
   - **插拔式生图适配器**：默认内置**零 API Key 离线过程艺术引擎**（水墨山水、浮世绘落日、包豪斯几何、植物版画、星空夜曲 5 种 6 色优化风格），并支持一键配置 BYOK **OpenAI Images + Whisper STT** 或本地 **ComfyUI**；
   - **专业 CIELAB 6 色电子墨水抖动引擎**：支持 Spectra 6（黑/白/黄/红/蓝/绿）与 ACeP 7 色硬件调色板、蛇形扫描 Floyd-Steinberg / Atkinson / 4×4 Ordered Bayer 抖动、饱和度/对比度/伽马/物理纸面反射色仿真、原图对比滑块，以及标准 16 字节头 + 192,000 字节 4-bit 打包 `.epd6` 硬件位图导出（带 IEEE 802.3 CRC32）；
   - **设备与播放列表管理**：支持多画框注册、Bearer Token 鉴权、`If-None-Match` ETag 304 省电跳过、定时换画播放列表、电量/RSSI 遥测与模拟 ESP32-S3 唤醒测试。
3. **超低功耗 ESP32-S3 固件（`firmware/esp32s3-voicecanvas/`）**：
   - 标准 ESP-IDF v5.x C11 工程：EXT1 双源唤醒（底边 PTT 键 `GPIO5` / PCF8563 定时中断 `GPIO4`）→ INMP441 I2S DMA 录音至 PSRAM 并封装 16 kHz 16-bit WAV → `POST /api/devices/:id/voice` 或 `GET /next-frame`（304 免刷屏）→ 流式下载 `.epd6` 至 PSRAM 校验 CRC32 → 10 MHz SPI 刷新 7.3" Spectra 6 屏 → 切断外设 PMOS 电源并进入深度睡眠。

### 系统参数规格

| 模块 | 参数与规格 |
|---|---|
| 整机外壳（Phase 1） | `212 × 154 × 18 mm`，7 件 3D 打印件，45° 斜面暖白卡纸，40° 磁吸桌脚 + 横/竖双挂槽 |
| 屏幕规格 | 7.3 英寸 Spectra 6 / ACeP 彩色电子墨水裸屏，`800 × 480`（有效区 `160 × 96 mm`），24-pin 0.5 mm FPC |
| 主控硬件（Phase 2） | `85 × 60 × 1.6 mm` 4 层板，ESP32-S3-WROOM-1-N16R8，PCF8563T RTC，INMP441 I2S 子板（`14 × 5.2 mm`） |
| 电池与续航 | 1S 3.7V 3000 mAh 保护软包，深度睡眠约 `19 µA`，按每日 2 次换画 + 6 次心跳估算理论待机数月 |
| 位图协议（`.epd6`） | 16 字节头（`"VC6E"` + 尺寸 + CRC32）+ `192,000` 字节 4-bit 打包像素 = 固定 `192,016` 字节 |
| 整机散买物料估算 | 外壳五金约 `¥36.23` + 7.3" 裸屏 `¥398.00` + 锂电/PCB/电子件 `¥112.30` ≈ **`¥546.53`**（见 `BOM.csv`） |

### 快速启动与使用指南

#### 1. 启动自托管 Web 服务（无需 API Key 即可体验）
```bash
# 方式 A：Docker Compose 一键部署
cd software/voicecanvas-server
cp .env.example .env
docker compose up -d --build
# 浏览器打开 http://127.0.0.1:8787

# 方式 B：本地 Node.js 22 + pnpm 开发/运行
cd software/voicecanvas-server
pnpm install
pnpm run build
pnpm start
```

#### 2. 硬件打样与 KiCad 验收
```bash
# 重新按 Phase 1 MECHANICAL_INTERFACE.json 生成并校验硬件包
python3 hardware/scripts/generate_kicad.py
python3 hardware/scripts/verify_hardware.py
# 在安装有 KiCad 8/9 的机器或 CI 中执行官方 ERC/DRC 终检
bash hardware/scripts/run_kicad_ci.sh
```
将 `hardware/fabrication/voicecanvas_main_gerbers.zip`、`jlcpcb_bom.csv` 与 `jlcpcb_cpl.csv` 上传嘉立创下单（4 层板 1.6 mm，单面正面贴片）。

#### 3. 编译与烧录 ESP32-S3 固件
```bash
# 本地零依赖运行 C11 协议与 CRC32 单元测试
make -C firmware/esp32s3-voicecanvas/test_host test

# 使用 ESP-IDF v5.3+ 编译烧录至 ESP32-S3-WROOM-1-N16R8
cd firmware/esp32s3-voicecanvas
idf.py set-target esp32s3
idf.py menuconfig   # 填写 Wi-Fi、自托管服务地址、Device ID 与 Bearer Token
idf.py build flash monitor
```

---

## English Documentation

### Overview & Originality
Inspired by the voice-to-art e-paper wall frame category (such as Kickstarter Fraimic Smart Canvas), **VoiceCanvas** is a **100% independently designed, MIT-licensed open-source system** spanning mechanical CAD (Phase 1), custom KiCad 8/9 electronics, ultra-low-power ESP32-S3 firmware, and a self-hosted web gallery & dithering engine (Phase 2). Press the hidden bottom push-to-talk button to speak an idea; the frame records audio via an INMP441 I2S microphone, sends it to your self-hosted server, generates and dithers a crisp 800×480 6-color Spectra 6 bitmap (`192,016` bytes `.epd6`), refreshes the e-paper display, and returns to ~19 µA deep sleep for months of cordless wall operation.

### Architecture Highlights
- **KiCad 8/9 Hardware (`hardware/`)**: 4-layer `85.0 × 60.0 × 1.6 mm` mainboard + `14.0 × 5.2 mm` INMP441 acoustic sub-board locked to Phase 1 `MECHANICAL_INTERFACE.json` (`77 × 52 mm` M2.5 mounting holes, `+2.0 mm` USB-C overhang, `H_front ≤ 3.16 mm`, flat `B.Cu`). Includes RS-274X Gerbers, Excellon drill, JLCPCB BOM/CPL (62 SMT parts), automated Python geometry/parity checker, and `run_kicad_ci.sh` for official `kicad-cli` ERC/DRC.
- **Self-Hosted Full-Stack Studio (`software/voicecanvas-server/`)**: Node.js 22 + TypeScript + built-in SQLite + React 19 + Docker Compose. Includes a zero-key deterministic offline procedural art engine (5 curated styles), pluggable BYOK OpenAI Images/Whisper & local ComfyUI adapters, perceptual CIELAB serpentine Floyd-Steinberg / Atkinson / Bayer 6-color dithering with live before/after walnut frame comparator, scheduled playlists, and authenticated ESP32-S3 REST APIs (`ETag` / `304 Not Modified` battery saver).
- **ESP32-S3 Firmware (`firmware/esp32s3-voicecanvas/`)**: ESP-IDF v5.x C11 project supporting dual EXT1 wakeup (PTT `GPIO5` & PCF8563 RTC `GPIO4`), PSRAM I2S WAV capture, HTTP REST sync, CRC32-verified `.epd6` streaming, 7.3" Spectra 6 SPI refresh, and PMOS peripheral power gating. Includes host-compiled C11 unit tests cross-verified byte-for-byte against server-generated `.epd6` binaries.

### Quick Start
```bash
# 1. Launch self-hosted VoiceCanvas Studio (zero API keys required)
cd software/voicecanvas-server && cp .env.example .env && docker compose up -d --build

# 2. Verify hardware alignment & firmware C11 protocol tests
python3 hardware/scripts/verify_hardware.py
make -C firmware/esp32s3-voicecanvas/test_host test
```

---

## 开源许可与合规声明 / License & Compliance

本项目仅借鉴海外众筹语音艺术画框的品类思路与交互理念，全部 3D 结构、电路原理图与 PCB、嵌入式固件、后端与前端代码、过程艺术引擎及文档均为 **100% 独立原创设计**，不含任何第三方专有设计、商标图形、Logo、硬编码密钥或受版权保护资产。本项目以 **MIT License** 开源发布，详见 [LICENSE](LICENSE)。

Copyright (c) 2026 Creative Guild Contributors. Distributed under the MIT License.