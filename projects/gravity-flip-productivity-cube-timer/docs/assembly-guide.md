# StudyFocus Flip — 重力翻转六面体专注计时魔方
### Gravity-Flip 6-Face Haptic Productivity Cube Timer

![StudyFocus Flip Product Hero](docs/thumbnail.png)

> **Creative Guild Batch 3 Open-Source Hardware Sample #80** · Slug: `gravity-flip-productivity-cube-timer` · Category: `electronics` · License: **MIT**

---

## 中文说明

### 1. 设计灵感与核心亮点
受亚马逊热销桌面重力翻转专注计时品类（Ticktime / Hexagon 等）的用户痛点启发，**StudyFocus Flip** 是 100% 独立原创的 MIT 开源硬件、固件与网页配套生态方案——专为图书馆、自习室与深度工作场景打造「极简零干扰」的实体专注仪表：

- **六面一翻即计时，倒扣即暂停**：将 **5 / 10 / 15 / 25 / 45 / 60 分钟**（可自由改写为 1–180 分钟）以浮雕/凹刻形式刻在 56mm 倒角正方体六面；翻至任意一面稳定 400ms 即锁定时长并自动计时，计时中将屏幕面朝下倒扣（`-Z`）即瞬间暂停并熄屏省电，翻回原面自动续接。
- **图书馆级零打扰静音震动**：板载 **DRV2605L + 8mm LRA 线性谐振马达**，提供清脆细腻的触觉反馈；同时保留 **MLT-5020 轻柔无源蜂鸣器 + MSK12C02 物理静音拨动开关** 与 **WS2812B-2020 柔光闪灯**，支持震动 / 蜂鸣 / 闪灯三模式无缝切换。
- **防误触 3 轴重力向量识别 + 屏幕自动旋转**：基于 **LIS3DH** 超低功耗加速度计（支持任意姿态翻转 `INT1` 硬件中断唤醒），内置重力模长冲击滤除（`0.75g–1.25g`）、30° 对齐锥角与 45° 棱边滞回死区、**400ms 持续稳定锁定**，并根据朝向自动将 1.28" 圆形屏旋转 **0° / 90° / 180° / 270°**。
- **内置 Flash 200 次专注历史 + 浏览器热力图控制台**：使用 W25Q16 2MB QSPI Flash 末扇区以 CRC32 校验环形缓冲区保存最近 **200 次**专注记录；配套 `software/studyfocus-web/` 浏览器工具支持**离线 3D 翻转模拟演示**、一键切换 **经典学习 / 健身 HIIT / 深度工作 / 番茄冲刺** 六面映射，并导入历史生成 **GitHub 风格 52 周每日专注热力图**。

### 2. 硬件规格参数（44×44mm 主板 / 56mm 立方体）

| 模块 | 选型与关键规格 |
| :--- | :--- |
| **主控 MCU** | RP2040（双核 ARM Cortex-M0+，QFN-56，12MHz 晶振，SWD 调试口） |
| **存储 Flash** | W25Q16JVSSIQ（16Mbit / 2MB QSPI NOR Flash，含 4KB 200 次专注记录环缓冲） |
| **姿态传感器** | LIS3DH（3 轴超低功耗 MEMS 加速度计，I2C0 `0x18`，`INT1` 接 GPIO2 翻转中断唤醒） |
| **显示屏接口** | 1.28" 240×240 圆形 IPS/OLED（GC9A01 SPI0 8-pin 1.27mm，兼容 0.96" I2C OLED 扩展） |
| **触觉与提醒** | DRV2605L（I2C0 `0x5A`）+ 8mm 币形 LRA 线性马达；MLT-5020 无源蜂鸣器（2N7002 PWM）+ MSK12C02 物理静音开关；WS2812B-2020 状态灯 |
| **电源与充放** | USB-C 16-pin（5.1kΩ CC 下拉 + USBLC6-2SC6 ESD + 500mA PTC 自恢复保险丝）+ TP4056（300mA 安全恒流充电）+ AO3401A/SS14 电源路径管理 + ME6211C33M5G 3.3V 低静态电流 LDO + 600mAh 3.7V 带保护板 602535 锂电池（典型轻度使用续航数周） |
| **PCB 尺寸** | **44.0 × 44.0 mm** 双层板（1.6mm FR-4，2.5mm 四角倒角，4× M2.5 安装孔位于 4/40mm） |
| **外观尺寸** | **56.0 × 56.0 × 56.0 mm** 倒角正方体（4.0mm 倒角，4.0mm 壁厚，水密 `.stl` + 多材质 `.glb`） |
| **DIY 散买总成本** | 约 **¥93.00 CNY**（见根目录 `BOM.csv`） |

