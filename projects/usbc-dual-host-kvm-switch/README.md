# #69 双主机桌面 USB-C/USB3 外设一键 KVM 切换器（KVM-Switch 2C） / KVM-Switch 2C: Dual-Host 4-Port USB Peripheral Switch with Hotkey & OLED

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![KVM-Switch 2C: Dual-Host 4-Port USB Peripheral Switch with Hotkey & OLED](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/kvm_switch_2c__3d_top.png" alt="PCB 3D PCBA 正面渲染（102×64mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（102×64mm · 4层）</sub> | <img src="hardware/pcb/renders_3d/kvm_switch_2c__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（102×64mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（102×64mm · 4层）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/companion-desktop-host-a.png" alt="软件与控制台界面（Companion Desktop Host A）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Companion Desktop Host A）</sub> | <img src="docs/images/companion-desktop-host-b.png" alt="软件与控制台界面（Companion Desktop Host B）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Companion Desktop Host B）</sub> |
| <img src="docs/images/companion-mobile.png" alt="移动端界面预览（Companion Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Companion Mobile）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：在“办公笔记本（MacBook / ThinkPad）+ 桌面主机（台式机 / Linux 工作站）”双机办公场景中，市面常见桌面 USB KVM 切换器（灵感品类参考：亚马逊热销桌面 USB 3.0/USB-C 外设切换器品类方向）普遍存在三大痛点： KVM-Switch 2C 是 100% 独立原创 MIT 开源硬件与软件方案，彻底解决以上痛点。
- **English**：KVM-Switch 2C is a 100% original, MIT-licensed open-source dual-host 4-port desktop USB-C/USB3 peripheral switch designed for dual-computer desk setups (e.g., Work MacBook + Gaming/Linux Desktop). Layer Impedance-Controlled Hardware (102×64 mm, KiCad 8/9):

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥85 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 4层沉金/喷锡PCB主板 | 102×64mm 4层 FR4 1.6mm JLC04161H-7628 90Ω阻抗控制 | 1 | pcs | 12.00 | 12.00 | 嘉立创4层板打样折合单片(5片约¥60包邮) |
| 主控芯片 RP2040 | Raspberry Pi RP2040 QFN-56 双核M0+ 133MHz | 1 | pcs | 4.80 | 4.80 | 立创商城 C2040 / 淘宝现货散买 |
| QSPI Flash 存储芯片 | W25Q16JVUXIQ 16Mbit(2MB) USON-8 | 1 | pcs | 1.10 | 1.10 | 立创商城 C2843335 |
| USB2.0高速复用开关 | TS3USB30ERSWR UQFN-10 480Mbps 2:1差分开关 | 1 | pcs | 2.40 | 2.40 | 立创商城 C129258 |
| USB3.0超高速复用开关 | HD3SS3212IRKSR VQFN-20 10Gbps 2:1差分开关 | 1 | pcs | 6.80 | 6.80 | 立创商城 C181070 / 优信电子 |
| 4口USB Hub控制器 | FE1.1s SSOP-28 USB2.0 4口MTT集线器芯片 | 1 | pcs | 3.50 | 3.50 | 立创商城 C9359 / 淘宝散买(兼容USB2514B方案) |
| 3.3V低压差稳压器 | ME6211C33M5G-N SOT-23-5 3.3V 500mA LDO | 1 | pcs | 0.35 | 0.35 | 立创商城 C82942 |
| 下行口限流供电开关 | SY6280AAC SOT-23-5 可调限流(1.0A) 过流保护开关 | 4 | pcs | 0.55 | 2.20 | 立创商城 C146750 |
| 防倒灌肖特基/理想二极管 | SS34 SMA 3A/40V 低压降防倒灌二极管(Host A/B/Aux) | 3 | pcs | 0.20 | 0.60 | 立创商城 C8678(支持升级LM66200理想二极管) |
| ESD静电防护TVS阵列 | USBLC6-2SC6 SOT-23-6 极低电容高速USB ESD防护 | 6 | pcs | 0.35 | 2.10 | 立创商城 C7519 |
| 无源晶振 12MHz | 3225 SMD 12.000MHz ±10ppm 12pF (RP2040+FE1.1s) | 2 | pcs | 0.45 | 0.90 | 立创商城 C9002 |
| USB-C 16Pin上行/供电母座 | TYPE-C-31-M-12 16Pin SMD 沉板/贴片母座(Host A/B/Aux/Port4) | 4 | pcs | 0.75 | 3.00 | 立创商城 C165948 |
| USB-A 3.0 下行母座 | USB3.0 AF 9Pin 卧式直插加强母座(Port 1-3) | 3 | pcs | 1.20 | 3.60 | 立创商城 / 1688 电子接插件 |
| 3.5mm TRS 线控音频座 | PJ-320A 3.5mm 贴片音频插座(外接桌面有线遥控按钮) | 1 | pcs | 0.45 | 0.45 | 立创商城 C95562 |
| 机械切换大按键 | 凯华矮轴/6×6×5mm硅胶静音轻触开关 + BOOTSEL微动 | 2 | pcs | 0.80 | 1.60 | 淘宝/立创散买 |
| 0.91英寸 OLED 屏幕模组 | SSD1306 128×32 白光/冰蓝 I2C 4Pin 模组 | 1 | pcs | 8.50 | 8.50 | 淘宝/1688 开源硬件模块 |
| 双色LED状态指示灯 | 0805 贴片 LED 琥珀橙(Host A)+冰青蓝(Host B)+红(故障) | 3 | pcs | 0.15 | 0.45 | 立创商城 0805 高亮贴片LED |
| 阻容基础件包 | 0402/0603 电阻(5.1kΩ CC/22Ω/10kΩ/6.8kΩ限流)与MLCC电容(100nF/10uF/22uF/18pF) | 1 | set | 3.20 | 3.20 | 立创商城基础库整包散买 |
| 外壳3D打印(铝合金质感) | 顶壳+底壳+大键帽(PETG/ABS哑光深空灰喷砂或铝粉丝绸PLA, ~48g) | 1 | set | 16.00 | 16.00 | 自用FDM打印电耗耗材约¥5 / 三维猴代打约¥16 |
| 紧固件与防滑脚垫 | M2.5×6mm沉头内六角螺丝×4 + M2.5热熔螺母×4 + 8mm硅胶防滑脚垫×4 | 1 | set | 3.50 | 3.50 | 淘宝五金件散买 |
| 外接桌面线控按钮(选配) | 3.5mm TRS 1.5m 带线桌面单键微动开关 | 1 | pcs | 7.50 | 7.50 | 淘宝/1688 成品线控按钮(或自焊) |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 32 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 16 个嵌入式固件源码与测试文件
- `software/` — 15 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/enclosure/kvm_switch_2c_assembly.glb`](hardware/3d-models/enclosure/kvm_switch_2c_assembly.glb)
- [`hardware/3d-models/kvm_switch_2c_assembly.glb`](hardware/3d-models/kvm_switch_2c_assembly.glb)
- [`hardware/pcb/production/kvm_switch_2c_gerber.zip`](hardware/pcb/production/kvm_switch_2c_gerber.zip)

## 预览图集 / Gallery

![companion-desktop-host-a.png](docs/images/companion-desktop-host-a.png)
![companion-desktop-host-a.png](docs/images/companion-desktop-host-a.png)
![companion-desktop-host-b.png](docs/images/companion-desktop-host-b.png)
![companion-desktop-host-b.png](docs/images/companion-desktop-host-b.png)
![companion-mobile.png](docs/images/companion-mobile.png)
![companion-mobile.png](docs/images/companion-mobile.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
