# #81 开源彩屏图标直播快捷键控台（StreamKey LCD） / StreamKey LCD: 6-Key Color IPS Icon Macro Stream Deck

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![StreamKey LCD: 6-Key Color IPS Icon Macro Stream Deck](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/scenes/scene_01_creator_desk_setup.png" alt="双屏创作与直播桌面场景" width="420" /><br/><code>场景预览</code> <sub>双屏创作与直播桌面场景</sub> | <img src="docs/scenes/scene_02_closeup_lcd_keys.png" alt="35° 仰角六枚发光 PMMA 导光键特写" width="420" /><br/><code>场景预览</code> <sub>35° 仰角六枚发光 PMMA 导光键特写</sub> |
| <img src="docs/scenes/scene_03_minimal_studio_hero.png" alt="极简石材桌面棚拍主视觉" width="420" /><br/><code>场景预览</code> <sub>极简石材桌面棚拍主视觉</sub> | <img src="docs/images/thumb.jpg" alt="3D 成品外观主预览图" width="420" /><br/><code>外观主图</code> <sub>3D 成品外观主预览图</sub> |


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/streamkey_lcd__3d_top.png" alt="PCB 3D PCBA 正面渲染（114×74mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（114×74mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/streamkey_lcd__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（114×74mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（114×74mm · 2层）</sub> |
| <img src="docs/images/pcb_layout_preview.png" alt="PCB 2D 正面 / 布局图（Pcb Layout Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Layout Preview）</sub> | <img src="hardware/pcb/fabrication/pcb_preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Preview）</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/assembly/assembly_00_exploded_master.png" alt="00 总装爆炸图与 12 组光学/机身索引（方案 A 整屏电容）" width="420" /><br/><code>爆炸图</code> <sub>00 总装爆炸图与 12 组光学/机身索引（方案 A 整屏电容）</sub> | <img src="docs/assembly/assembly_step_01_inserts_frame.png" alt="01 空壳清理与 8 枚 M2.5×3 铜嵌件热熔（严禁代换 M3）" width="420" /><br/><code>Step 01</code> <sub>01 空壳清理与 8 枚 M2.5×3 铜嵌件热熔（严禁代换 M3）</sub> |
| <img src="docs/assembly/assembly_step_02_keys_lcd.png" alt="02 3.5&quot; 整屏 IPS、0.30 OCA 贴合与 K1–K6 固定 PMMA 盖" width="420" /><br/><code>Step 02</code> <sub>02 3.5&quot; 整屏 IPS、0.30 OCA 贴合与 K1–K6 固定 PMMA 盖</sub> | <img src="docs/assembly/assembly_step_03_pcb_fpc.png" alt="03 钢配重绝缘、主板锁附与 J1–J7 排线插接" width="420" /><br/><code>Step 03</code> <sub>03 钢配重绝缘、主板锁附与 J1–J7 排线插接</sub> |
| <img src="docs/assembly/assembly_step_04_rear_stand.png" alt="04 竖直合壳、底钉对角锁紧与 Ø12 硅胶脚垫" width="420" /><br/><code>Step 04</code> <sub>04 竖直合壳、底钉对角锁紧与 Ø12 硅胶脚垫</sub> | <img src="docs/assembly/assembly_step_05_qc_sheet.png" alt="05 三向正交尺寸（132×92×48 mm · 40°）与 H0–H6 产测门禁" width="420" /><br/><code>Step 05</code> <sub>05 三向正交尺寸（132×92×48 mm · 40°）与 H0–H6 产测门禁</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="docs/images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：直播、剪辑、编程与桌面自动化场景中，创作者需要在不切出主窗口的前提下，一眼辨认当前场景并盲操翻页。
- **English**：ESP32-S3-WROOM-1-N16R8 Hardware: 16 MB Flash + 8 MB Octal PSRAM for multi-page RGB565 icon caching, native USB-OTG FS (HID + CDC/WebUSB), 18-pin 0.5 mm FPC for a 3.5" 480×320 SPI IPS display (Option A) plus a 14-pin 6-CS expansion bus for six 0.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥145 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| M01 暖白 PLA | 上壳含支撑和调试余量 | 85 | g | 0.07 | 5.95 | 国内普通 PLA 每千克约 70 元按用量折算 |
| M02 深蓝灰 PLA | 可拆托盘与遮光框含损耗 | 60 | g | 0.07 | 4.20 | 淘宝同类卷料散买估算 |
| M03 橙色 PLA | 两枚翻页盖含试打 | 3 | g | 0.08 | 0.24 | 按余料用量折算 |
| M04 透明 PMMA 光导 | 21.5×21.5×4.95 R3.25 四边抛光 | 6 | 片 | 4.50 | 27.00 | 淘宝亚克力小件定制估算 以 结构设计 DXF/STEP 为准 |
| M05 背胶硅胶脚 | 直径12×1.6 含背胶 | 4 | 枚 | 0.35 | 1.40 | 1688 机箱防滑脚散买折算 |
| M06 钢配重 | 80×38×2 R1 低碳钢去毛刺 | 1 | 片 | 6.00 | 6.00 | 五金激光下料散件估算 |
| M07 黄铜热熔螺母 | M2.5 外径3.6 长3 贯通短款 | 8 | 个 | 0.30 | 2.40 | 淘宝滚花嵌件 板柱4个和壳柱4个 |
| M08 板螺钉 | M2.5×4 低圆头 头径不超过4.8 头高不超过1.6 | 4 | 颗 | 0.12 | 0.48 | 不锈钢散件折算 |
| M09 合壳螺钉 | M2.5×6 低圆头 头径不超过5.2 头高不超过1.6 | 4 | 颗 | 0.12 | 0.48 | 不锈钢散件折算 |
| M10 固定及绝缘材料 | 0.15双面胶固定钢片 PET上覆膜不超过0.10 0.18面框胶 | 1 | 套 | 3.00 | 3.00 | 绝缘胶带与双面胶分摊 |
| M11 贴合材料 | 0.30光学透明胶与同厚周边黑色胶框 | 1 | 套 | 5.00 | 5.00 | 光学胶片和遮光胶裁切折算 |
| E01 主控 PCB 制板 | 114×74×1.2mm 2层FR4 沉金/有铅喷锡(硬件与固件 Gerber) | 1 | 块 | 8.00 | 8.00 | 嘉立创 5 片起打单板均摊(含孔距106×66与禁布丝印) |
| E02 ESP32-S3-WROOM-1-N16R8 | 16MB Flash + 8MB Octal PSRAM 原生USB-OTG(LCSC C2913202) | 1 | 颗 | 21.50 | 21.50 | 立创商城/淘宝现货散买参考价 |
| E03 USB-C 16-pin 母座 | TYPE-C-31-M-12 顶贴中心高2.0mm(LCSC C2765186) | 1 | 只 | 1.20 | 1.20 | 立创商城散买 严丝合缝对齐后壁+Y开孔 |
| E04 USBLC6-2SC6 ESD 保护 | SOT-23-6 USB2.0 低容值TVS阵列(LCSC C7519) | 1 | 颗 | 0.65 | 0.65 | 立创商城散买 保护D+/D-/VBUS |
| E05 电源与背光保护套组 | ME6211C33M5G LDO + 500mA PPTC + SS34 + AO3400A MOSFET | 1 | 套 | 2.40 | 2.40 | 立创商城散买(C82942/C70067/C8678/C20917) |
| E06 1N4148W 防鬼键二极管 | SOD-123 2×3 按键矩阵防鬼键 D2-D7(LCSC C81598) | 6 | 颗 | 0.08 | 0.48 | 立创商城散买 支持全键无冲矩阵 |
| E07 贴片阻容与按键指示套组 | 0603/0805 阻容19颗 + BOOT/RST轻触键2颗 + 绿/琥珀LED2颗 | 1 | 套 | 3.80 | 3.80 | 立创商城基础库散买合集(R1-R12/C1-C7/SW1-2/LED1-2) |
| E08 FPC 与排线连接器套组 | 18P/14P/6P 0.5mm FPC座 + 12P/4P JST-GH 含匹配软排线 | 1 | 套 | 6.50 | 6.50 | 立创/淘宝散买(J2-J7 兼容整屏与分屏总线) |
| E09 翻页薄膜电极与导线 | 绝缘铜箔电容翻页电极(贴前沿内面 X=±24 Y=-36)+4P排线 | 2 | 片 | 1.10 | 2.20 | 淘宝铜箔胶带与预焊端子线估算 |
| A01 整屏方案(推荐) | 3.5英寸 480×320 SPI IPS 裸屏(ST7796S/ILI9488 含背光) | 1 | 片 | 42.00 | 42.00 | 淘宝裸屏散买 需核实有效区>=72×46.8mm 与B01二选一 |
| B01 分屏方案(可选) | 0.85英寸 128×128 GC9107 SPI 裸屏(6路独立片选) | 6 | 片 | 15.00 | 90.00 | 淘宝小尺寸彩屏散买 接主板J3总线 与A01二选一 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 85 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 17 个嵌入式固件源码与测试文件
- `software/` — 15 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/variants/reference/cad_raw.glb`](hardware/3d-models/variants/reference/cad_raw.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/plates/01_ivory.3mf`](hardware/3d-models/plates/01_ivory.3mf)
- [`hardware/3d-models/plates/02_ink.3mf`](hardware/3d-models/plates/02_ink.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/parts/bezel.step`](hardware/3d-models/parts/bezel.step)
- [`hardware/3d-models/parts/foot_1.step`](hardware/3d-models/parts/foot_1.step)
- [`hardware/pcb/fabrication/gerber_streamkey_lcd.zip`](hardware/pcb/fabrication/gerber_streamkey_lcd.zip)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![exploded.jpg](docs/images/exploded.jpg)
![exploded.jpg](docs/images/exploded.jpg)
![pcb_layout_preview.png](docs/images/pcb_layout_preview.png)
![pcb_layout_preview.png](docs/images/pcb_layout_preview.png)
![sheet.png](docs/images/sheet.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