### 3. 六面方向与自动旋转映射

| 面编号 | 重力朝上轴 | 默认时长 | 屏幕自动旋转 | 交互行为 |
| :--- | :---: | :---: | :---: | :--- |
| Face 0 | `+Y`（顶面） | `5 min` | `0°` | 翻至该面稳停 400ms 自动开始计时 |
| Face 1 | `+X`（右侧） | `10 min` | `270°` | 屏幕逆时针旋转 270° 保持正立 |
| Face 2 | `-Y`（底边） | `15 min` | `180°` | 屏幕倒转 180° 保持正立 |
| Face 3 | `-X`（左侧） | `25 min` | `90°` | 屏幕顺时针旋转 90° 保持正立 |
| Face 4 | `+Z`（屏幕朝上） | `45 min` | `0°` | 屏幕直面向上开始 45 分钟深度专注 |
| Face 5 | `-Z`（屏幕朝下） | `60 min` | `0°`（熄屏） | **计时中倒扣即暂停**；待机态翻转 `-Z` 启动 60 分钟长专注 |

### 4. 快速开始与复现指南

#### 4.1 PCB 制造与 3D 打印外壳
- **PCB 打样**：直接将 `hardware/manufacturing/studyfocus-flip-gerbers.zip` 上传至嘉立创（2 层板，1.6mm，推荐哑光黑阻焊）；如需贴片，上传 `jlc_bom.csv` 与 `jlc_cpl.csv`（全部元器件均已标注 LCSC 料号）。
- **本地 KiCad 8/9 复检**：使用 KiCad 8/9 打开 `hardware/kicad/studyfocus-flip.kicad_pro`，在投板前建议运行官方 `kicad-cli sch erc` 与 `kicad-cli pcb drc` 做最终投产核验。
- **3D 打印外壳**：切片打印 `hardware/cad/studyfocus-body.stl` 与 `hardware/cad/studyfocus-lid.stl`（推荐 PLA/PETG，0.2mm 层高，20% 填充，无需支撑或仅局部支撑），并可用任意 3D 查看器预览 `hardware/cad/studyfocus-cube.glb`。

#### 4.2 组装步骤
1. 在 `studyfocus-body.stl` 内部 4 个立柱孔压入 4 颗 M2.5 热熔铜螺母。
2. 将 1.28" 圆形屏放入 `+Z` 沉台并连接至主板 `J2` 8-pin 接口；用 3M 背胶将 8mm LRA 线性马达粘于壳体内壁并接入 `J4`。
3. 对齐 USB-C 口（`-Y` 侧）与物理静音拨动开关（`-X` 侧），用 4 颗 M2.5 螺丝将 44×44mm 主板固定至立柱。
4. 将带保护板的 600mAh 602535 锂电池插入 `J3`（JST-PH 2.0mm，**务必核对红正黑负极性**），贴合缓冲海绵放入后腔。
5. 盖上带 `60` 浮雕的 `-Z` 后盖 `studyfocus-lid.stl`，锁紧 4 颗 M2.5 沉头螺丝并粘贴防滑硅胶脚垫。

#### 4.3 固件编译与单元测试（C++17）
```bash
# 1. 在 Linux/macOS/Windows 主机运行完整核心单元测试（88 项断言：重力向量、400ms 锁定、FSM、200 条 Flash 环缓冲、协议）
cmake -S firmware -B firmware/build-host -DBUILD_HOST_TESTS=ON
cmake --build firmware/build-host -j
ctest --test-dir firmware/build-host --output-on-failure

# 2. 交叉编译 RP2040 .uf2 固件（需提前配置 PICO_SDK_PATH）
cmake -S firmware -B firmware/build-rp2040 -DBUILD_HOST_TESTS=OFF
cmake --build firmware/build-rp2040 -j
# 按住 BOOTSEL 连接 USB-C，拖入 studyfocus_rp2040.uf2 即可刷写
```

