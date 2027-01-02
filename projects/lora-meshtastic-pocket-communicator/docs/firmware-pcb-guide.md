# MeshDeck (MD55-A) — 离网 LoRa 口袋加密对讲机 / Off-Grid LoRa Mesh Pocket Communicator

**Creative Guild · Batch 2 · Project #55** · `lora-meshtastic-pocket-communicator` · Category: `hybrid` · **MIT License**

![MeshDeck MD55-A Product Render](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/meshdeck__3d_top.png" alt="PCB 3D PCBA 正面渲染（57.4×103.4mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（57.4×103.4mm · 4层）</sub> | <img src="../hardware/pcb/renders_3d/meshdeck__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（57.4×103.4mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（57.4×103.4mm · 4层）</sub> |
| <img src="../hardware/pcb/verification/pcb_overview.png" alt="PCB 2D 正面 / 布局图（Pcb Overview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Overview）</sub> | <img src="../hardware/pcb/verification/pcb_overview.svg" alt="PCB 2D 正面 / 布局图（Pcb Overview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Overview）</sub> |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 中文说明 · 项目总览

**MeshDeck (MD55-A)** 是一款 100% 原创开源的**离网 LoRa 加密多跳口袋通信终端**，集成了 **35 键 QWERTY 实体拇指键盘**、**2.13 英寸低功耗电子墨水屏（E-Ink）**、**ESP32-S3 + SX1262 射频硬件**、**AES-256-CTR + HMAC-SHA256 端到端加密多跳洪泛固件**，以及**100% 离线浏览器 WebSerial 配置台与地形多跳仿真器**。

### 设计灵感与原创声明
- **品类灵感**：参考海外开源户外 Cyberdeck 与 LoRa/Meshtastic 口袋离网通信终端的拇指输入、强光可读电子纸、现场免工具换电与应急 SOS 交互理念。
- **100% 独立原创**：本项目全部 3D 壳体几何、4 层 KiCad 原理图与 PCB 版图、C/C++ 嵌入式加密路由固件、TypeScript 浏览器配置与仿真工具以及文档均为独立原创设计，以 **MIT License** 开源，不涉及任何第三方商标、专有外壳或受版权保护代码。

### 核心亮点
1. **机电 0.000 mm 精准对齐（4 层 0.8 mm 沉金主板）**：
   - 严格解析 Phase 1 `MECHANICAL_INTERFACE.json` 生成 **57.4 × 103.4 × 0.8 mm**（R2 圆角）四层板（`F.Cu / In1.Cu GND / In2.Cu 3V3 / B.Cu`）。
   - **正面（F.Cu）100% 齐平**：零常规 SMD 突件，精确布设 35 个 ENIG 沉金锅仔片焊盘（对齐误差 `0.000 mm`）、4 个 Ø2.90 mm NPTH 安装孔（Ø8 mm 禁布）、Ø2.20 mm 反贴 LED 透光孔与 14.0 × 1.8 mm 电子纸 FPC 穿板槽。
   - **背面（B.Cu）严格避让 18650 电池禁布区**（`u=8.7..36.7, v=5.7..97.7` 零器件、零露铜、零过孔），单面集成 ESP32-S3-MINI-1、SX1262（433/868/915 MHz 通用匹配焊盘 + 50 Ω 共面波导至 U.FL/SMA）、32 MHz TCXO、PE4259 RF 开关、24-pin E-Ink 排线座与 SSD1680 升压电路、TP4056 + DW01A/FS8205A 单节锂电充放电保护 + SY8089 3.3 V 同步降压、SMD 蜂鸣器、USB-C ESD 保护及 19 颗 BAT54C 防鬼影双二极管。
2. **离网端到端加密 Mesh 固件（ESP-IDF C/C++）**：
   - **密码学安全**：纯标准 C++17 实现 FIPS-197 **AES-256-CTR** + FIPS-180-4 **SHA-256** + RFC-2104 **HMAC-SHA256** + HKDF 独立加密/认证密钥派生 + 常量时间 MAC 验签 + 每节点 64 包滑动防重放窗口；绝不硬编码真实私钥。
   - **可控洪泛多跳路由**：`hop_limit` (TTL) 中继递减不破坏 MAC、128 条 LRU `(origin_id, msg_id)` 去重缓存防广播风暴、边缘节点弱 SNR 优先退避、SOS 紧急广播最低延迟与最小 5 跳扩展、加密单播 `ACK` 与 `NODE_BEACON` 位置信标邻居表。
   - **低功耗与人机交互**：2.13" `250×122` E-Ink 脏矩形局部刷新（每 8 次局刷自动全刷防残影）、35 键 4×10 矩阵 3 周期软件消抖与 `SH`/`123` 修饰键、ESP32-S3 深度睡眠（SX1262 DIO1/按键/SOS/RTC 唤醒）与 18650 电池 SoC 曲线估算。
3. **100% 离线浏览器配置与多跳仿真面板（`software/mesh-config/`）**：
   - 支持 **Web Serial API**（115200 8N1）与内置 **虚拟 MeshDeck 终端**，在线/离线一键配置呼号、频段（`EU868`/`US915`/`CN470`/`ISM433`/`AS923`）、SF/BW/功率/跳数与 256-bit 随机频道密钥。
   - 内置 **AES-256-CTR + HMAC-SHA256 帧加密与 1-Bit 篡改拦截实验室**（与固件 100% 同源算法）。
   - **离线等高线地形多跳仿真器**（山谷徒步 / 城市街区 / 山地搜救 3 套场景），支持实时 FSPL + 地形衰减计算、故障节点屏蔽、异密钥隔离验证与交互式 2.13" E-Ink + 35 键软终端。

### 关键参数规格

| 参数项 / Specification | 数值 / Value |
| :--- | :--- |
| 整机尺寸 / Enclosure | `118 × 68 × 23 mm`（不含外接 SMA 天线） |
| 主板规格 / Main PCB | `57.4 × 103.4 × 0.8 mm`，4 层 FR4 ENIG，50 Ω RF 控阻 |
| 主控芯片 / MCU | `ESP32-S3-MINI-1-N8`（双核 240 MHz，8 MB Flash，原生 USB） |
| 射频芯片 / LoRa Radio | `SX1262`（+22 dBm，支持 433 / 470 / 868 / 915 / 923 MHz） |
| 显示屏 / Display | `2.13"` 黑白裸屏 E-Ink（`250 × 122`，SSD1680，局部刷新） |
| 键盘输入 / Keypad | 35 键 QWERTY（10+9+9+7）ENIG 锅仔片 + 全键防鬼影二极管 |
| 安全协议 / Security | `AES-256-CTR` + `HMAC-SHA256` (128-bit Tag) + HKDF + 64-pkt 防重放 |
| 供电续航 / Battery | 单节平头 18650（3200 mAh），TP4056 + DW01A/FS8205A，理论待机 > 30 天 |
| 整机散买 BOM 成本 | 机械壳体约 **¥39.38** + 全套电子/屏幕/电芯约 **¥170.26** = **¥209.64**（含可选 GNSS 模组） |

### 快速开始（复现、编译、测试与使用）

#### 1. 硬件打样与验证（KiCad 8/9 & 嘉立创）
```bash
# 重新生成并运行确定性 ERC/DRC、机械对齐与 Gerber 回读验证
python3 hardware/scripts/generate_and_verify_kicad.py

# 在安装了 KiCad 8/9 的电脑上运行官方 ERC/DRC 最终投产复核
bash hardware/scripts/run_kicad_cli.sh
```
- 直接上传 `hardware/manufacturing/meshdeck-gerbers.zip` 至嘉立创（选择 **4 层、0.8 mm 板厚、沉金 ENIG**），SMT 贴片上传 `jlcpcb_bom.csv` 与 `jlcpcb_cpl.csv`（433/868/915 MHz 射频匹配件替换见 `rf_matching_variants.csv`）。

#### 2. 嵌入式固件测试与烧录（ESP-IDF v5.2+）
```bash
# 在任意 Linux/macOS/WSL 主机编译并运行全部 C++17 密码学与多节点 Mesh 仿真测试
cmake -S firmware/tests -B firmware/build_host
cmake --build firmware/build_host -j
ctest --test-dir firmware/build_host --output-on-failure -V

# 在安装有 ESP-IDF v5.2+ 的环境下交叉编译并烧录至 ESP32-S3
cd firmware
idf.py set-target esp32s3
idf.py build flash monitor
```

#### 3. 启动离线浏览器配置与多跳仿真面板（Node.js 22 / pnpm）
```bash
cd software/mesh-config
pnpm run typecheck
pnpm run test
pnpm run serve
# 浏览器打开 http://127.0.0.1:4173 （支持 WebSerial 直连硬件或点击“启动虚拟终端”离线体验）
```

### 整机装配要点
1. **无电机械试装**：按 Phase 1 指南将 4 颗 M2.5×5 铜嵌件热熔齐平于 Z19.90；在 PCB 背面电池禁布区（丝印虚线框）贴覆薄 PET 绝缘膜。
2. **电气安全先测**：上真电芯前先用稳压电源验证 3.3 V 轨无短路、DW01A/FS8205A 过放/过流保护与 TP4056 充电电流正常。
3. **排线与组装**：将 2.13" 裸屏排线穿过 `(41.7, 42.6)` FPC 槽锁入背面 `J_EPD`，连接 SMA/GNSS/USB-C/电源/SOS 软线，贴覆 35 键锅仔片定位膜，用 4 颗超薄头 M2.5×6 螺钉对角轻锁面盖。
4. **密钥配网**：通过 USB-C 连接电脑浏览器配置台，点击“生成随机密钥”并写入 NVS，确保同队所有节点写入相同频道名与 256-bit PSK。

---

## English Guide · Complete Hardware, Firmware & Offline Web Configurator

**MeshDeck (MD55-A)** is a 100% original, MIT-licensed off-grid LoRa encrypted pocket communicator featuring a **35-key QWERTY thumb keyboard**, **2.13" monochrome bare E-Ink display**, **4-layer 0.8 mm KiCad 8/9 PCB** mechanically aligned to Phase 1 (`0.000 mm` key/hole delta), **ESP-IDF C/C++ managed-flood encrypted firmware**, and a **zero-dependency offline WebSerial configurator & multi-hop topology simulator**.

### Repository Structure
- `hardware/kicad/` — Native KiCad 8/9 project (`meshdeck.kicad_pro`, `meshdeck.kicad_sch`, `meshdeck.kicad_pcb`)
- `hardware/manufacturing/` — RS-274X Gerbers + Excellon drills (`meshdeck-gerbers.zip`), JLCPCB SMT `jlcpcb_bom.csv` / `jlcpcb_cpl.csv`, and `rf_matching_variants.csv` (433/868/915 MHz)
- `hardware/scripts/` — Parametric KiCad/Gerber generator, deterministic ERC/DRC & mechanical keepout verifier, and `run_kicad_cli.sh`
- `firmware/` — Modular ESP-IDF v5.x C/C++ firmware (`mesh_crypto`, `mesh_protocol`, `mesh_router`, `epd_ui`, `kbd_matrix`, `lora_sx1262`, `power_mgr`) + native host C++17 test suite (`firmware/tests/`)
- `software/mesh-config/` — Offline TypeScript WebSerial configurator, Web Crypto AES-256-CTR/HMAC lab, interactive topographic multi-hop simulator, and E-Ink/35-key deck preview + unit & Playwright E2E tests
- `BOM.csv` — Merged Phase 1 mechanical + Phase 2 electronics bill of materials (~CNY 209.64 single-unit estimate incl. optional GNSS & 18650 cell)

### Security & Originality Notice
- **Zero Hardcoded Secrets**: Production builds never embed a static channel PSK; users generate and provision a fresh 256-bit key locally over WebSerial into ESP32-S3 NVS.
- **Compliance**: Verify local ISM band frequency, EIRP, and duty-cycle regulations before transmitting over RF. Always test 18650 protection circuitry before installing a live lithium cell.
- **License**: Released under the [MIT License](LICENSE) (`Copyright 2026 Creative Guild Contributors`).