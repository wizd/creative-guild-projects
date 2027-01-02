# #58 毫米波无接触助眠呼吸台灯（SleepHalo） / SleepHalo: Contactless mmWave Sleep & Circadian Bedside Lamp

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![SleepHalo: Contactless mmWave Sleep & Circadian Bedside Lamp](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/amber.jpg" alt="3D 模型与成品视图（Amber）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Amber）</sub> | <img src="docs/images/sunrise.jpg" alt="3D 模型与成品视图（Sunrise）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Sunrise）</sub> |


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/sleephalo_led_ring__3d_top.png" alt="PCB 3D PCBA 正面渲染（sleephalo_led_ring · 96×96mm · 1层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（sleephalo_led_ring · 96×96mm · 1层）</sub> | <img src="hardware/pcb/renders_3d/sleephalo_led_ring__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（sleephalo_led_ring · 96×96mm · 1层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（sleephalo_led_ring · 96×96mm · 1层）</sub> |
| <img src="hardware/pcb/renders_3d/sleephalo_main__3d_top.png" alt="PCB 3D PCBA 正面渲染（sleephalo_main · 115×115mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（sleephalo_main · 115×115mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/sleephalo_main__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（sleephalo_main · 115×115mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（sleephalo_main · 115×115mm · 2层）</sub> |
| <img src="hardware/pcb/kicad/led_ring/reports/board_preview.svg" alt="PCB 2D 正面 / 布局图（Board Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Board Preview）</sub> | <img src="hardware/pcb/kicad/mainboard/reports/board_preview.svg" alt="PCB 2D 正面 / 布局图（Board Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Board Preview）</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/assembly.png" alt="装配指引图（Assembly）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly）</sub> | <img src="docs/images/qa_sheet.png" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 02</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="docs/images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：SleepHalo 毫米波无接触助眠呼吸台灯：无摄像头纯本地隐私架构，融合柔光散射 3D 壳体、双板 KiCad 硬件、24 GHz 毫米波存在/呼吸感知与昼夜节律无频闪调光固件，配套局域网低蓝光睡眠趋势 Web 看板。
- **English**：SleepHalo contactless mmWave sleep and circadian bedside lamp combining a diffused 3D-printed luminaire, dual-board KiCad PCB, camera-free 24 GHz mmWave presence/breathing sensing, flicker-free circadian dimming firmware, and local low-blue-light web dashboard.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥197 |
| 当前状态 / Status | 完整交付 (Blender 柔光呼吸台灯壳体 + 双板 KiCad PCB + 24GHz 毫米波隐私固件 + 本地低蓝光 Web 看板) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| P01 P02 P04 P06 外壳用料 | 无填充浅色 PETG 1.75 mm 含试打余量 (透波面禁碳纤/金属粉) | 0.18 | kg | 68.00 | 12.24 | 淘宝耗材按卷折算 Phase 1 外壳件 |
| P03 承灯环用料 | 耐热级 PETG 1.75 mm 需核实热变形温度 | 0.04 | kg | 85.00 | 3.40 | 淘宝耗材按卷折算 Phase 1 结构件 |
| P05 柔光罩用料 | 乳白半透 PLA 1.75 mm 含透光试片 | 0.10 | kg | 75.00 | 7.50 | 淘宝耗材按卷折算 Phase 1 柔光罩 |
| H01 防滑环 | 背胶硅胶 外径110 内径94 总厚1 mm | 1 | 件 | 2.80 | 2.80 | 1688 模切胶垫小样估价 |
| H02 钢配重 | 低碳钢圆片 Ø82×4 mm 去毛刺防锈 | 1 | 件 | 9.00 | 9.00 | 淘宝激光切割散件估价 |
| 绝缘隔片 | 阻燃 PET 绝缘片 Ø82×0.25 mm 覆于钢片与主板之间 | 1 | 片 | 0.80 | 0.80 | 电子材料店裁片 |
| 固定与绝缘辅料 | 电子级中性 RTV 硅胶与背胶 约 6 g (避开雷达透波区) | 1 | 份 | 3.50 | 3.50 | 淘宝按用量分摊 |
| H11 散热环 | 铝环 外径98 内径68 厚3 mm 去毛刺 | 1 | 件 | 16.00 | 16.00 | 淘宝铝板激光切割散件 |
| 导热界面 | 薄型绝缘导热双面胶 环切 外径96 内径70 mm | 1 | 片 | 2.50 | 2.50 | 淘宝导热材料 |
| H14 顶部电极 | 单面背胶铜箔 外径46 内径34 总厚约0.1 mm (贴于P06内侧) | 1 | 片 | 1.50 | 1.50 | 淘宝铜箔裁切 |
| H03 主控 PCB 裸板 | Ø115×1.6 mm 双层 FR4 绿油喷锡 底面0器件 (sleephalo_main) | 1 | 片 | 12.00 | 12.00 | 嘉立创 5 片打样按片分摊 含 Gerber |
| U1 主控模组 | ESP32-C3-MINI-1-N4 4MB Flash RISC-V Wi-Fi/BLE (LCSC C2838502) | 1 | 颗 | 12.80 | 12.80 | 立创商城散件 本地边缘解析无云端 |
| U2 降压稳压电路 | SY8089AAAC 5.5V/2A 同步降压3.3V (C78989) + L1 2.2uH 电感 (C167220) | 1 | 组 | 2.20 | 2.20 | 立创商城散件 >92% 效率 |
| U3-U7 恒流 PWM 驱动 | CN5711 线性恒流 LED 驱动 SOP-8-EP (LCSC C181414) 25kHz 无频闪零EMI | 5 | 颗 | 1.40 | 7.00 | 立创商城散件 5通道独立恒流 |
| U8 电容触摸前端 | TTP223-BA6 单键电容触摸 SOT-23-6 (LCSC C80757) + 22pF 调谐电容 | 1 | 组 | 0.80 | 0.80 | 立创商城散件 适配2mm顶盖 |
| 电源与雷达滤波保护 | USBLC6-2SC6 TVS (C7519) + AO3401A (C15127) + 2.5A PTC (C70091) + 600R磁珠 | 1 | 组 | 3.20 | 3.20 | 立创商城散件 输入防反接与雷达EMI隔离 |
| RT1 RT2 过温保护 NTC | 10kΩ B3950 0603 热敏电阻 (LCSC C13564) 主板与灯环双点测温 | 2 | 颗 | 0.30 | 0.60 | 立创商城散件 55°C降流/65°C断电保护 |
| 板载连接器与按键 | JST-XH 4P/6P + GH1.25 5P/2P×2 + 调试 USB-C + BOOT/RST 微动开关 | 1 | 组 | 5.80 | 5.80 | 立创商城/淘宝散件 匹配 JLC_BOM |
| 贴片阻容无源件包 | 5.1k CC下拉 + Iset 精密电阻 + 100R匹配 + 47uF/22uF/10uF/1uF/100nF 共30颗 | 1 | 套 | 4.50 | 4.50 | 立创商城基础库贴片料按单板分摊 |
| H12 环形铝基板 MCPCB | Ø96/Ø70×1.5 mm 单层导热铝基板 (sleephalo_led_ring) | 1 | 片 | 16.00 | 16.00 | 嘉立创铝基板小批打样分摊 含 Gerber |
| H13 发光器件 | 5050 6-pin RGBWW 灯珠 24位 (12×1800K琥珀+12×4000K暖白+RGB环 LCSC C2890364) | 24 | 颗 | 0.85 | 20.40 | 1688/立创商城散买 Ø84mm节圆15°均布 |
| H08 存在感应模块 (基准) | HLK-LD2410B 24GHz 毫米波雷达 无直排针版 UART 256000bps | 1 | 块 | 18.00 | 18.00 | 淘宝海凌科散买 基准在床/微动方案 |
| H04-H07 带线 USB-C 母座 | 面板安装带线 USB-C 母座与绝缘垫座 (中心高20mm 适配13×7mm后开孔) | 1 | 套 | 5.50 | 5.50 | 淘宝面板母座 接主板 J1 |
| 连接线束与辅料 | GH1.25/JST-XH 硅胶端子线 + 顶部触摸屏蔽引线 + 热缩管 | 1 | 套 | 4.00 | 4.00 | 淘宝电子辅料 |
| 外部供电电源 | 合规隔离式 5V 2A USB-C 电源适配器与供电线 | 1 | 套 | 25.00 | 25.00 | 品牌零售预算 整机热限流≤7W |
| 备选呼吸雷达 (互斥替换H08) | MR60BHA1 60GHz 呼吸/存在评估模组 (默认数量0 不可与H08叠装) | 0 | 块 | 129.00 | 0.00 | 淘宝/专业渠道估价 替换后总价约308.04元 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 66 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 21 个嵌入式固件源码与测试文件
- `software/` — 20 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 4 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/model.glb`](hardware/3d-models/model.glb)
- [`hardware/3d-models/model.3mf`](hardware/3d-models/model.3mf)
- [`hardware/3d-models/plates_256/A_body_PETG.3mf`](hardware/3d-models/plates_256/A_body_PETG.3mf)
- [`hardware/3d-models/plates_256/B_carrier_heat_PETG.3mf`](hardware/3d-models/plates_256/B_carrier_heat_PETG.3mf)
- [`hardware/3d-models/plates_256/C_diffuser_PLA.3mf`](hardware/3d-models/plates_256/C_diffuser_PLA.3mf)
- [`hardware/3d-models/stl/P01_Keel.stl`](hardware/3d-models/stl/P01_Keel.stl)
- [`hardware/3d-models/stl/P02_Veil.stl`](hardware/3d-models/stl/P02_Veil.stl)
- [`hardware/3d-models/stl/P03_Halo.stl`](hardware/3d-models/stl/P03_Halo.stl)
- [`hardware/3d-models/stl/P04_Cradle.stl`](hardware/3d-models/stl/P04_Cradle.stl)
- [`hardware/3d-models/stl/P05_Silk.stl`](hardware/3d-models/stl/P05_Silk.stl)
- [`hardware/3d-models/stl/P06_Luna.stl`](hardware/3d-models/stl/P06_Luna.stl)
- [`hardware/pcb/kicad/led_ring/sleephalo_led_ring.kicad_pcb`](hardware/pcb/kicad/led_ring/sleephalo_led_ring.kicad_pcb)
- [`hardware/pcb/kicad/mainboard/sleephalo_main.kicad_pcb`](hardware/pcb/kicad/mainboard/sleephalo_main.kicad_pcb)
- [`hardware/pcb/kicad/led_ring/sleephalo_led_ring.kicad_sch`](hardware/pcb/kicad/led_ring/sleephalo_led_ring.kicad_sch)
- [`hardware/pcb/kicad/mainboard/sleephalo_main.kicad_sch`](hardware/pcb/kicad/mainboard/sleephalo_main.kicad_sch)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![amber.jpg](docs/images/amber.jpg)
![assembly.png](docs/images/assembly.png)
![qa_sheet.png](docs/images/qa_sheet.png)
![sunrise.jpg](docs/images/sunrise.jpg)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
