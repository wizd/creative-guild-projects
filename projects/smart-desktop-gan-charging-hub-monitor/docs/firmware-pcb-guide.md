# DockPower 140 — 桌面 4 口智能 USB-C 功率分配与监控充电站
# DockPower 140: Smart 4-Port Desktop USB-C PD Charging Station & Telemetry Hub

> **Creative Guild（创客公会 · https://guild.vcorp.ai）Batch 3 开源样例项目 #94**  
> Slug: `smart-desktop-gan-charging-hub-monitor` · Category: `online-service` · License: **MIT**

![DockPower 140 产品主图 / Product Hero Render](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/dockpower140_io__3d_top.png" alt="PCB 3D PCBA 正面渲染（dockpower140_io · 33.6×31.6mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（dockpower140_io · 33.6×31.6mm · 2层）</sub> | <img src="../hardware/pcb/renders_3d/dockpower140_io__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（dockpower140_io · 33.6×31.6mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（dockpower140_io · 33.6×31.6mm · 2层）</sub> |
| <img src="../hardware/pcb/renders_3d/dockpower140_main__3d_top.png" alt="PCB 3D PCBA 正面渲染（dockpower140_main · 110×68mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（dockpower140_main · 110×68mm · 4层）</sub> | <img src="../hardware/pcb/renders_3d/dockpower140_main__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（dockpower140_main · 110×68mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（dockpower140_main · 110×68mm · 4层）</sub> |
| <img src="images/pcb-alignment-preview.png" alt="PCB 2D 正面 / 布局图（Pcb Alignment Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Alignment Preview）</sub> | <img src="../hardware/pcb/kicad/fab/pcb_alignment_preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Alignment Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Alignment Preview）</sub> |


## 软件与界面截图 / Software & UI Screenshots

![软件与控制台界面（Dashboard Desktop 1440x900）](images/dashboard-desktop-1440x900.png)

*软件与控制台界面（Dashboard Desktop 1440x900）*
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 1. 设计灵感与项目定位
受桌面多设备快充痛点启发（灵感品类参考亚马逊热销带屏桌面 GaN 多口充电站，**全部机械几何、电路原理图与 PCB、ESP32-S3 固件、自托管监控平台及文档均为 100% 独立原创 MIT 开源设计**），DockPower 140 将 **15° 后仰人体工学双区面板**（左 2.0" IPS 实时功率屏 + 右 4 口单列 USB-C 与独立导光柱）、**侧边内嵌滚花拨轮**、**4 路独立同步降压 PD 3.0/PPS 功率动态分配硬件** 与 **自托管桌面充电监控与电池保护平台** 整合为一套可复现的软硬件开源工程。

### 2. 核心亮点
- **100% 精准对齐 结构设计 机械接口（`MECHANICAL_INTERFACE.json`）**：
  - **主板（4 层大电流板）**：`110.0 × 68.0 × 1.6 mm`，`2oz` 外层 + `1oz` 内层 GND / 24V_BUS 平面，4× M3 定位孔（`Ø3.4 mm`，孔距 `102.0 × 60.0 mm`），底部预留 `82.0 × 48.0 mm` 零 THT 禁布区直接经 `0.50 mm` 绝缘导热垫贴合 6061 阶梯均热铝板。
  - **前置 I/O 子板（2 层 2oz）**：`33.6 × 31.6 × 1.0 mm`，2× M2 固定孔（`Ø2.3 mm`），4× 5A 直立 USB-C 母座（沿斜面 9.0 mm 节距）与 4× 低矮状态 LED（`H ≤ 1.0 mm`）逐行对准 `Ø2.2 mm` PMMA 导光柱。
- **4 路独立 PD 硬件 + 双 INA3221 实时采流**：
  - 外置隔离 SELV `24–28 V DC` 输入（默认 XT60，DC5525 互斥备用）→ 10A 慢熔保险丝 + SMBJ30A TVS + LM74700 理想二极管防反接 → 4 路独立 **SW3518S** 同步降压 + PD 3.0 / PPS / QC4+（每路独立 10 µH / 10 A 屏蔽电感与 3×3 散热过孔阵列）→ 2× **INA3221**（`0x40` / `0x41` + 10 mΩ 1% 2512 检流电阻）→ 2× 10 kΩ B3950 NTC + 24V 4010 PWM 静音风扇 + **ESP32-S3-WROOM-1-N16R8**。
- **ESP-IDF C/C++ 智能功率分配与热降额固件（`firmware/esp32s3-dockpower/`）**：
  - **3 种功率分配模式**：`AI 动态平衡`（负载感知借调余量 + 5 W 防抖滞回）、`单口优先 100W`（优先保障笔记本 20 V / 5 A，余量 40 W 分配给其余端口）、`夜间静音限温`（总功率 ≤65 W、单口 ≤45 W、风扇 ≤35% PWM）。
  - **过温阶梯降额与故障安全**：`65 °C → 80% (112 W)`、`75 °C → 55% (77 W)`、`85 °C → 0 W` 紧急切断（含 3 °C 滞回恢复、NTC 断线/短路立即停机、4010 风扇堵转 `-10 °C` 降额保护）。
  - **充满涓流提醒与电池保护**：`IDLE → NEGOTIATING → FAST_CHARGE → TAPER → TRICKLE_FULL → PROTECT_CUTOFF`，支持自动断电防过充。
- **自托管桌面充电监控与电池保护平台（`software/dockpower-dashboard/`）**：
  - Node.js 22 + TypeScript + 内置 SQLite（WAL）+ SSE 1 Hz 实时推送 + Docker Compose 一键部署。
  - 实时 4 口电压/电流/瓦数/协议动态仪表、每口 5–100 W 功率限额滑块与使能/护电池开关、实时功率与双 NTC/PWM 热管理曲线、浏览器通知 + SSRF 防护 Webhook 推送、CSV 数据导出，内置 **4 设备快充模拟演示**（标准办公 108 W / 满载 140 W / 充满涓流 / 高温降额压测）。

### 3. 核心参数规格

| 项目 | 规格说明 |
|---|---|
| 机身外廓 | `124.0 × 82.0 × 44.0 mm`，15° 后仰前脸，右侧内嵌 Ø23 mm 52 齿滚花拨轮 |
| 输入电源 | **外置认证隔离 SELV `24–28 V DC`（≥160 W）**，XT60 默认（严禁市电入壳或双口并插） |
| 单口与总输出 | 单口最高 **100 W（20 V / 5 A PD 3.0 & PPS 3.3–21 V / 5 A）**；4 口动态合计 **140 W** |
| 主板 / I/O 子板 | 主板 `110.0 × 68.0 × 1.6 mm`（4L 2oz/1oz）；子板 `33.6 × 31.6 × 1.0 mm`（2L 2oz） |
| 遥测与热管理 | 2× INA3221 + 4× 10 mΩ 1% 采样、2× NTC 10k B3950、4010 24V PWM+TACH 风扇、6061 均热铝板 |
| 主控与显示 | ESP32-S3-WROOM-1-N16R8 + 2.0" 320×240 ST7789V IPS + EC11 编码拨轮 |
| 整机散买参考 BOM | 机壳+铝板+光学 ¥100.02 + PCB/机电 ¥95.90 + 电子料 ¥126.50 + 外置电源 ¥95.00 ≈ **¥417.42**（详见 `BOM.csv`） |

### 4. 快速开始与复现指南

#### 4.1 启动自托管监控平台（含内置 4 设备快充模拟演示）
```bash
cd software/dockpower-dashboard
pnpm install
pnpm run build
PORT=3000 DB_PATH=/tmp/dockpower140.db pnpm start
# 浏览器打开 http://127.0.0.1:3000
```
或使用 Docker Compose：
```bash
cd software/dockpower-dashboard
docker compose up -d --build
```

#### 4.2 运行固件 C++ 单元测试 & 烧录 ESP32-S3
```bash
# Linux / macOS 本机运行功率分配、热降额与涓流状态机单元测试
cmake -S firmware/esp32s3-dockpower/test_host -B /tmp/dp_fw_build
cmake --build /tmp/dp_fw_build
ctest --test-dir /tmp/dp_fw_build --output-on-failure

# 使用 ESP-IDF v5.2+ 编译烧录至 ESP32-S3 实物
cd firmware/esp32s3-dockpower
idf.py set-target esp32s3 && idf.py build && idf.py -p /dev/ttyACM0 flash monitor
```

#### 4.3 硬件 KiCad 工程与生产包校验
```bash
python3 hardware/kicad/scripts/generate_kicad_project.py
python3 hardware/kicad/scripts/verify_hardware.py
# 投板前在本地 KiCad 8/9 中执行原生 ERC/DRC 并重铺铜区（快捷键 B）：
# kicad-cli sch erc --exit-code-violations hardware/kicad/main_board/dockpower140_main.kicad_sch
# kicad-cli pcb drc --exit-code-violations hardware/kicad/main_board/dockpower140_main.kicad_pcb
```

### 5. 安全注意事项（必读）
1. **仅限外置隔离 SELV 24–28 V 直流供电**：严禁将 110/220 V 市电引入壳内；XT60 与 DC5525 互斥，未使用的开孔必须安装绝缘封孔塞，DC5525 须按实测插座/线束额定电流降额。
2. **降压拓扑余量说明**：SW3518S 为纯同步降压架构，在 24–28 V DC 输入下可稳定输出单口 20 V / 5 A（100 W）与 4 口合计 140 W，**无法保证单口 28 V / 5 A（140 W EPR）**；如需单口 140 W EPR 需改用升降压（Buck-Boost）方案。
3. **耐热阻燃外壳与电气绝缘**：PLA 仅用于 结构设计 冷态试配；通电实机必须使用耐热阻燃工程料（如 UL94 V-0 ABS-FR / PETG-FR），底部 6061 均热铝板与主板间必须可靠贴合耐压 ≥3 kV/mm 的 `0.50 mm` 绝缘导热垫，并在完成原生 KiCad ERC/DRC、绝缘耐压与满载热成像测试前勿无人值守带载运行。

---

## English Documentation

### 1. Inspiration & Overview
Inspired by the desktop multi-device LCD GaN charging station product category (100% independent, original MIT-licensed hardware, firmware, software, and mechanical design with zero third-party logos or proprietary assets), **DockPower 140** pairs a 15°-tilted ergonomic desktop hub with 4 independent USB-C PD 3.0 / PPS buck channels, dual-INA3221 telemetry, an ESP32-S3 controller with a 2.0" IPS display and knurled rotary wheel, and a self-hosted Node.js + SQLite telemetry and battery protection dashboard.

### 2. Key Highlights
- **100% Aligned to 结构设计 `MECHANICAL_INTERFACE.json`**:
  - **Main Board (`110.0 × 68.0 × 1.6 mm`, 4-Layer 2oz/1oz FR4)**: 4× M3 `Ø3.4 mm` mounts (`102.0 × 60.0 mm` pitch), `82.0 × 48.0 mm` zero-THT bottom thermal window over the 6061 aluminum spreader (`0.50 mm` insulating thermal pad).
  - **I/O Sub-Board (`33.6 × 31.6 × 1.0 mm`, 2-Layer 2oz FR4)**: 2× M2 `Ø2.3 mm` mounts, 4× 5A vertical USB-C receptacles (`9.0 mm` V-pitch), and 4× `≤1.0 mm` top-emitting LEDs aligned to the `Ø2.2 mm` PMMA light pipes.
- **4-Channel Independent Power Hardware**: Isolated external SELV `24–28 V DC` input → 10A slow-blow fuse + SMBJ30A TVS + LM74700 ideal diode → 4× **SW3518S** buck + PD 3.0/PPS/QC4+ channels (10 µH / 10 A inductors + 3×3 thermal via arrays) → 2× **INA3221** (`0x40`/`0x41`, 10 mΩ 1% shunts) → 2× 10 kΩ B3950 NTCs + 4010 24V PWM exhaust fan + **ESP32-S3-WROOM-1-N16R8**.
- **ESP-IDF C/C++ Firmware (`firmware/esp32s3-dockpower/`)**: 3 allocation modes (`AI_DYNAMIC_BALANCE`, `SINGLE_PORT_PRIORITY_100W`, `NIGHT_QUIET`), 5 W anti-flapping hysteresis, stepped thermal derating (`65 °C → 80%`, `75 °C → 55%`, `85 °C → 0 W` with hysteresis, NTC fault & fan stall fail-safes), and trickle-full / battery-protection cutoff state machine verified with native C++ CTest unit tests.
- **Self-Hosted Telemetry & Battery Protection Platform (`software/dockpower-dashboard/`)**: Node.js 22 + TypeScript + built-in `node:sqlite` (WAL) + 1 Hz SSE + Docker Compose. Includes real-time 4-port V/A/W/protocol gauges, per-port power cap sliders & switches, live power & dual-NTC/PWM charts, browser + SSRF-safe webhook notifications, CSV export, and a built-in 4-device fast-charge simulator verified with Playwright E2E tests.

### 3. Quick Start
```bash
# 1) Self-hosted dashboard (with built-in 4-device fast-charge simulator)
cd software/dockpower-dashboard
pnpm install && pnpm run build
PORT=3000 DB_PATH=/tmp/dockpower140.db pnpm start
# Visit http://127.0.0.1:3000 (or run: docker compose up -d --build)

# 2) Host C++ unit tests for firmware power/thermal/trickle engine
cmake -S firmware/esp32s3-dockpower/test_host -B /tmp/dp_fw_build
cmake --build /tmp/dp_fw_build && ctest --test-dir /tmp/dp_fw_build --output-on-failure

# 3) Hardware verification (run native kicad-cli ERC/DRC locally before ordering PCBs)
python3 hardware/kicad/scripts/verify_hardware.py
```

### 4. Electrical & Thermal Safety
- Power exclusively from an external certified **isolated SELV `24–28 V DC` (≥160 W)** supply. Never route AC mains inside the enclosure or connect XT60 and DC5525 simultaneously.
- Because SW3518S is a buck-only converter, single-port output is rated up to **100 W (20 V / 5 A PD 3.0 & PPS)** and 4-port aggregate output up to **140 W** (single-port 28 V / 5 A EPR requires a buck-boost revision).
- Use flame-retardant heat-resistant enclosure materials (e.g., UL94 V-0 ABS-FR / PETG-FR) and a verified `0.50 mm` electrically insulating thermal pad between the bottom PCB window and aluminum spreader. Complete native KiCad 8/9 ERC/DRC, dielectric withstand, and full-load thermal bench testing before unattended use.

---

## 开源许可 / License

Copyright © 2026 Creative Guild Contributors. Released under the [MIT License](LICENSE).  
All original schematics, PCB layouts, firmware, dashboard software, and documentation may be used, modified, manufactured, and redistributed freely with copyright and license notices retained. No third-party brand affiliation or endorsement is implied.
