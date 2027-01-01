# IR-Blaster Hub 360 — 360° 全向智能红外万能遥控中枢

> **Creative Guild Batch 3 Open Hardware Sample #74** · Slug: `universal-smart-ir-tv-remote-hub` · Category: `electronics`  
> **License**: MIT License (`Copyright (c) 2026 Creative Guild Contributors`)

---

## 中文说明

### 1. 设计灵感与项目定位
灵感源自亚马逊 / 沃尔玛热销的万能电视遥控器与智能红外中枢品类（如客厅老电视、变频空调、风扇、功放/音响仍大量依赖传统红外遥控，遥控器散落且无法接入本地智能家居的痛点）。本项目为 **100% 独立原创 MIT 开源软硬件实现**，不含任何第三方商标、云端绑定或专有协议依赖，整机物料成本仅约 **¥46.26 RMB**，即可把家中所有老旧红外家电一键接入手机浏览器与 Home Assistant 本地局域网控制。

### 2. 核心工程亮点
- **Ø64mm 圆形全向发射主板（KiCad 8/9）**：
  - 主控采用 **ESP32-C3-MINI-1-N4**（RISC-V 160MHz，4MB Flash，Wi-Fi 2.4GHz + BLE 5.0）；
  - **6 颗 940nm 大功率红外发射管**：环周 5 颗（间隔 72° 水平外射）+ 中心 1 颗广角向上（天花板漫反射补盲），采用 3 路串联平衡限流 + **AO3400A N-MOSFET** 脉冲大电流驱动（33% 占空比峰值约 660mA）+ 470µF 低 ESR 储能电容，轻松覆盖 10 米房间无死角；
  - **38kHz 一键录码接收头（VS1838B / TSOP4838）**：独立 100Ω + 47µF RC 供电滤波，精准捕获原装遥控器码值与空调长帧 RAW 波形；
  - **Sensirion SHT40-AD1B-R2 高精度温湿度传感器**：板边热隔离槽布局，实现室温滞回阈值自动联动开关空调；
  - **SELV 5V USB-C 供电保护**：双 5.1kΩ CC 下拉电阻（兼容 C-to-C 线）、1.5A 自恢复 PTC 保险丝、USBLC6-2SC6 ESD 防护与 MOSFET 栅极 10kΩ 上电下拉防误导通。
- **低矮透红外磨砂圆顶外壳（STL / GLB）**：
  - 整机外径 **Ø70mm × 高 24.5mm**，1.4mm 均匀透红外圆顶壁厚，内置 4 颗 M2.5 定位柱与防滑底座，全部网格均通过 0 非流形边水密校验。
- **ESP-IDF C++17 精准 RMT 固件**：
  - 1µs 分辨率硬件 RMT 载波调制，完整支持 **NEC（标准/16位扩展/连发）**、**Sony SIRC（12/15/20-bit @ 40kHz）**、**Philips RC5/RC6 曼彻斯特编码（@ 36kHz）**、**Samsung32** 及 **变频空调 300–600 边沿长码 RAW 录播（RLE 压缩）**；
  - 内置定时场景宏调度器（如「观影模式：开电视 → 切 HDMI 2 → 开音响 → 关氛围灯」）、SHT40 温度滞回防频繁启停控制、**Home Assistant MQTT 自动发现**与本地 **REST API**。
- **浏览器可视化遥控器面板生成器（`software/irhub-web/`）**：
  - 支持拖拽定制客厅电视 / 变频空调 / 音响虚拟遥控面板、一键录码学习、1µs RMT 波形示波器、360° 红外脉冲雷达动画、场景宏演练、SHT40 温控模拟与 Home Assistant YAML 一键导出，内置**离线模拟设备模式**开箱即玩。

### 3. 关键规格参数
| 项目 | 规格 |
|---|---|
| 主板尺寸与工艺 | Ø64.0mm 圆形 2 层 FR4 1.6mm，最小线宽 0.25mm（满足嘉立创标准工艺） |
| 整机外观尺寸 | Ø70.0mm × 24.5mm（哑光底座 + 透红外磨砂圆顶） |
| 主控芯片 | ESP32-C3-MINI-1-N4 (Wi-Fi 2.4GHz / BLE 5.0 / 4MB Flash) |
| 红外发射 | 6× 940nm（5 水平 + 1 顶部），脉冲驱动 660mA 峰值 @ 36/38/40kHz |
| 红外接收 | VS1838B / TSOP4838 38kHz 带通解码 |
| 环境传感 | Sensirion SHT40-AD1B-R2（±0.2°C / ±1.8%RH，I2C `0x44`） |
| 供电方式 | USB-C 5V DC（SELV 安全特低电压，1.5A PTC 过流保护） |
| 单套原型成本 | 约 ¥46.26 RMB（详见 [`BOM.csv`](./BOM.csv)） |

