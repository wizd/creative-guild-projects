# FindTag BLE — 开源超低功耗蓝牙防丢寻物标签
# FindTag BLE: Open-Source Low-Power BLE Item Tracker & Proximity Beacon

> **Creative Guild Batch 3 · Project #65** | Slug: `open-ble-item-tracker-tag` | Category: `electronics` | License: **MIT**

![FindTag BLE Hero Preview](images/thumb.jpg)

---

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="assembly/assembly_00_exploded_master.png" alt="00 总装爆炸图与 01–08 零件索引" width="420" /><br/><code>爆炸图</code> <sub>00 总装爆炸图与 01–08 零件索引</sub> | <img src="assembly/assembly_step_01_pcb_battery.png" alt="01 空板定位、板背 J1 烧录与 CR2032 极性（H1 停检）" width="420" /><br/><code>Step 01</code> <sub>01 空板定位、板背 J1 烧录与 CR2032 极性（H1 停检）</sub> |
| <img src="assembly/assembly_step_02_button_seal.png" alt="02 键帽偏心对位与止口余深核查（H2 停检）" width="420" /><br/><code>Step 02</code> <sub>02 键帽偏心对位与止口余深核查（H2 停检）</sub> | <img src="assembly/assembly_step_03_shell_snap.png" alt="03 对角扣合试装与挂环穿接（H3 停检 · 无螺钉）" width="420" /><br/><code>Step 03</code> <sub>03 对角扣合试装与挂环穿接（H3 停检 · 无螺钉）</sub> |
| <img src="assembly/assembly_step_04_qc_sheet.png" alt="04 三向正交尺寸基准与 H4 出厂质检卡" width="420" /><br/><code>Step 04</code> <sub>04 三向正交尺寸基准与 H4 出厂质检卡</sub> |   |
<!-- ASSEMBLY_VISUALS_END -->

## 1. 设计灵感与原创声明 / Inspiration & Originality

- **中文**：本项目灵感汲取自亚马逊/沃尔玛常年热销的个人蓝牙寻物标签品类（如 Apple AirTag、Tile Mate 所解决的钥匙/背包防丢与近场响铃寻物痛点），**全部硬件原理图、Ø34mm 圆形 PCB、2.4GHz 倒 F 天线布局、3D 钥匙扣卡扣外壳、防追踪 MAC 轮换 C 固件与浏览器 WebBluetooth 寻物雷达均为 100% 独立原创 MIT 开源设计**，不包含任何第三方商标、Logo、专有协议或受版权保护外观。
- **English**: Inspired by the everyday item-tracking use case popularized by top-selling BLE trackers (Apple AirTag / Tile Mate), **FindTag BLE** is a 100% original, MIT-licensed open-source hardware + firmware + WebBluetooth software reference design. No third-party trademarks, logos, proprietary networks, or copyrighted enclosures are copied.

---

## 2. 核心亮点 / Key Highlights

1. **Ø34.0mm 超薄圆形双层主板（KiCad 8/9）**：
   - 主控 **Nordic nRF52840-QIAA**（BLE 5.3 + 内部 Buck DC-DC 降压，深度休眠 ~1.5 µA）；
   - 板载 **2.4GHz 倒 F 天线（PCB IFA）** + `C10/L2/C11` π 型阻抗匹配网络 + 严格双面天线净空区（`y < 89.5mm` 禁止铺铜与过孔入侵）；
   - **≥85 dB 压电升压寻物蜂鸣器**：`MMBT3904` + `4.7mH` 谐振升压电感驱动 `MLT-8530` 无源贴片压电片（4.0 kHz PWM，仅由 3.0V CR2032 即可激励至 12–16 Vpp 高响度声压）；
   - **P-MOSFET 零压降电池防反接**（`SI2301`）、47µF 发射峰值缓冲电容、超薄微动按键（寻手机/重置）、微光状态 LED 与底部 5-Pin 1.27mm SWD 烧录触点。
