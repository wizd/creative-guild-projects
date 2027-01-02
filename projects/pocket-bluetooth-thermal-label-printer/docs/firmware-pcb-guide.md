# LabelSnap BT — 口袋蓝牙无线热敏标签打印机
**LabelSnap BT: Pocket Wireless Bluetooth Thermal Label & QR Maker**

> **Creative Guild（创客公会）· Batch 3 · Sample #86 · `pocket-bluetooth-thermal-label-printer` · Category: `hybrid` · Rev A · MIT License**

![LabelSnap BT](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/labelsnp_bt__3d_top.png" alt="PCB 3D PCBA 正面渲染（92×68mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（92×68mm · 2层）</sub> | <img src="../hardware/pcb/renders_3d/labelsnp_bt__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（92×68mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（92×68mm · 2层）</sub> |
| <img src="images/pcb_layout_preview.png" alt="PCB 2D 正面 / 布局图（Pcb Layout Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Layout Preview）</sub> | <img src="../hardware/pcb/manufacturing/pcb_layout_preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Layout Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Layout Preview）</sub> |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 1. 设计灵感与项目定位
LabelSnap BT 面向电子创客、实验室、工作室与桌面收纳场景，解决市面便携热敏标签机（品类灵感参考 Phomemo D30/M110、Niimbot 与 Brother P-touch）常见的 **专有加密耗材、必须装手机 App、宽幅与窄幅切换繁琐、1S 电池满行打印压降发虚** 四大痛点。

本项目为 **100% 独立原创 MIT 开源全栈硬件工程**（结构设计 工业外观与机械结构 + 硬件与固件 KiCad 硬件电路、ESP-IDF 热敏打印固件与浏览器零安装标签工作室），不依赖厂商私有 App 或加密标签芯片，支持市面通用 **15–58 mm**（外径 ≤ 40 mm）普通热敏纸与模切标签卷。

### 2. 核心工程亮点
- **结构设计 精密双壳机械契约（106 × 84 × 44 mm）**：暖白 / 深海蓝 / 柿橙三色工业造型，单侧按压手动翻盖，滑动导盘兼容 15–50 mm 与 58 mm 全宽卷，内置 40 齿不锈钢隐蔽撕纸条；底部主板舱精确定义 **92 × 68 × 1.2 mm** 板框、**65 × 29 mm** 卷纸贯通避让窗与 4 颗 M2.5（84 × 60 mm 孔距）固定孔。
- **硬件与固件 KiCad 8/9 硬件电路（`hardware/`）**：
  - 100% 对齐 结构设计 `PCB_outline_mm.dxf` 与 `MECHANICAL_INTERFACE.json` 全部空间禁布区（顶面避让 18650 绝缘托架、机芯双立柱与纸轴托座；底面全部器件限高 ≤ 2.4 mm 适配 2.9 mm 净空；ESP32-S3-MINI-1 天线位于左侧 `-X` 无金属净空区）。
  - **大电流 7.4 V 升压级 + 硬件开盖断热互锁**：TI `TPS61088`（10 A 同步升压）+ 2×220 µF 低 ESR 储能电容防压降；`AO4407A` 高端 P-MOS 负载开关由 `VH_EN` 与 `LID_SW` 串联硬件互锁，开盖瞬间硬件切断 7.4 V 热敏供电。
  - **完整 1S 充放与驱动链路**：USB-C 5V（对齐右侧 `Y = -0.65 mm` 开孔）+ `USBLC6-2SC6` ESD + 2A PTC + `TP4056`（带 10k NTC 电池测温）+ `DW01A`/`FS8205A` 独立 1S PCM + 5A 快断保险丝 + `DRV8833` 步进电机驱动 + 24-pin 1.0 mm FPC（FTP-628MCL / PT48D 兼容）。
  - 直接交付可上传嘉立创的 RS-274X Gerber/Excellon 钻孔包（`labelsnp_bt_gerbers.zip`）、`jlcpcb_bom.csv` 与 `jlcpcb_cpl.csv`。
- **硬件与固件 ESP-IDF C/C++ 打印固件（`firmware/`）**：
  - 兼容标准 **ESC/POS**（`ESC @`、`GS v 0`、`ESC 7`、`ESC J`/`ESC d`、`GS V`、内置 8×16 ASCII 字库）与紧凑蓝牙 **PackBits RLE 协议（`0x1F 0x11`）**，支持任意 BLE MTU 分片流式解析。
  - **6 分区防压降加热算法（384 dots/line）**：将 6 组 64-dot 选通线按电芯电压动态分相（`VBAT ≥ 3.85V` 限 128 dots/相，低压自动降至 64 dots/相），结合 $V_H^2$ 恒能脉宽补偿与上一行热历史衰减（-20%），确保 1S 18650 电池不掉电、字迹不拖影。
  - **多级保护状态机**：30k NTC（B=3950）开路/短路检测、68°C 过热停机 / 50°C 迟滞恢复、3 次防抖缺纸检测（过滤模切间隙误报）、开盖瞬断与自动光学寻缝定位。
- **硬件与固件 浏览器零安装标签工作室（`software/labelsnap-designer/`）**：
  - 纯前端 TypeScript + React，零安装、100% 离线可用，打开浏览器即可自由拖放 **中英文文本、Code128 条码、QR 二维码、12 种贴片阻容/芯片封装图标（0402/0603/0805/1206/SOT-23/SOIC-8/QFN-32/ESP32-S3）、Floyd-Steinberg / Atkinson / Bayer 4×4 抖动图片**。
  - 实时 **203 DPI 热敏出纸预览** + **6 分区加热负荷可视化**，一键生成标准 ESC/POS 或 RLE 打印流，支持 **WebBLE（Nordic UART Service）**、**WebSerial（USB-C 115200）** 直连打印及离线导出 `.escpos` / `203 DPI .png` / `.labelsnp.json`。

### 3. 核心参数规格

| 项目 | 规格参数 |
|---|---|
| 外形尺寸与质量 | 106 × 84 × 44 mm（结构设计 Rev A 双壳），总 BOM 估算 **¥262.50** |
| 打印分辨率与幅宽 | 203 DPI（8 dots/mm），最大有效打印宽 48 mm（384 dots/line），支持 15 / 25 / 30 / 40 / 50 / 58 mm 纸卷 |
| 主板尺寸与工艺 | 92 × 68 × 1.2 mm 双层 FR4（R4.3），含 65 × 29 mm 卷纸贯通窗与 4× Ø2.9 mm M2.5 安装孔 |
| 主控与连接 | `ESP32-S3-MINI-1-N8`（兼容 ESP32-C3 配置），BLE 5.0（NUS GATT）+ USB-C 原生串口 |
| 供电与安全 | 1S 18650 2000 mAh（SELV 5V USB-C 充电），`TPS61088` 7.4V 升压 + 硬件开盖断热 + NTC 过温保护 |
| 协议与软件 | ESC/POS (`GS v 0`) + PackBits RLE (`0x1F 0x11`)；浏览器零安装工作室（WebBLE / WebSerial / 离线导出） |

### 4. 快速开始与复现指南

1. **硬件打样（嘉立创）**：直接上传 `hardware/manufacturing/labelsnp_bt_gerbers.zip`（选 1.2 mm 板厚、双层 FR4），SMT 贴片上传 `jlcpcb_bom.csv` 与 `jlcpcb_cpl.csv`。在 KiCad 8/9 中可直接打开 `hardware/kicad/labelsnp_bt.kicad_pro`。
2. **固件单元测试与烧录**：
   ```bash
   # Linux 主机运行核心协议/热管理/安全状态机单元测试（ASan + UBSan）
   cmake -S firmware/tests -B build-fw-tests && cmake --build build-fw-tests && ctest --test-dir build-fw-tests --output-on-failure

   # ESP-IDF v5.x 编译并烧录至 ESP32-S3（需本地安装 ESP-IDF）
   cd firmware && idf.py set-target esp32s3 && idf.py build flash monitor
   ```
3. **浏览器标签设计工作室**：
   ```bash
   cd software/labelsnap-designer
   pnpm install
   pnpm test          # Vitest 单元测试
   pnpm dev           # 本地开发 http://127.0.0.1:5173
   pnpm build         # 构建离线静态站点 dist/
   ```

### 5. 安全注意事项与开源声明
- **电气安全（SELV）**：仅使用合规 5 V 安全特低电压 USB 电源；18650 电芯严禁直焊或无 PCM 裸接；首次通电前先用限流电源（5 V / 1 A）逐级验证 `3.3 V` 与 `7.4 V` 空载输出及开盖断热互锁动作。
- **机械与热敏安全**：热敏头长时间满黑打印会显著升温，维护前务必断电冷却；撕纸齿条为 0.5 mm 不锈钢锯齿，请远离儿童。
- **原创与许可**：本项目所有电路设计、固件源码、Web 应用、机械结构与文档均按 [MIT License](LICENSE) 开源（Copyright 2026 Creative Guild Contributors），不含任何第三方商标或私有代码。

---

## English Documentation

### 1. Concept & Highlights
**LabelSnap BT** is a 100% original, MIT-licensed open-source pocket wireless thermal label & QR maker inspired by the portable label-maker category (Phomemo D30/M110, Niimbot, Brother P-touch) while eliminating DRM label rolls, mandatory mobile apps, and single-cell brownout fading.

- **Exact 结构设计 Mechanical Alignment (`92 × 68 × 1.2 mm`)**: KiCad 8/9 schematic, routed 2-layer PCB, RS-274X Gerbers, Excellon drills, and JLCPCB BOM/CPL locked to 结构设计 `PCB_outline_mm.dxf` (`65 × 29 mm` roll cutout, `4× M2.5 Ø2.9 mm` NPTH holes, top-side keepouts for 18650 cradle/towers/roll brackets, bottom-side ≤ 2.4 mm clearance, and metal-free `-X` RF antenna keepout for `ESP32-S3-MINI-1-N8`).
- **7.4 V High-Current Boost & Hardware Lid Interlock**: `TPS61088` synchronous boost + bulk anti-droop capacitors + `AO4407A` high-side P-MOSFET switch gated in hardware by `VH_EN AND LID_SW` so opening the lid immediately removes heating power; `TP4056` + `DW01A/FS8205A` 1S PCM + 5 A fuse + `DRV8833` bipolar stepper driver + 24-pin 1.0 mm FPC (`FTP-628MCL` / `PT48D`).
- **ESP-IDF C/C++ Firmware (`firmware/`)**: Streaming ESC/POS (`GS v 0`, `ESC 7`, `ESC J/d`, `GS V`, built-in 8×16 font) + compact BLE PackBits RLE (`0x1F 0x11`), 6-zone partitioned heating anti-droop planner (`384 dots/line`) with $V_H^2$ pulse & thermal-history compensation, NTC open/short + 68 °C/50 °C hysteresis overheat protection, debounced paper-out, lid interlock, and auto gap alignment — verified by host ASan/UBSan unit tests.
- **Zero-Install Browser WYSIWYG Studio (`software/labelsnap-designer/`)**: Pure TypeScript/React offline-first editor supporting bilingual EN/ZH text, Code128 barcodes, QR codes, 12 SMD electronic package footprints (`0402/0603/0805/1206/SOT-23/SOIC-8/QFN-32/ESP32-S3`), dithered image import (Floyd-Steinberg / Atkinson / Bayer 4×4 / Threshold), live 203 DPI thermal strip & 6-zone load preview, WebBLE/WebSerial printing, and offline `.escpos` / `.png` / `.json` export.

### 2. Quick Build & Test
- **Hardware verification**: `python3 hardware/scripts/verify_erc_drc.py`
- **Firmware host unit tests (ASan/UBSan)**: `cmake -S firmware/tests -B build-fw && cmake --build build-fw && ctest --test-dir build-fw --output-on-failure`
- **ESP-IDF build (ESP32-S3)**: `cd firmware && idf.py set-target esp32s3 && idf.py build flash monitor`
- **Web Studio**: `cd software/labelsnap-designer && pnpm install && pnpm test && pnpm build`

### 3. Safety & License
Use only a certified 5 V SELV USB supply and a protected 1S 18650 cell with thermal monitoring. Never solder directly to bare Li-Ion cells. Verify hardware lid-open `VH` cutoff before powered print trials. Released under the [MIT License](LICENSE) — Copyright (c) 2026 Creative Guild Contributors.