### 4. 快速上手与组装部署
1. **PCB 打样与贴片**：直接将 `hardware/fab/gerbers.zip`、`hardware/fab/jlcpcb-bom.csv`、`hardware/fab/jlcpcb-cpl.csv` 上传至嘉立创下单；手工焊接 6 颗 940nm IR LED（5 颗沿板边向外弯折 90°，1 颗居中竖直向上）及 VS1838B 接收头。
2. **外壳打印组装**：打印 `hardware/enclosure/ir_hub_base.stl`（黑色 PETG/PLA+）与 `ir_hub_dome.stl`（半透/烟熏色透红外 PETG 或光固化树脂），用 4 颗 M2.5×6mm 螺丝将主板固定在底座定位柱上，扣合圆顶罩。
3. **固件编译与测试**：
   ```bash
   # 运行主机端 C++17 红外协议与调度器单元测试（无需硬件）
   cmake -S firmware/tests -B build-fw-tests && cmake --build build-fw-tests && ctest --test-dir build-fw-tests --output-on-failure

   # 使用 ESP-IDF v5.x 编译并烧录到 ESP32-C3
   cd firmware && idf.py set-target esp32c3 && idf.py build flash monitor
   ```
4. **启动浏览器遥控面板生成器**：
   ```bash
   cd software/irhub-web
   pnpm install
   pnpm dev    # 访问 http://127.0.0.1:4173 体验离线模拟或连接实机 LAN IP
   ```

### 5. 安全注意事项与合规声明
- **电气安全**：本设备仅允许通过符合安规认证的 5V USB-C 适配器供电（SELV 安全特低电压）；严禁私自接入高压交流电源。
- **人眼安全（940nm 红外光）**：发射管仅在毫秒级 33% 占空比脉冲下工作，但调试期间请勿近距离长时间直视裸露的高功率红外 LED。
- **零信任隐私**：Wi-Fi 与 MQTT 凭据仅在配网时写入本地 NVS 分区，源码与仓库中严禁硬编码任何密钥或密码；所有局域网控制无需第三方云端中转。
- **原创与开源声明**：本项目所有电路、PCB、3D 外壳、固件与 Web 工具均为 Creative Guild 100% 独立原创作品，基于 **MIT License** 开源，严禁冒用任何商业品牌商标。

---

## English Overview

### 1. Overview & Motivation
**IR-Blaster Hub 360** is a 100% original, MIT-licensed, local-first Wi-Fi universal IR hub inspired by the everyday consumer need to unify legacy TV, inverter AC, fan, and Hi-Fi remotes into modern mobile and Home Assistant workflows—without cloud lock-in or subscriptions.

### 2. Highlights
- **Ø64mm Circular Mainboard (KiCad 8/9)**: ESP32-C3-MINI-1-N4 + **6× 940nm high-power IR LEDs** (5× horizontal at 72° intervals + 1× zenith upward ceiling bounce) driven by an **AO3400A N-MOSFET** pulsed stage (~660mA peak, 470µF reservoir cap) + **VS1838B/TSOP4838** 38kHz learning receiver with RC supply filter + thermally isolated **Sensirion SHT40** temp/humidity sensor + USB-C SELV 5V power with dual 5.1kΩ CC pulldowns, 1.5A PTC fuse, and ESD protection.
- **Fabrication & Enclosure Ready**: Complete RS-274X Gerbers (`hardware/fab/gerbers.zip`), JLCPCB BOM/CPL with LCSC part numbers, and watertight manifold `.stl` / multi-material `.glb` low-profile frosted dome enclosure (`Ø70mm × 24.5mm`).
- **ESP-IDF v5.x C++17 Firmware (`firmware/`)**: RMT v2 1µs carrier modulation supporting **NEC** (standard/extended/repeat), **Sony SIRC** (12/15/20-bit @ 40kHz), **Philips RC5/RC6** (36kHz Manchester), **Samsung32**, and **AC Long-Frame RAW** record/replay with compact RLE serialization, plus timed scene macros ("Movie Night"), SHT40 hysteresis auto-climate rules, Home Assistant MQTT Auto-Discovery, and a local REST API—verified by a 10-case native C++17 host unit test suite.
- **Browser Visual Remote Studio (`software/irhub-web/`)**: React + TypeScript drag-and-drop virtual remote designer with built-in offline hub simulator, one-click 38kHz IR code learning, real-time RMT pulse oscillogram, 360° emitter radar, timed macro runner, SHT40 climate linkage tester, and Home Assistant MQTT YAML exporter.

### 3. License
Released under the **MIT License** (`Copyright (c) 2026 Creative Guild Contributors`). See [`LICENSE`](./LICENSE).
