# #61 语音生成 6 色水墨艺术画框（VoiceCanvas） / VoiceCanvas: Voice-to-Art 6-Color E-Paper Smart Wall Canvas

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![VoiceCanvas: Voice-to-Art 6-Color E-Paper Smart Wall Canvas](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/interior.jpg" alt="内部结构透视与开盖视图" width="420" /><br/><code>内部结构</code> <sub>内部结构透视与开盖视图</sub> | <img src="docs/images/easel.png" alt="3D 模型与成品视图（Easel）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Easel）</sub> |
| <img src="docs/images/evening-ferry.jpg" alt="3D 模型与成品视图（Evening Ferry）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Evening Ferry）</sub> | <img src="docs/images/six-ink.png" alt="3D 模型与成品视图（Six Ink）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Six Ink）</sub> |


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/voicecanvas_main__3d_top.png" alt="PCB 3D PCBA 正面渲染（voicecanvas_main · 85×60mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（voicecanvas_main · 85×60mm · 4层）</sub> | <img src="hardware/pcb/renders_3d/voicecanvas_main__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（voicecanvas_main · 85×60mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（voicecanvas_main · 85×60mm · 4层）</sub> |
| <img src="hardware/pcb/renders_3d/voicecanvas_mic_subboard__3d_top.png" alt="PCB 3D PCBA 正面渲染（voicecanvas_mic_subboard · 14×5.2mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（voicecanvas_mic_subboard · 14×5.2mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/voicecanvas_mic_subboard__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（voicecanvas_mic_subboard · 14×5.2mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（voicecanvas_mic_subboard · 14×5.2mm · 2层）</sub> |


### 组装与结构图解

![多视角与结构工程表（Sheet）](docs/images/sheet.png)

*多视角与结构工程表（Sheet）*


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="docs/images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：VoiceCanvas 语音生成 6 色电子纸艺术画框：按下机身 PTT 语音键说出灵感，通过自托管服务端转写、生图并执行 Spectra 6 色误差扩散抖动，无线推送至超低功耗彩色电子纸画框长期零耗电展示，含画廊壳体、PCB、固件与完整后端。
- **English**：VoiceCanvas voice-to-art 6-color e-paper smart wall frame: press the frame's PTT button to speak a prompt, then a self-hosted server generates and 6-color dithers artwork for zero-power gallery display; includes 3D frame, ESP32-S3 PCB, firmware, and server.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 联网服务 / Online Service (`online-service`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥547 |
| 当前状态 / Status | 完整交付 (CadQuery 6色水墨画廊框体 + ESP32-S3/I2S 麦克风 KiCad PCB + 固件 + 自托管语音生图抖动服务) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 胡桃色哑光PLA | 1.75mm 前框与折脚键帽含余量(Phase1) | 70 | g | 0.07 | 4.90 | 淘宝国产哑光卷料按70元每公斤分摊 |
| 暖白PLA | 1.75mm 45度斜面卡纸含余量(Phase1) | 43 | g | 0.06 | 2.58 | 淘宝国产卷料分摊 |
| 石墨灰PLA | 1.75mm 后盖内衬开关座含余量(Phase1) | 145 | g | 0.06 | 8.70 | 淘宝国产卷料分摊 |
| 合壳自攻钉 | M2.5×8 塑料用低头 头径≤5 高≤1.4 | 8 | pcs | 0.25 | 2.00 | 淘宝紧固件散买折算 |
| 主板自攻钉 | M2.5×5 塑料用低头 | 4 | pcs | 0.20 | 0.80 | 淘宝紧固件散买折算 |
| 支架转轴 | 不锈钢光轴 Ø2×26 两端去毛刺 | 1 | pcs | 1.50 | 1.50 | 淘宝销轴或圆棒截切 |
| 磁铁 | 轴向充磁钕铁硼 N35 Ø6×1 | 2 | pcs | 0.55 | 1.10 | 1688小包折算 |
| 屏边胶膜 | 0.2mm绝缘双面胶 3mm宽 2m分切 | 1 | set | 3.00 | 3.00 | 淘宝胶材 屏边与卡纸用 |
| 结构胶 | 双组分环氧 胶线垫片0.2mm | 1 | set | 3.50 | 3.50 | 淘宝小支装用量分摊 固定桥与磁体 |
| 防尘与绝缘辅料 | 声学透气网 闭孔泡棉 PET绝缘膜 电芯可拉胶 | 1 | set | 5.00 | 5.00 | 淘宝电子辅料小包分摊 |
| 墙面固定件 | Ø3.5杆 Ø7×2.5盘头螺钉 配墙体锚栓及防转贴 | 1 | set | 2.50 | 2.50 | 淘宝五金 按墙材选锚栓 |
| PTT轻触开关 | 6×6×5mm 常开瞬时型 柱高1.5 行程0.2~0.3 | 1 | pcs | 0.65 | 0.65 | 嘉立创商城或淘宝 装入SwitchSeat |
| 7.3英寸6色电子墨水屏 | 800×480 Spectra 6薄屏 170.2×111.2×2.2 24P FPC裸屏 | 1 | pcs | 398.00 | 398.00 | 淘宝微雪同尺寸级裸屏 采购前用fit-A4.pdf核对料号 |
| 保护锂电池 | 1S 3.7V 3000mAh 605080级 带保护板 成品≤52×82×6 | 1 | pcs | 36.00 | 36.00 | 淘宝电池商 配JST-GH 2P 1.25mm端子 |
| 主控板四层PCB空板 | 85×60×1.6mm FR4 4层沉金/喷锡(voicecanvas_main) | 1 | pcs | 14.00 | 14.00 | 嘉立创4层板5片打样分摊(约70元/5片) |
| 麦克风双层子板空板 | 14×5.2×1.0mm FR4 2层(voicecanvas_mic_subboard) | 1 | pcs | 4.00 | 4.00 | 嘉立创2层板5片打样分摊 |
| ESP32-S3主控模组 | ESP32-S3-WROOM-1-N16R8 16MB Flash 8MB PSRAM (U1) | 1 | pcs | 22.50 | 22.50 | 嘉立创商城 C2913202 |
| INMP441数字麦克风 | 底进声I2S MEMS麦克风 INMP441ACEZ-R7 (Mic U1) | 1 | pcs | 6.80 | 6.80 | 嘉立创商城 C110373 或淘宝成品模块 |
| 超低静态3.3V LDO | XC6220B331MR-G 1A Iq=8uA SOT-23-5 (U2) | 1 | pcs | 2.40 | 2.40 | 嘉立创商城 C86534 |
| 锂电充电管理IC | MCP73831T-2ACI/OT 500mA 1S LiPo SOT-23-5 (U3) | 1 | pcs | 2.20 | 2.20 | 嘉立创商城 C424093 |
| 超低功耗硬件RTC | PCF8563T I2C 0.25uA定时唤醒 SOIC-8 (U4) + 32.768kHz晶振(Y1) | 1 | set | 2.80 | 2.80 | 嘉立创商城 C7440 + C32346 |
| USB-C座与ESD防护 | TYPE-C-31-M-12 16P母座(J1) + USBLC6-2SC6 ESD(U5) | 1 | set | 2.10 | 2.10 | 嘉立创商城 C165948 + C7519 |
| 24P电子纸FPC座 | AFC01-S24FCA-00 0.5mm间距下接翻盖式 (J3) | 1 | pcs | 1.60 | 1.60 | 嘉立创商城 C2856800 |
| 电子纸升压驱动器件 | 10uH屏蔽电感NR3015(L1)+AO3400A(Q3)+SI2301×3(Q1/Q2/Q4)+MBR0530×4(D1-D4) | 1 | set | 6.50 | 6.50 | 嘉立创商城 C167220/C20917/C10487/C20549 |
| 板载阻容与微动套件 | 0603电阻×17 + 0603电容×23(含50V X7R) + 0603 LED + PTS810微动×2 | 1 | set | 5.20 | 5.20 | 嘉立创商城基础库+扩展库散买估算 |
| JST连接器与线束 | JST-GH 2P(电池) + JST-SH 6P×2(麦克风) + JST-SH 2P(PTT)及对插硅胶线 | 1 | set | 6.20 | 6.20 | 嘉立创商城 C160390/C160402/C160406 + 淘宝成品端子线 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 59 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 20 个嵌入式固件源码与测试文件
- `software/` — 30 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 5 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/gallery.glb`](hardware/3d-models/gallery.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/plates/01.3mf`](hardware/3d-models/plates/01.3mf)
- [`hardware/3d-models/plates/02.3mf`](hardware/3d-models/plates/02.3mf)
- [`hardware/3d-models/plates/03.3mf`](hardware/3d-models/plates/03.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/parts/Back.step`](hardware/3d-models/parts/Back.step)
- [`hardware/3d-models/parts/Bridge.step`](hardware/3d-models/parts/Bridge.step)
- [`hardware/3d-models/parts/Easel.step`](hardware/3d-models/parts/Easel.step)
- [`hardware/3d-models/parts/Gallery.step`](hardware/3d-models/parts/Gallery.step)
- [`hardware/3d-models/parts/Passepartout.step`](hardware/3d-models/parts/Passepartout.step)
- [`hardware/3d-models/parts/SwitchSeat.step`](hardware/3d-models/parts/SwitchSeat.step)
- [`hardware/3d-models/parts/Talk.step`](hardware/3d-models/parts/Talk.step)
- [`hardware/3d-models/fit-A4.pdf`](hardware/3d-models/fit-A4.pdf)
- [`hardware/3d-models/parts/Back.stl`](hardware/3d-models/parts/Back.stl)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![easel.png](docs/images/easel.png)
![evening-ferry.jpg](docs/images/evening-ferry.jpg)
![interior.jpg](docs/images/interior.jpg)
![sheet.png](docs/images/sheet.png)
![six-ink.png](docs/images/six-ink.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