2. **水密流形 3D 钥匙扣卡扣外壳（STL + PBR GLB）**：
   - 参数化 Python 脚本直接生成 `findtag-top-shell.stl`、`findtag-bottom-shell.stl`、`findtag-assembled.stl` 与带 5 种 PBR 材质的 `findtag-enclosure.glb`；
   - 外径 **Ø38.6 mm × 厚 7.6 mm**，内置 Ø34.4 mm PCB 止口与双定位销（配合 PCB 双 Ø1.6 mm NPTH 孔）、一体化 Ø4.8 mm 钥匙挂孔、4 处卡扣倒钩及 6 孔声学发声格栅；所有网格均通过数学级水密流形 QA（0 边界边、0 非流形边、0 退化三角形）。
3. **防追踪隐私安全 C 固件（附 ASan/UBSan 主机单元测试）**：
   - 零依赖纯 C11 实现 FIPS 180-4 SHA-256、RFC 2104 HMAC-SHA256、RFC 5869 HKDF-SHA256；
   - **每 15 分钟（900s Epoch）自动轮换蓝牙隐私 MAC（RPA `0b01` 前缀）与 8 字节广播 Token**，防止第三方被动轨迹追踪，同时支持机主端在时钟漂移窗口内离线核验归属；
   - 27 字节标准 BLE Legacy 广播帧（`≤31B` 严格限长，含 2 字节 HMAC 防篡改校验）+ 挑战-响应鉴权 GATT 寻物服务（响铃/LED 闪烁/丢失模式/自适应广播间隔/CR2032 非线性电量曲线与低电告警）；
   - **5 点中值 + 1D 卡尔曼 RSSI 滤波**与 Log-Distance 距离估算，有效滤除多径突发毛刺。
4. **零安装 WebBluetooth 寻物雷达（`software/findtag-web/`）**：
   - 支持真实 **WebBluetooth GATT 直连**，同时内置**离线双标签模拟寻物雷达模式**（开箱即体验：钥匙扣近距 + 通勤背包远距低电告警）；
   - 实时同心 RSSI 距离圆环、卡尔曼滤波前后波形对比、一键响铃（内置 4 kHz Web Audio 蜂鸣合成音效）、LED 闪烁、丢失模式联系提示、15 分钟隐私 MAC 轮换演示、中英双语切换与**实时解析渲染 `findtag-enclosure.glb` 的 3D 交互检视器**。

---

## 3. 核心参数规格 / Technical Specifications

| 参数项 / Parameter | 指标 / Specification |
| :--- | :--- |
| 主控芯片 / MCU | Nordic nRF52840-QIAA (AQFN-73, ARM Cortex-M4F 64MHz, BLE 5.3) |
| PCB 尺寸与工艺 / PCB | Ø34.0 mm 圆形，2 层 1.0 mm FR-4，1 oz 铜，沉金 / 无铅喷锡 |
| 整机外壳尺寸 / Enclosure | Ø38.6 mm × 7.6 mm（含钥匙孔耳全长 45.5 mm，挂孔 Ø4.8 mm） |
| 供电方式 / Power | 单粒 CR2032 3.0V 锂锰纽扣电池（225 mAh，SELV 安全特低电压） |
| 理论续航 / Est. Battery Life | 正常 2000ms 广播约 **846 天**（~2.3 年，含 1.5µA 休眠与 0.88 脉冲折减）；丢失模式 1000ms 约 460 天 |
| 寻物声压 / Piezo Output | 4.0 kHz 谐振升压驱动 `MLT-8530`，**≥85 dB @ 10 cm** |
| 隐私安全 / Anti-Tracking | 15 分钟 Epoch HKDF 派生 RPA MAC + 8B 轮换 Token + 挑战-响应 GATT 鉴权 |
| 开源成本 / DIY BOM Cost | 约 **¥36.53 CNY**（单套散买参考，详见 `BOM.csv`） |

---

## 4. 目录结构 / Repository Layout

