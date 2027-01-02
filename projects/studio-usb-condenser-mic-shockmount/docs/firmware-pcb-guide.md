# QuadMic USB — Studio USB-C Condenser Streaming Microphone

**桌面 USB 广播级电容麦克风与四点防震架 · 完整机械 + 4层低噪PCB + ESP32-S3固件 + 浏览器实时人声DSP调音台**  
**Studio USB-C Condenser Streaming Microphone with Tap-to-Mute, Shockmount, 4-Layer PCB, UAC1 Firmware & Browser Vocal DSP Mixer**

Creative Guild · Batch 3 · Project #87 · Category: `hybrid` · Slug: `studio-usb-condenser-mic-shockmount` · **R2.0 (整机结构与电子硬件 Complete)** · **MIT License**

![QuadMic USB](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/quadmic-usb__3d_top.png" alt="PCB 3D PCBA 正面渲染（36×100mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（36×100mm · 4层）</sub> | <img src="../hardware/pcb/renders_3d/quadmic-usb__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（36×100mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（36×100mm · 4层）</sub> |
| <img src="../hardware/pcb/fabrication/pcb_bottom_preview.svg" alt="PCB 2D 背面图（Pcb Bottom Preview）" width="420" /><br/><code>2D 背面</code> <sub>PCB 2D 背面图（Pcb Bottom Preview）</sub> | <img src="../hardware/pcb/fabrication/pcb_top_preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Top Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Top Preview）</sub> |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/mixer_desktop_live.png" alt="软件与控制台界面（Mixer Desktop Live）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Mixer Desktop Live）</sub> | <img src="images/mixer_desktop_muted.png" alt="软件与控制台界面（Mixer Desktop Muted）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Mixer Desktop Muted）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 设计灵感与定位

直播、播客与远程语音开发中最常见的三大痛点是：**敲键盘的桌面共振轰鸣、找不到盲操的静音键、以及突然提高音量时的数字爆麦削波**。本项目借鉴桌面广播级 USB 电容麦克风的品类方向与用户痛点，以 **100% 独立原创 MIT 开源** 交付完整机电软闭环方案：

- **机械结构与防震架**（上游 `20261231-1005c69f`）：Ø52 × 168 mm 筒身、1,620 孔蜂窝金属色网罩、四区八段橙色硅胶弹力绳悬架、顶部内凹触控静音盘 + 导光环、底端 90 槽滚花阻尼增益旋钮、0.88 kg 钢配重台座（兼容 5/8"-27 与 3/8"-16 悬臂）。
- **电子硬件、嵌入式固件与浏览器调音台**（本轮交付）：
  1. **KiCad 8/9 四层低底噪混信号 PCB（`hardware/pcb/`）**：严格锁定 结构设计 `MECHANICAL_INTERFACE.json` 契约——`36.0 × 100.0 × 1.6 mm` 立板，四个 Ø2.3 mm M2 安装孔精确落在 `(3,4) / (33,4) / (3,96) / (33,96)`，后置 USB-C `(25.5, 93.0)` 与 3.5 mm TRS `(10.5, 93.0)` 精确对齐 `z = 29 mm`、`15.0 mm` 中心距。采用 `L2` AGND/DGND 分区单点星形接地（`R_NT1`）+ `LP5907` 6.5 µVrms 模拟超低噪 LDO，支持 **OPA1656 + PCM1808（25/16mm 电容咪芯）** 与 **V02 双 ICS-43434/INMP441 I2S MEMS 阵列（心形/全向切换）** 双前端，集成 **ESP32-S3 UAC1 48kHz/24-bit**、**PCM5102A + MAX97220 3.5 mm 零延迟耳返监听**、**TTP223-BA6 顶盖拍击静音**与 **12 颗 WS2812B-2020 环形 RGB 状态灯**。完整输出 RS-274X Gerber、Excellon 钻孔、嘉立创 SMT BOM（含 LCSC 编号）与 CPL 坐标文件。
  2. **ESP-IDF C11 实时音频固件（`firmware/`）**：零堆分配 48 kHz 实时人声 DSP 管线——80 Hz 2 阶巴特沃斯高通低切（实测 `20 Hz = -24.08 dB`、`80 Hz = -3.02 dB`、`1 kHz = 0.00 dB`）、双咪芯心形波束成形（实测后方键盘声抑制 `13.96 dB`）、迟滞降噪门、软拐点人声压缩器 + `-1.0 dBFS` 砖墙限幅器（实测 `+12 dBFS` 极强爆麦输入输出峰值 `-1.00 dBFS`、**0 削波采样**）、15 ms 升余弦无噼啪声拍击静音（实测静音底噪精确 `0.000000`、零阶跃跳变）以及 EC11 增益旋钮同步。宿主机 C11 单元测试 18/18 全部通过并输出校验版 24-bit/48 kHz `.wav`。
  3. **浏览器实时人声 DSP 调音台（`software/quadmic-mixer/`）**：TypeScript + Vite + WebAudio 播客级控制台，内置含 32 Hz 桌面轰鸣与爆发音的模拟人声试听源、支持实时麦克风与本地 WAV 试听、实时 Input/Output/GR 双弹道 VU 表与 FFT 频谱（叠加 80 Hz HPF 曲线）、可交互 12 颗 RGB 环灯顶盖与 WebSerial USB-CDC 协议同步控制台。Vitest 6/6 + Playwright 无头 Chromium E2E 12/12 全部通过。

### 核心规格参数

| 模块 | 关键指标 |
|---|---|
| 主控与接口 | ESP32-S3-WROOM-1-N16R8，原生 USB-OTG UAC1（48 kHz / 24-bit 拾音 + 立体声耳返）+ USB-CDC 调音控制 |
| 拾音前端 | 方案 A：OPA1656（2.9 nV/√Hz）+ PCM1808 24-bit ADC 配 25/16 mm 驻极体；方案 B：V02 双 ICS-43434/INMP441 I2S MEMS 阵列（心形/全向切换） |
| 零延迟监听 | PCM5102A + MAX97220 DirectDrive 无隔直电容 3.5 mm TRS 立体声耳放，支持硬件 SHDN 防冲击 |
| 交互与灯效 | 顶部 TTP223-BA6 电容拍击静音（15 ms 升余弦无噼啪淡入淡出）+ 12× WS2812B-2020 环灯（红/灭=静音，薄荷青/暖白/自定义=拾音）+ 底端 EC11 增益旋钮（-12 ~ +36 dB） |
| PCB 规格 | 36.0 × 100.0 × 1.6 mm，4 层 FR4 沉金（JLC04161H-7628），65 颗 SMT 器件，AGND/DGND 隔离，4× Ø2.3 mm M2 安装孔 |
| 电源安全 | 严格 5 V SELV 安全特低电压（CC1/CC2 5.1 kΩ 下拉，禁 USB-PD 高压、禁 48 V 幻象电源），SY6280 450 mA 限流 + PMOS 枚举前 <100 mA 保护 + USBLC6 ±15 kV ESD |
| 参考总成本 | 完整整机散买/打样参考价约 **¥377.70**（详见 [BOM.csv](BOM.csv)，结构件 ¥213.10 + 电子/PCB/线材 ¥164.60） |

### 快速开始与复现验证

```bash
# 1. 重新生成并校验 KiCad 8/9 PCB、RS-274X Gerber 与嘉立创 BOM/CPL
python3 hardware/pcb/scripts/generate_and_verify_pcb.py
# 如本机安装了 KiCad 8/9，可运行原生 ERC/DRC 终验：
bash hardware/pcb/verify_kicad_cli.sh

# 2. 编译并运行固件 C11 DSP 单元测试（生成实测 24-bit/48kHz .wav 并校验 0 削波）
make -C firmware/tests test

# 3. 烧录 ESP32-S3 固件（需 ESP-IDF v5.2+ 环境）
cd firmware && idf.py set-target esp32s3 && idf.py build && idf.py -p /dev/ttyACM0 flash monitor

# 4. 启动浏览器实时人声 DSP 调音台
cd software/quadmic-mixer
pnpm install
pnpm run typecheck && pnpm run test:unit && pnpm run build
pnpm run preview   # 打开 http://127.0.0.1:4173/
```

### 安全注意事项

1. 仅使用合规隔离的 **5 V USB 安全特低电压（SELV）** 端口供电，严禁外接市电、48 V 幻象电源或高压 PD 供电。
2. 首次通电前用万用表确认 `+5V_USB`、`+3V3_A`、`+3V3_D` 对地无短路；3.5 mm 耳机监听请从最低音量开始试听以保护听力。
3. 拍击顶盖静音后，在重要会议/直播场景建议同步核对软件端电平归零，不单独依赖灯光状态判断隐私。

---

## English

### Overview & Inspiration

QuadMic USB solves three everyday pain points of desktop streaming and podcast microphones: **desk/keyboard vibration rumble, hard-to-reach mute switches, and sudden shout clipping**. Inspired by the consumer streaming condenser microphone category while remaining a **100% original MIT open-source design**, QuadMic USB delivers a complete mechanical + electronics + firmware + web software stack:

- **结构设计 Mechanical Enclosure & 4-Point Shockmount** (upstream `20261231-1005c69f`): Ø52 × 168 mm barrel, 1,620-cell honeycomb grille, 8-cord elastic shockmount, capacitive top mute dish with light diffuser ring, bottom 90-flute gain dial, and 0.88 kg steel-ballasted desk stand (5/8"-27 & 3/8"-16 boom compatible).
- **硬件与固件 Mixed-Signal PCB, ESP32-S3 UAC1 Firmware & Browser DSP Mixer**:
  1. **4-Layer Low-Noise KiCad 8/9 PCB (`hardware/pcb/`)**: Mechanically locked to 结构设计 `MECHANICAL_INTERFACE.json` (`36.0 × 100.0 × 1.6 mm`, four Ø2.3 mm M2 holes at `(3,4)/(33,4)/(3,96)/(33,96)`, rear USB-C at `(25.5, 93.0)` and 3.5 mm TRS at `(10.5, 93.0)` with `15.0 mm` pitch). Features split `AGND`/`DGND` planes bridged at star net-tie `R_NT1`, ultra-low-noise `LP5907` 3.3 V analog LDO, dual front-end support (**OPA1656 + PCM1808** for 25/16 mm electret capsules OR **V02 dual ICS-43434 / INMP441 I2S MEMS array** for Cardioid/Omni switching), **ESP32-S3 UAC1 48 kHz / 24-bit**, **PCM5102A + MAX97220** zero-latency direct headphone monitor, **TTP223-BA6** tap-to-mute, and **12× WS2812B-2020** RGB ring. Includes RS-274X Gerbers, Excellon drills, and JLCPCB SMT BOM/CPL.
  2. **ESP-IDF C11 Real-Time Firmware (`firmware/`)**: Zero-allocation 48 kHz vocal DSP chain — 80 Hz 2nd-order Butterworth HPF (`-24.08 dB @ 20 Hz`, `-3.02 dB @ 80 Hz`, `0.00 dB @ 1 kHz`), dual-MEMS Cardioid beamformer (`13.96 dB` rear rejection), hysteresis noise gate, soft-knee compressor + `-1.0 dBFS` brickwall peak limiter (`0` clipped samples on `+12 dBFS` shouts), clickless 15 ms raised-cosine tap-to-mute (`0.000000` floor, zero step discontinuity), and EC11 gain dial sync. Verified with 18/18 host C11 assertions and disk-audited 24-bit/48 kHz `.wav` output.
  3. **Browser Vocal DSP Mixer (`software/quadmic-mixer/`)**: TypeScript + Vite + WebAudio broadcast console with dual-ballistics Input/Output/GR VU meters, live FFT spectrum + HPF transfer overlay, interactive 12-LED top crown, built-in simulated vocal test track (plus live mic & WAV upload), and WebSerial USB-CDC protocol monitor. Verified with 6/6 Vitest unit tests and 12/12 headless Chromium Playwright E2E checks.

### Safety & Open-Source License

- **5 V SELV Only**: USB-C CC1/CC2 5.1 kΩ pulldowns prohibit high-voltage USB-PD; `SY6280AAC` enforces a 450 mA cap with a MOSFET LED gate keeping pre-enumeration draw under 100 mA; `USBLC6-2SC6` adds ±15 kV ESD protection. Never apply mains or 48 V phantom power.
- **Originality & License**: Released under the [MIT License](LICENSE), Copyright (c) 2026 Creative Guild Contributors. All schematics, PCB layouts, firmware, mixer code, mechanical files, and documentation are independently authored with zero third-party trademarks or proprietary assets.
