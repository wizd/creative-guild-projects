# KVM-Switch 2C — Dual-Host 4-Port USB-C/USB3 Peripheral Switch with Hotkey & OLED

**双主机 4 口桌面 USB-C/USB3 外设一键 KVM 切换器（KVM-Switch 2C）**

> **Creative Guild Open-Source Hardware Showcase #69** · Slug: `usbc-dual-host-kvm-switch` · Category: `electronics` · License: **MIT**

---

## 中文说明

### 1. 设计灵感与解决痛点
在“办公笔记本（MacBook / ThinkPad）+ 桌面主机（台式机 / Linux 工作站）”双机办公场景中，市面常见桌面 USB KVM 切换器（灵感品类参考：亚马逊热销桌面 USB 3.0/USB-C 外设切换器品类方向）普遍存在三大痛点：
1. **热切换导致主机 USB 挂死**：低端切换器直接硬切 D+/D- 而不做断电延迟，经常导致摄像头、USB 麦克风或机械键盘在 macOS/Windows 间切换后失灵，必须重新插拔；
2. **看不清当前连在哪台电脑**：仅靠一颗小绿灯，盲按经常切错；
3. **闭源且无法用快捷键/脚本联动切换**：无法通过电脑快捷键或桌面自动化脚本触发切换。

**KVM-Switch 2C** 是 100% 独立原创 MIT 开源硬件与软件方案，彻底解决以上痛点。

### 2. 核心亮点
- **4 层 90Ω 阻抗匹配硬件主板（102×64mm）**：
  - 2 路主机上行 USB-C（独立 5.1kΩ CC 下拉 + 防倒灌二极管，杜绝双主机互相反灌供电）；
  - 1 路独立 `5V / 3A` USB-C 辅助供电口，轻松带动 4K 摄像头、RGB 机械键盘与电容麦；
  - 4 路下行外设口（3× USB-A 3.0 + 1× USB-C），全端口配备 `USBLC6-2SC6` 超低电容 ESD 静电防护 + 独立 `SY6280AAC` 1.0A 限流保护开关；
  - 高速切换与集线架构：`TS3USB30E` (USB 2.0 480Mbps) + `HD3SS3212` (USB 3.2 10Gbps SuperSpeed) + `FE1.1s` 4 口 MTT Hub（兼容 `USB2514B` 方案）。
- **RP2040 主控 + 安全断电-延迟-重枚举固件（Pico SDK C11）**：
  - 严格 4 阶段 Break-Before-Make 安全切换时序（`80ms` 断电复位 → `120ms` 隔离高阻放电 → `40ms` 切换通道 → `60ms` 释放重枚举，总计 `300ms`），杜绝主机 USB 挂死；
  - 硬件过流保护锁存（`FAULT` 状态自动切断 VBUS 与高速开关），支持长按 1.5s 或串口 `RESET` 恢复；
  - 双通道按键防抖（机顶机械大按键 + 3.5mm TRS 桌面有线遥控按钮口）+ `0.91"` SSD1306 OLED 实时显示当前 Host A/B、自定义别名与切换计数。
- **桌面铝合金风格水密外壳（`.stl` / `.glb`）**：
  - `108×70×22mm` 45° 倒角 CNC 风格外壳（顶壳 + 底壳 + 大键帽），支持 FDM/光固化 3D 打印或 CNC 铝合金加工，附带多材质 PBR `.glb` 预览模型。
- **跨平台 WebSerial + Node CLI 伴侣工具（`software/kvm-companion/`）**：
  - 开箱即用的离线双主机切换演示模式 + 浏览器 WebSerial 直连硬件；
  - 自定义主机别名（默认“MacBook 工作 / 台式游戏”）、快捷键（`Alt+1` / `Alt+2` / `Alt+S`）、实时 OLED 镜像、端口电流监控与切换计数统计。

### 3. 核心参数规格

| 项目 | 规格 |
| :--- | :--- |
| 主板尺寸与层数 | `102.0 × 64.0 × 1.6 mm`，4 层 FR4（嘉立创 `JLC04161H-7628` 90Ω 差分阻抗） |
| 上行主机接口 | 2× USB-C（Host A / Host B，独立防倒灌） |
| 辅助供电接口 | 1× USB-C `5V / 3A`（SELV 安全特低电压） |
| 下行外设接口 | 3× USB-A 3.0 + 1× USB-C（每口 1.0A `SY6280AAC` 独立限流 + `USBLC6-2SC6` ESD） |
| 主控与显示 | RP2040 (QFN-56) + W25Q16JV (2MB) + `0.91"` 128×32 I2C OLED + 双色状态灯 |
| 切换方式 | 机顶机械大按键 / 3.5mm 外接桌面线控按钮 / USB-CDC 串口指令 / WebSerial & CLI 快捷键 |
| 外壳尺寸 | `108.0 × 70.0 × 22.0 mm`（含键帽高 `24.6 mm`） |
| DIY 散买参考成本 | 约 **¥84.55**（详见 `BOM.csv`） |

### 4. 快速组装与使用指南
1. **PCB 制板与贴片**：
   - 本地用 KiCad 8/9 打开 `hardware/kicad/kvm_switch_2c.kicad_pro` 执行一次官方 `ERC`/`DRC` 复核；
   - 将 `hardware/production/kvm_switch_2c_gerber.zip`、`jlcpcb_bom.csv`、`jlcpcb_cpl.csv` 上传至嘉立创（4 层板选 `JLC04161H-7628` 阻抗控制）。
