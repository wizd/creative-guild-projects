# AirTally OBS — 无线相机热靴与桌面直播提示灯 / Wireless Wi-Fi Camera Hot-Shoe & Desk OBS Tally Light

> **Creative Guild Batch 3 Open-Source Hardware Project #73** · Slug: `wifi-camera-streaming-tally-light` · Category: `electronics` · License: **MIT**

![AirTally OBS Studio Render](images/thumb.jpg)

---

## 1. 设计灵感与项目简介 / Inspiration & Overview

**中文**：多机位直播、播客录制与桌面评测创作者在切换机位时，出镜主播常常不知道哪一台相机正在直播（Program），而摄影师在暗光环境下又需要低眩光的提示灯确认当前预监（Preview）或录音静音状态。借鉴亚马逊热销直播演播室配件与 OBS Live 提示灯的品类痛点，**AirTally OBS** 是一套 **100% 独立原创、MIT 开源** 的 Wi-Fi 无线相机热靴/桌面双面直播状态提示灯系统，包含：

1. **46 × 36 mm 开源 KiCad 8/9 双层硬件主板**：ESP32-C3-MINI-1-N4 主控 + 8 颗前后双面 WS2812B-2020 广角 RGB LED（正面 6 颗高亮度面向主播、背面 2 颗限流低眩光面向摄影师）+ SN74LVC1T45 电平转换 + TP4056 500mA 锂电充电与 AO3401A/SS34 无缝电源路径 + 100k/100k 1% ADC 电量监测 + USB-C (5.1kΩ CC + USBLC6 ESD + 500mA PPTC) + 一体化 ISO 518 相机冷靴与 1/4"-20 三脚架螺母扩散灯罩外壳（`.stl` / `.glb`）。
2. **ESP-IDF C/C++ 原生固件**：原生直连 **OBS Studio WebSocket v5**（完整 FIPS 180-4 SHA-256 + Salt/Challenge 鉴权、RFC 6455 帧编解码与指数退避自动重连），兼容 **vMix TCP (:8099) / HTTP XML**，支持 `CAM1–CAM8` 多机位绑定、低电量（`<3.45V`）背面心跳提醒与按键亮度/配网控制，附带 ASan/UBSan 零报错主机单元测试。
3. **浏览器多机位导播与仿真控制面板（`software/airtally-console/`）**：基于 Node.js 22 / TypeScript 构建，支持局域网 UDP 发现多盏 Tally 灯、一键切换 PGM/PVW 与 `CUT` 互换、配置机位映射与 OBS/vMix 地址，并内置**离线 4 机位模拟演播室**，零硬件即可体验完整导播联动。

**English**: Multi-camera livestreamers, studio podcasters, and solo tech creators need instant visual feedback showing which camera is **On-Air (Program)** vs **Preview**, without blinding the camera operator behind the viewfinder. Inspired by popular streaming studio tally accessories, **AirTally OBS** is a **100% independent, original MIT open-source** hardware, firmware, and web director console stack:

- **Ultra-compact 46 × 36 mm KiCad 8/9 2-layer PCB** with ESP32-C3-MINI-1-N4, 8× dual-sided WS2812B-2020 LEDs (6 front talent + 2 rear low-glare operator), SN74LVC1T45 level translator, TP4056 500mA charger + MOSFET power-path, 1% battery ADC divider, USB-C with 5.1kΩ CC resistors, ESD array, and 500mA SELV polyfuse.
- **Watertight 3D printable enclosure (`.stl` & PBR `.glb`)** integrating an **ISO 518 standard camera cold-shoe foot**, a **1/4"-20 brass tripod hex nut pocket**, and snap-fit frosted opal front/rear optical diffusers.
- **ESP-IDF C/C++ firmware** implementing native **OBS Studio WebSocket v5** (SHA-256 challenge-response auth + exponential backoff auto-reconnect), **vMix TCP/HTTP**, `CAM1–CAM8` scene binding, low-battery blink alert, and ASan/UBSan-verified host unit tests.
- **Browser Director & 4-Cam Simulator Console** (`software/airtally-console/`) in strict TypeScript with LAN UDP discovery (`:44590`), live PGM/PVW/CUT switching, REC/Mute flags, device mapping, and Playwright E2E coverage.

---

## 2. 核心参数规格 / Technical Specifications

| 参数项 / Specification | 指标 / Value |
| :--- | :--- |
| **主板尺寸 / PCB Size** | `46.0 × 36.0 × 1.6 mm`，2层 FR4，4× M2.2 安装孔 |
| **整机外壳 / Enclosure** | `52.0 × 22.0 × 48.6 mm`（含 ISO 518 冷靴与 1/4"-20 螺母底座） |
| **主控芯片 / MCU** | ESP32-C3-MINI-1-N4（RISC-V 160MHz，2.4GHz Wi-Fi 4 + BLE 5，4MB Flash） |
| **双面指示灯 / Dual-Sided LEDs** | 正面 6× WS2812B-2020（160° 匀光罩）+ 背面 2× WS2812B-2020（固件硬限 ≤25% 亮度防眩光） |
| **状态色标 / Tally Color Map** | 红 `#FF1E1E` = 直播中 PGM · 绿 `#12E060` = 预监 PVW · 蓝 `#1E78FF` = 录制中 REC · 琥珀 `#FF9800` = 静音警示 |
| **电池与充电 / Power & Battery** | USB-C 5V（双 5.1kΩ CC + 500mA PPTC + USBLC6 ESD）+ TP4056（500mA 限流）+ 3.7V 700mAh 603035 锂电 |
| **电量监测 / Battery Monitor** | GPIO0 (`ADC1_CH0`) 100kΩ/100kΩ 1% 分压，`<3.45V` 触发背面低电琥珀心跳闪烁 |
| **协议兼容 / Protocols** | OBS Studio WebSocket v5（SHA-256 鉴权 + 1s–30s 指数退避重连）、vMix TCP `:8099` / HTTP XML |
| **物理按键 / Physical Controls** | 侧拨电源开关 `SW1`；多功能键 `SW2`（短按循环 25/50/75/100% 亮度、双击自检、长按 3s 进 SoftAP 配网） |
| **单台参考物料成本 / Unit BOM** | 约 **¥46.62 CNY**（国内淘宝/嘉立创散买，详见 `BOM.csv`） |

