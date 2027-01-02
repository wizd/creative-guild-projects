# #89 自托管多路 DC/USB-PD 电量计量智能排插（SmartPlug Meter） / SmartPlug Meter: Self-Hosted Multi-Channel USB-PD/DC Energy Monitoring Smart Strip

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![SmartPlug Meter: Self-Hosted Multi-Channel USB-PD/DC Energy Monitoring Smart Strip](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/smartplug_meter__3d_top.png" alt="PCB 3D PCBA 正面渲染（144×46mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（144×46mm · 4层）</sub> | <img src="hardware/pcb/renders_3d/smartplug_meter__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（144×46mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（144×46mm · 4层）</sub> |


### 组装与结构图解

![多视角与结构工程表（Sheet）](docs/images/sheet.png)

*多视角与结构工程表（Sheet）*


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/dashboard-desktop-dark.png" alt="桌面端深色界面（Dashboard Desktop Dark）" width="420" /><br/><code>Desktop</code> <sub>桌面端深色界面（Dashboard Desktop Dark）</sub> | <img src="docs/images/dashboard-desktop-light.png" alt="桌面端浅色界面（Dashboard Desktop Light）" width="420" /><br/><code>Desktop</code> <sub>桌面端浅色界面（Dashboard Desktop Light）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：受 Amazon / Walmart 热销智能计量插座（如 TP-Link Kasa / Tapo Energy Monitoring Plugs）的使用场景启发，SmartPlug Meter · 04 是 100% 独立原创 MIT 开源的桌面低压直流 / USB-PD 四路独立计量排插与自托管能耗平台： 路独立计量与物理同轴控制：左侧 0.96 英寸 OLED 实时显示总功耗，右侧 4 枚带双色导光圈的浮动按键与正面 PD 01、PD 02（USB-C PD）、DC 03、DC 04（5.5×2.1 mm）输出口一一对齐。
- **English**：Inspired by best-selling smart energy plugs on Amazon and Walmart, SmartPlug Meter · 04 is a 100% original, MIT-licensed open-hardware + self-hosted software platform for metering and automating four low-voltage desktop DC & USB-PD devices: ESP-IDF v5.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 联网服务 / Online Service (`online-service`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥194 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| M01 深灰打印料 | PETG/阻燃ABS或PLA 1.75 mm 底壳与四键面含余量 | 65 | g | 0.08 | 5.20 | 淘宝国产卷材按80元/kg估算 通电样机建议PETG/ABS-FR |
| M02 雾白打印料 | PETG/阻燃ABS或PLA 1.75 mm 上盖含余量 | 46 | g | 0.08 | 3.68 | 淘宝国产卷材分摊 通电样机建议PETG/ABS-FR |
| M03 透光打印料 | 乳透自然色 PETG/PLA 1.75 mm 四键芯导光圈 | 10 | g | 0.09 | 0.90 | 淘宝半透耗材分摊 |
| M04 透明镜片 | 透明 PC 32×22×1.5 mm R3 CNC 切片 | 1 | 片 | 6.00 | 6.00 | 淘宝透明板余料小件加工 按Phase1 lens.dxf |
| M05 低头螺钉 | M3×14 头径≤6.0 高≤2.0 mm | 4 | 颗 | 0.30 | 1.20 | 1688 紧固件小包分摊 |
| M06 热熔铜螺母 | M3 外径4.6 长6 mm 通孔滚花 | 4 | 颗 | 0.38 | 1.52 | 淘宝热熔螺母小包分摊 |
| M07 自粘防滑垫 | 硅胶圆片 Ø10×1.5 mm | 4 | 片 | 0.25 | 1.00 | 淘宝透明背胶脚垫分摊 |
| M08 双面胶 | 0.2 mm 绝缘模切框 用于镜片及屏边 | 1 | 组 | 1.20 | 1.20 | 淘宝薄膜双面胶估算 |
| M09 键面胶 | 透明低雾绝缘胶 四个键面薄涂 | 1 | 份 | 0.80 | 0.80 | 淘宝兼容塑料胶估算 |
| W01 壁挂选件 | 圆头螺钉杆3.5 头约7.5×2.4 mm 含墙锚 | 2 | 套 | 0.80 | 1.60 | 淘宝五金估算 可选 |
| E01 四层主板PCB | 144×46×1.6 mm FR4 4层 1oz 沉金/有铅喷锡 | 1 | 片 | 14.00 | 14.00 | 嘉立创4层板打样5片70元分摊 含gerbers压缩包 |
| E02 主控模组 | ESP32-C3-MINI-1-N4 4MB Flash Wi-Fi/BLE (LCSC C2934560) | 1 | 颗 | 11.50 | 11.50 | 立创商城散买 乐鑫原装模组 |
| E03 三路电流计量芯片 | INA3221AIRGVR 16-VQFN I2C 0x40/0x41 (LCSC C126067) | 2 | 颗 | 7.80 | 15.60 | 立创商城散买 覆盖4输出+总输入+3.3V监测 |
| E04 24V转3.3V降压IC | TPS54302DDCR SOT-23-6 28V/3A同步降压 (LCSC C116593) | 1 | 颗 | 4.20 | 4.20 | 立创商城散买 |
| E05 理想二极管互锁IC | LM74700QDBVRQ1 SOT-23-6 防反接/防反灌 (LCSC C2845224) | 2 | 颗 | 4.80 | 9.60 | 立创商城散买 DC_IN与PD_IN双路互锁 |
| E06 USB-C PD受电芯片 | CH224K ESSOP-10 PD3.0协议诱骗芯片 (LCSC C970725) | 1 | 颗 | 1.60 | 1.60 | 立创商城散买 沁恒原厂 |
| E07 USB-C PD输出芯片 | SW3518S QFN-28 降压快充协议IC (LCSC C2685020) | 2 | 颗 | 6.50 | 13.00 | 立创商城散买 OUT1/OUT2独立PD3.0输出 |
| E08 高边软启过流控制器 | LM5069MM-2 VSSOP-10 热插拔/OCP/软启动 (LCSC C153985) | 4 | 颗 | 6.20 | 24.80 | 立创商城散买 4路独立过流保护与软启动 |
| E09 低内阻功率MOSFET | BSC032N04LS TDSON-8 40V 3.2mΩ N-MOS (LCSC C209412) | 10 | 颗 | 2.60 | 26.00 | 立创商城散买 4路背靠背×2+双输入互锁×2 |
| E10 采样分流电阻 | 10mΩ 1% 2512 2W 合金采样电阻 (LCSC C25458) | 5 | 颗 | 0.65 | 3.25 | 立创商城散买 4输出+总输入开尔文采样 |
| E11 功率电感套件 | 15uH/3A×1 + 10uH/5A×2 屏蔽功率电感 (LCSC C167220/C167219) | 3 | 颗 | 1.40 | 4.20 | 立创商城散买 3.3V及双PD输出降压电感 |
| E12 熔断器与TVS保护 | 6A 2410贴片快断保险丝×2 + SMBJ26A TVS×2 | 1 | 套 | 4.80 | 4.80 | 立创商城散买 SELV 24V输入过流与浪涌保护 |
| E13 移位寄存器与热敏套件 | SN74HC595DR + NTC 10K B3950 + 阻容/排针杂件包 | 1 | 套 | 6.50 | 6.50 | 立创商城散买含0603/0805阻容及100uF/35V电容 |
| E14 轻触开关 | 6×6 mm 圆头 板上总高14 mm 行程约0.3 mm (LCSC C318884) | 4 | 颗 | 0.45 | 1.80 | 立创商城或淘宝散买 与Phase1键芯对齐 |
| E15 双色状态灯 | 直插3 mm 双色漫射 LED 每键两颗 (LCSC C264517) | 8 | 颗 | 0.35 | 2.80 | 淘宝或立创商城散买 绿/琥珀双色指示 |
| E16 总功耗OLED屏 | 0.96英寸 128×64 I2C SSD1306 低背模块 ≤27×27×4 mm | 1 | 块 | 12.50 | 12.50 | 淘宝或立创商城散买 对齐Phase1窗口 |
| E17 USB-C母座 | 卧式板边母座 中心高1.8 mm 2输出1输入 (LCSC C165948) | 3 | 颗 | 2.60 | 7.80 | 立创商城散买 16P大电流款 |
| E18 DC输出座 | 5.5×2.1 mm 直角板载 中心高5 mm (LCSC C381082) | 2 | 颗 | 1.25 | 2.50 | 立创商城或淘宝散买 OUT3/OUT4 |
| E19 DC输入座 | 5.5×2.5 mm 直角板载 中心高5 mm 24V/5A额定 (LCSC C381085) | 1 | 颗 | 6.00 | 6.00 | 立创商城散买 核对实测温升与插针额定电流 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 58 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 18 个嵌入式固件源码与测试文件
- `software/` — 20 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/parts/deck.step`](hardware/3d-models/parts/deck.step)
- [`hardware/3d-models/parts/guide_1.step`](hardware/3d-models/parts/guide_1.step)
- [`hardware/pcb/kicad/gerbers/smartplug_meter_gerbers.zip`](hardware/pcb/kicad/gerbers/smartplug_meter_gerbers.zip)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![dashboard-desktop-dark.png](docs/images/dashboard-desktop-dark.png)
![dashboard-desktop-dark.png](docs/images/dashboard-desktop-dark.png)
![dashboard-desktop-light.png](docs/images/dashboard-desktop-light.png)
![dashboard-desktop-light.png](docs/images/dashboard-desktop-light.png)
![sheet.png](docs/images/sheet.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