```text
├── hardware/
│   ├── kicad/             # KiCad 8/9 工程 (.kicad_pro / .kicad_sch / .kicad_pcb)
│   ├── production/        # Gerber ZIP、嘉立创 BOM/CPL、静态 ERC/DRC 报告、PCB SVG 预览
│   ├── enclosure/         # 水密 3D 卡扣外壳 STL (上壳/下壳/总成) + PBR GLB + 网格 QA 报告
│   └── scripts/           # 硬件生成、静态 ERC/DRC 校验、3D 外壳生成、本地 kicad-cli 脚本
├── firmware/              # 可移植 C11 蓝牙安全固件 + nRF52840 HAL + ASan/CTest 单元测试
├── software/findtag-web/  # TypeScript + Vite WebBluetooth 寻物雷达与离线双标签模拟器
├── BOM.csv                # 淘宝/嘉立创/1688 真实散买物料清单
├── LICENSE                # MIT License
└── SPEC.md                # 系统架构、引脚契约、BLE 帧格式与验证矩阵
```

---

## 5. 快速复现与组装指南 / Quick Start & Assembly

### 5.1 硬件打样与 3D 打印 / Hardware & 3D Printing
1. 将 `hardware/production/findtag-ble-gerber.zip` 上传至嘉立创（JLCPCB），板厚选择 **1.0 mm**；如需 SMT 贴片，直接上传 `jlcpcb-bom.csv` 与 `jlcpcb-cpl.csv`（含 LCSC 编号与精确坐标）。
2. 如需在本地 KiCad 8/9 复核官方 ERC/DRC，执行：`bash hardware/scripts/run_kicad_cli.sh`。
3. 使用 FDM（0.16 mm 层高，PLA+/PETG）或 SLA 光固化打印 `hardware/enclosure/findtag-top-shell.stl` 与 `findtag-bottom-shell.stl`。
4. **组装顺序**：先用 5-Pin 1.27 mm 弹簧烧录针接入背面 `J1`（SWD）烧录固件 → 装入 CR2032 电池（正极朝外对应 `BT1` 弹片，负极贴合中心圆盘 GND）→ 将主板双 Ø1.6 mm 定位孔对准下壳定位销放入 → 对准上壳声学格栅与按键帽，轻压卡扣合拢 → 穿入 Ø22 mm 钥匙环。

### 5.2 固件编译与主机测试 / Firmware Build & Unit Tests
```bash
make -C firmware test     # 编译并运行 43 项主机断言测试 (-Wall -Wextra -Werror)
make -C firmware asan     # AddressSanitizer + UndefinedBehaviorSanitizer 内存安全测试
make -C firmware sim      # 运行 nRF52840 广播帧与续航仿真输出
```

### 5.3 启动 WebBluetooth 寻物雷达 / Run WebBluetooth Radar
```bash
pnpm --dir software/findtag-web install
pnpm --dir software/findtag-web test       # Vitest 协议与卡尔曼滤波单元测试
pnpm --dir software/findtag-web dev        # 启动本地雷达 (http://127.0.0.1:4173)
```
> 浏览器直接支持**离线双标签模拟寻物雷达**；使用 Chrome / Edge 桌面或 Android 端在 HTTPS / `localhost` 环境下点击「连接真实 BLE 标签」即可连接刷入 FindTag 固件的实物硬件。

---

## 6. 安全注意事项 / Safety & Compliance

- **SELV 安全特低电压**：整机仅使用单粒 3.0V CR2032 锂锰纽扣电池供电，无市电高压、无锂离子快充热失控风险。
- **儿童吞咽警示 / Coin Cell Safety Warning**：CR2032 纽扣电池对婴幼儿存在严重误吞危险，请务必确认外壳卡扣扣紧后再日常佩戴，并远离儿童放置。
- **隐私与反滥用**：本固件强制启用 15 分钟 MAC 轮换与公开服务 UUID `0xFD7A`，仅限用于个人合法物品防丢追踪，严禁用于未经他人同意的隐蔽跟踪。
- **零硬编码密钥**：主密钥（256-bit Master Key）应在量产/个人烧录时通过 SWD 写入 nRF52840 UICR 独立随机生成，仓库中仅含公开仿真演示测试向量。

---

## 7. 开源许可 / License

Copyright (c) 2026 Creative Guild Contributors. Released under the **MIT License** — see [`LICENSE`](./LICENSE).
