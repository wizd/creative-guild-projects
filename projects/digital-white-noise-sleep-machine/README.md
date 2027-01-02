# #70 无循环数字白噪音与风扇助眠仪（SoundCalm Mini） / SoundCalm Mini: Non-Looping Procedural White/Pink/Brown Noise Sleep Machine

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![SoundCalm Mini: Non-Looping Procedural White/Pink/Brown Noise Sleep Machine](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/soundcalm_mini__3d_top.png" alt="PCB 3D PCBA 正面渲染（88×88mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（88×88mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/soundcalm_mini__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（88×88mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（88×88mm · 2层）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/studio-desktop.png" alt="软件与控制台界面（Studio Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Studio Desktop）</sub> | <img src="docs/images/studio-mobile.png" alt="移动端界面预览（Studio Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Studio Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：市面上大量廉价助眠白噪音机依赖 10–30 秒短音频循环（MP3/WAV Loop），安静夜里极易听出“循环接缝”让人更加清醒；刺眼的蓝白光 LED 与粗糙按键也会破坏褪黑素分泌。 受桌面级无循环助眠白噪音品类痛点启发（借鉴 Amazon 热销品类方向如 LectroFan Classic 与 Yogasleep 机械风声的使用场景，100% 独立原创设计，不含任何第三方商标、Logo 或受版权保护的专有外观），我们打造了这款完全开源（MIT）的 SoundCalm Mini：
- **English**：SoundCalm Mini: Non-Looping Procedural White/Pink/Brown Noise Sleep Machine: 100% original MIT open-source maker project inspired by Amazon Best-Seller LectroFan Classic & Yogasleep Dohm portable white noise machines, complete with interactive 3D models, engineering source files, standardized BOM, and step-by-step build guide.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥65 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| RP2040 微控制器 | QFN-56 双核 Cortex-M0+ 133MHz (C2040) | 1 | 颗 | 5.20 | 5.20 | 嘉立创商城 / 立创商城 |
| W25Q16JVSSIQ SPI Flash | 16Mbit (2MB) SOP-8 3.3V (C179173) | 1 | 颗 | 1.35 | 1.35 | 嘉立创商城基础库 |
| 12MHz 无源晶振 | SMD 3225 ±10ppm 12pF (C9002) | 1 | 颗 | 0.45 | 0.45 | 嘉立创商城基础库 |
| MAX98357AETE+T I2S功放 | 3.2W D类单声道无滤波功放 TQFN-16 (C910544) | 1 | 颗 | 5.80 | 5.80 | 立创商城 / 淘宝散片 |
| AMS1117-3.3 稳压芯片 | SOT-223 3.3V 1A LDO (C6186) | 1 | 颗 | 0.35 | 0.35 | 嘉立创商城基础库 |
| TP4056 锂电充电IC | SOP-8 1A线性充电带热保护 (C16581) | 1 | 颗 | 0.55 | 0.55 | 嘉立创商城基础库 |
| DW01A+FS8205A 锂电保护套片 | SOT-23-6 + TSSOP-8 过充过放保护 | 1 | 套 | 0.65 | 0.65 | 嘉立创商城 / 淘宝 |
| AO3401A P沟道MOSFET | SOT-23 -30V -4A 电源路径切换 (C15127) | 1 | 颗 | 0.28 | 0.28 | 嘉立创商城基础库 |
| USBLC6-2SC6 ESD保护芯片 | SOT-23-6 USB高速静电防护 (C7519) | 1 | 颗 | 0.42 | 0.42 | 嘉立创商城基础库 |
| USB-C 16Pin 母座 | 贴片沉板 16P Type-C 供电口 (C2765186) | 1 | 个 | 0.85 | 0.85 | 嘉立创商城 |
| PJ-320A 3.5mm 耳机母座 | 卧式贴片 5脚带插入检测开关 (C95562) | 1 | 个 | 0.75 | 0.75 | 立创商城 / 淘宝 |
| EC11E 阻尼旋转编码器 | 20定位点带按键 15mm D形轴无咔哒静音阻尼 | 1 | 个 | 4.20 | 4.20 | 淘宝 Alps/国产高阻尼款 |
| 静音轻触按键开关 | 6×6×5mm 硅胶静音低噪按键 (电源/模式/定时/童锁) | 4 | 颗 | 0.45 | 1.80 | 淘宝 / 立创商城 |
| 超暗琥珀色贴片LED | 0603 595nm 暖琥珀色微光指示灯 (C72038) | 4 | 颗 | 0.08 | 0.32 | 嘉立创商城基础库 |
| 0603/0805 贴片阻容与自恢复保险丝包 | 5.1kΩ CC电阻/4.7kΩ限流/100nF去耦/10uF储能/500mA PTC等 | 1 | 套 | 2.60 | 2.60 | 嘉立创商城基础库 |
| 3W 4Ω 全频内磁喇叭 | Ø50mm 橡皮边长冲程全频声学单元 (带PH2.0端子线) | 1 | 只 | 9.50 | 9.50 | 1688 / 淘宝电声店 |
| 3.7V 2000mAh 聚合物锂电池 | 605060带保护板与PH2.0端子 (实测续航≥16h) | 1 | 块 | 14.80 | 14.80 | 淘宝 / 1688 认证电芯 |
| Ø88mm 圆形 2层 FR-4 PCB | 1.6mm 沉金/有铅喷锡 哑光黑阻焊 (按5片均摊单片) | 1 | 片 | 4.00 | 4.00 | 嘉立创 PCB 打样 |
| 3D打印声学外壳三件套 | 哑光暖灰PLA/PETG (织物感上壳+倒相腔底座+旋钮帽 ~95g耗材) | 1 | 套 | 8.50 | 8.50 | 自打印耗材或三维猴/嘉立创3D |
| M2.5×6mm 不锈钢螺丝与硅胶防滑脚垫圈 | PCB固定螺丝×4 + 底部Ø88mm防滑静音减震垫 | 1 | 套 | 2.20 | 2.20 | 淘宝五金件 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 27 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 8 个嵌入式固件源码与测试文件
- `software/` — 14 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 4 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/enclosure/soundcalm_mini_assembly.glb`](hardware/3d-models/enclosure/soundcalm_mini_assembly.glb)
- [`hardware/3d-models/soundcalm_mini_assembly.glb`](hardware/3d-models/soundcalm_mini_assembly.glb)
- [`hardware/pcb/manufacturing/soundcalm_mini_gerber.zip`](hardware/pcb/manufacturing/soundcalm_mini_gerber.zip)

## 预览图集 / Gallery

![studio-desktop.png](docs/images/studio-desktop.png)
![studio-desktop.png](docs/images/studio-desktop.png)
![studio-mobile.png](docs/images/studio-mobile.png)
![studio-mobile.png](docs/images/studio-mobile.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
