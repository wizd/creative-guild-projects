# StreamKey LCD · 开源彩屏图标直播快捷键控台
**StreamKey LCD: 6-Key Color IPS Icon Macro Stream Deck**

**Creative Guild · Batch 3 · #81**　|　Slug: `open-lcd-key-stream-deck`　|　Category: `hybrid`　|　License: [MIT](LICENSE)

![StreamKey LCD 暖白机身、深色面框与六颗彩屏图标键](images/thumb.jpg)

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/streamkey_lcd__3d_top.png" alt="PCB 3D PCBA 正面渲染（114×74mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（114×74mm · 2层）</sub> | <img src="../hardware/pcb/renders_3d/streamkey_lcd__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（114×74mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（114×74mm · 2层）</sub> |
| <img src="images/pcb_layout_preview.png" alt="PCB 2D 正面 / 布局图（Pcb Layout Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Layout Preview）</sub> | <img src="../hardware/pcb/fabrication/pcb_preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Preview）</sub> |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 中文说明

### 1. 设计灵感与核心亮点
直播、剪辑、编程与桌面自动化场景中，创作者需要在不切出主窗口的前提下，一眼辨认当前场景并盲操翻页。本项目从桌面彩屏快捷键控台品类汲取方向与痛点，**100% 独立原创 MIT 开源**，完整涵盖 **机械结构（40° 倾角可拆底托配重外壳）** 与 **电子硬件（KiCad 8 PCB + 嘉立创制造包）+ ESP32-S3 彩屏固件 + 浏览器拖放式工作台（StreamKey Studio）**：

- **100% 机械接口精准对齐**：主控板严格遵循 结构设计 `MECHANICAL_INTERFACE.json`（`114.0 × 74.0 × 1.2 mm`、4 颗 Ø2.9 mm M2.5 安装孔 `106.0 × 66.0 mm`、USB-C `+Y` 后置居中探出 `+0.8 mm`、前带 `-32 ≤ Y ≤ -18 mm` 顶面零器件禁布、底面零器件避开 `80 × 38 mm` 钢配重）。
- **ESP32-S3 + 8 MB PSRAM 硬件架构**：主控 `ESP32-S3-WROOM-1-N16R8`（16 MB Flash + 8 MB Octal PSRAM 缓存多页 72×72 RGB565 图标 + 原生 USB-OTG FS），板载 `18-pin 0.5 mm FPC`（支持 3.5" 480×320 SPI IPS 整屏）与 `14-pin FFC`（预留 6 路独立片选 0.85" GC9107 小屏总线），支持 `2×3` 1N4148W 防鬼键矩阵与 I2C 电容触控盖板双模接入，以及 2 路底部翻页电极。
- **高效 RLE-RGB565 图标帧协议与微缩动效固件**：ESP-IDF C++17 核心引擎实现原生 USB-HID 键盘/组合键/媒体键、无限层级翻页文件夹栈、按下 `100% → 88%` 弹性微缩发光动画反馈、CRC-16/CCITT-FALSE 校验的 RLE-RGB565 压缩图标协议（实测 72×72 图标压缩率 >85%，单帧 ~1 KB），通过 500 项主机单元测试断言。
- **零安装浏览器拖放工作台（StreamKey Studio）**：深色高颜值创作者界面，支持 6 格键位拖拽互换、预设动作拖放、上传本地图片/选择 SVG 或 Emoji 图标、绑定快捷键 / 媒体键 / OBS Studio WebSocket v5 场景 / Webhook / 无限子文件夹 / 多步宏、一键离线模拟点击预览与 WebSerial 实时下发 RLE-RGB565 图标帧、配置 JSON 导入导出。

### 2. 参数规格一览