2. **外壳打印与机械装配**：
   - 使用深空灰哑光 PETG/ABS 打印 `enclosure/kvm_switch_2c_bottom_tray.stl` 与 `kvm_switch_2c_top_shell.stl`（层高 0.16mm，顶壳倒扣 PEI 板打印获得阳极喷砂质感）；使用橙色/银色耗材打印 `kvm_switch_2c_button_cap.stl`；
   - 在底壳 4 个支撑柱压入 M2.5 热熔螺母，装入 PCB 并插入 0.91" OLED 排针，放入键帽后合上顶壳，拧入 4 颗 M2.5×6mm 螺丝并贴好底部防滑硅胶垫。
3. **烧录 RP2040 固件**：
   - 安装 Raspberry Pi Pico SDK，按 `firmware/README.md` 编译生成 `kvm_switch_2c.uf2`；
   - 按住板载 `SW2 (BOOTSEL)` 接通 USB，将 `.uf2` 拖入 `RPI-RP2` U 盘即可完成烧录。
4. **启动桌面伴侣工具（Node.js 22+）**：
   ```bash
   cd software/kvm-companion
   pnpm run build
   pnpm run start
   # 浏览器访问 http://127.0.0.1:4173 （无硬件可直接体验离线双主机切换演示模式）
   ```

### 5. 安全注意事项与合规声明
- **电气安全（SELV 5V DC）**：本设备仅支持标准 `5V DC` 供电（辅助口请使用具备过流/过压认证的 5V/3A 充电头，严禁接入高于 5.5V 的非标直流电源或高压 PD 诱骗器）。
- **防倒灌与过流保护**：上行 USB-C 与辅助供电之间均串接防倒灌二极管，下行 4 口均配备 `1.0A` 限流开关；若外设短路触发红灯 `FAULT`，请先拔除异常外设后再长按切换键 1.5 秒或发送 `RESET` 恢复。
- **100% 原创开源声明**：本项目仅借鉴桌面 USB KVM 切换器的通用产品品类方向与用户痛点，所有电路原理图、4 层 PCB、3D 外壳几何、RP2040 固件、桌面伴侣软件与视觉素材均为 **100% 独立原创 MIT 开源设计**，不含任何第三方商标、Logo 或受版权保护的专有外观。

---

## English Overview

### Overview & Key Highlights
**KVM-Switch 2C** is a 100% original, MIT-licensed open-source **dual-host 4-port desktop USB-C/USB3 peripheral switch** designed for dual-computer desk setups (e.g., Work MacBook + Gaming/Linux Desktop).

- **4-Layer Impedance-Controlled Hardware (`102×64 mm`, KiCad 8/9)**:
  - 2× Host USB-C upstreams (`5.1 kΩ` CC Rd + reverse-current blocking) + 1× Auxiliary `5V/3A` USB-C power input;
  - 4× Downstream ports (3× USB-A 3.0 + 1× USB-C), each protected by `USBLC6-2SC6` ESD TVS and `SY6280AAC` `1.0 A` current-limiting switch;
  - High-speed signal path: `TS3USB30E` (USB 2.0 480 Mbps) + `HD3SS3212` (USB 3.2 10 Gbps) + `FE1.1s` 4-port MTT Hub (`USB2514B`-compatible architecture);
  - `RP2040` MCU + `0.91"` SSD1306 OLED + tactile top switch + `3.5 mm` TRS wired remote button jack + dual-color status LEDs.
- **Safe Break-Before-Make RP2040 Firmware (`firmware/`, C11 / Pico SDK)**:
  - Deterministic 4-stage `DISCONNECT_VBUS → ISOLATE_MUX → SWITCH_SELECT → REENUMERATE` sequence (`300 ms` total) prevents host USB controller hangs;
  - Dual-channel hardware debounce, overcurrent `FAULT` latch/recovery, SSD1306 framebuffer UI, and ASCII USB-CDC command protocol (`PING`, `STATUS`, `SWITCH`, `ALIAS`, `TIMING`, `STATS`, `RESET`, `HELP`);
  - Verified with host-native C11 unit tests (`cmake -DKVM_HOST_TEST=ON && ctest`).
- **Watertight Desktop Enclosure (`enclosure/`)**:
  - Chamfered anodized-aluminum aesthetic (`108×70×22 mm`), exported as verified watertight 2-manifold `.stl` parts plus PBR multi-material `.glb`.
- **Cross-Platform WebSerial & Node CLI Companion (`software/kvm-companion/`)**:
  - Works out of the box in **Offline Dual-Host Demo Mode** or connected directly to hardware over Chrome/Edge **WebSerial**;
  - Custom host aliases, hotkeys (`Alt+1` / `Alt+2` / `Alt+S`), live pixel OLED mirror, per-port current telemetry, switch analytics, and `kvm-cli` automation.

### Quick Verification Commands

```bash
# 1. Verify KiCad 8/9 hardware & Gerber/BOM/CPL parity
python3 hardware/scripts/verify_hardware.py

# 2. Verify watertight 2-manifold STL & PBR GLB enclosure
python3 enclosure/verify_mesh.py

# 3. Run C11 firmware unit tests (host GCC)
cmake -S firmware -B /tmp/kvm-fw-build -DKVM_HOST_TEST=ON
cmake --build /tmp/kvm-fw-build && ctest --test-dir /tmp/kvm-fw-build --output-on-failure

# 4. Run TypeScript companion typecheck, unit tests, and Playwright E2E
cd software/kvm-companion && pnpm run typecheck && pnpm run test && pnpm run e2e
```

### License
Released under the **MIT License** — Copyright (c) 2026 Creative Guild Contributors. See [LICENSE](./LICENSE).
