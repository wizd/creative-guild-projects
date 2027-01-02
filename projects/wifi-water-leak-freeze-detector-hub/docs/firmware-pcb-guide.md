# AquaGuard Hub — 自托管厨卫漏水与低温防冻传感告警系统

**Self-Hosted Wi-Fi Water Leak & Pipe Freeze Detector System (结构设计 CAD + 硬件与固件 PCB · Firmware · Self-Hosted Server)**

Creative Guild · Batch 3 · Project #90 · `wifi-water-leak-freeze-detector-hub` · `online-service` · **MIT License**

![AquaGuard Hub Overview](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/aquaguard-sensor-pcb__3d_top.png" alt="PCB 3D PCBA 正面渲染（56×56mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（56×56mm · 2层）</sub> | <img src="../hardware/pcb/renders_3d/aquaguard-sensor-pcb__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（56×56mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（56×56mm · 2层）</sub> |
| <img src="images/pcb-assembly.png" alt="PCB 2D 正面 / 布局图（Pcb Assembly）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Assembly）</sub> | <img src="../hardware/pcb/aquaguard-sensor-pcb/preview/aquaguard-pcb-assembly.svg" alt="PCB 2D 正面 / 布局图（Aquaguard Pcb Assembly）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Aquaguard Pcb Assembly）</sub> |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/desktop-alarm.png" alt="告警与异常状态界面（Desktop Alarm）" width="420" /><br/><code>Desktop</code> <sub>告警与异常状态界面（Desktop Alarm）</sub> | <img src="images/desktop-normal.png" alt="软件与控制台界面（Desktop Normal）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Desktop Normal）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 1. 设计灵感与项目定位
厨卫软管爆裂、洗衣机排水倒灌与冬季地下室水管结冰往往发生在隐蔽角落。本项目汲取亚马逊/沃尔玛热销家庭安防品类（Wi-Fi 漏水与防冻传感器）的用户痛点与使用场景，打造 **100% 独立原创、完全可自托管、无云端月费订阅** 的 MIT 开源软硬件全栈方案：

- **结构设计 机械套件（已交付于上游 Rev A）**：Ø68 × 21 mm 厨卫防泼溅探测圆饼（底面 3 枚 316L 不锈钢探针 0.30 mm 离地 + 顶部集水斗双镀金针 + 60×1.5 mm 硅胶 O 圈 + 疏水 ePTFE 声膜 + 全封闭水滴电容静音区）及可选桌立声光网关壳体。
- **硬件与固件 硬件 PCB（`hardware/aquaguard-sensor-pcb/`）**：100% 对齐 结构设计 `MECHANICAL_INTERFACE.json` 的 Ø56.0 × 1.0 mm 圆形 2 层 KiCad 8/9 PCB；采用 `ESP32-C3-MINI-1-N4` + `TPS63900`（75 nA 升降压）+ `TLV3691`（75 nA 硬件比较器，遇水 <50 ms 硬中断唤醒）+ `SHT40`（±0.2°C 防冻）+ `PAM8904`（3× 升压 ~18 Vpp 驱动压电蜂鸣器），计算待机电流 **~7.3 µA（<15 µA 目标）**，底层电池投影区 **0 SMD 元件**。
- **硬件与固件 超低功耗固件（`firmware/aquaguard-node/`）**：ESP-IDF v5.2+ C11 固件，支持深度睡眠 + 每日 24h 心跳报活、遇水/低温（<3.0°C，4.5°C 回差）立即连网推送并拉响本地蜂鸣器、电容按键湿手锁定（2s 防误触）+ 短按 15 分钟消音 + 长按 3 秒自检、以及每设备独立 `HMAC-SHA256` 报文签名。
- **硬件与固件 自托管家庭安防中心（`software/aquaguard-server/`）**：零运行时第三方依赖的 Node.js 22 + TypeScript + SQLite (`node:sqlite` WAL) + SSE 实时控制中心 + Docker Compose 一键部署。支持家庭 SVG 户型平面图多区域探头总览（厨房水槽、洗衣机、卫生间、地下室）、**漏水 / 结冰 / 低电 / 失联四级告警**、内置**飞书 / Telegram / Discord / Email / Custom Webhook 推送适配器**与**一键模拟漏水演练**。

### 2. 核心规格参数

| 模块 | 规格与设计目标 |
|---|---|
| 探测圆饼外形 / PCB | 壳体 Ø68 × 21 mm；PCB Ø56.0 × 1.0 mm，6 处 NPTH 机械孔与 结构设计 `sensor_pcb.dxf` 误差 <0.001 mm |
| 漏水感知与唤醒 | 底面 3×M3 316L 探针（1 MΩ SELV 限流）+ 顶部双镀金滴水针；`TLV3691` 比较器 `<50 ms` 硬中断唤醒 `GPIO2` |
| 低温防冻监测 | `SHT40-AD1B-R2`（±0.2°C，板边缘低热滞后布置）；默认 `<3.0°C` 触发防冻预警、`≥4.5°C` 回差解除 |
| 供电与待机预算 | 2×AAA 碱性串联（默认推荐）或单节带保护板 14500（二选一）；硬件计算待机 ~7.3 µA（含每日心跳均流 ~11.0 µA） |
| 本地声光告警 | `PAM8904` 3× 电荷泵 BTL 驱动背装 Ø12×7.5 mm 无源压电片经 Ø7.0 mm 板孔出声（100 dB @0.1m 需实物声级计复测） |
| 自托管服务端 | Node.js 22 + TypeScript + `node:sqlite` + SSE + Docker Compose（多阶段非 root 镜像，内存占用低） |
| 物料参考成本（见 `BOM.csv`） | 单只无线探测圆饼（含 3D 壳体+五金+电子+2×AAA）：**约 ¥128.74**；加可选桌立网关全套：**约 ¥186.64** |

### 3. 快速上手与部署指南

#### A. 启动自托管家庭漏水安防中心（Docker Compose）
```bash
cd software/aquaguard-server
cp .env.example .env
docker compose up -d --build
# 浏览器访问 http://localhost:8080 ，点击「一键模拟漏水演练」体验全链路告警与 Webhook 推送
```

#### B. 本地 Node.js 22 开发与全套验证
```bash
cd software/aquaguard-server
pnpm install
pnpm run verify          # TypeScript 严检 + 单元测试 + 全栈 API & Mock Webhook 集成测试
pnpm run build
AQUAGUARD_DB_PATH=/tmp/aquaguard.sqlite AQUAGUARD_ALLOW_PRIVATE_WEBHOOKS=true node dist/main.js
```

#### C. 固件核心单元测试与 ESP-IDF 烧录
```bash
# 1. 宿主 Linux/macOS 直接运行 C11 状态机、SHT40 CRC-8、低功耗预算与 HMAC 协议单测（ASan+UBSan）
cmake -S firmware/aquaguard-node/tests -B /tmp/aquaguard-fw-build
cmake --build /tmp/aquaguard-fw-build
ctest --test-dir /tmp/aquaguard-fw-build --output-on-failure

# 2. 在已安装 ESP-IDF v5.2+ 的开发机上编译烧录至 ESP32-C3
cd firmware/aquaguard-node
idf.py set-target esp32c3
idf.py menuconfig   # 配置 Wi-Fi、自托管服务 URL、Device ID 与服务端生成的 HMAC Secret
idf.py build && idf.py -p /dev/ttyUSB0 flash monitor
```

#### D. 硬件 PCB 复现与制板校验
```bash
python3 hardware/scripts/generate_kicad_project.py
python3 hardware/scripts/verify_pcb.py
# 投板前请在本机 KiCad 8/9 中执行官方 ERC/DRC 并复核铺铜与天线净空：
# kicad-cli sch erc --severity-all hardware/aquaguard-sensor-pcb/aquaguard-sensor-pcb.kicad_sch
# kicad-cli pcb drc --severity-all hardware/aquaguard-sensor-pcb/aquaguard-sensor-pcb.kicad_pcb
```

### 4. 安全注意事项（Electrical & Operational Safety）
1. **严格遵守安全特低电压（SELV）**：探测圆饼仅允许使用单一合格预接线电池包（2×AAA 碱性或带保护板 14500，严禁混用、严禁壳内充电、严禁焊接裸电芯）；所有外露漏水探针均串联 `1 MΩ` 限流保护电阻并配 ESD 二极管。可选桌立网关仅接认证隔离 5 V DC 电源并保持在干区，**严禁引入市电**。
2. **原型边界与防冻提示**：本开源工程尚未取得商业 IP 防水认证、声压计量认证或 UL/CE 认证；温度读数受壳体热容与摆放位置影响，不能直接等同于水管内部水温。请勿在耳边近距离测试高分贝蜂鸣器，也勿将 DIY 原型作为唯一财产保护手段。
3. **零信任网络安全**：仓库不包含任何硬编码密钥、Wi-Fi 密码或真实 Webhook URL；生产部署建议启用反向代理 HTTPS、设置 `AQUAGUARD_ADMIN_TOKEN`，并保持 `AQUAGUARD_ALLOW_PRIVATE_WEBHOOKS=false` 防止 SSRF。

---

## English Documentation

### 1. Overview & Motivation
Hidden leaks under kitchen sinks, behind washing machines, and freezing basement pipes cause severe property damage. Inspired by popular home-safety water leak & freeze detectors, **AquaGuard Hub** is a **100% original, MIT-licensed, fully self-hosted** open-source stack with zero cloud subscriptions:

- **结构设计 Enclosures (Rev A)**: Ø68 × 21 mm splash-resistant detector puck (3× 316L stainless floor probes at 0.30 mm clearance, dual gold-plated top drip pins, 60×1.5 mm silicone O-ring, hydrophobic ePTFE acoustic membrane, sealed capacitive touch zone) + optional dry-area desktop gateway shell.
- **硬件与固件 Hardware (`hardware/aquaguard-sensor-pcb/`)**: Circular `Ø56.0 × 1.0 mm` 2-layer KiCad 8/9 PCB aligned `<0.001 mm` to 结构设计 `MECHANICAL_INTERFACE.json`. Combines `ESP32-C3-MINI-1-N4`, `TPS63900` (75 nA buck-boost), `TLV3691` (75 nA comparator for `<50 ms` leak wake), `SHT40` (`±0.2°C` freeze sensor), and `PAM8904` (3× charge-pump piezo driver). Calculated standby is **~7.3 µA (`<15 µA` target)** with **zero underside SMD components** inside the battery keepout zone.
- **硬件与固件 Firmware (`firmware/aquaguard-node/`)**: ESP-IDF v5.2+ C11 firmware featuring deep sleep, daily 24 h heartbeat, instant leak/freeze wake and Wi-Fi reporting, capacitive touch wet-lockout + 15-minute mute + 3 s self-test, and per-device `HMAC-SHA256` telemetry signing. Portable core verified natively with `gcc -Werror` + ASan/UBSan.
- **硬件与固件 Self-Hosted Server (`software/aquaguard-server/`)**: Zero-runtime-dependency Node.js 22 + TypeScript + `node:sqlite` (WAL) + SSE dashboard + Docker Compose. Includes an interactive SVG home floorplan, 4-level alert engine (`LEAK`, `FREEZE`, `LOW_BATTERY`, `OFFLINE`), built-in **Feishu / Telegram / Discord / Email / Custom** webhook adapters, and a **One-Click Drill Simulator**.

### 2. Quick Start
```bash
# Start self-hosted server via Docker Compose
cd software/aquaguard-server
cp .env.example .env
docker compose up -d --build
# Visit http://localhost:8080
```

See `hardware/README.md`, `firmware/aquaguard-node/README.md`, and `software/aquaguard-server/README.md` for complete fabrication, flashing, and verification runbooks.

### 3. Open-Source License
Copyright © 2026 Creative Guild Contributors. All original hardware layouts, firmware, server software, scripts, and documentation are released under the [MIT License](LICENSE). No third-party trademarks, logos, or proprietary designs are used. Provided "AS IS" without warranty.
