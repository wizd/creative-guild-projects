# SleepHalo · 毫米波无接触助眠呼吸台灯

**SleepHalo: Contactless mmWave Sleep & Circadian Bedside Lamp**  
Creative Guild · Batch 2 · Project #58 · `contactless-mmwave-sleep-lamp` · Category `hybrid` · Phase 1 + Phase 2 · MIT License

![SleepHalo 晚安琥珀光主图 / Amber Dusk Preview](images/thumb.jpg)

> **100% 独立原创 MIT 开源设计** · 本项目仅借鉴无接触睡眠监测与昼夜节律床头照明品类理念，全部 3D 外壳几何（Phase 1）、双板 KiCad 8/9 硬件电路、ESP-IDF C/C++ 本地隐私固件、本地低蓝光 Web 看板与文档均为 100% 原创。严禁用于医疗诊断或生命体征监护。

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/sleephalo_led_ring__3d_top.png" alt="PCB 3D PCBA 正面渲染（sleephalo_led_ring · 96×96mm · 1层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（sleephalo_led_ring · 96×96mm · 1层）</sub> | <img src="../hardware/pcb/renders_3d/sleephalo_led_ring__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（sleephalo_led_ring · 96×96mm · 1层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（sleephalo_led_ring · 96×96mm · 1层）</sub> |
| <img src="../hardware/pcb/renders_3d/sleephalo_main__3d_top.png" alt="PCB 3D PCBA 正面渲染（sleephalo_main · 115×115mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（sleephalo_main · 115×115mm · 2层）</sub> | <img src="../hardware/pcb/renders_3d/sleephalo_main__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（sleephalo_main · 115×115mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（sleephalo_main · 115×115mm · 2层）</sub> |
| <img src="../hardware/pcb/kicad/led_ring/reports/board_preview.svg" alt="PCB 2D 正面 / 布局图（Board Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Board Preview）</sub> | <img src="../hardware/pcb/kicad/mainboard/reports/board_preview.svg" alt="PCB 2D 正面 / 布局图（Board Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Board Preview）</sub> |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 核心亮点

1. **严格机械对齐的双板 KiCad 8/9 硬件工程（`hardware/kicad/`）**
   - **主控板（`sleephalo_main`）**：Ø115.0 × 1.6 mm 圆形双层 FR4，底面（`B.Cu`）0 贴片器件且阻焊全盖油，与下方 Ø82 mm 钢配重保持 2 mm 绝缘净空；精准留空 `P04` 雷达支架（`X: ±14.5 mm, Y: -55.145 ~ -34.0 mm`）与后置 `USB-C` 垫座（`X: ±7.5 mm, Y: 46 ~ 57.5 mm`）；ESP32-C3-MINI-1 天线避开钢配重阴影区。
   - **高频无频闪恒流 PWM 驱动**：5 路独立 `CN5711` 线性恒流驱动（`1800K 琥珀 400mA` + `4000K 日出暖白 500mA` + `RGB 呼吸环 200/150/120mA`），25 kHz 10-bit PWM 调光零频闪、无开关电感 EMI（不干扰 24 GHz/60 GHz 毫米波雷达），双路 10k B3950 NTC 实现 55°C 线性降流 / 65°C 硬关断保护 PETG 外壳。
   - **环形铝基板（`sleephalo_led_ring`）**：Ø96.0 / Ø70.0 × 1.5 mm 单层导热铝基板，24 颗 5050 RGBWW 精确分布在 Ø84.0 mm 节圆（起始 `+X`、步进 `15°`），完整输出 RS-274X Gerber、Excellon 钻孔与嘉立创 SMT `JLC_BOM.csv` / `JLC_CPL.csv`。
2. **100% 本地边缘隐私固件（`firmware/sleephalo/`，ESP-IDF v5.2+ C/C++）**
   - **零云端、无摄像头、无麦克风**：全部雷达解算、睡眠节律统计与 7 晚历史均在 ESP32-C3 本地完成。
   - **双模毫米波协议解析**：支持基准 24 GHz `HLK-LD2410B`（严格仅输出在床/体动/翻身/离床，**不伪造呼吸率**）与备选 60 GHz `MR60BHA1`（支持校验和与直接呼吸率 BPM 解析），具备拆包/粘包/坏帧自恢复。
   - **完整助眠与昼夜节律状态机**：5 点中值滤波 + EMA 去噪、**4-7-8 呼吸灯引导助眠**（0% 蓝光余弦平滑包络）、**起夜离床自动极暗脚底暖光**（8s 防误触发滞回 + 1800K 2.5% 极暗琥珀 + 回床 45s 缓灭）、**清晨 30 分钟渐变日出闹钟**（1800K → 2700K → 4000K 单调渐亮）、`TTP223` 单击/双击/长按双向无极调光。