---

## 3. 快速上手与组装指南 / Build, Assembly & Usage Guide

### 3.1 PCB 制板与贴片 / PCB Fabrication & SMT
- KiCad 8/9 源文件：`hardware/kicad/airtally-obs.{kicad_pro,kicad_sch,kicad_pcb}`
- 直接上传嘉立创生产包：`hardware/manufacturing/airtally-obs-gerbers.zip`
- SMT 贴片清单：`hardware/manufacturing/jlcpcb-bom.csv` 与 `hardware/manufacturing/jlcpcb-cpl.csv`
- 本地重新生成与校验：
  ```bash
  python3 hardware/scripts/generate_hardware.py
  python3 hardware/scripts/verify_kicad.py
  ```

### 3.2 3D 打印外壳与结构组装 / 3D Printing & Mechanical Assembly
- 打印件清单（`hardware/enclosure/`）：
  - `airtally-body.stl` — 主体与 ISO 518 冷靴底座（建议哑光黑 PETG/PLA，0.2mm 层高，3 圈外壁，15% 填充）
  - `airtally-front-diffuser.stl` — 正面乳白匀光扩散罩（建议乳白色/半透明 PLA，0.16mm 层高，100% 填充实现均匀漫反射）
  - `airtally-rear-cover.stl` — 背面盖板与摄影师低亮视窗（哑光黑 + 乳白视窗）
  - `airtally-assembly.glb` — 多材质 PBR 3D 装配预览文件
- 组装步骤：
  1. 将标准 **1/4"-20 黄铜六角螺母** 压入冷靴底座中心六角槽内（可滴少量结构胶固定）。
  2. 将 700mAh 603035 锂电池粘贴在主板背面空位（**务必确认 JST-PH 2.0 正负极与 PCB 丝印 `BAT+ / BAT-` 一致**），插入 `J2`。
  3. 将 46×36mm 主板正面朝前对准壳内 4 颗 M2 定位柱装入，确认 USB-C 口、侧拨电源开关与亮度按键顺畅对位。
  4. 卡入正面乳白扩散罩，盖上背盖并拧紧 4 颗 M2×6mm 沉头螺丝即可安装至相机热靴或 1/4" 桌面三脚架。

### 3.3 固件测试与烧录 / Firmware Tests & ESP-IDF Flashing
- 在 Linux/macOS 主机直接运行 C 语言核心协议单元测试（含 OBS WebSocket v5 SHA-256 鉴权、RFC 6455 帧编解码、vMix 与双面 LED 逻辑，带 ASan/UBSan 检查）：
  ```bash
  make -C firmware/test_host test
  ```
- 使用 ESP-IDF v5.x 编译烧录至 ESP32-C3：
  ```bash
  cd firmware
  idf.py set-target esp32c3
  idf.py build flash monitor
  ```

### 3.4 启动浏览器多机位导播控制面板 / Launch Browser Director Console
需要 Node.js 22+：
```bash
cd software/airtally-console
pnpm install
pnpm run build
pnpm run start
# 打开浏览器访问 http://127.0.0.1:3480（默认内置离线 4 机位演播室模拟，可直接点击 CUT / PGM / PVW / REC / MUTE 体验）
```

---

## 4. 安全与合规注意事项 / Safety & Compliance Notes

1. **安全特低电压（SELV）供电**：本设备仅使用 5V DC USB-C 与单节 3.7V（满电 4.2V）锂聚合物电池供电，板载 500mA 自恢复保险丝（PPTC）与 USBLC6 ESD 防护，严禁接入高于 5.5V 的外部电源。
2. **锂电池极性与热安全**：务必选用自带保护板（过充/过放/短路保护）的正规 603035 锂电池；TP4056 充电电流通过 `R3 = 2.4kΩ` 限制在 500mA（< 0.8C）；插接 JST-PH 2.0 前必须用万用表核对正负极。
3. **相机热靴电气隔离**：本外壳冷靴脚采用全绝缘 3D 打印塑料（ISO 518 机械冷靴，无底部金属触点），严禁在底部粘贴导电金属片，以免短接相机热靴同步触点。
4. **隐私与网络安全**：OBS WebSocket v5 密码采用本地 SHA-256 加盐质询认证且不会在控制面板 API 中回显；建议仅在受信任的局域网 VLAN 内启用 OBS WebSocket 服务。

---

## 5. 原创性与开源许可 / Originality & License

- 本项目仅借鉴直播演播室 Tally 提示灯的品类需求，所有原理图、PCB、外壳几何模型、ESP-IDF 固件、TypeScript 控制面板与文档均为 **100% 独立原创设计**，不包含任何第三方商标、受保护外观或闭源二进制。
- 遵循 **MIT License** 开源发布（`Copyright (c) 2026 Creative Guild Contributors`），详见 `LICENSE`。
