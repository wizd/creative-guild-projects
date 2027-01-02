# #82 屏幕色彩同步 RGBIC 氛围背光灯控系统（BiasSync TV） / BiasSync TV: Screen-Synced RGBIC Monitor & TV Ambient Backlight Kit

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![BiasSync TV: Screen-Synced RGBIC Monitor & TV Ambient Backlight Kit](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 模型与成品视图（Preview）](docs/images/preview.jpg)

*3D 模型与成品视图（Preview）*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/biassync_tv__3d_top.png" alt="PCB 3D PCBA 正面渲染（74×44mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（74×44mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/biassync_tv__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（74×44mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（74×44mm · 2层）</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/exploded.jpg" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="docs/images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：本项目汲取 Amazon 与 Walmart 畅销智能氛围灯品类（如屏幕色彩同步 TV 背光与 RGBIC 氛围灯带）的用户痛点与使用场景，以 100% 独立原创 MIT 开源架构 完成从 3D 快拆结构、74×44 mm 双层 PCB、ESP32-S3 RMT DMA 零抖动固件到浏览器实时取色仿真控制台的全链路工程设计： 检修不费劲：机械结构 设计的双燕尾快拆背板让主控盒可一键滑出，免拆电视即可换线/刷机；45° 倾斜灯槽将光漫反射到墙面，消除灯珠亮斑。
- **English**：KiCad 8/9 74×44 mm PCB (hardware/kicad/): ESP32-S3-MINI-1-N8 MCU + SN74AHCT125DR 3.3V→5V dual-channel level shifter (up to 300 SK6812 RGBW / WS2812B LEDs) + 5V 5A resettable PPTC & SMBJ5.0A TVS + AON7403 PMOS reverse-polarity protection + dual 2.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥207 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| M01 结构耗材 | PETG 1.75 mm（20件不透明壳体/背板/线夹/斜槽/双底座总耗量折算） | 0.28 | kg | 55.00 | 15.40 | 淘宝国产 PETG 线材按用量折算 |
| M02 透明耗材 | 透明 PETG 1.75 mm（顶部红外与环境光共用窗） | 0.01 | kg | 68.00 | 0.68 | 淘宝按用量折算，装机前需实测红外透过率 |
| M03 合盖螺钉 | M2.5×20 塑料用 90° 沉头螺钉（头径≤5.6 mm） | 4 | 颗 | 0.35 | 1.40 | 淘宝紧固件按粒折算 |
| M04 防提螺钉 | M3×4 塑料用盘头螺钉（头径 6 mm，背板止退用） | 1 | 颗 | 0.30 | 0.30 | 淘宝紧固件 |
| M05 背板安装螺钉 | M4 低头螺钉（头径≤9 mm 高≤3 mm，VESA 空闲孔挂装） | 2 | 颗 | 0.60 | 1.20 | 淘宝紧固件，采用无痕背胶时可省 |
| M06 贴装材料 | 10 mm 宽耐温可移除双面胶条（灯槽/转角/背板粘贴） | 2 | m | 3.50 | 7.00 | 淘宝可移除背胶 |
| M07 线束固定与点胶 | 小号绝缘扎带 + 粘贴理线片 + 中性透明电子硅胶（固定光窗法兰） | 1 | 组 | 7.00 | 7.00 | 淘宝辅料，仅点粘光窗法兰勿涂光学面 |
| E01 地址灯带 | 5V SK6812 RGBW 或 WS2812B 12 mm 裸板背胶 60 珠/m（三焊盘） | 2 | m | 19.50 | 39.00 | 淘宝/1688 散买（120 珠标准配置，双通道最高支持 300 珠） |
| E02 免焊转角跳线 | 12 mm 3 针双端夹头软线桥（夹头≤16×6×18 mm） | 4 | 条 | 3.20 | 12.80 | 淘宝，适配 结构设计 L 形转角槽 |
| E03 预压接锁扣尾线 | JST-SM 3P 公母对 22AWG 铜线（外置锁扣防拉扯）+ 12 mm 单端夹线 | 2 | 套 | 5.10 | 10.20 | 淘宝线束，通电前务必核对 +5V/DATA/GND 极性 |
| E04 5V SELV 电源适配器 | 成品认证隔离稳压 5V 4A DC5521 内正电源（含过流短路保护） | 1 | 个 | 35.00 | 35.00 | 淘宝/京东 3C 认证电源，严禁使用杂牌非隔离电源 |
| E05 USB-C 数据线 | 1 m 窄头 USB-C 数据线（支持 1 Mbps 串口同步与固件烧录） | 1 | 条 | 8.00 | 8.00 | 淘宝，需实测胶壳宽≤13 mm 高≤5.5 mm |
| P01 主控 PCB 裸板 | 74×44×1.6 mm 双层 FR4 1 oz 沉金/喷锡（5 片起打样） | 1 | 组 | 20.00 | 20.00 | 嘉立创常规小板打样（含 `biassync_tv_gerbers_jlcpcb.zip`） |
| P02 主控模组 U1 | ESP32-S3-MINI-1-N8（8MB Flash，原生 USB，RMT DMA，I2S，LCSC C2913206） | 1 | 片 | 18.50 | 18.50 | 立创商城/淘宝 |
| P03 电平转换 U3 | SN74AHCT125DR SOIC-14（3.3V→5V 双通道高速缓冲，LCSC C6226） | 1 | 片 | 1.40 | 1.40 | 立创商城基础库 |
| P04 电源稳压与防护 | TLV1117-33（C535069）+ AON7403 PMOS（C115482）+ USBLC6-2SC6（C7519）+ 2×SS54（C22452） | 1 | 套 | 4.90 | 4.90 | 立创商城（含 USB VBUS 防回灌与 DC 防反接） |
| P05 过流与浪涌保护 | SMD2920 5A PPTC（C2935675）+ 2×1812 2.0A PPTC（C70094）+ SMBJ5.0A TVS（C25059）+ 1000µF/10V 卧式电解电容（C2837218） | 1 | 套 | 4.45 | 4.45 | 立创商城（双层硬件限流 + 1000µF 退耦大电容） |
| P06 音频与光学传感 | INMP441 I2S 麦克风（C2935677）+ VEML7700 环境光（C438661）+ IRM-H638T 38kHz 红外（C115364） | 1 | 套 | 11.80 | 11.80 | 立创商城，U5/U6 对准顶盖光窗（限高≤8.6 mm） |
| P07 板载接插件 | TYPE-C-31-M-12（C165948）+ DC-005 5A 卧式座（C381096）+ 2×JST-XH-3P 卧式（C160403） | 1 | 套 | 5.60 | 5.60 | 立创商城，轴高严格匹配 结构设计 壳体开孔 |
| P08 阻容与按键 LED | 0603/0805 贴片电阻电容（11 阻 7 容）+ 绿色状态灯 + 2×TS-1187A 轻触按键 | 1 | 套 | 2.10 | 2.10 | 立创商城基础库 |
| D01 桌面双面灯柱（选配） | 乳白 PC 矩管 20×10×1 mm 长 90 mm（2 支）+ 绝缘背衬条（2 片）+ M3×6 尼龙紧定螺钉防滑垫 | 1 | 套 | 21.00 | 21.00 | 淘宝灯饰型材与五金，可选桌面双灯柱形态 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 76 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 26 个嵌入式固件源码与测试文件
- `software/` — 19 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/parts/corner_1.step`](hardware/3d-models/parts/corner_1.step)
- [`hardware/3d-models/parts/corner_2.step`](hardware/3d-models/parts/corner_2.step)
- [`hardware/pcb/kicad/production/biassync_tv_gerbers_jlcpcb.zip`](hardware/pcb/kicad/production/biassync_tv_gerbers_jlcpcb.zip)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![exploded.jpg](docs/images/exploded.jpg)
![exploded.jpg](docs/images/exploded.jpg)
![preview.jpg](docs/images/preview.jpg)
![preview.jpg](docs/images/preview.jpg)
![sheet.png](docs/images/sheet.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
