# NurseryGuard Local — 零云端局域网隐私母婴与宠物看护仪

**Zero-Cloud LAN Privacy Baby & Pet Video/Cry Monitor**  
Creative Guild · Batch 3 · Sample #93 · `local-privacy-baby-pet-monitor` · Category: `online-service` · **MIT Open Source**

![NurseryGuard Local Showcase](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/nurseryguard-main__3d_top.png" alt="PCB 3D PCBA 正面渲染（62×62mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（62×62mm · 2层）</sub> | <img src="../hardware/pcb/renders_3d/nurseryguard-main__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（62×62mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（62×62mm · 2层）</sub> |
| <img src="../hardware/pcb/renders/pcb-preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Preview）</sub> |   |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/desktop-cry-alert.png" alt="告警与异常状态界面（Desktop Cry Alert）" width="420" /><br/><code>Desktop</code> <sub>告警与异常状态界面（Desktop Cry Alert）</sub> | <img src="images/desktop-dark.png" alt="桌面端深色界面（Desktop Dark）" width="420" /><br/><code>Desktop</code> <sub>桌面端深色界面（Desktop Dark）</sub> |
| <img src="images/desktop-light.png" alt="桌面端浅色界面（Desktop Light）" width="420" /><br/><code>Desktop</code> <sub>桌面端浅色界面（Desktop Light）</sub> |   |
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 1. 设计灵感与核心痛点
本项目汲取大众零售热销母婴/室内看护品类（如 Infant Optics DXR-8 Pro、Wyze Cam Pan 的桌面云台与本地监护体验方向）的真实家庭痛点：**市面主流看护摄像头强制绑定云端服务器与月费订阅，且软件“关闭镜头”无法让家长肉眼确认是否真正遮挡**。

**NurseryGuard Local** 提供 100% 独立原创、MIT 开源的软硬一体方案（机械结构 + 硬件与固件 硬件电路、离线固件与自托管家长 Web 控制台）：
- **肉眼可见的物理隐私闭环**：结构设计 珊瑚色实体滑盖 + 硬件与固件 `GPIO45` 物理微动检测开关；推合滑盖时不仅物理遮挡光路，固件同时强制清空 MJPEG 视频帧并关闭 940 nm 红外补光（麦克风独立供电与拾音，按 结构设计 契约清晰解耦）。
- **100% 纯局域网零云端**：ESP32-S3 固件与 Node 22 自托管 Web 控制台双端强制执行 RFC1918/Loopback 局域网源 IP 校验、严格 `CSP default-src 'self'`、可选 HMAC-SHA256 局域网 PIN 会话认证（5 次错输自动锁定 5 分钟），**实测 0 个外网请求**。
- **端侧多频带哭声 / 宠物犬吠检测**：16 kHz I2S（INMP441）配合 Goertzel 4 频段能量分析（80–250 Hz 环境底噪、300–900 Hz 哭声基频、900–2500 Hz 哭声谐波、峰值因子波峰比），精准区分婴儿持续哭声与宠物短促犬吠，并内置宽带白噪/空调底噪防误报抑制。
- **开箱即用的暗夜模式家长控制台**：手机/平板/桌面自适应深色护眼大屏（支持日/夜切换）、实时房间温湿度单轴双图曲线（避免误导性双纵轴，附 WCAG 表格视图）、SQLite 事件时间轴、一键 2700K 柔光夜灯与摇篮曲/白噪音安抚，并内置**实时仿真 MJPEG 视频流与模拟哭声/犬吠/高温演示模式**。

### 2. 硬件与机械精准对齐（结构设计 `MECHANICAL_INTERFACE.json`）

| 参数项 | 结构设计 机械契约 | 硬件与固件 KiCad 8/9 硬件实现 |
|---|---|---|
| PCB 外形 | `Ø62.00 × 1.6 mm` 圆形板 (`Z = 11.5..13.1 mm`) | 2 层 FR-4 单面贴片（`Edge.Cuts` 精确 `Ø62.00 mm`） |
| 固定孔 | 4 × `Ø2.80 mm` NPTH，PCD `53.00 mm` @ 45° | 精确 `(±18.73833, ±18.73833) mm` + `Ø7.20 mm` 螺柱禁布区 |
| USB-C 接口 | `+Y` 背面中心 `X=0, Y=+31.0 mm, Z=15.15 mm` | 16-pin USB-C 母座对齐 `+Y` 边沿 + 双 5.1kΩ CC + 1.5A PPTC + TVS + ESD |
| 底面禁布 | 底面全空避开 `1/4-20` 螺母、钢配重与探头舱 | `B.Cu` **0 颗器件**（完整接地层与阻焊全覆盖） |
| 核心器件 | ESP32-S3 + OV2640/5640 + 4×940nm IR + INMP441 + MAX98357A + SHT40 | `ESP32-S3-WROOM-1-N16R8` (8MB PSRAM) 天线外置避开 Ø43mm 钢环，含 `JP_IR_EN` 硬件红外安全跳线（默认断开） |

### 3. 快速上手与运行

#### A. 运行自托管纯局域网家长控制台（内置演示模式，无需硬件即可体验）
```bash
cd software/nurseryguard-web
pnpm install
pnpm build
node dist/server.js
# 浏览器打开 http://127.0.0.1:8093 （仅限本机或局域网访问）
```
或使用 Docker Compose（默认绑定 `127.0.0.1:8093`，可在 `.env` 修改为局域网内网 IP）：
```bash
cd software/nurseryguard-web
cp .env.example .env
docker compose up -d --build
```

#### B. 运行固件端侧 DSP 与局域网鉴权 C 单元测试
```bash
cmake -S firmware/tests -B /tmp/ng_core_build
cmake --build /tmp/ng_core_build
ctest --test-dir /tmp/ng_core_build --output-on-failure
```
在安装 ESP-IDF v5.x 的开发机上编译烧录至 ESP32-S3：
```bash
cd firmware && idf.py set-target esp32s3 && idf.py build && idf.py -p /dev/ttyACM0 flash monitor
```

#### C. 嘉立创打样与贴片（KiCad 8/9）
- 直接上传 `hardware/manufacturing/nurseryguard-gerbers.zip`、`jlcpcb-bom.csv` 与 `jlcpcb-cpl.csv`；
- 投板前请在安装 KiCad 8/9 的本机执行官方 ERC/DRC 终检：
  ```bash
  kicad-cli sch erc --severity-all --exit-code-violations hardware/kicad/nurseryguard-main.kicad_sch
  kicad-cli pcb drc --severity-all --exit-code-violations hardware/kicad/nurseryguard-main.kicad_pcb
  ```

### 4. 安全边界与合规声明
- **绝不替代成人看护或医疗监护**；本原型未做儿童用品防坠、勒颈、光生物或电气安规认证。
- **物理安全**：请将机身、支架与电源线固定于婴幼儿及宠物无法触及处，**电源线距婴儿床至少 1 m**，严禁夹装在婴儿床护栏或悬于睡眠区正上方。
- **电气与光安全**：仅允许使用经 3C/UL 等认证的隔离 **5 V DC SELV** 电源适配器，严禁市电入壳；940 nm 红外虽无明显红曝但仍存在近红外光生物眼部风险，硬件跳线 `JP_IR_EN` 默认保持断开，完成光安全评估前请勿短接。

---

## English Documentation

### 1. Inspiration & Core Value
Inspired by popular retail baby and indoor security monitor form factors (such as Infant Optics DXR-8 Pro and Wyze Cam Pan), **NurseryGuard Local** solves the biggest parent privacy pain points — mandatory cloud subscriptions and software-only privacy toggles — with a **100% original, MIT-licensed, zero-cloud LAN open-source system**:

- **Verifiable Physical + Electronic Privacy Interlock**: Pairs 结构设计's tactile coral sliding lens shutter with a `GPIO45` hardware microswitch (`J_PRIVACY`). Sliding the shutter closed physically blocks optics, blanks the LAN MJPEG feed, and forces 940 nm IR emitters OFF (while keeping microphone & climate telemetry clearly independent per 结构设计 spec).
- **100% LAN-Only, Zero Cloud**: Both ESP32-S3 firmware and the Node 22 + SQLite web console enforce RFC1918/loopback LAN source IP filtering, strict `Content-Security-Policy: default-src 'self'`, optional HMAC-SHA256 LAN PIN lock (with 5-attempt lockout), and **zero outbound internet traffic**.
- **On-Device Multi-Band Acoustic Detection**: 16 kHz Goertzel 4-band DSP (`80–250 Hz`, `300–900 Hz`, `900–2500 Hz`, high-frequency broadband guard + crest factor) distinguishes sustained baby cries and impulsive pet barks while rejecting steady white noise/HVAC hum, plus a nursery-SPL-capped PCM lullaby/pink-noise synthesizer for MAX98357A.
- **Self-Hosted Bedside Dark-Mode Parent Console (`software/nurseryguard-web/`)**: Zero external runtime npm dependencies, built-in `node:sqlite`, responsive phone/tablet/desktop UI, real local `multipart/x-mixed-replace` MJPEG simulator (`/api/stream.mjpeg`), synchronized single-axis Temperature & Humidity charts with WCAG Table View, SQLite event timeline, and 1-click night-light, lullaby, shutter, and cry/bark demo triggers.

### 2. Quick Start
```bash
# 1. Start the self-hosted LAN web console (built-in live MJPEG + cry simulator)
cd software/nurseryguard-web
pnpm install && pnpm build && node dist/server.js
# Visit http://127.0.0.1:8093

# 2. Run C unit tests for Goertzel DSP, SHT40 CRC-8, LAN filter & HMAC-SHA256 auth
cmake -S firmware/tests -B /tmp/ng_core_build
cmake --build /tmp/ng_core_build
ctest --test-dir /tmp/ng_core_build --output-on-failure

# 3. Verify KiCad Ø62mm mechanical alignment, netlist ERC & Gerbers
python3 hardware/scripts/verify_hardware.py
```

### 3. Safety & Open-Source Origin
All CAD geometry, KiCad schematics/PCB, Gerber/BOM/CPL outputs, ESP-IDF C firmware, and Node 22 web console code are 100% original independent designs released under the [MIT License](LICENSE). No third-party trademarks, logos, or proprietary industrial designs are copied. Keep the unit and all cords at least **1 m away from cribs**, never mount over a sleeping area, power strictly from a certified isolated **5 V DC SELV** adapter, and keep hardware jumper `JP_IR_EN` open until photobiological safety is verified.

Copyright © 2026 Creative Guild Contributors
