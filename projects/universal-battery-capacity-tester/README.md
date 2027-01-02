# #67 四通道万能电池内阻与容量测试仪（CellCheck Pro） / CellCheck Pro: 4-Channel Smart AA/AAA/18650 Battery Capacity & IR Analyzer

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![CellCheck Pro: 4-Channel Smart AA/AAA/18650 Battery Capacity & IR Analyzer](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/cellcheck-pro__3d_top.png" alt="PCB 3D PCBA 正面渲染（118×76mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（118×76mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/cellcheck-pro__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（118×76mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（118×76mm · 2层）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/desktop-dark.png" alt="桌面端深色界面（Desktop Dark）" width="420" /><br/><code>Desktop</code> <sub>桌面端深色界面（Desktop Dark）</sub> | <img src="docs/images/desktop-light-en.png" alt="桌面端浅色界面（Desktop Light En）" width="420" /><br/><code>Desktop</code> <sub>桌面端浅色界面（Desktop Light En）</sub> |
| <img src="docs/images/mobile-dark.png" alt="移动端界面预览（Mobile Dark）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Mobile Dark）</sub> | <img src="docs/images/print-labels-modal.png" alt="软件与控制台界面（Print Labels Modal）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Print Labels Modal）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：灵感源自亚马逊与沃尔玛常年热销的万能数字 LCD 电池测试仪与 18650 容量分析仪品类痛点：市面廉价测试仪往往只能测开路电压（虚电严重，无法识别内阻老化），而多通道专业容量仪又缺乏 PC 曲线对比与批量分级标签打印能力。 CellCheck Pro 是一套 100% 独立原创、MIT 开源 的桌面级 4 通道全化学类型电池体检仪，将低成本开源硬件（单台 DIY 物料成本约 ¥90）、高精度 16-bit 采样、两步脉冲直流内阻（DC-IR）算法、恒流电子负载、3D 打印 15° 倾斜测试底座与零安装浏览器 WebSerial 分析面板整合为完整方案。
- **English**：Inspired by the everyday utility of Amazon & Walmart best-selling universal digital battery testers and 18650 capacity analyzers, CellCheck Pro is a 100% original, MIT-licensed open-source 4-channel smart battery analyzer designed for home labs and electronics benches (~$12.5 USD DIY BOM).

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥90 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| ESP32-C3-MINI-1-N4 模组 | RISC-V 160MHz 4MB Flash 原生USB | 1 | pcs | 11.50 | 11.50 | 立创商城 C2838502 / 淘宝单买 |
| ADS1115IDGSR 16位ADC芯片 | 4通道 I2C 16-bit ADC MSOP-10 | 1 | pcs | 6.80 | 6.80 | 立创商城 C37593 / 淘宝散片 |
| LM324DR 四运放芯片 | 单电源四路运算放大器 SOIC-14 | 1 | pcs | 0.55 | 0.55 | 立创基础库 C7950 |
| IRLZ44NPBF 逻辑电平MOSFET | N沟道 55V 47A TO-220 恒流负载管 | 4 | pcs | 1.80 | 7.20 | 淘宝电子元件 / 立创 C181092 |
| 1Ω 5W 绕线/水泥功率电阻 | 1.0Ω ±1% 5W 卧式无感采样负载电阻 | 4 | pcs | 0.95 | 3.80 | 淘宝功率电阻散买 |
| AO3400A N沟道MOSFET | 30V 5.7A SOT-23 防反接与风扇开关 | 5 | pcs | 0.18 | 0.90 | 立创基础库 C20917 |
| LM393DR 双比较器芯片 | 防反接极性检测 SOIC-8 | 2 | pcs | 0.35 | 0.70 | 立创基础库 C7953 |
| AMS1117-3.3 稳压芯片 | 3.3V 1A LDO SOT-223 | 1 | pcs | 0.45 | 0.45 | 立创基础库 C6186 |
| PCF8574T I2C IO扩展芯片 | 8位I2C扩展 SOIC-16（LED与按键） | 1 | pcs | 1.60 | 1.60 | 立创商城 C86832 |
| BSS138 N沟道MOSFET | 50V 220mA SOT-23 I2C 3.3V/5V电平转换 | 2 | pcs | 0.12 | 0.24 | 立创基础库 C21655 |
| NTC 10kΩ B3950 热敏电阻 | MF52AT 1% 温度监测探头（每通道1颗） | 4 | pcs | 0.45 | 1.80 | 淘宝 / 1688 电子元件 |
| 1.3寸 SH1106 I2C OLED屏模块 | 128x64 白光 4针 2.54mm 排针 | 1 | pcs | 11.80 | 11.80 | 淘宝创客模块 |
| USB Type-C 16P 母座 | 贴片供电+原生USB调试接口 | 1 | pcs | 0.85 | 0.85 | 立创基础库 C165948 |
| 4010 5V 静音散热风扇 | 40x40x10mm 5V 2Pin XH2.54 含油/双滚珠 | 1 | pcs | 6.50 | 6.50 | 淘宝散热配件 |
| 通用弹簧电池盒套件 | 2×2槽 AA/AAA + 4槽 18650/21700 弹簧片接线座 | 1 | set | 9.80 | 9.80 | 淘宝 / 1688 电池座套件 |
| 通道状态 LED 与限流电阻包 | 0805 绿/黄/青/紫 LED×4 + 贴片阻容(10k/4.7k/1k/100nF/10uF) + BAT54S×4 + 1N5819×1 + 500mA自恢复保险丝 | 1 | set | 6.50 | 6.50 | 立创基础库 SMT 贴片/样片包 |
| 轻触按键与无源蜂鸣器 | 6×6mm 贴片轻触开关×3 + 5V 贴片蜂鸣器×1 + XH2.54座×1 | 1 | set | 2.20 | 2.20 | 立创基础库 / 淘宝 |
| 2层 PCB 沉金/喷锡打样 | 118x76mm FR-4 1.6mm 1oz（嘉立创5片均摊单片价） | 1 | pcs | 6.00 | 6.00 | 嘉立创打样 30元/5片（含邮均摊） |
| 3D打印 15°倾斜测试底座 | PLA+ / PETG 哑光炭黑（约68g耗材+电费） | 1 | pcs | 8.50 | 8.50 | 自打 FDM 或 淘宝代打 |
| M3 紧固件与防滑硅胶脚垫 | M3×6 螺丝×4 + M3×5 热熔螺母×4 + 8mm 硅胶脚垫×4 | 1 | set | 2.50 | 2.50 | 淘宝标准件五金 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 23 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 14 个嵌入式固件源码与测试文件
- `software/` — 16 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/cellcheck-pro-dock.glb`](hardware/3d-models/cellcheck-pro-dock.glb)
- [`hardware/3d-models/enclosure/cellcheck-pro-dock.glb`](hardware/3d-models/enclosure/cellcheck-pro-dock.glb)
- [`hardware/pcb/fab/gerber/cellcheck-pro-gerber.zip`](hardware/pcb/fab/gerber/cellcheck-pro-gerber.zip)

## 预览图集 / Gallery

![desktop-dark.png](docs/images/desktop-dark.png)
![desktop-dark.png](docs/images/desktop-dark.png)
![desktop-light-en.png](docs/images/desktop-light-en.png)
![desktop-light-en.png](docs/images/desktop-light-en.png)
![mobile-dark.png](docs/images/mobile-dark.png)
![print-labels-modal.png](docs/images/print-labels-modal.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
