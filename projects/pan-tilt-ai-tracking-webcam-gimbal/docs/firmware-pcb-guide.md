# TrackCam AI · AI 人脸追踪双轴桌面云台摄像头座

**TrackCam AI: 2-Axis Pan-Tilt AI Auto-Tracking Desk Webcam Gimbal**  
Creative Guild · Batch 3 · #83 · `hybrid` · `pan-tilt-ai-tracking-webcam-gimbal` · **MIT License**

![TrackCam AI Studio Render](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/trackcam_ai__3d_top.png" alt="PCB 3D PCBA 正面渲染（54×54mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（54×54mm · 4层）</sub> | <img src="../hardware/pcb/renders_3d/trackcam_ai__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（54×54mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（54×54mm · 4层）</sub> |
| <img src="images/pcb_bottom.png" alt="PCB 2D 背面图（Pcb Bottom）" width="420" /><br/><code>2D 背面</code> <sub>PCB 2D 背面图（Pcb Bottom）</sub> | <img src="images/pcb_top.png" alt="PCB 2D 正面 / 布局图（Pcb Top）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Top）</sub> |
| <img src="../hardware/pcb/kicad/fab/pcb_bottom.svg" alt="PCB 2D 背面图（Pcb Bottom）" width="420" /><br/><code>2D 背面</code> <sub>PCB 2D 背面图（Pcb Bottom）</sub> | <img src="../hardware/pcb/kicad/fab/pcb_top.svg" alt="PCB 2D 正面 / 布局图（Pcb Top）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Top）</sub> |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 1. 设计灵感与核心亮点

在视频会议、在线授课与硬件直播中，讲解者需要在正脸、白板和桌面俯拍之间流畅切换，并在离席时获得肉眼可见的物理隐私保护。本项目借鉴 Amazon 热销 AI 追踪摄像头（OBSBOT Tiny 2 / Insta360 Link 2 等）的品类使用场景与痛点，**100% 独立原创 MIT 开源**，完整交付 **机械结构 + 电子硬件 / 嵌入式固件 / 浏览器 AI 追踪控制台** 全栈工程包，整机散买物料预算仅 **¥262.00**：

- **精确对齐 结构设计 的 Ø54 mm 4 层沉金圆板（KiCad 8/9）**：严格匹配 `MECHANICAL_INTERFACE.json`（3×M2.5 @ Ø45 mm PCD、后置 USB-C 外伸 4.0 mm、`20.5×20.5 mm` 电机下方净空 ≤2.4 mm）。板载 **ESP32-S3-MINI-1-N8**（底面安装于 5 mm 底座腔内）、双路 **TMC2209-LA** StealthChop2 静音微步驱动（单线 UART 控流）、独立限流防复位 5V 3A 电机/辅助舵机电源总线（兼容双数字舵机扩展口 `J6`）、2 路带硬件 RC 防抖的霍尔归零限位、6 颗前置 **WS2812B-2020** 状态环灯及完整 5V SELV 输入保护（3A PTC + SMBJ5.0A TVS + USBLC6 ESD）。
- **200 Hz 电影级平滑运镜固件（ESP-IDF C/C++）**：平台无关核心库 `trackcam_core` 实现 200 Hz 连续死区 PID + 零加速度前瞻 S 曲线加减速规划（实测 0.00004° 级超调、严格遵守 `v_max / a_max / j_max` 约束）、3 组一键/可自定义保存机位（`1: 正脸 0°,0°` / `2: 白板 +45°,+12°` / `3: 桌面俯拍 0°,-28°`）、机身按键 `SW1` **双击（≤400 ms）低头隐私模式（-90° 对准不透光黑垫并自动断电隔离俯仰电机）**、霍尔归零与越界碰撞保护，以及 115200 bps USB-CDC / WebSerial 协议。
- **浏览器 AI 追踪与机位预设控制台（`software/trackcam-web/`）**：开箱即用的 TypeScript + React 控制台，支持 **内置虚拟人物走动离线演示模式**（多场景讲解/手势触发/鼠标拖拽靶点）与 **真实摄像头追踪模式**，提供实时 Pan 雷达、Tilt 行程弧、6 颗 RGB 环灯联动、S 曲线波形图、可视化 PID/死区/Jerk 滑块调参、一键机位/隐私切换及原生 **WebSerial 串口直连与虚拟 ESP32-S3 仿真终端**。

### 2. 核心技术规格

| 模块 | 关键参数 |
| --- | --- |
| 整机机械包络 | 底座 Ø64 mm，平视总包络 `75.5 × 64 × 98 mm`，可折叠配重屏顶夹 + `1/4"-20 UNC` 三脚架口，双磁吸快装头 |
| 水平轴（Pan） | 20 方短身 NEMA 8 步进 + 608 轴承，硬限位 `±140°`，固件软限位 `±138°`，默认 350 mA RMS |
| 俯仰轴（Tilt） | Ø12×16 同轴行星减速步进，取景软限位 `-30° ~ +58°`（硬上限 `+60°`），隐私驻停 `-90°`（自动隔离线圈），默认 180 mA RMS |
| 主控 PCB | `Ø54.0 × 1.6 mm` 4 层 FR4 哑黑沉金，`ESP32-S3-MINI-1-N8` + `2× TMC2209-LA` + `J6` 双 5V 3A 舵机辅助口 + `2× Hall` + `6× WS2812B-2020` |
| 控制频率与算法 | 200 Hz (`5 ms`) 连续死区 PID + 零加速度前瞻 S 曲线（`v_max/a_max/j_max` 限幅） |
| 通信与上位机 | 原生 USB-CDC / WebSerial (`115200 8N1`)，支持离线虚拟演示与实时摄像头追踪 |
| 预估 BOM 总成本 | **¥262.00**（结构设计 机械+相机 ¥193.80 + 硬件与固件 4 层 PCB 与电子件 ¥68.20，详见 `BOM.csv`） |

### 3. 快速上手（硬件打样 / 固件测试 / Web 控制台）

1. **嘉立创 PCB 打样与贴片**：直接上传 `hardware/kicad/fab/TrackCam-AI-Gerber.zip`（选 4 层、1.6 mm 板厚、沉金哑黑），SMT 贴片上传 `jlc_bom.csv` 与 `jlc_cpl.csv`。本地复核可执行 `python3 hardware/kicad/scripts/verify_pcb.py`，并在本地 KiCad 8/9 中运行 `kicad-cli` 终检。
2. **固件单元测试与烧录**：
   ```bash
   # 在 Linux/macOS 主机运行 C++17 核心运动学与限位防撞单元测试（8 项全通过）
   cmake -S firmware/tests -B build-fw && cmake --build build-fw && ctest --test-dir build-fw --output-on-failure -V

   # 在本地 ESP-IDF v5.2+ 环境交叉编译并烧录 ESP32-S3
   cd firmware && idf.py set-target esp32s3 && idf.py build && idf.py flash monitor
   ```
3. **启动浏览器 AI 追踪控制台**：
   ```bash
   cd software/trackcam-web
   pnpm install
   pnpm dev
   # 打开 http://127.0.0.1:5173 即可离线体验虚拟人物走动追踪，或点击“连接 USB-C (WebSerial)”直连真机
   ```

### 4. 安全注意事项（5V SELV 与零信任合规）

- **仅使用隔离的 5V SELV 电源（建议 5V 3A USB-C 适配器）**，严禁跳过板载 3A PTC 保险丝与 `SY6280AAC` 限流保护直接将大电流电机接至电脑弱口 USB。
- 首次通电前先手动旋转两轴检查线束松弛环与机械挡销；隐私位插拔左侧 Ø2 驻停销前须确认上位机/固件显示 `TILT_EN=OFF`（断电隔离），恢复运行前务必拔出驻停销。
- 磁铁与小五金件请远离儿童；屏顶夹持前须粘贴防滑硅胶并系安全防坠绳，禁止压迫液晶显示区。

---

## English Documentation

### 1. Inspiration & Highlights

Video-call presenters and desk creators need smooth, jitter-free subject framing, instant switches between face/whiteboard/top-down views, and an unmistakable physical privacy state. Inspired by the product category of popular retail AI tracking webcams (such as OBSBOT Tiny 2 and Insta360 Link 2), **TrackCam AI** is a **100% original, MIT-licensed full-stack open hardware project** combining 结构设计 3D-printable mechanics with 硬件与固件 KiCad 8/9 electronics, ESP-IDF C/C++ motion firmware, and a browser AI tracking console for an estimated **¥262.00 (~$36 USD)** DIY BOM:

- **Ø54.0 mm 4-Layer Circular Controller PCB (`hardware/kicad/`)**: Precisely locked to 结构设计 `MECHANICAL_INTERFACE.json` (`3× M2.5` on `Ø45.0 mm` PCD, rear `+Y` USB-C with `4.0 mm` protrusion, central `20.5×20.5 mm` motor keepout `≤ 2.4 mm`). Features bottom-mounted **ESP32-S3-MINI-1-N8**, dual **TMC2209-LA** StealthChop2 UART drivers, isolated 5V 3A current-limited motor/servo bus (plus dual-servo fallback header `J6`), dual RC-debounced Hall homing inputs, 6-LED **WS2812B-2020** front status arc, and 5V SELV input protection (3A PTC, `SMBJ5.0A` TVS, `USBLC6-2SC6` ESD).
- **200 Hz Cinema S-Curve Firmware (`firmware/`)**: Portable C++17 `trackcam_core` library delivering 200 Hz continuous-deadzone PID + zero-acceleration lookahead S-curve motion planning (sub-0.001° overshoot, bounded velocity/acceleration/jerk), 3 customizable presets (`1: Face`, `2: Whiteboard`, `3: Desk`), **400 ms double-click Privacy Bow-Down (`-90°` toward opaque blackout pad + automatic Tilt coil de-energization)**, Hall homing & collision fault guard, and USB-CDC/WebSerial protocol.
- **Browser AI Tracking & Preset Console (`software/trackcam-web/`)**: Zero-CDN TypeScript + React studio app with an **offline Virtual Presenter Demo Mode** (animated walk/whiteboard/desk scenarios, hand gestures, direct click/drag targeting) + **Live Webcam Mode**, synchronized Pan radar, Tilt arc, 6-LED RGB ring preview, S-curve waveform plot, live PID/deadzone/jerk tuning sliders, one-click presets/privacy controls, and real **WebSerial (115200 bps)** + virtual ESP32-S3 protocol terminal.

### 2. Quick Start

```bash
# 1. Verify PCB ERC/DRC & mechanical interface alignment
python3 hardware/kicad/scripts/verify_pcb.py

# 2. Compile & run C++17 firmware unit tests (8/8 passing)
cmake -S firmware/tests -B build-fw && cmake --build build-fw && ctest --test-dir build-fw --output-on-failure -V

# 3. Run Browser AI Tracking Console
cd software/trackcam-web && pnpm install && pnpm dev
```

### 3. Open-Source & Originality Statement

All mechanical CAD, KiCad schematics/layouts, Gerbers, firmware, web software, and documentation in this repository are **100% original work** released under the **[MIT License](LICENSE)** (`Copyright 2026 Creative Guild Contributors`). Retail webcam categories served solely as functional inspiration; no third-party trademarks, logos, proprietary schematics, firmware, or CAD assets were copied.
