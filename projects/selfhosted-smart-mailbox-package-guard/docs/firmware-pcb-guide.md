# MailGuard · 自托管智能信箱与快递传感枢纽

**MailGuard: Self-Hosted Smart Mailbox Sensor & Parcel Alert Hub**  
Creative Guild (https://guild.vcorp.ai) · Batch 2 · Sample #64 · `selfhosted-smart-mailbox-package-guard` · `online-service` · **MIT License**

![MailGuard Outdoor Sensor and Indoor Red-Flag Dock](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/mailguard-field__3d_top.png" alt="PCB 3D PCBA 正面渲染（mailguard-field · 60×38mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（mailguard-field · 60×38mm · 2层）</sub> | <img src="../hardware/pcb/renders_3d/mailguard-field__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（mailguard-field · 60×38mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（mailguard-field · 60×38mm · 2层）</sub> |
| <img src="../hardware/pcb/renders_3d/mailguard-dock__3d_top.png" alt="PCB 3D PCBA 正面渲染（mailguard-dock · 48×48mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（mailguard-dock · 48×48mm · 2层）</sub> | <img src="../hardware/pcb/renders_3d/mailguard-dock__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（mailguard-dock · 48×48mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（mailguard-dock · 48×48mm · 2层）</sub> |
| <img src="../hardware/pcb/field-sensor-pcb/preview-field.svg" alt="PCB 2D 正面 / 布局图（Preview Field）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Preview Field）</sub> | <img src="../hardware/pcb/indoor-dock-pcb/preview-dock.svg" alt="PCB 2D 正面 / 布局图（Preview Dock）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Preview Dock）</sub> |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 1. 设计灵感与项目定位

本项目汲取海外众筹中免月费快递投递提醒器（smart parcel dropboxes & zero-subscription delivery alert sensors）的产品交互思路，**100% 独立原创设计并采用 MIT 协议开源**。

MailGuard 彻底摆脱云订阅月费与厂商锁定，由三部分构成完整闭环：

1. **室外磁吸传感盒 + 超低功耗传感板（60×38×1.0 mm）**：背面 4 枚钕铁硼磁铁直接吸附在钢制信箱/快递箱内壁；采用 **干簧管门磁硬件外部中断唤醒 + VL53L0X 940 nm 激光测距二次验证 + 负载开关隔离的 2×AA 电压采样**，配合 `TPS63900`（75 nA 静态电流升降压芯片），实算静态休眠电流 **< 25 µA（理论典型 ~8.5 µA）**，两节普通 1.5 V AA 碱性电池可稳定续航 **6–12 个月**。
2. **室内桌面小红旗指示坞 + 控制板（48×48×1.6 mm）**：内置 ESP32-C3 接收 ESP-NOW 投递事件（同时充当本地 Wi-Fi 桥接器转发至自托管看板），自动通过高侧 MOSFET 电源门控驱动微舵机将小红旗从 `-90°` 升至 `0°`，点亮琥珀/暖白前灯窗呼吸灯；按下顶部机械复位键（精确对齐 Phase 1 `(-7.0, +1.0) mm`，高 7.0 mm）即可降旗、闪绿确认并同步清零看板。
3. **自托管包裹与信箱守护看板（`software/mailguard-hub/`）**：基于 Node.js 22 + TypeScript + 内置 SQLite（WAL 模式）+ Docker Compose，零外部付费服务，支持多信箱/多快递点管理、投递与取件时间轴、2×AA 电池电压走势与低电告警、室内坞实时数字孪生同步，以及 **通用 Webhook / Telegram / 飞书（Feishu） / Discord** 四渠道推送测试器与一键模拟投递触发按钮。

---

### 2. 核心参数与 Phase 1 机械接口对齐

所有 PCB 外廓、安装孔、高度包络与交互坐标均严格读取自 Phase 1 [`docs/MECHANICAL_INTERFACE.json`](docs/MECHANICAL_INTERFACE.json)：

| 模块 | 关键规格 | 机械对齐与工程细节 |
|---|---|---|
| **室外传感板 (`mailguard-field`)** | `60.0 × 38.0 × 1.0 mm` | 4× Ø2.4 mm NPTH 孔心 `(±27.6, ±16.6)`（孔距 55.2×33.2），**全元件置于 B.Cu 背面且高度 ≤ 1.0 mm**（避让电池上方 1.15 mm 净空与平贴盒盖）；ESP32-C3FH4 + TPS63900 + 双 SI2301 负载开关 |
| **室内指示板 (`mailguard-dock`)** | `48.0 × 48.0 × 1.6 mm` | 4× Ø2.4 mm NPTH 孔心 `(±21.0, ±21.0)`（孔距 42×42）；复位键 `SW1`（6×6×7.0 mm）精准位于 `(-7.0, +1.0) mm`；USB-C 居中 `X=0` 后沿并配 `J1_EXT` 尾线座延展至 `Y=31`；高侧电源门控舵机口（适配 Phase 1 3.7g 微舵机，电气兼容 SG90 50 Hz PWM）+ 暖白/绿双路 MOSFET LED 驱动 |
| **双端固件 (`firmware/`)** | ESP-IDF v5.x (ESP32-C3) + C11 共用核心 | 32 字节 CRC16-CCITT ESP-NOW 二进制帧 + 防重放窗口 + 5 采样中值滤波 + 堆叠包裹检测 + 迟滞消抖 + 主机端 GCC ASan/UBSan 单元测试全通过 |
| **自托管看板 (`software/mailguard-hub/`)** | Node.js 22 + TypeScript + SQLite + SSE | 单容器非 root 运行（端口 `8787`），自带 SSRF 私有网段防护、通道密钥脱敏、中英双语响应式界面与 Playwright 桌面/移动端 E2E 验收 |
| **整机参考成本 (`BOM.csv`)** | 约 **¥164.98**（含 3D 打印耗材、双板、器件、舵机与 5V 电源） | 贴合淘宝/立创商城/嘉立创真实散买与打样分摊成本，详见 [`BOM.csv`](BOM.csv) |

---

### 3. 目录结构

```text
.
├── docs/                           # Phase 1 机械接口真源 (MECHANICAL_INTERFACE.json & DXF)
├── hardware/
│   ├── field-sensor-pcb/           # 室外传感板 KiCad 8 工程、Gerber ZIP、嘉立创 BOM/CPL、SVG 预览
│   ├── indoor-dock-pcb/            # 室内指示板 KiCad 8 工程、Gerber ZIP、嘉立创 BOM/CPL、SVG 预览
│   ├── scripts/                    # generate_boards.py 与 verify_boards.py (S表达式 ERC/DRC/机械校验)
│   └── Makefile                    # 一键生成、静态校验与本地 kicad-cli ERC/DRC 门禁
├── firmware/
│   ├── common/                     # 跨平台 C11 协议编解码、室外测距状态机、室内翻旗/呼吸灯状态机
│   ├── outdoor-sensor/             # ESP32-C3 室外超低功耗深度休眠固件 (ESP-IDF)
│   ├── indoor-dock/                # ESP32-C3 室内小红旗+双色LED+Hub桥接固件 (ESP-IDF)
│   └── tests/                      # 主机端 C11 单元测试 (CMake + ASan + UBSan)
├── software/
│   └── mailguard-hub/              # 自托管快递守护看板 (Node 22 + TS + SQLite + Docker Compose + Playwright E2E)
├── BOM.csv                         # 合并 Phase 1 机械 + Phase 2 电子完整散买物料清单
├── LICENSE                         # MIT License
└── README.md
```

---

### 4. 快速复现与部署指南

#### 4.1 硬件打样与本地 KiCad ERC/DRC 校验
```bash
# 重新生成双板 KiCad 8 工程、Gerber ZIP 与嘉立创 BOM/CPL，并执行机械对齐与静态 ERC/DRC 校验
python3 hardware/scripts/generate_boards.py
python3 hardware/scripts/verify_boards.py

# 若本机已安装 KiCad 8/9，打样前请运行官方 CLI 终检（0 错误）
make -C hardware kicad-check
```
直接上传 `hardware/field-sensor-pcb/production/mailguard-field-gerbers.zip`（**板厚选 1.0 mm**）与 `hardware/indoor-dock-pcb/production/mailguard-dock-gerbers.zip`（**板厚选 1.6 mm**）至嘉立创下单，可配套上传同目录的 `jlcpcb-bom.csv` 与 `jlcpcb-cpl.csv` 进行 SMT 贴片。

#### 4.2 固件主机单元测试与 ESP32-C3 烧录
```bash
# 1. 运行主机端 C11 状态机与协议单元测试（开启 ASan + UBSan + -Werror）
cmake -S firmware/tests -B firmware/tests/build
cmake --build firmware/tests/build
./firmware/tests/build/test_mailguard_fsm

# 2. 在已安装 ESP-IDF v5.x 的机器上编译烧录室外/室内固件
cd firmware/outdoor-sensor && idf.py set-target esp32c3 && idf.py menuconfig && idf.py build flash monitor
cd firmware/indoor-dock    && idf.py set-target esp32c3 && idf.py menuconfig && idf.py build flash monitor
```

#### 4.3 启动自托管 MailGuard Hub 看板

**方式 A：Docker Compose 一键部署（推荐）**
```bash
cd software/mailguard-hub
cp .env.example .env
docker compose up -d --build
# 浏览器访问 http://localhost:8787
# 如需启用内置 Mosquitto MQTT Broker：docker compose --profile mqtt up -d
```

**方式 B：本地 Node.js 22 直接运行**
```bash
cd software/mailguard-hub
pnpm install
pnpm run build
MAILGUARD_ALLOW_LOCAL_WEBHOOKS=1 PORT=8787 node dist/server.js
# 运行单元与接口测试：pnpm test
```

---

### 5. 组装与调试要点

1. **室外盒安装**：按 Phase 1 指南先用耐候环氧封固 4 枚 Ø10×3 mm 磁铁与 940 nm 光学窗片，在 VL53L0X 发射/接收之间粘贴黑色泡棉遮光隔断以消除盖片串扰；组装 2 节反向串联的 AA 电池与弹片后，将 **元件朝下** 的 1.0 mm 室外板用 4 颗 M2×10 低头螺钉与盒盖对角锁紧，并在钉头处涂覆可移除中性防水 RTV。
2. **室内坞安装**：用 4 颗 M2×6 螺钉固定 48×48×1.6 mm 室内板至底座，确认顶部复位键杆垂直落于 `SW1`（`(-7, 1)`）中心且回弹顺畅；通过 `J1_EXT` 固定 USB-C 尾线至后方 `Y=31` 开口；先上电让舵机归位 `-90°` 零点后再锁装小红旗臂，确保放平时朝 `+Y` 向后平放不干涉桌面。
3. **联调验证**：在看板点击右上角「一键模拟投递」或在「多渠道推送测试器」中配置 Webhook / Telegram / 飞书 / Discord 测试推送；确认室内指示坞同步立旗、按下顶键清零降旗并记录时间轴。

---

## English Documentation

### 1. Overview & Design Inspiration

Inspired by subscription-free smart parcel dropboxes and home delivery alert sensors, **MailGuard** is a **100% original, MIT-licensed** open-source hardware + self-hosted software stack with zero cloud fees or vendor lock-in:

- **Outdoor Magnetic Sensor (`60 × 38 × 1.0 mm` PCB)**: Attaches magnetically inside ferromagnetic steel mailboxes. Combines a **hardware magnetic reed-switch external GPIO wakeup**, **load-switched VL53L0X 940 nm laser Time-of-Flight verification** (eliminating false alarms from wind or quick lid checks), and **switched 2× AA battery ADC telemetry** powered by a 75 nA quiescent `TPS63900` buck-boost converter (`< 25 µA` deep sleep target, **6–12 months** on 2× AA alkaline cells).
- **Indoor Desk Flag Dock (`48 × 48 × 1.6 mm` PCB)**: ESP32-C3 receiver and Wi-Fi-to-Hub bridge. Raises a physical red flag (`-90° → 0°`) via a MOSFET power-gated micro servo and illuminates a warm-white breathing mail-slot diffuser on new deliveries; a top mechanical reset button (`SW1` at exact CAD `(-7.0, +1.0) mm`, H = `7.0 mm`) lowers the flag, flashes green confirmation, and syncs clearance back to the hub.
- **Self-Hosted MailGuard Hub (`software/mailguard-hub/`)**: Lightweight Node.js 22 + TypeScript + built-in SQLite (WAL) web application packaged with multi-stage Docker Compose. Supports multi-mailbox tracking, delivery/pickup timeline filtering, 2× AA voltage trend charts with low-battery alerting (`≤ 2400 mV`), an interactive indoor dock digital twin, one-click delivery simulation, and a **4-channel push tester (Generic Webhook, Telegram, Feishu/Lark, Discord)** with SSRF protection and secret masking.

### 2. Quick Start

```bash
# Hardware: regenerate & verify KiCad 8 projects, Gerbers, JLCPCB BOM/CPL vs Phase 1 MECHANICAL_INTERFACE.json
python3 hardware/scripts/generate_boards.py
python3 hardware/scripts/verify_boards.py
# Local KiCad 8/9 CLI ERC/DRC check before fab submission:
make -C hardware kicad-check

# Firmware: run host C11 protocol & FSM unit tests (GCC + ASan + UBSan + -Werror)
cmake -S firmware/tests -B firmware/tests/build
cmake --build firmware/tests/build
./firmware/tests/build/test_mailguard_fsm

# Self-Hosted Hub: run via Docker Compose or Node.js 22
cd software/mailguard-hub && cp .env.example .env && docker compose up -d --build
# Or local Node.js 22:
cd software/mailguard-hub && pnpm install && pnpm test && pnpm start
```

---

## 开源与原创合规声明 / Open-Source & Originality Statement

Copyright © 2026 Creative Guild Contributors. Released under the **[MIT License](LICENSE)**.  
本项目仅借鉴海外众筹品类方向与免订阅本地提醒的交互理念；全部电路原理图、PCB 版图、嵌入式固件、自托管服务代码、前端界面、物料清单与工程文档均为 100% 独立原创设计，不含任何第三方受版权保护的商标、Logo、专有设计或硬编码凭据。第三方器件型号仅用于说明物料兼容规格。