3. **夜间低蓝光护眼本地看板（`software/sleep-dashboard/`，Node.js 22 / TypeScript / React / Vite）**
   - 经 `validate_palette.js` 校验通过的暗色低蓝光护眼色板（`#1a1511` 表面，全 4 系列满足 CVD ΔE ≥ 8.4、正常视觉 ΔE ≥ 15.5、对比度 ≥ 3:1）与晨光浅色切换。
   - 展示昨夜体动曲线、翻身标记、起夜夜灯区间高亮、近 7 晚在床/安静时长对比、交互式 4-7-8 呼吸光环与日出闹钟/夜灯配置；支持**离线模拟预览**与**本地局域网 HTTP API**双模式。

### 关键参数规格

| 项目 | 参数 |
| :--- | :--- |
| 整机外廓（Phase 1） | Ø148 × 162 mm（含 1 mm 硅胶脚垫），40 条螺旋棱柔光罩 |
| 主控 PCB / 环形灯板 | Ø115 × 1.6 mm 2-layer FR4 / Ø96×Ø70 × 1.5 mm 1-layer 铝基板 MCPCB |
| 主控与供电 | ESP32-C3-MINI-1-N4 (RISC-V 160MHz, 4MB) · USB-C 5V/2A（固件热限流 ≤ 7W） |
| 毫米波雷达 | 基准 `HLK-LD2410B` (24 GHz) / 备选 `MR60BHA1` (60 GHz)，仰角 15° 朝床 `-Y` |
| 调光与安全 | 25 kHz 10-bit CIE 1931 伽马恒流 PWM · 双点 NTC 55°C 降载 / 65°C 断电 |
| 隐私架构 | 100% 本地解析与局域网访问 · 0 云端上传 · 无摄像头 |
| 整机参考 BOM 成本 | **¥197.04**（24 GHz 基准含 3D 壳体+PCB+外置电源）/ **¥308.04**（换装 60 GHz 模组） |

### 快速复现与运行

#### 1. 重新生成并校验硬件 KiCad 工程、Gerber 与嘉立创 BOM/CPL
```bash
python3 hardware/scripts/generate_hardware.py
python3 hardware/scripts/verify_kicad.py
# 若本机已安装 KiCad 8/9 CLI，可一键运行原生 ERC/DRC：
./hardware/scripts/verify_kicad_cli.sh
```

#### 2. 编译并运行固件 C++17 单元测试与 8 小时整夜仿真（Linux/macOS/WSL）
```bash
cmake -S firmware/sleephalo/tests -B /tmp/sleephalo-fw-build
cmake --build /tmp/sleephalo-fw-build -j
/tmp/sleephalo-fw-build/test_sleephalo
/tmp/sleephalo-fw-build/sim_night software/sleep-dashboard/src/data/firmware_sim_night.json
# 在已安装 ESP-IDF v5.2+ 的环境交叉编译烧录 ESP32-C3：
./firmware/sleephalo/scripts/build_esp_idf.sh /dev/ttyACM0
```

#### 3. 启动本地床头控制与睡眠趋势看板（含离线模拟与本地 REST 桥接）
```bash
cd software/sleep-dashboard
pnpm install
pnpm run check          # TypeScript 类型检查 + Node 单元测试 + 生产构建
pnpm run serve          # 启动 http://127.0.0.1:4173（零云端本地服务）
```

