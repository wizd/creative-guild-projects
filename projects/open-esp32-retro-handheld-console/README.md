# #84 复古竖版开源掌上游戏机（PocketBit Retro） / PocketBit Retro: Open-Source Vertical Pocket Retro Handheld Console (ESP32-S3)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![PocketBit Retro: Open-Source Vertical Pocket Retro Handheld Console (ESP32-S3)](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/scenes/scene_01_desk_hero.png" alt="桌面创作与暖侧逆光主视觉（数字渲染预览）" width="420" /><br/><code>场景预览</code> <sub>桌面创作与暖侧逆光主视觉（数字渲染预览）</sub> | <img src="docs/scenes/scene_02_handheld_commute.png" alt="咖啡馆休憩随身尺度参考场景（无人物手持）" width="420" /><br/><code>场景预览</code> <sub>咖啡馆休憩随身尺度参考场景（无人物手持）</sub> |
| <img src="docs/scenes/scene_03_workbench_open_source.png" alt="开源硬件防静电工作台与主板示意并排场景" width="420" /><br/><code>场景预览</code> <sub>开源硬件防静电工作台与主板示意并排场景</sub> | <img src="docs/images/hero.jpg" alt="整机外观主视觉渲染" width="420" /><br/><code>主视图</code> <sub>整机外观主视觉渲染</sub> |


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/pocketbit_retro__3d_top.png" alt="PCB 3D PCBA 正面渲染（66×98mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（66×98mm · 4层）</sub> | <img src="hardware/pcb/renders_3d/pocketbit_retro__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（66×98mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（66×98mm · 4层）</sub> |
| <img src="docs/images/pcb_layout_preview.png" alt="PCB 2D 正面 / 布局图（Pcb Layout Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Layout Preview）</sub> | <img src="hardware/pcb/production/pcb_layout_preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Layout Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Layout Preview）</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/assembly/assembly_00_exploded_master.png" alt="00 总装爆炸图与 01–12 部件索引（HOLD 设计评审）" width="420" /><br/><code>爆炸图</code> <sub>00 总装爆炸图与 01–12 部件索引（HOLD 设计评审）</sub> | <img src="docs/assembly/assembly_step_01_front_screen_keys.png" alt="01 前壳清洁、2.8&quot; IPS 试放与全套按键定位" width="420" /><br/><code>Step 01</code> <sub>01 前壳清洁、2.8&quot; IPS 试放与全套按键定位</sub> |
| <img src="docs/assembly/assembly_step_02_pcb_fpc_speaker.png" alt="02 主板六孔预对位、18P ZIF 锁扣与声腔净空（HOLD）" width="420" /><br/><code>Step 02</code> <sub>02 主板六孔预对位、18P ZIF 锁扣与声腔净空（HOLD）</sub> | <img src="docs/assembly/assembly_step_03_battery_harness.png" alt="03 绝缘假芯试装、J_BAT 极性核对与仓口走线（HOLD）" width="420" /><br/><code>Step 03</code> <sub>03 绝缘假芯试装、J_BAT 极性核对与仓口走线（HOLD）</sub> |
| <img src="docs/assembly/assembly_step_04_rear_shell_shoulders.png" alt="04 肩键背视次序、顶边操作件与六点交叉紧固" width="420" /><br/><code>Step 04</code> <sub>04 肩键背视次序、顶边操作件与六点交叉紧固</sub> | <img src="docs/assembly/assembly_step_05_qc_sheet.png" alt="05 成品三视图（74×108×20 R8）与 H0–H6 产测门禁" width="420" /><br/><code>Step 05</code> <sub>05 成品三视图（74×108×20 R8）与 H0–H6 产测门禁</sub> |


### 软件与控制台界面

![2.8&quot; IPS 掌机像素画面预览（LastLight）](hardware/3d-models/src/LastLight.png)