#### 4.4 浏览器伴侣工具（`software/studyfocus-web/`）
```bash
cd software/studyfocus-web
pnpm install
pnpm test        # 运行核心 Vitest 单元测试
pnpm dev         # 启动本地交互控制台（含离线 3D 翻转模拟与 52 周热力图）
pnpm build       # 构建静态部署产物 dist/
```

### 5. 电气安全与合规声明（SELV）
- **安全特低电压（SELV）**：整机严格运行于 5V USB-C 输入与 3.7V 单节锂电 / 3.3V 逻辑域，不涉及任何市电高压。
- **过流与充电保护**：USB-C 入口配置 `500mA PTC` 自恢复保险丝与 `USBLC6-2SC6` ESD 防护；TP4056 经 `4kΩ` 电阻将充电电流严格限定在 `300mA`（0.5C 安全倍率），且强制要求选用**自带 PCM 过充/过放/短路保护板**的 600mAh 锂电池，切勿使用无保护裸电芯或反接极性。
- **原创与开源声明**：本项目所有电路原理图、PCB、3D CAD 结构、C++ 固件、Web 工具与文档均为 100% 独立原创 MIT 开源作品，不含任何第三方受保护商标、Logo 或专有外观设计。

---

## English Overview

### 1. Concept & Key Features
Inspired by the ergonomics of desk gravity-flip productivity timers, **StudyFocus Flip** is a 100% original, MIT-licensed open-source hardware, firmware, and web companion project engineered for distraction-free study and deep work:

- **Flip to Focus, Face-Down to Pause**: Six engraved durations (**5 / 10 / 15 / 25 / 45 / 60 min**, customizable `1–180 min`) on a 56mm chamfered cube. Flipping any face up locks after **400ms** and starts counting immediately; flipping screen-down (`-Z`) pauses instantly and sleeps the OLED.
- **Library-Safe Haptics & Tri-Mode Alerts**: Onboard **DRV2605L + 8mm coin LRA** delivers crisp silent tactile alerts, paired with a soft **MLT-5020 passive buzzer + physical MSK12C02 hardware mute slide switch** and **WS2812B-2020** subtle LED flash.
- **Anti-Jitter 3-Axis Gravity Vector Engine & Auto Screen Rotation**: **LIS3DH** ultra-low-power MEMS accelerometer (`INT1` hardware wake) with gravity magnitude shock filtering (`0.75g–1.25g`), 30° alignment cone + 45° deadzone rejection, 400ms debounce lock, and automatic **0° / 90° / 180° / 270°** display rotation.
- **200-Session Flash Ring Buffer & Web Companion (`software/studyfocus-web/`)**: CRC32-protected 4KB Flash ring buffer on W25Q16 stores the latest 200 focus sessions. The browser companion includes an **offline 3D interactive gravity-flip simulator**, one-click **Study / HIIT / Deep Work / Pomodoro** presets, USB-CDC command generator, and a **52-week GitHub-style daily focus heatmap** with JSON/CSV import & export.

### 2. Quickstart
```bash
# Verify Hardware KiCad/Gerber/BOM-CPL invariants
python3 hardware/scripts/verify_hardware.py

# Build & Run C++17 Firmware Unit Tests (88 assertions)
cmake -S firmware -B firmware/build-host -DBUILD_HOST_TESTS=ON
cmake --build firmware/build-host -j
ctest --test-dir firmware/build-host --output-on-failure

# Run Web Companion App (TypeScript + React + Vite)
cd software/studyfocus-web
pnpm install && pnpm test && pnpm dev
```

### 3. License
Released under the **MIT License** — `Copyright (c) 2026 Creative Guild Contributors`. See [LICENSE](LICENSE).
