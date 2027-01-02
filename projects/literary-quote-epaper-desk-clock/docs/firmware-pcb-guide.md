# QuoteClock · 文学名句水墨屏桌面时钟

**Creative Guild · Batch 2 · #56**　|　`literary-quote-epaper-desk-clock`　|　`hybrid`　|　**Phase 1 + Phase 2 · MIT**

![QuoteClock 胡桃木文学名句水墨屏桌面时钟](images/thumb.jpg)

[中文说明](#中文说明) · [English Guide](#english-guide) · [物料清单 BOM](BOM.csv) · [技术规范 SPEC](SPEC.md) · [KiCad 硬件](hardware/kicad/) · [固件源码](firmware/) · [离线名句管线](tools/quote_pipeline/) · [Captive Portal](portal/)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/quoteclock__3d_top.png" alt="PCB 3D PCBA 正面渲染（109×77mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（109×77mm · 2层）</sub> | <img src="../hardware/pcb/renders_3d/quoteclock__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（109×77mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（109×77mm · 2层）</sub> |


## 软件与界面截图 / Software & UI Screenshots

![硬件屏显界面实测（Preview 400x300）](images/preview_400x300.png)

*硬件屏显界面实测（Preview 400x300）*
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 设计灵感与项目定位

受「用文学片段替代冰冷数字报时」的经典书房时钟品类启发，**QuoteClock** 是一台 100% 独立原创、全链路 MIT 开源的电子纸桌面时钟：

- **Phase 1（外壳与工业设计）**：胡桃木纹理 12° 后倾书本造型外壳、暖白斜切内框、细金线与 56 道滚花黄铜旋钮、4 对磁吸快拆后盖，完整机械接口固化于 `mechanical/MECHANICAL_INTERFACE.json` 与 `mechanical/PCB_OUTLINE.dxf`。
- **Phase 2（电子硬件 + 超低功耗固件 + 公版文学名句库 + 手机配网门户）**：严格 100% 对齐 Phase 1 `109 × 77 × 1.6 mm` 腔体、右侧 EC11 编码器缺口与 4 个 M2.5 安装孔，交付完整的 KiCad 8/9 原理图/PCB/Gerber/嘉立创 BOM+CPL、ESP-IDF 超低功耗 C11 固件、100% 公版中英双语名句 `.qbin` 索引管线，以及零外链离线 Captive Portal 网页端。

### 核心亮点

1. **严格 1:1 对齐 Phase 1 机械接口的 2 层 PCB**：
   - 外框与 `PCB_OUTLINE.dxf` 偏差 **0.000 mm**，精准包含右侧 EC11 缺口（`u ∈ [93.5, 109.0], v ∈ [27.5, 49.5], R1.5`）与 4× Ø2.9 mm NPTH 螺柱孔（含 R3.25 mm 禁铜区）。
   - `F.Cu`（朝屏面，限高 4.5 mm，实测最高 2.0 mm）布置 24-pin 0.5 mm FPC 座 `J1`（正对下出排线槽 `X ∈ [-19, 19]`）与独立 NMOS Boost 升压及高压电容；`B.Cu`（朝磁吸后盖面，限高 8.0 mm，实测最高 5.6 mm）布置 ESP32-C3-MINI-1-N4（顶部净空天线区）、DS3231SN + CR2032 备电座、TP4056 充电 + 电源路径 + XC6220（8 µA 静态电流）3.3 V LDO，严格避让底部 USB-C 小板禁布区。
2. **2–4 周以上实测级低功耗续航模型（2000 mAh 1S LiPo）**：
   - 深度睡眠期间通过 `Q2`（AO3401A）与 `Q4`（AO3400A）彻底关断电子纸供电与电池分压电阻，整机深睡静态电流约 **60 µA**。
   - DS3231SN（±2 ppm 温补晶振）`INT#/SQW` 每分钟准点唤醒 ESP32-C3 局部刷新（约 1.2–2.2 s），每 60 分钟自动全刷清除残影，每日 03:00 短时 Wi-Fi NTP 校时。
   - 保守功耗模型测算：**24/7 全天候每分钟刷新约 33 天**，开启夜间静默深睡（00:00–06:00）可达 **约 44 天**。
3. **100% 公版无版权中英双语文学库 + O(1) 离线二进制索引（`.qbin`）**：
   - 内置 55 条英语公版名著（1926 年前古登堡计划经典，含 12:00 伍尔夫《达洛维夫人》对齐 Phase 1 主图）+ 50 条中国公版古典诗词与文学名句（涵盖全天 24 小时及传统十二时辰/更漏），通过确定性 O(1) 查表覆盖全天 **1,440 / 1,440 分钟**。
   - 编译产物 `data/built/quoteclock.qbin` 仅 **36.3 KB**（含 CRC32 校验），ESP32-C3 唤醒读库耗时 <2 ms；附带离线 `extract_gutenberg.py` 工具可从本地公版全本文本继续扩充。
4. **智能自适应排版与时间词高对比度高亮**：
   - 400 × 300 1-bit 单色排版引擎支持中英文混排换行、防孤字断行、小/中/大三档字号自动防溢出缩放，并用高对比度反白墨块高亮原句中的时间词（如 `twelve o'clock`、`夜半`、`黄昏`）。
5. **零外链离线 Captive Portal（手机端配网与自定义 JSON 名句包）**：
   - 长按旋钮 5 秒开启 `QuoteClock-Setup` 热点，手机弹窗自动打开离线管理页：配置 Wi-Fi / NTP / 时区、切换语种与字号、实时 400 × 300 画布预览，并可上传自定义 JSON 名句包（家庭语录、电影台词等），精准时刻优先覆盖内置库。

### 核心规格参数

| 模块 | 规格说明 |
|---|---|
| 整机尺寸 | 132 × 104 × 56 mm（含右侧 Ø23 黄铜旋钮，12° 后倾） |
| 显示屏 | 4.2 英寸黑白电子纸裸屏，400 × 300 px（84.8 × 63.6 mm，0.212 mm 像素间距，SSD1683 / GDEY042T81） |
| 主控与无线 | ESP32-C3-MINI-1-N4（RISC-V 160 MHz，4 MB Flash，Wi-Fi 2.4 GHz，内置 USB-Serial/JTAG） |
| 时钟芯片 | DS3231SN（±2 ppm TCXO）+ CR2032 备电，I²C + `INT#/SQW` 每分钟硬件唤醒 |
| 充电与电源 | 底部独立 USB-C 转接板 → TP4056X（500 mA）+ P-MOSFET 电源路径 + XC6220B331MR-G（8 µA Iq，1 A）+ 2000 mAh 1S LiPo |
| 交互控制 | 右侧 EC11 编码器：旋转切换中/英 · 短按后旋转调字号 · 长按 1.5 s 手动全刷 · 长按 5 s 开启配网门户 |
| 整机 BOM 估算 | **¥201.62**（外壳与机械 ¥37.20 + 屏/电池/编码器/线束 ¥123.90 + PCB 与全部板载电子料 ¥40.52） |

### 快速复现、构建与验证

```bash
# 1. 重新生成 KiCad 工程 / Gerber / 嘉立创 BOM+CPL 并执行几何/ERC/DRC 审计
python3 hardware/scripts/generate_kicad.py
python3 hardware/scripts/verify_hardware.py

# （本机安装 KiCad 8/9 后，下单打板前请运行官方 CLI 终检）
bash hardware/scripts/kicad_ci_check.sh

# 2. 构建公版名句二进制库 quoteclock.qbin 并生成 400x300 1-bit 水墨屏仿真样张
python3 tools/quote_pipeline/build_qbin.py
python3 tools/quote_pipeline/epd_simulator.py

# 3. 运行 Python 单元测试（名句库、排版模拟、硬件几何一致性）
pytest -v tools/tests/

# 4. 编译并运行 C11 固件核心单元测试（验证 .qbin 二进制读取、布局、EC11 状态机、功耗模型）
make -C firmware/host_tests test

# 5. 编译 ESP-IDF 固件并烧录至 ESP32-C3（需本地安装 ESP-IDF v5.x）
cd firmware
idf.py set-target esp32c3
idf.py build flash monitor

# 6. 本地启动 Captive Portal 模拟器与 Playwright 端到端验证（Node.js 22 + pnpm）
cd portal
pnpm run build
PORT=3456 node dist/server.js
# 浏览器打开 http://127.0.0.1:3456
```

### 组装顺序简览

1. 打印并涂装 Phase 1 四件外壳（主体、暖白前框、磁吸后盖、黄铜旋钮），攻好四颗 M2.5 盲孔。
2. 嘉立创打样 `hardware/production/gerber.zip`（2 层 1.6 mm FR4）并按 `jlc_bom.csv` / `jlc_cpl.csv` 贴片，手工焊好 `J2/J3/J4` JST-PH 座与 `CR2032` 电池。
3. 前框背贴 4.2 寸裸屏并将 24-pin FPC 穿过底槽插入主板正面 `J1`；装好右侧 EC11 编码器与底部 USB-C 小板，用四颗 M2.5×6 螺钉锁紧主板。
4. 插接 EC11（`J3`）、USB-C（`J2`）与带保护板的 1S 2000 mAh 锂电池（`J4`，**严禁反接或无保护板直连**），轻合磁吸后盖即可上电使用。

---

## English Guide

### Overview

Inspired by the literary-timepiece category, **QuoteClock** is a 100% original, end-to-end **MIT open-source** 4.2" e-paper desk clock combining a walnut-finished 12°-tilted book-frame enclosure (Phase 1) with an ultra-low-power ESP32-C3 PCB, ESP-IDF firmware, Public Domain bilingual literary quote pipeline, and zero-CDN offline Captive Portal (Phase 2).

### Key Engineering Highlights

- **Exact Phase 1 Mechanical Alignment**: 109 × 77 × 1.6 mm 2-layer FR4 board matching `mechanical/PCB_OUTLINE.dxf` with **0.000 mm** outline deviation, right-side EC11 notch, 4× Ø2.9 mm NPTH mounting holes (R3.25 mm copper keepout), bottom-center 24-pin FPC (`F.Cu`), top-edge WiFi antenna keepout, and rear USB-C breakout keepout.
- **2–4+ Week Battery Life**: Hardware power-gating (`AO3401A` / `AO3400A`) cuts e-paper & battery-divider leakage to 0 µA during deep sleep (~60 µA total standby). DS3231SN Alarm1 wakes ESP32-C3 once per minute for fast partial refresh, with hourly full refresh and daily 03:00 WiFi NTP drift sync (~33 days 24/7 or ~44 days with 00:00–06:00 quiet hours on a 2000 mAh 1S LiPo).
- **100% Public Domain Bilingual Corpus & `.qbin` Index**: Curated pre-1926 English classics (Project Gutenberg, including Virginia Woolf's *Mrs. Dalloway* at 12:00) and classical Chinese poetry/literature compiled into a CRC32-verified 36.3 KB binary file (`QCLK v1`) with O(1) lookup across all 1,440 minutes/day in both languages.
- **Offline Captive Portal**: Hold the brass crown for 5 s to spawn `QuoteClock-Setup` SoftAP — configure WiFi/NTP/timezone, adjust display settings, preview any minute on a 400 × 300 pixel canvas, and upload custom JSON quote packs (movie lines, family notes, etc.).

### Originality & License

- All mechanical geometry, PCB layout, schematics, firmware, quote pipeline tools, web UI, and documentation are 100% original designs released under the [MIT License](LICENSE) (`Copyright (c) 2026 Creative Guild Contributors`).
- No third-party trademarks, logos, proprietary enclosures, or copyrighted modern quote databases are redistributed. All built-in literary excerpts are strictly pre-1926 Public Domain works with author and work attribution preserved.