| 模块 | 核心参数 |
|---|---|
| 整机尺寸 | `132 × 92 × 48 mm`（含脚垫），按键面倾角 `40°`，2×3 视窗 `22 × 22 mm`（列距 `25.0 mm`，斜行距 `24.8 mm`） |
| 主控 PCB | `114.0 × 74.0 × 1.2 mm` 2 层 FR4，单面顶贴 SMD（底面 0 器件），4× M2.5 Ø2.9 mm 孔（`106 × 66 mm`） |
| 主控与存储 | `ESP32-S3-WROOM-1-N16R8`（240 MHz 双核，16 MB Flash，8 MB Octal PSRAM，原生 USB-HID + CDC/WebUSB） |
| 显示接口（二选一） | **方案 A（推荐）**：3.5" 480×320 SPI IPS（ST7796S/ILI9488，18P FPC）；**方案 B**：6× 0.85" GC9107（14P 6 路片选总线） |
| 按键与翻页 | 2×3 1N4148W 防鬼键矩阵（J4）+ I2C 电容触控接口（J5）+ 2 路底部翻页（GPIO1/GPIO2，J6） |
| 供电与安全 | 隔离限流 **5 V USB SELV**（USB-C 16-pin + 双 5.1 kΩ CC 下拉 + 500 mA PPTC 自恢复保险丝 + SS34 + USBLC6-2SC6 ESD + ME6211 3.3 V LDO） |
| 物料估算（见 `BOM.csv`） | 机械件 ¥56.15 + 电子主板与接插件 ¥46.73 + 整屏方案 A ¥42.00 = **¥144.88**（选 6 屏方案 B 约 **¥192.88**，国内散买参考价） |

### 3. 制造、烧录与使用指南

#### 3.1 PCB 打样与 SMT（`hardware/`）
- 直接将 `hardware/fabrication/gerber_streamkey_lcd.zip` 上传至嘉立创，选择 **2 层板、1.2 mm 板厚、FR4**；如需 SMT 贴片，直接导入 `hardware/fabrication/jlcpcb_bom.csv` 与 `hardware/fabrication/jlcpcb_cpl.csv`（100% 顶面单面贴片，含 LCSC 料号）。
- 使用 KiCad 8/9 打开 `hardware/kicad/streamkey_lcd.kicad_pro` 可查看或二次修改原理图与 PCB，并在本地运行原生 `kicad-cli sch erc` / `kicad-cli pcb drc` 复验。

#### 3.2 固件单元测试与烧录（`firmware/`）
```bash
# 1) 在任意 Linux/macOS/WSL 主机运行 C++17 核心单元测试（无需安装 ESP-IDF）
cmake -S firmware/host_tests -B build-host && cmake --build build-host && ctest --test-dir build-host --output-on-failure

# 2) 在已安装 ESP-IDF v5.2+ 的环境编译并烧录至 ESP32-S3-WROOM-1-N16R8
cd firmware
idf.py set-target esp32s3
idf.py build
idf.py -p /dev/ttyACM0 flash monitor   # 首次烧录按住 SW1(BOOT) 再点按 SW2(RST)
```

#### 3.3 运行浏览器工作台 StreamKey Studio（`software/streamkey-studio/`）
```bash
cd software/streamkey-studio
pnpm install
pnpm run dev        # 打开 http://127.0.0.1:4173 即可离线模拟或通过 Chrome/Edge WebSerial 连接真机
pnpm run test       # 运行协议跨语言单元测试
pnpm run build      # 生成纯静态产物 dist/
```

#### 3.4 整机装配摘要（整机结构与电子硬件）
1. 在断电状态下将 8 颗 M2.5×3 黄铜热熔螺母嵌入 结构设计 上壳与底托；将 `80×38×2 mm` 钢配重贴入底托槽并**完整覆盖 PET 绝缘膜**。
2. 用 4 颗 `M2.5×4` 低圆头螺钉将 `114×74×1.2 mm` 主板固定到底托，插入 USB-C 线确认与后壁凹口对齐无应力。
3. 将 3.5" IPS 屏（方案 A）或 6× GC9107（方案 B）与透明导光盖/遮光框贴装至上壳，将 2 片翻页铜箔电极贴于前沿内侧并接入 `J6`，连接 `J2`/`J5` 排线并避开铜柱。
4. 合拢底托并用 4 颗 `M2.5×6` 螺钉对角锁紧，贴好 4 枚 Ø12×1.6 硅胶脚垫；先用带限流保护的 5 V USB 口首次上电验证。

