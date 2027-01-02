# #57 翻片莫尔斯电码桌面提示器（MorseDot） / MorseDot: Kinetic Mechanical Flip-Dot & Morse Code Desk Notifier

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![MorseDot: Kinetic Mechanical Flip-Dot & Morse Code Desk Notifier](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/hero.jpg" alt="整机外观主视觉渲染" width="420" /><br/><code>主视图</code> <sub>整机外观主视觉渲染</sub> | <img src="docs/images/service.jpg" alt="局部细节与结构特写（Service）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Service）</sub> |


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/morsedot__3d_top.png" alt="PCB 3D PCBA 正面渲染（175×36mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（175×36mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/morsedot__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（175×36mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（175×36mm · 2层）</sub> |
| <img src="hardware/pcb/production/pcb_preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Preview）</sub> |   |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/exploded.jpg" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="docs/images/contact.jpg" alt="工程质检与多视图总览（Contact）" width="420" /><br/><code>Step 01</code> <sub>工程质检与多视图总览（Contact）</sub> |
| <img src="docs/images/qa_sheet.png" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 02</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |   |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="docs/images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：MorseDot 桌面机械翻片莫尔斯电码提示器：7 枚双面 Ø18 mm 亮色/哑黑圆片由微舵机精准翻转，发出清脆温柔的物理“咔哒”声播报待办、番茄钟或 Webhook 消息，提供完整 3D 壳体、KiCad 主板、ESP32 固件与 Web 控制台。
- **English**：MorseDot desktop kinetic flip-dot and Morse code notifier flipping seven double-sided Ø18 mm discs via micro-servos for tactile audio-visual alerts from timers or webhooks; includes complete 3D enclosure, KiCad servo-driver PCB, ESP32 firmware, and web console.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥196 |
| 当前状态 / Status | 完整交付 (Blender 7片翻片机械结构 + ESP32-C3/舵机驱动 KiCad PCB + 固件 + Webhook/Web 控制面板) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 微型定位舵机 | GH-S37D 级 3.7g 含舵盘及原配螺丝（180度定位型，非连续旋转） | 7 | 只 | 12.80 | 89.60 | 淘宝航模店零售估算（先买1只核对尺寸与行程） |
| 哑黑PETG耗材 | 1.75mm 机壳与7片翻片共用（含试打与支撑余量） | 0.18 | kg | 65.00 | 11.70 | 淘宝耗材整卷按用量分摊 |
| 高遮盖模型色漆 | 明黄+亮橙+白底漆小瓶套装（仅涂翻片正面） | 1 | 组 | 12.00 | 12.00 | 淘宝模型漆小瓶估算 |
| 背胶橡胶脚垫 | 直径10mm 厚1.6mm 黑色防滑脚垫 | 4 | 片 | 0.25 | 1.00 | 1688标准件小包分摊 |
| 后盖自攻螺钉 | M2×8 塑料用低头自攻（头径≤4mm 头高≤1.1mm） | 4 | 颗 | 0.18 | 0.72 | 淘宝紧固件小包分摊 |
| PCB固定螺钉 | M2.5×6 塑料用成形螺钉（头径≤5mm） | 4 | 颗 | 0.16 | 0.64 | 淘宝紧固件小包分摊 |
| 舵机固定双面胶片 | 厚0.5mm 强力双面胶 裁切19.6×8.3mm | 7 | 片 | 0.30 | 2.10 | 淘宝胶带按用量分摊 |
| 双组分结构胶 | 塑料兼容结构胶小支（用于舵盘与翻片底脚粘接） | 1 | 组 | 9.90 | 9.90 | 淘宝模型胶（先做材料相容试粘） |
| 外观UV转印贴（可选） | 前后面板白墨彩色UV转印 各196×54.4mm | 1 | 套 | 8.00 | 8.00 | 淘宝定制估算（可选） |
| 主控PCB打样 | 175×36×1.6mm 2层FR4 哑黑阻焊 R1圆角 4×M2.5 NPTH | 1 | 片 | 10.00 | 10.00 | 嘉立创5片小批打样分摊（用打样券可降为0元） |
| ESP32-C3主控模组 | ESP32-C3-MINI-1-N4 4MB Flash Wi-Fi/BLE（LCSC C2838502） | 1 | 颗 | 11.50 | 11.50 | 立创商城/淘宝单颗零售 |
| 16路PWM舵机驱动IC | PCA9685PW TSSOP-28 I2C地址0x40（LCSC C125824） | 1 | 颗 | 4.20 | 4.20 | 立创商城单颗零售 |
| 3.3V逻辑稳压与防倒灌 | AP2112K-3.3TRG1（C51118）+ SS34肖特基（C8678）+ 100uF保持电容 | 1 | 组 | 1.80 | 1.80 | 立创商城SMT基础库散买 |
| USB-C保护与舵机电源开关 | 3A自恢复保险丝1812（C883129）+ SMBJ5.0A TVS + USBLC6 ESD + AO3401A/2N7002 | 1 | 组 | 3.60 | 3.60 | 立创商城SMT散买 |
| 舵机储能低ESR电解电容 | 470uF 10V 径向直插 Ø8×9mm P3.5mm（LCSC C134788） | 2 | 颗 | 0.65 | 1.30 | 立创商城零售（板内侧双路储能防跌压复位） |
| 贴片阻容与状态LED包 | 0603/0805阻容36颗（7×10uF退耦+7×220R+5.1k CC+4.7k I2C+琥珀LED） | 1 | 套 | 3.50 | 3.50 | 立创商城SMT基础库配单 |
| 直立USB-C母座 | 16P直立母座 面高8.1mm 壳宽9.1mm（LCSC C2765186） | 1 | 只 | 2.50 | 2.50 | 立创商城零售（精确对齐后盖11.8×6.6mm开孔） |
| 后置微动开关及键帽 | 6×6mm轻触开关+Ø5.3mm圆帽 总高8.3mm 橙/灰各1（LCSC C318884） | 2 | 组 | 0.90 | 1.80 | 立创商城/淘宝配帽（TEST与MUTE键） |
| 舵机2.54mm直排针 | 1×3直针 间距2.54mm 板内侧焊接（LCSC C2883698） | 7 | 组 | 0.15 | 1.05 | 立创商城整排裁切（1:GND 2:5V 3:PWM） |
| 无源压电蜂鸣器（可选） | Ø9×4.5mm P5.0mm 对齐前面板66孔声学栅（LCSC C94599） | 1 | 只 | 1.20 | 1.20 | 立创商城零售（静音/夜间自动关闭） |
| USB-C 5V/3A电源套装 | 5V/2A-3A电源适配器+USB-C数据供电线 | 1 | 套 | 18.00 | 18.00 | 淘宝/京东成品套装（自备手机充电头可省） |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 58 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 25 个嵌入式固件源码与测试文件
- `software/` — 19 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 5 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/model.glb`](hardware/3d-models/model.glb)
- [`hardware/3d-models/model.3mf`](hardware/3d-models/model.3mf)
- [`hardware/3d-models/PCB_reference_mm.dxf`](hardware/3d-models/PCB_reference_mm.dxf)
- [`hardware/3d-models/stl/A01_Sleeve.stl`](hardware/3d-models/stl/A01_Sleeve.stl)
- [`hardware/3d-models/stl/A02_Fascia.stl`](hardware/3d-models/stl/A02_Fascia.stl)
- [`hardware/3d-models/stl/A03_Service_lid.stl`](hardware/3d-models/stl/A03_Service_lid.stl)
- [`hardware/3d-models/stl/A04_Light_trap.stl`](hardware/3d-models/stl/A04_Light_trap.stl)
- [`hardware/3d-models/stl/A05_Servo_comb.stl`](hardware/3d-models/stl/A05_Servo_comb.stl)
- [`hardware/3d-models/stl/B01_Rotor_DIT.stl`](hardware/3d-models/stl/B01_Rotor_DIT.stl)
- [`hardware/3d-models/stl/B02_Rotor_DIT.stl`](hardware/3d-models/stl/B02_Rotor_DIT.stl)
- [`hardware/3d-models/stl/B03_Rotor_DAH.stl`](hardware/3d-models/stl/B03_Rotor_DAH.stl)
- [`hardware/3d-models/stl/B04_Rotor_DIT.stl`](hardware/3d-models/stl/B04_Rotor_DIT.stl)
- [`hardware/3d-models/stl/B05_Rotor_DAH.stl`](hardware/3d-models/stl/B05_Rotor_DAH.stl)
- [`hardware/3d-models/stl/B06_Rotor_DAH.stl`](hardware/3d-models/stl/B06_Rotor_DAH.stl)
- [`hardware/3d-models/stl/B07_Rotor_DIT.stl`](hardware/3d-models/stl/B07_Rotor_DIT.stl)
- [`hardware/pcb/kicad/morsedot.kicad_pcb`](hardware/pcb/kicad/morsedot.kicad_pcb)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![contact.jpg](docs/images/contact.jpg)
![exploded.jpg](docs/images/exploded.jpg)
![hero.jpg](docs/images/hero.jpg)
![qa_sheet.png](docs/images/qa_sheet.png)
![service.jpg](docs/images/service.jpg)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