### 组装与调试要点（承接 Phase 1 外壳）
1. **底托与主控板**：先在 `P01` 槽内固定 Ø82×4 mm 钢配重并覆 0.25 mm 阻燃 PET 绝缘片；将 Ø115 mm 主控板（`B.Cu` 全平无器件）放入 Z9 肩台，边缘点涂少量可拆中性硅胶固定。
2. **雷达与 USB-C 线束**：将 `P04` 斜托对齐主板前侧禁布区贴合，雷达经 `GH1.25-5P`（`J2`）穿支架 15 mm 中央槽接通（严禁在雷达前方 `Y<0, X∈[-20,20]` 走线或贴金属）；后侧带线 USB-C 母座穿过 `P02` 13×7 mm 开孔接入 `J1`。
3. **环形灯板与触摸电极**：将 Ø96/70 mm 铝基板经导热双面胶贴合 Ø98/68×3 mm 铝散热环，6 芯灯线与 2 芯 NTC 线穿 `P03` 中央 Ø66 mm 孔接至主板 `J3` / `J5`；`P06` 顶盖 Ø46/34 mm 铜箔电极屏蔽线沿后壁下行接至 `J4`。
4. **首通电安全验证**：使用限流 5V 台架电源逐步测试 3.3V 轨、雷达串口数据、25 kHz 调光、TTP223 触摸灵敏度与合盖持续满载温升（确认 NTC 保护生效），**热测试通过前切勿整夜无人看管通电**。

---

## English Documentation

### Highlights

1. **Mechanically-Aligned Dual-Board KiCad 8/9 Hardware (`hardware/kicad/`)**
   - **Main Controller (`sleephalo_main`)**: Ø115.0 × 1.6 mm 2-layer FR4 with 0 bottom-side components and fully tented bottom soldermask above the Ø82 mm insulated steel ballast; honors `P04` radar cradle and rear `USB-C` keepout zones from Phase 1 `MECHANICAL_INTERFACE.json`.
   - **Flicker-Free Constant-Current LED Driver**: 5 × `CN5711` linear constant-current sinks (`1800K Amber 400mA`, `4000K Sunrise 500mA`, `RGB Breathing Ring`) driven by 25 kHz 10-bit LEDC PWM — zero switching inductor EMI near the mmWave antenna, plus dual 10k B3950 NTC thermal derating (`>55°C`) and safety cutoff (`>=65°C`).
   - **LED Ring MCPCB (`sleephalo_led_ring`)**: Ø96.0 / Ø70.0 × 1.5 mm aluminum-core MCPCB carrying 24 × 5050 RGBWW emitters on an exact Ø84.0 mm pitch circle (`+X` start, `15°` step), complete with RS-274X Gerbers, Excellon drill, and JLCPCB SMT `BOM/CPL`.
2. **100% Local-Edge Privacy Firmware (`firmware/sleephalo/`, ESP-IDF v5.2+ C/C++)**
   - **Zero Cloud, Zero Camera**: All radar parsing, sleep stage estimation, and 7-night history stay strictly on-device.
   - **Dual mmWave Protocol Support**: Streaming parsers for 24 GHz `HLK-LD2410B` (presence/micro-motion/tosses only — never fabricates respiration BPM) and 60 GHz `MR60BHA1` (checksum-verified presence & breathing BPM).
   - **Circadian Sleep Automation**: 5-point median + EMA denoising, 4-7-8 zero-blue breathing halo, 8s-hysteresis nocturnal bed-exit 1800K ultra-dim footlight (45s fade-out on return), 30-minute monotonic sunrise ramp (1800K → 4000K), and `TTP223` tap/double-tap/long-hold dimming.
3. **Night Low-Blue Local Web Dashboard (`software/sleep-dashboard/`, Node.js 22 / TypeScript / React / Vite)**
   - CVD-validated dark circadian palette (`#1a1511` surface, 0 harsh blue) + sunrise light theme, interactive SVG overnight micro-motion/toss/nightlight chart (with accessible table view), 7-night duration trend, live 4-7-8 breathing halo, and persistent sunrise/nightlight settings. Works both in **Offline Preview** and against the **Local LAN HTTP API**.

### Reference Cost & Open-Source License

- Complete merged BOM ([BOM.csv](BOM.csv)): **CNY 197.04** (reference 24 GHz `HLK-LD2410B` build including 3D enclosure, dual PCBs, and 5V/2A power adapter) or **CNY 308.04** with the mutually exclusive 60 GHz `MR60BHA1` module.
- **Originality & License**: Inspired solely by the contactless bedside sleep-lamp product category; all CAD interfaces, KiCad schematics/layouts, firmware algorithms, dashboard UI, and documentation are 100% original and released under the [MIT License](LICENSE) (`Copyright (c) 2026 Creative Guild Contributors`).