### 4. 安全与合规注意事项
- **严格 SELV 5 V USB 供电**：本设备仅支持隔离限流 5 V USB 安全特低电压供电，**严禁将任何高压或市电引入壳体内部**；钢配重上方必须可靠覆盖绝缘膜防止短路。
- **零信任与隐私安全**：导出分享 `streamkey-lcd-profile.json` 前请勿在 Webhook URL 或载荷中填入真实 API Key / Bearer Token。
- **100% 原创开源声明**：本项目仅从创作者桌面控台品类汲取功能灵感，全部 3D 结构、原理图/PCB、固件代码、图标与软件均为独立原创，以 [MIT License](LICENSE) 开源，不代表亦未获任何第三方商业品牌背书。

---

## English Documentation

### 1. Overview & Highlights
**StreamKey LCD** is an open-source, MIT-licensed 6-key color IPS macro stream deck inspired by desktop creator consoles and engineered completely from scratch across 结构设计 (3D-printable 40° angled weighted enclosure) and 硬件与固件 (KiCad 8 electronics, ESP32-S3 firmware, and browser drag-and-drop configurator).

- **100% 结构设计 Mechanical Alignment**: `114.0 × 74.0 × 1.2 mm` 2-layer FR4 PCB matching `MECHANICAL_INTERFACE.json` (`4× Ø2.9 mm` M2.5 mounting holes on `106.0 × 66.0 mm` pitch, rear `+Y` USB-C centered at `X=0` protruding `+0.8 mm`, zero top components in the front `-32 ≤ Y ≤ -18 mm` keepout strip, and zero bottom components over the `80 × 38 mm` steel ballast).
- **ESP32-S3-WROOM-1-N16R8 Hardware**: 16 MB Flash + 8 MB Octal PSRAM for multi-page RGB565 icon caching, native USB-OTG FS (HID + CDC/WebUSB), `18-pin 0.5 mm FPC` for a 3.5" `480×320` SPI IPS display (Option A) plus a `14-pin` 6-CS expansion bus for six 0.85" GC9107 screens (Option B), `2×3` 1N4148W anti-ghosting key matrix + I2C capacitive overlay header + 2 bottom page-control pads, `500 mA` PPTC fuse, `USBLC6-2SC6` ESD protection, and `ME6211` 3.3 V LDO.
- **ESP-IDF C++17 Firmware & Host Unit Tests**: Native USB-HID keyboard/media/macro dispatch, infinite nested folder & page stack, smooth `100% → 88%` press-shrink animation with glowing border feedback, and a CRC-16/CCITT-FALSE framed RLE-RGB565 icon protocol (>85% savings on 72×72 icons), verified by 500 native C++17 host assertions.
- **StreamKey Studio Web App (`software/streamkey-studio/`)**: Dark creator workbench with drag-and-drop key swapping, preset action palette, custom image upload / SVG / Emoji icon picker, Hotkey / Media / OBS WebSocket v5 / Webhook / Nested Folder / Macro bindings, full offline interactive deck simulator, WebSerial RLE-RGB565 icon flashing, and JSON profile import/export.

### 2. Quick Start
1. **Fabricate PCB**: Upload `hardware/fabrication/gerber_streamkey_lcd.zip` (2-layer, 1.2 mm FR4) with `jlcpcb_bom.csv` & `jlcpcb_cpl.csv` (single-sided top SMD).
2. **Test & Flash Firmware**:
   - Host tests: `cmake -S firmware/host_tests -B build-host && cmake --build build-host && ctest --test-dir build-host --output-on-failure`
   - Target build (ESP-IDF v5.2+): `cd firmware && idf.py set-target esp32s3 && idf.py build flash`
3. **Launch StreamKey Studio**: `cd software/streamkey-studio && pnpm install && pnpm run dev` (or open static files from `dist/`).

### 3. Electrical Safety & License
Use an isolated, current-limited **5 V USB SELV** supply only. Keep the steel ballast insulated with PET film and never introduce mains voltage into the enclosure. Do not store real secrets or API keys inside exported profile JSON files. Released under the [MIT License](LICENSE) — Copyright (c) 2026 Creative Guild Contributors.
