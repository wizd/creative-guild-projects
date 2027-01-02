# ZenSand Mini · 桌面迷你双轴磁力沙画禅意茶几

**ZenSand Mini: Desktop 2-Axis Polar Kinetic Sand Art Table**  
Creative Guild · Batch 2 · Sample #60 · `desktop-2axis-kinetic-sand-table` · `hybrid` · **MIT License**

![ZenSand Mini 产品主图](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/zensand_mini__3d_top.png" alt="PCB 3D PCBA 正面渲染（85×55mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（85×55mm · 2层）</sub> | <img src="../hardware/pcb/renders_3d/zensand_mini__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（85×55mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（85×55mm · 2层）</sub> |
| <img src="../hardware/pcb/fab/pcb_preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Preview）</sub> |   |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 设计灵感与原创声明
ZenSand Mini 是一款面向桌面禅意疗愈与创客复现的开源双轴极坐标磁力沙画机。项目在品类方向上汲取了桌面动能沙画艺术桌的交互灵感，但全部机械结构、85×55 mm 控制板原理图与双层 PCB、ESP-IDF 极坐标运动控制固件、12 款数学图案生成器与浏览器 `.thr` 图案工作室均为 **100% 独立原创设计**，以 **MIT 协议**完整开源，不包含任何第三方商标、专利机构或受版权保护的专有设计。

> **阶段说明**：Phase 1（`20261231-9ab5f203`）已交付全套 17 件可 3D 打印水密壳体/齿轮/导轨模型与 `MECHANICAL_INTERFACE.json`；本 Phase 2 发布严格锁定 Phase 1 机械接口，交付完整 **KiCad 8/9 控制板硬件与生产包**、**ESP-IDF 极坐标运动控制固件（含 C++17 主机单测）** 以及 **浏览器 `.thr` 图案编辑器与播放队列 WebUI（Playwright E2E 验证）**。所有设计均已完成数字与软件自动化验证，实物打样与电气安规实测需在装机阶段完成。

### 核心亮点
1. **1:1 锁定 Phase 1 机械包络的 85×55 mm 双层控制板（`hardware/`）**
   - 外形精确 `85.0 × 55.0 × 1.6 mm`，4 个 M2.5（Ø2.9 mm）安装孔位严格匹配 `78.0 × 48.0 mm` 孔距（整机坐标 `(±39, 46)/(±39, 94)`）并留出 Ø6.8 mm 螺柱禁布区。
   - 全部贴装器件与卧式 JST-PH 连接器最大高度仅 **4.5 mm**（整机最高 `Z = 16.6 mm ≤ 19.0 mm` 限高，为旋转 ρ 电机下表面 `Z = 21.5 mm` 留出 4.9 mm 空间）。
   - **ESP32-C3-MINI-1-N4** 主控 + 双路 **ULN2003A**（兼容 28BYJ-48 5V 步进电机）+ **双路预留静音 TMC2209-LA (QFN-28) 升级焊盘与 0Ω 跳线** + 双路霍尔归零接口（10 kΩ 上拉 + 100 nF 硬件去抖）+ **AO3400A 20 kHz PWM 暖白 COB 调光驱动** + USB-C 5V/2A（独立双 5.1 kΩ CC 下拉、2.5A 自恢复保险丝、SMBJ5.0A TVS、USBLC6 ESD 保护）。
   - 出线方向逐一对应机舱走线：`J1/J2`（USB-C）与 `J7`（灯带）朝 `+Y` 后舱、`J3`（θ 电机）朝 `+X`、`J5`（θ 霍尔）朝 `-X`、`J4/J6`（ρ 电机与 ρ 霍尔）朝 `-Y` 中心滑环。
2. **极坐标运动学与 `.thr` 轨迹引擎固件（`firmware/`）**
   - 平台无关 C++17 核心库 `zensand_core`：标准 Sisyphus `.thr`（`<theta_rad> <rho_0_to_1>`）解析器、严格锁定 Phase 1 齿轮传动比（θ 20T:172T = `-8.6×`；ρ 24T 节圆 Ø24 mm = `75.398223686 mm/turn`，`0–88.0 mm` 软限位）。
   - 支持 **笛卡尔弦高细分**（默认弦误差 `≤ 0.50 mm`）、**双电机防缠绕与机械耦合补偿**、**前瞻拐角融合梯形加减速** 与 **精确零丢步双轴 DDA 步进脉冲生成**。
   - **双霍尔自动回零安全状态机**：先 ρ 后 θ 归零、多采样去抖抗主磁铁干扰、退让二次精找零、以及针对“ρ 无机械硬限位”的严格超时急停保护。
   - 内置 **12 款经典数学图案生成器**（阿基米德螺旋、黄金角曼陀罗、极坐标利萨如编织、禅意涟漪、十二瓣莲花纹、玫瑰曲线、费马双臂漩涡、万花尺外摆线、旋扭星形多边形、极坐标回字迷宫、日出放射线、全盘清沙抚平），并已实测兼容 Phase 1 上游 `spiral.csv` 与 `petals.csv`。
3. **高拟真浏览器 `.thr` 图案工作室与播放列表 WebUI（`software/zensand-web/`）**
   - 极轻量 TypeScript + Vite SPA（生产构建 gzip 仅 **16.6 KB**，可直接装入 ESP32-C3 SPIFFS 分区）。
   - HTML5 Canvas 实时渲染细沙颗粒、双侧迎光/背光沙脊、2700–3000K 暖白侧光光晕（实时联动亮度滑块）、Ø10 mm 钢球与可选极坐标机械臂透视图。
   - 支持 12 款经典图案一键预览、参数化自定义新图案实时调节并一键导出标准 `.thr` 文件、拖拽/粘贴外部 `.thr` 解析预览、暖白灯光常亮/呼吸模式控制与播放队列增删改排序，支持中英双语切换与移动端自适应。

### 系统参数规格

| 模块 | 参数 | 规格值 |
|---|---|---|
| 整机外观 (Phase 1) | 尺寸 / 净沙面 / 顶盖 | Ø240 × 76 mm，Ø205 mm 净沙面，Ø218 × 3 mm 透明 PMMA 防尘盖（不可承重） |
| 机械传动 (Phase 1) | θ 轴 / ρ 轴 / 磁耦 | 28BYJ-48 × 2；θ `20T:172T` (`-8.6×`)；ρ `24T` 齿条行程 `0–88 mm`；Ø12×5 mm N52 + Ø10 mm 钢球 |
| 控制 PCB (Phase 2) | 尺寸 / 安装 / 限高 | `85.0 × 55.0 × 1.6 mm` 2 层 FR4，4× M2.5 (`78×48 mm` 孔距)，最高器件 `4.5 mm` (`Z ≤ 16.6 mm`) |
| 主控与驱动 | MCU / 驱动 / 升级 | ESP32-C3-MINI-1-N4，双 ULN2003A（默认）+ 双 TMC2209-LA QFN-28 预留焊盘（DNP） |
| 电源与灯光 | 输入 / 保护 / 灯带 | USB-C 5V/2A–3A（双 5.1 kΩ CC、2.5A PTC、SMBJ5.0A TVS），20 kHz MOSFET PWM 暖白 COB |
| 固件引擎 | 格式 / 速度 / 图案 | 标准 `.thr` 解析器，默认 `6.5 mm/s` 梯形加减速，双霍尔防撞超时回零，内置 12 款图案 |
| 整机估算 BOM | 国内散买参考总价 | 约 **¥293.15**（31 项，含 3D 打印耗材、滑环、定制 PCB、电子件、PMMA、灯带与辅材，详见 [BOM.csv](BOM.csv)） |

### 快速构建、验证与使用指南

#### 1. 硬件打样与 KiCad 复核
```bash
# 重新生成 KiCad 8/9 工程、Gerber、钻孔与嘉立创 BOM/CPL 并运行 ERC/DRC/机械对齐校验
python3 hardware/scripts/generate_kicad_project.py
python3 hardware/scripts/verify_hardware.py

# 投板前，在已安装 KiCad 8/9 的本机执行官方 kicad-cli 最终复核与出图：
bash hardware/scripts/kicad_cli_verify.sh
```
将 `hardware/fab/gerbers/` 打包上传嘉立创下单双层 1.6 mm FR4，SMT 贴片使用 `hardware/fab/BOM_JLCPCB.csv` 与 `hardware/fab/CPL_JLCPCB.csv`（默认 `Populate=YES` 的 43 颗器件；若需静音 TMC2209 升级则补焊 `U5/U6`、`R13–R16`、`J8/J9` 并将 `JP1–JP4` 改焊至 2-3 脚）。

#### 2. 固件主机单元测试与 ESP32-C3 编译烧录
```bash
# Linux/macOS 主机 C++17 单元测试（零硬件依赖）
cmake -S firmware/tests -B /tmp/zensand-fw-build
cmake --build /tmp/zensand-fw-build -j
ctest --test-dir /tmp/zensand-fw-build --output-on-failure

# 在已安装 ESP-IDF v5.2+ 的开发机编译烧录到 ESP32-C3（原生 USB-Serial/JTAG）
cd firmware
idf.py set-target esp32c3
idf.py build
idf.py -p /dev/ttyACM0 flash monitor
```

#### 3. 启动浏览器图案工作室 WebUI
```bash
cd software/zensand-web
pnpm install
pnpm run typecheck
pnpm run test:unit
pnpm run build
pnpm run serve   # 启动本地模拟器与静态服务：http://127.0.0.1:8787
```

### 安全提示
强磁体与 Ø10 mm 钢球请远离儿童、宠物及植入式医疗器械；切勿在透明亚克力防尘盖上放置杯具或热物；首次通电请使用限流 5V 电源验证双霍尔触发边沿后再执行自动回零与画图。

---

## English Documentation

### Design Inspiration & Originality Statement
**ZenSand Mini** is an open-source, desktop-scale 2-axis polar kinetic sand art table built for makers. While inspired by the broader category of kinetic sand art tables, every mechanical part (Phase 1), 85×55 mm 2-layer KiCad PCB, ESP-IDF polar motion-control firmware, 12 mathematical pattern generators, and browser-based `.thr` studio WebUI are **100% original designs** released under the **MIT License**, with zero third-party logos, proprietary geometry, or patented mechanisms.

### Highlights
- **KiCad 8/9 Controller PCB (`hardware/`)**: Strictly aligned to Phase 1 `MECHANICAL_INTERFACE.json` (`85.0 × 55.0 × 1.6 mm`, 4 × Ø2.9 mm M2.5 holes at `78 × 48 mm` pitch, max populated height `4.5 mm` keeping top `Z = 16.6 mm ≤ 19.0 mm`). Features **ESP32-C3-MINI-1-N4**, dual **ULN2003A** drivers (28BYJ-48 5V), reserved **dual TMC2209-LA QFN-28** silent-upgrade pads with 0Ω jumpers, dual debounced Hall-effect homing ports, 20 kHz **AO3400A** warm-white COB LED dimmer, and protected USB-C 5V/2A power input (dual 5.1 kΩ CC pulldowns, 2.5A PTC fuse, SMBJ5.0A TVS, USBLC6 ESD). Includes RS-274X Gerbers, Excellon drill files, JLCPCB BOM/CPL, and automated ERC/DRC verification scripts.
- **ESP-IDF Polar Kinematics Firmware (`firmware/`)**: Portable C++17 `zensand_core` engine with standard Sisyphus `.thr` parser, Phase 1 gear ratios (`theta` 20T:172T = `-8.6×`, `rho` 24T = `75.398223686 mm/turn`, `0–88 mm` soft limit), Cartesian chord subdivision (`≤ 0.5 mm`), anti-windup & coupling compensation, lookahead trapezoidal acceleration planner, zero-drift synchronized DDA step generator, dual Hall homing FSM with no-endstop timeout protection, and 12 built-in mathematical patterns. Verified via native `g++` C++17 unit tests (including Phase 1 `spiral.csv` & `petals.csv` ingestion).
- **Browser `.thr` Pattern Studio & Playlist WebUI (`software/zensand-web/`)**: Lightweight TypeScript + Vite app (16.6 KB gzipped) with real-time side-lit quartz sand Canvas preview, parametric pattern creator & `.thr` exporter, external `.thr` drag/paste importer, warm COB LED PWM brightness/breathe controls, playback queue management, bilingual ZH/EN UI, local ESP32-C3 API simulator, and Playwright headless Chromium E2E test suite.

### License
Released under the [MIT License](LICENSE). Copyright © 2026 Creative Guild Contributors.