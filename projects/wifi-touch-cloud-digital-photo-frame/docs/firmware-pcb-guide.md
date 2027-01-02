# MemoFrame WiFi · 零订阅家庭 Wi-Fi 云端电子相框
# MemoFrame WiFi: Zero-Subscription Self-Hosted Family Wi-Fi Digital Photo Frame

**Creative Guild · Batch 3 · #92**  
Slug: `wifi-touch-cloud-digital-photo-frame` · Category: `online-service` · 整机结构与电子硬件 Complete · License: **MIT**

![MemoFrame WiFi Studio Product Hero](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/memoframe-carrier__3d_top.png" alt="PCB 3D PCBA 正面渲染（90×60mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（90×60mm · 2层）</sub> | <img src="../hardware/pcb/renders_3d/memoframe-carrier__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（90×60mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（90×60mm · 2层）</sub> |
| <img src="images/07-pcb-top.png" alt="PCB 2D 正面 / 布局图（Pcb Top）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Top）</sub> | <img src="images/08-pcb-bottom.png" alt="PCB 2D 背面图（Pcb Bottom）" width="420" /><br/><code>2D 背面</code> <sub>PCB 2D 背面图（Pcb Bottom）</sub> |
| <img src="../hardware/pcb/renders/pcb-bottom.svg" alt="PCB 2D 背面图（Pcb Bottom）" width="420" /><br/><code>2D 背面</code> <sub>PCB 2D 背面图（Pcb Bottom）</sub> | <img src="../hardware/pcb/renders/pcb-top.svg" alt="PCB 2D 正面 / 布局图（Pcb Top）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Top）</sub> |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 1. 设计灵感与核心痛点
本项目灵感源自 Amazon 与 Walmart 电子礼品类常年热销的 Wi-Fi 电子相框品类（如 Skylight Frame / Nixplay 等产品方向），针对家庭用户最关心的四大痛点提供 **100% 独立原创、MIT 开源、零月费订阅、数据全归自己掌控** 的完整软硬件方案：
- **拒绝永久月费**：彻底脱离云厂商按年收费的订阅墙，家庭照片全部存在自家局域网 / NAS / 树莓派 SQLite 与本地目录中。
- **长辈与家人零门槛**：无需下载 App、无需注册账号——家人微信/手机相机扫描控制台二维码即可发照片 + 写留言，1 秒内通过 WebSocket 实时推送到客厅相框；同时提供邮件附件 Webhook（`/api/webhooks/email`）兼容自托管邮件网关。
- **有温度的双向互动**：客厅长辈轻触屏幕或按下顶部实体收藏键（`SW1`），即可向传图家人实时回传 **「已收到爱心回执 ❤️」**。
- **软硬一体精细对齐**：90 × 60 mm 扩展载板与 结构设计 3D 打印外壳（`198 × 132 × 22 mm`）的 `MECHANICAL_INTERFACE.json` 实现 0.000 mm 孔位对齐，集成 BH1750 自动光感息屏、25 kHz 无频闪 PWM 背光平滑渐变、1W 提示音功放与 SELV 5V/3A 供电保护。

### 2. 核心参数规格

| 模块 | 规格参数 |
| :--- | :--- |
| **整机外形** | `198 × 132 × 22 mm`（不含可拆旋扣支架），7 英寸 `1024 × 600` IPS 电容触屏（净窗 `154 × 86 mm`），支持横竖 90° 快速换向与壁挂 |
| **扩展载板** | `90.0 × 60.0 mm` 2 层 FR-4（板厚 `1.2 mm`），单面贴片（背面器件 `0.0 mm ≤ 1.5 mm`，正面最高 `4.3 mm ≤ 5.5 mm`） |
| **机械安装孔** | 双兼容孔距：外圈 4× M2.5 `82 × 52 mm`（载板模式）+ 内圈 4× M2.5 `58 × 23 mm`（Raspberry Pi Zero 2 W 模式），均为 `Ø2.84 mm` NPTH |
| **供电与安规边界** | 外置认证隔离 SELV `5V / 3A` USB-C 输入；板载双 `5.1 kΩ` CC 下拉（禁止 PD 高压诱骗）、`3A` PTC 自恢复保险丝、`SMBJ5.0A` TVS、`SY6280AAC` 限流防反灌开关与 `AP2112K-3.3` 低噪 LDO |
| **环境光与背光** | `BH1750FVI` I²C 环境光传感器（支持板载 `U3` 或 `J3` 引线至后盖 `[77, 50]` 窗口）+ `AO3400A` 25 kHz PWM 平滑背光调光，夜间关灯自动息屏节能 |
| **提示音与实体按键** | `NS4150B` 1W 单声道 D 类功放 + `J5`（8Ω 1W 腔体喇叭）；顶部 2 颗侧按微动 `SW1`（收藏/爱心回执 `GPIO17`）与 `SW2`（下一张 `GPIO27`）含硬件 RC 消抖 |
| **软件服务栈** | Node.js 22 + TypeScript (`pnpm`) + Express 5 + `ws` WebSocket + 内置 `node:sqlite` (WAL) + `sharp`（EXIF 1/3/6/8 自动摆正与去 GPS 隐私剥离）+ Docker Compose |
| **全套参考成本** | 约 **¥497.20 CNY**（含 3D 打印外壳、7 寸触屏、Zero 2 W、定制载板 PCB+SMT、喇叭、探头与电源，详见 [BOM.csv](BOM.csv)），**¥0/月订阅费** |

### 3. 目录结构

```text
├── LICENSE                            # 标准 MIT 开源协议
├── README.md                          # 中英双语项目总说明
├── BOM.csv                            # 整机结构与电子硬件 合并完整物料清单
├── SPEC.md                            # 架构契约、坐标映射、API 与测试矩阵
├── mechanical/
│   └── MECHANICAL_INTERFACE.json      # 结构设计 机械接口真源契约
├── hardware/
│   ├── README.md                      # 硬件设计说明与嘉立创打样指南
│   ├── kicad/                         # KiCad 8/9 工程 (.kicad_pro/.kicad_sch/.kicad_pcb)
│   ├── manufacturing/                 # RS-274X Gerber、Excellon 钻孔、gerber.zip、jlc-bom.csv、jlc-cpl.csv
│   ├── renders/                       # PCB 顶层/底层矢量预览图 (pcb-top.svg / pcb-bottom.svg)
│   ├── qa/verification-report.json    # 自动化机械对齐与静态 ERC/DRC 检查报告
│   └── scripts/                       # generate_kicad.py & verify_hardware.py
└── software/memoframe-server/
    ├── src/                           # TypeScript 后端 (app.ts, db.ts, imageProcessor.ts, lighting.ts, seed.ts)
    ├── public/                        # 三端原生 Web UI：Kiosk (/kiosk)、手机免注册传图 (/upload)、家庭控制台 (/)
    ├── hardware-bridge/               # 树莓派 BH1750 + PWM + GPIO 按键守护脚本 (含 --simulate)
    ├── scripts/kiosk-launch.sh        # 7 寸树莓派全屏 Chromium Kiosk 启动脚本
    ├── tests/                         # unit.test.ts (EXIF/缩略图/睡眠/Webhook单测) & e2e.mjs (Playwright 双端 E2E)
    ├── Dockerfile                     # 多阶段非 root 生产镜像
    └── docker-compose.yml             # 一键自托管编排配置
```

### 4. 快速部署与运行指南

#### 方式 A：Docker Compose 一键自托管（推荐用于 NAS / 家用主机 / 树莓派）
```bash
cd software/memoframe-server
cp .env.example .env
# 在 .env 中将 PUBLIC_BASE_URL 设为本机局域网地址，例如 http://192.168.1.50:3000
docker compose up -d --build
```
启动后访问：
- **家庭管理台 & 二维码**：`http://<你的局域网IP>:3000/`
- **手机扫码传图页**：`http://<你的局域网IP>:3000/upload?token=<控制台显示邀请码>`
- **7 寸全屏相框 Kiosk 端**：`http://<你的局域网IP>:3000/kiosk`

#### 方式 B：本地 Node.js 22 直接运行
```bash
cd software/memoframe-server
pnpm install
pnpm run build
PORT=3000 PUBLIC_BASE_URL=http://192.168.1.50:3000 pnpm start
```

#### 方式 C：树莓派 Zero 2 W 实机联动（Kiosk + 硬件桥接）
```bash
# 1. 启动 BH1750 光感与 GPIO 按键桥接守护（无硬件时可加 --simulate 测试）
python3 software/memoframe-server/hardware-bridge/memoframe_hw_bridge.py \
  --server http://127.0.0.1:3000 --sleep-lux 3.0

# 2. 启动 7 寸 1024×600 全屏 Kiosk 播放端
KIOSK_URL=http://127.0.0.1:3000/kiosk bash software/memoframe-server/scripts/kiosk-launch.sh
```

#### 邮件附件入库 Webhook 示例
```bash
# 支持 multipart/form-data 或 JSON base64；配置 EMAIL_WEBHOOK_SECRET 后须携带 X-MemoFrame-Signature: sha256=<hmac>
curl -X POST http://127.0.0.1:3000/api/webhooks/email \
  -F "from=爷爷 <grandpa@family.local>" \
  -F "subject=院子里的桂花开了！" \
  -F "attachments=@photo.jpg"
```

### 5. 硬件打样与装配安全须知
1. **生产前 KiCad 终检**：本仓库已附完整 `hardware/kicad/`、`hardware/manufacturing/memoframe-carrier-gerber.zip` 与 `jlc-bom.csv`/`jlc-cpl.csv`，并通过了脚本级静态 ERC/DRC 与 `0.000 mm` 机械对齐验证；因云端开发沙箱未预装 `kicad-cli`，**向嘉立创下单打样前请在本地 KiCad 8/9 中执行一次原生 `kicad-cli sch erc` 与 `kicad-cli pcb drc` 终审并目检 3D 限高**。
2. **安全特低电压（SELV）规范**：仅允许使用经 3C/UL/CE 认证的外置隔离 `5V / 3A` USB-C 电源适配器；严禁接入市电、严禁使用高压 PD 诱骗板、严禁双口并供。
3. **机械与散热装配**：使用 4 组 `M2.5×8` 沉头螺钉 + `2 mm` 绝缘隔柱将载板安装于 结构设计 后盖内侧（元件面朝屏幕），保持 56 个散热槽与后盖 Ø4.8 mm BH1750 采光窗畅通。

### 6. 开源与原创声明
本项目全部代码、电路设计、脚本、3D 壳体接口及文档均为 **100% 独立原创设计**，依据 [MIT License](LICENSE) 开源（Copyright (c) 2026 Creative Guild Contributors）。未抄袭、未包含任何第三方品牌的商标、Logo、专有外观或商业固件。

---

## English Documentation

### 1. Inspiration & Problem Solved
Inspired by the popular Wi-Fi family digital photo frame category on Amazon and Walmart (such as Skylight Frame and Nixplay), **MemoFrame WiFi** is a **100% independently designed, MIT-licensed, zero-subscription, self-hosted** hardware + software solution:
- **Zero Monthly Fees & Full Privacy**: All family photos stay on your own Raspberry Pi, home server, or NAS inside SQLite + local WebP storage—no cloud lock-in and no recurring subscription.
- **Zero-Registration Mobile QR Sharing**: Family members simply scan the QR code on the admin console, pick a photo, and add a warm note. Photos are auto-oriented via EXIF, stripped of GPS metadata, thumbnailed, and pushed to the living-room frame over WebSockets in under a second. An optional Email-to-Frame webhook (`/api/webhooks/email`, supporting HMAC-SHA256 verification) enables email-attachment ingestion.
- **Two-Way Emotional Feedback**: Tapping the living-room touchscreen (or pressing top tactile button `SW1`) sends a live **"Heart Receipt ❤️"** notification straight back to the family member's phone.
- **100% Mechanically Aligned 90 × 60 mm Carrier PCB**: Built directly from 结构设计 `MECHANICAL_INTERFACE.json` with `0.000 mm` hole delta, dual `82 × 52 mm` / `58 × 23 mm` (RPi Zero 2 W) M2.5 patterns, BH1750 ambient auto-dimming & dark-room sleep, 25 kHz flicker-free PWM backlight control, 1W Class-D chime speaker amplifier, 2 physical top buttons, and SELV 5V/3A USB-C protection.

### 2. Quick Start

```bash
# Option 1: Docker Compose (recommended for NAS / Raspberry Pi / Home Server)
cd software/memoframe-server
cp .env.example .env
docker compose up -d --build

# Option 2: Local Node.js 22 (pnpm)
cd software/memoframe-server
pnpm install
pnpm run typecheck && pnpm run test:unit && pnpm run build
PORT=3000 pnpm start
```

- **Admin Dashboard & QR Code**: `http://127.0.0.1:3000/`
- **Mobile QR Upload Page**: `http://127.0.0.1:3000/upload`
- **Fullscreen 7" Kiosk Frame**: `http://127.0.0.1:3000/kiosk`

### 3. Hardware Manufacturing & Safety Notes
- **KiCad 8/9 & JLCPCB Package**: Located in `hardware/kicad/` and `hardware/manufacturing/` (`memoframe-carrier-gerber.zip`, `jlc-bom.csv`, `jlc-cpl.csv`). Regenerate and statically verify anytime via:
  ```bash
  python3 hardware/scripts/generate_kicad.py
  python3 hardware/scripts/verify_hardware.py
  ```
- **Pre-Fab Sign-Off**: Because `kicad-cli` is not installed in the automated software build container, run native KiCad 8/9 ERC/DRC (`kicad-cli sch erc` and `kicad-cli pcb drc`) on your workstation before submitting Gerbers for fabrication.
- **Electrical Safety (SELV 5V/3A)**: Power exclusively from a certified isolated `5V / 3A` SELV USB-C supply. Dual `5.1 kΩ` CC pull-downs enforce 5V negotiation; never introduce mains voltage or high-voltage USB-PD triggers into the enclosure.

### 4. License
Released under the [MIT License](LICENSE), Copyright (c) 2026 Creative Guild Contributors. All hardware designs, code, artwork, and documentation are 100% original.
