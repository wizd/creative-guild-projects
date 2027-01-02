# #94 桌面 4 口智能 USB-C 功率分配与监控充电站（DockPower 140） / DockPower 140: Smart 4-Port Desktop USB-C PD Charging Station & Telemetry Hub

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![DockPower 140: Smart 4-Port Desktop USB-C PD Charging Station & Telemetry Hub](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/dockpower140_io__3d_top.png" alt="PCB 3D PCBA 正面渲染（dockpower140_io · 33.6×31.6mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（dockpower140_io · 33.6×31.6mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/dockpower140_io__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（dockpower140_io · 33.6×31.6mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（dockpower140_io · 33.6×31.6mm · 2层）</sub> |
| <img src="hardware/pcb/renders_3d/dockpower140_main__3d_top.png" alt="PCB 3D PCBA 正面渲染（dockpower140_main · 110×68mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（dockpower140_main · 110×68mm · 4层）</sub> | <img src="hardware/pcb/renders_3d/dockpower140_main__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（dockpower140_main · 110×68mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（dockpower140_main · 110×68mm · 4层）</sub> |
| <img src="docs/images/pcb-alignment-preview.png" alt="PCB 2D 正面 / 布局图（Pcb Alignment Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Alignment Preview）</sub> | <img src="hardware/pcb/kicad/fab/pcb_alignment_preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Alignment Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Alignment Preview）</sub> |


### 组装与结构图解

![多视角与结构工程表（Sheet）](docs/images/sheet.png)

*多视角与结构工程表（Sheet）*


### 软件与控制台界面

![软件与控制台界面（Dashboard Desktop 1440x900）](docs/images/dashboard-desktop-1440x900.png)

*软件与控制台界面（Dashboard Desktop 1440x900）*
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：受桌面多设备快充痛点启发（灵感品类参考亚马逊热销带屏桌面 GaN 多口充电站，全部机械几何、电路原理图与 PCB、ESP32-S3 固件、自托管监控平台及文档均为 100% 独立原创 MIT 开源设计），DockPower 140 将 15° 后仰人体工学双区面板（左 2.0" IPS 实时功率屏 + 右 4 口单列 USB-C 与独立导光柱）、侧边内嵌滚花拨轮、4 路独立同步降压 PD 3.0/PPS 功率动态分配硬件 与 自托管桌面充电监控与电池保护平台 整合为一套可复现的软硬件开源工程。
- **English**：Inspired by the desktop multi-device LCD GaN charging station product category (100% independent, original MIT-licensed hardware, firmware, software, and mechanical design with zero third-party logos or proprietary assets), DockPower 140 pairs a 15°-tilted ergonomic desktop hub with 4 independent USB-C PD 3.0 / PPS buck channels, dual-INA3221 telemetry, an ESP32-S3 controller with a 2.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 联网服务 / Online Service (`online-service`) |
| 难度 / Difficulty | ★★★★★ (5/5) |
| 估算成本 / Est. Cost | ¥417 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| A01 上罩与底盘 | 阻燃PETG或ABS-FR（冷态试配可用PLA 含局部支撑余量） | 85 | g | 0.10 | 8.50 | 淘宝 1kg工程料按用量折算 带电版须用耐热阻燃料 |
| A02 前嵌板 | 墨黑PETG或ABS-FR（冷态试配可用PLA） | 8 | g | 0.10 | 0.80 | 淘宝 1kg工程料折算 |
| A03 滚花拨轮 | 铜橙色丝绸PLA或PETG 含试印 | 6 | g | 0.12 | 0.72 | 淘宝 丝绸耗材折算 |
| A04 铜嵌件 | M3 外径4.2 长3.5 短型热熔 | 4 | pcs | 0.35 | 1.40 | 淘宝 五金散件 |
| A05 主板螺钉 | M3×5 超低头 头径≤5.5 高≤0.8 | 4 | pcs | 0.85 | 3.40 | 淘宝 精密螺丝按Phase1尺寸图选型 |
| A06 底部合壳螺钉 | ST2.5×8 塑胶用90度沉头 头径≤5.2 | 4 | pcs | 0.15 | 0.60 | 淘宝 小包装折算 |
| A07 接口板螺钉 | M2×5 塑胶自攻 | 2 | pcs | 0.15 | 0.30 | 淘宝 小包装折算 |
| A08 阶梯均热板 | 6061铝 88×54 总厚3.55 底凸81.2×47.2 CNC去毛刺 | 1 | pcs | 42.00 | 42.00 | 嘉立创CNC或本地机加单件估价 按STEP询价 |
| A09 绝缘导热垫 | 高导热绝缘硅胶垫 压后0.50 耐压≥3kV/mm | 1 | set | 5.50 | 5.50 | 淘宝 裁切贴于82×48底窗区 |
| A10 透明镜片 | 光学级PC 41.1×30.7×1.6 R1.4 | 1 | pcs | 9.00 | 9.00 | 淘宝 透明板材精切抛边 |
| A11 状态光导 | 透明PMMA 帽径3.6 杆径2.2 长8.8 | 4 | pcs | 4.50 | 18.00 | 1688或本地车削小批折算 |
| A12 粘接辅料 | 0.20耐热面板胶 0.18屏框胶 光学胶 0.15耐热绝缘结构胶 | 1 | set | 8.00 | 8.00 | 淘宝 小包装按用量分摊 |
| A13 防滑脚垫 | 硅胶自粘 直径6 高2 外廓外 | 4 | pcs | 0.25 | 1.00 | 淘宝 硅胶脚垫 |
| A14 备用孔封孔塞 | 适用12.2开孔 夹持1.4后壁 绝缘 | 1 | pcs | 0.80 | 0.80 | 淘宝 默认封闭未用DC5525孔 |
| B01 四层大电流主板PCB | 110×68×1.6 FR4 4层 外层2oz 内层1oz 沉金 | 1 | pcs | 28.00 | 28.00 | 嘉立创 5片起订按单片折算 dockpower140_main |
| B02 前置接口子板PCB | 33.6×31.6×1.0 FR4 2层 2oz 沉金 | 1 | pcs | 6.00 | 6.00 | 嘉立创 5片起订按单片折算 dockpower140_io |
| B03 2.0英寸IPS彩屏 | 320×240 横置裸屏 ST7789V 12P 0.5mm FPC | 1 | pcs | 26.00 | 26.00 | 淘宝或1688 核对46.5×33×3.1包络 |
| B04 侧边编码器 | EC11面板螺纹M7 D轴6 配薄螺母及5P线束 | 1 | pcs | 5.50 | 5.50 | 淘宝 轴端按Phase1图截短 |
| B05 4010静音PWM风扇 | 40×40×10 24V 4线PWM带测速 32孔距 含ST3×8×4 | 1 | pcs | 23.00 | 23.00 | 淘宝 静音风扇 |
| B06 XT60面板输入座 | XT60E-M法兰型 孔距23 配绝缘护套及M3×8×2 | 1 | set | 7.40 | 7.40 | 淘宝或立创商城 主SELV输入座 |
| C01 主控模组ESP32-S3 | ESP32-S3-WROOM-1-N16R8 16MB Flash 8MB PSRAM | 1 | pcs | 22.50 | 22.50 | 立创商城 C2913202 |
| C02 同步降压PD协议芯片 | SW3518S QFN-40 单口100W PD3.0/PPS/QC4+ | 4 | pcs | 7.80 | 31.20 | 立创商城 C512255 四路独立 |
| C03 大电流功率电感 | 10uH 10A 一体成型屏蔽电感 10.4×10.4×4.8 | 4 | pcs | 2.60 | 10.40 | 立创商城 C167217 |
| C04 三通道功率监测芯片 | INA3221AIRGVR VQFN-16 I2C 0x40/0x41 | 2 | pcs | 6.50 | 13.00 | 立创商城 C130041 |
| C05 合金检流电阻 | 10mΩ 1% 2512 2W 四路电流采样 | 4 | pcs | 0.45 | 1.80 | 立创商城 C25127 |
| C06 输入保护器件组 | LM74700理想二极管+AON6512 MOSFET+10A保险丝+SMBJ30A TVS | 1 | set | 9.80 | 9.80 | 立创商城 C2654605/C209428/C182442/C21398 |
| C07 辅助电源与母线滤波 | TPS54302 24V转5V+AMS1117-3.3+470uF/35V+22uF/35V×4+10uH/3A | 1 | set | 11.50 | 11.50 | 立创商城 逻辑供电与母线低ESR滤波 |
| C08 温度探头与风扇驱动 | NTC 10k B3950 0603×2+AO3400A+I2C/NTC阻容 | 1 | set | 2.80 | 2.80 | 立创商城 C13564/C20917/基础库 |
| C09 大电流USB-C母座 | 5A 16P直立型 壳体9.35×3.75 | 4 | pcs | 2.50 | 10.00 | 立创商城 C2765186 |
| C10 状态LED与板间互联 | 0603青蓝LED×4+Micro-Fit 8P+16P/12P FPC座排线+JST连接器 | 1 | set | 13.50 | 13.50 | 立创商城/淘宝 主板与I/O子板高流互联 |
| D01 外置SELV电源适配器 | 隔离24V 7A（168W）或28V 6A成品GaN电源+XT60线束 | 1 | pcs | 95.00 | 95.00 | 淘宝/1688 3C/UL认证成品电源 机外供电 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 65 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 19 个嵌入式固件源码与测试文件
- `software/` — 19 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/hardware/Al_spreader.step`](hardware/3d-models/hardware/Al_spreader.step)
- [`hardware/3d-models/hardware/Lens.step`](hardware/3d-models/hardware/Lens.step)
- [`hardware/3d-models/hardware/Lightpipe_1.step`](hardware/3d-models/hardware/Lightpipe_1.step)
- [`hardware/pcb/manufacturing/dockpower140-gerbers-jlcpcb.zip`](hardware/pcb/manufacturing/dockpower140-gerbers-jlcpcb.zip)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![dashboard-desktop-1440x900.png](docs/images/dashboard-desktop-1440x900.png)
![dashboard-desktop-1440x900.png](docs/images/dashboard-desktop-1440x900.png)
![pcb-alignment-preview.png](docs/images/pcb-alignment-preview.png)
![pcb-alignment-preview.png](docs/images/pcb-alignment-preview.png)
![sheet.png](docs/images/sheet.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