*2.8&quot; IPS 掌机像素画面预览（LastLight）*
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：灵感来自亚马逊/沃尔玛热销的便携竖版复古掌机品类（如 Anbernic RG35XX、Miyoo Mini Plus）对「单手握持、误触肩键、易拆维修、开箱可玩」的痛点总结。本项目 100% 独立原创并采用 MIT 协议开源，不复刻任何第三方专有外观、商标或商业 ROM，完整打通 3D 机械壳体→ 4 层 ESP32-S3 主板→ 60fps C++ 固件与 CHIP-8/Super-CHIP 虚拟机 → 浏览器 1:1 仿真与 8×8 像素卡带工作室全栈闭环。
- **English**：mm Mechanical-Electrical Lock: The 4-layer 66.0 × 98.0 × 1.2 mm PCB (hardware/kicad/) is parametrically driven from mechanical/MECHANICAL_INTERFACE.json, aligning all 6× M2 NPTH holes (Ø2.30 mm), 15× SMD game tactile switches (D-Pad, 12°-angled ABXY, 14°-tilted SELECT/MENU/START, 4 rear shoulder triggers), power button, volume rotary encoder, USB-C, MicroSD, and 3.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★★★ (5/5) |
| 估算成本 / Est. Cost | ¥178 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| M01 前壳耗材 | 暖灰 PETG 含试打余量(结构设计 P1_Front.3mf) | 23 | g | 0.08 | 1.84 | 淘宝 80 元/kg 耗材分摊 |
| M02 后壳耗材 | 透明靛蓝韧性光敏树脂 含支撑损耗(结构设计 P2_Back.3mf) | 36 | g | 0.25 | 9.00 | 淘宝 250 元/kg 需全固化与表层处理 |
| M03 屏框耗材 | 深墨 PETG(结构设计 P3_Bezel.3mf) | 4 | g | 0.09 | 0.36 | 淘宝 耗材分摊 |
| M04 按键耗材 | 多色韧性树脂 含14枚独立键帽(结构设计 P4_Controls.3mf) | 18 | g | 0.24 | 4.32 | 淘宝 或改用 0.2mm 喷嘴 PETG |
| M05 壳体螺钉 | M2×12 低盘头塑料成形螺钉(外径≤4.0 高≤1.6) | 6 | pcs | 0.20 | 1.20 | 1688 五金包分摊 |
| M06 屏框背胶 | 0.12mm 黑色 PET 双面胶 | 1 | set | 1.50 | 1.50 | 淘宝 避开 58×44mm 可视区 |
| M07 电芯固定与绝缘 | 0.30mm 可移背胶 + 0.30mm 阻燃绝缘麦拉片 | 1 | set | 1.60 | 1.60 | 淘宝 贴覆电芯与主板背面之间 |
| M08 光学保护盖 | 透明 PMMA 阶梯盖片(59.7×45.7 / 57.38×43.38mm) | 1 | pcs | 12.00 | 12.00 | 淘宝 亚克力小件定制 |
| M09 表面图文 | 移印或水贴标识与哑光保护涂层 | 1 | set | 6.00 | 6.00 | 淘宝 可选外观件 |
| E01 4层主板PCB | 66×98×1.2mm 4层 FR4 ENIG沉金 6×M2 NPTH(pocketbit_retro_gerbers.zip) | 1 | pcs | 14.00 | 14.00 | 嘉立创 4层小批量打样单片折算 |
| E02 主控模组 U1 | ESP32-S3-WROOM-1-N16R8 16MB Flash + 8MB Octal PSRAM (LCSC C2913202) | 1 | pcs | 24.50 | 24.50 | 立创商城散买实价 |
| E03 2.8英寸IPS裸屏 | 2.8" 320×240 IPS SPI ILI9341/ST7789 18P 0.5mm FPC | 1 | pcs | 26.00 | 26.00 | 淘宝散买 匹配58×44mm净窗 |
| E04 1S保护锂电池包 | 3.7V 2000mAh软包(≤51.8×35.8×6mm含保护板/NTC/JST-PH) | 1 | pcs | 29.00 | 29.00 | 淘宝 严禁无保护板电芯 |
| E05 充放管理芯片 U2 | IP5306 ESOP-8 1S 2.1A充放+5V/2.4A升压PMIC (LCSC C181692) | 1 | pcs | 1.80 | 1.80 | 立创商城 |
| E06 3.3V同步降压 U3 | SY8089AAAC SOT-23-5 2A高效同步降压稳压 (LCSC C78989) | 1 | pcs | 0.90 | 0.90 | 立创商城 |
| E07 I2S扬声器功放 U4 | MAX98357AETE+T TQFN-16 3.2W D类单声道功放 (LCSC C910544) | 1 | pcs | 8.50 | 8.50 | 立创商城 |
| E08 I2S立体声耳机DAC U5 | PCM5100APWR TSSOP-20 无输出电容立体声耳机DAC (LCSC C110443) | 1 | pcs | 7.80 | 7.80 | 立创商城 |
| E09 16位按键I2C扩展 U7 | TCA9555PWR TSSOP-24 16位带中断IO扩展 (LCSC C181054) | 1 | pcs | 1.60 | 1.60 | 立创商城 |
| E10 USB-C接口与保护 | TYPE-C-31-M-12(C165948) + USBLC6-2SC6(C7519) + 2A PTC保险丝(C369161) | 1 | set | 2.60 | 2.60 | 立创商城 含5.1kΩ CC下拉与ESD |
| E11 3.5mm自动切换耳机座 | PJ-320A SMD带机械检测脚(C95562) + 2N7002静音MOS(C8545) | 1 | set | 1.80 | 1.80 | 立创商城 插入自动静音MAX98357A |
| E12 MicroSD自弹卡座 | TF-01A SMD Push-Push MicroSD卡槽 (LCSC C91145) | 1 | pcs | 1.50 | 1.50 | 立创商城 |
| E13 屏显FPC座与背光管 | AFC01-S18FCA-00 18P 0.5mm ZIF(C2856800) + AO3400A MOS(C20917) | 1 | set | 1.40 | 1.40 | 立创商城 |
| E14 电池座与喇叭座 | JST-PH-2P SMD卧贴(C160404) + MX1.25-2P SMD(C145956) | 1 | set | 1.20 | 1.20 | 立创商城 |
| E15 音量拨轮编码器 | EC10E 低型D轴正交旋转编码器 (LCSC C269173) | 1 | pcs | 4.50 | 4.50 | 立创商城/淘宝 匹配36齿D轴拨轮 |
| E16 轻触游戏与电源开关 | TS-1187A/TS-1185EC SMD微动(15游戏键+1电源侧按键 · C318884) | 16 | pcs | 0.45 | 7.20 | 立创商城 含正面11+背面4肩键+1电源 |
| E17 微型腔体喇叭与垫片 | 8Ω 1W 15×11×3mm腔体扬声器 + 密封泡棉 + 3mm十字键支点 | 1 | set | 5.30 | 5.30 | 淘宝 |
| E18 功率电感 | 1uH 4A(C167220) + 2.2uH 3A(C167221) SMD功率电感 | 2 | pcs | 0.85 | 1.70 | 立创商城 |
| E19 阻容LED贴片辅料 | 0402/0603/0805 1%电阻/MLCC电容/薄荷绿&琥珀色0603 LED(共38颗) | 1 | set | 4.50 | 4.50 | 立创商城散料打包 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 77 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 24 个嵌入式固件源码与测试文件
- `software/` — 21 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/model.glb`](hardware/3d-models/model.glb)
- [`hardware/3d-models/print/P1_Front.3mf`](hardware/3d-models/print/P1_Front.3mf)
- [`hardware/3d-models/print/P2_Back.3mf`](hardware/3d-models/print/P2_Back.3mf)
- [`hardware/3d-models/print/P3_Bezel.3mf`](hardware/3d-models/print/P3_Bezel.3mf)
- [`hardware/pcb/production/pocketbit_retro_gerbers.zip`](hardware/pcb/production/pocketbit_retro_gerbers.zip)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![hero.jpg](docs/images/hero.jpg)
![hero.jpg](docs/images/hero.jpg)
![pcb_layout_preview.png](docs/images/pcb_layout_preview.png)
![pcb_layout_preview.png](docs/images/pcb_layout_preview.png)
![qa_sheet.jpg](docs/images/qa_sheet.jpg)
![qa_sheet.jpg](docs/images/qa_sheet.jpg)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
