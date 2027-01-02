# #78 口袋激光测距仪与电子水平尺（LaserTape Mini） / LaserTape Mini: Pocket Time-of-Flight Laser Distance Meter & Digital Level

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![LaserTape Mini: Pocket Time-of-Flight Laser Distance Meter & Digital Level](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/lasertape-mini__3d_top.png" alt="PCB 3D PCBA 正面渲染（82×36mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（82×36mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/lasertape-mini__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（82×36mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（82×36mm · 2层）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/lasertape-sketch-desktop.png" alt="软件与控制台界面（Lasertape Sketch Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Lasertape Sketch Desktop）</sub> | <img src="docs/images/lasertape-sketch-mobile.png" alt="移动端界面预览（Lasertape Sketch Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Lasertape Sketch Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：装修、木工、定制橱柜与 3D 建模测绘中，便携式数字激光测距仪（如亚马逊工具热销品类 Bosch Blaze / Huepar 便携测距仪）解决了传统卷尺单手拉尺难、高处测高麻烦的痛点。但在创客、开源家装与 CAD 测绘工作流中，市售成品大多封闭协议、无法直接向电脑吐出结构化毫米数据，更无法边测边画 2D 户型草图。 LaserTape Mini 是 100% 独立原创的 MIT 开源软硬件全栈方案：
- **English**：LaserTape Mini: Pocket Time-of-Flight Laser Distance Meter & Digital Level: 100% original MIT open-source maker project inspired by Amazon Best-Seller Bosch Blaze & Huepar pocket digital laser distance measures, complete with interactive 3D models, engineering source files, standardized BOM, and step-by-step build guide.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥93 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| ESP32-C3-MINI-1-N4 | RISC-V Wi-Fi/BLE 5.0 模组 4MB Flash QFN | 1 | pcs | 11.50 | 11.50 | 嘉立创商城 (LCSC C2934560) / 淘宝散买 |
| ST VL53L4CX | Class 1 940nm 多目标 ToF 激光测距传感器 (1cm-6m) LGA-12 | 1 | pcs | 24.00 | 24.00 | 立创商城 / 淘宝原装散片或分线模块拆片 |
| ICM-42688-P | 6轴 MEMS 陀螺仪+加速度计 (兼容 MPU6050 I2C 备选位) LGA-14 | 1 | pcs | 9.80 | 9.80 | 嘉立创商城 (LCSC C2655110) / 1688 |
| 650nm 红光瞄准激光模组 | Class 1/2 (<1mW 恒流限流) Ø3.3x8mm 3.3V 低功率瞄准二极管 | 1 | pcs | 4.50 | 4.50 | 淘宝 / 1688 光学配件（串联限流电阻+MOSFET开关） |
| 1.14英寸 IPS 竖屏 | ST7789V 135x240 RGB IPS SPI 8-pin 焊盘/FPC 液晶屏 | 1 | pcs | 12.80 | 12.80 | 淘宝中景园 / 1688 现货 |
| TP4056X 锂电充电管理IC | 1A 线性恒流恒压充电芯片 SOP-8 (设 400mA 充电) | 1 | pcs | 0.45 | 0.45 | 嘉立创基础库 (LCSC C16581) |
| DW01A + FS8205A 锂电保护组 | 单节锂电池过充/过放/过流保护芯片+双MOS | 1 | set | 0.60 | 0.60 | 嘉立创基础库 (LCSC C14213 / C16052) |
| ME6211C33M5G-N | 3.3V 500mA 低压差 LDO 稳压器 SOT-23-5 | 1 | pcs | 0.40 | 0.40 | 嘉立创基础库 (LCSC C82942) |
| USB Type-C 16P 母座 | 中置沉板/贴片 16-pin USB-C 接口 (含5.1k CC下拉) | 1 | pcs | 0.65 | 0.65 | 嘉立创基础库 (LCSC C2765186) |
| SI2302 / AO3400A N-MOSFET | 激光二极管开关与防反接控制 SOT-23 | 2 | pcs | 0.20 | 0.40 | 嘉立创基础库 (LCSC C20917) |
| 硅胶轻触侧按/顶按键 | 3x6x4.3mm 贴片轻触开关 (测量/模式/基准3键+复位) | 4 | pcs | 0.25 | 1.00 | 嘉立创基础库 (LCSC C318884) |
| 阻容感与保护贴片包 | 0402/0603 电阻/电容/10uF钽/TVS ESD保护管 USBLC6-2SC6 | 1 | set | 3.20 | 3.20 | 嘉立创基础库贴片散料套装 |
| 聚合物锂电池 502540 | 3.7V 500mAh 带保护板与 PH1.25 端子 (40x25x5mm) | 1 | pcs | 9.50 | 9.50 | 淘宝 / 1688 航模与便携锂电 |
| 双层 FR-4 PCB 82x36mm | 1.6mm 沉金/有铅喷锡 哑光黑阻焊 5片起打摊销单片价 | 1 | pcs | 4.00 | 4.00 | 嘉立创免费打样券(0元)或常规5片20元摊销 |
| 3D 打印直尺外壳套件 | PETG/PLA+ 哑光黑+橙色按键 (上壳+下壳+按键帽约24g) | 1 | set | 6.50 | 6.50 | 家用FDM自打耗材约2元 / 嘉立创三维猴树脂代打 |
| M2x5mm 沉头自攻/机丝螺丝 | 304不锈钢紧固螺丝+M2热熔铜螺母 4套 | 4 | set | 0.35 | 1.40 | 淘宝紧固件散买 |
| 光学保护窗亚克力片 | 1.0mm 透明防刮亚克力裁切 (18x8mm ToF窗+屏保) | 1 | set | 1.20 | 1.20 | 淘宝亚克力激光切片 |
| 尼龙腕带挂绳 | 3mm 编织防脱手腕挂绳 (适配下壳挂绳孔) | 1 | pcs | 1.50 | 1.50 | 淘宝 / 1688 工具配件 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 29 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 19 个嵌入式固件源码与测试文件
- `software/` — 18 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 4 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/enclosure/lasertape-mini-assembly.glb`](hardware/3d-models/enclosure/lasertape-mini-assembly.glb)
- [`hardware/3d-models/lasertape-mini-assembly.glb`](hardware/3d-models/lasertape-mini-assembly.glb)
- [`hardware/pcb/production/lasertape-mini-gerber.zip`](hardware/pcb/production/lasertape-mini-gerber.zip)

## 预览图集 / Gallery

![lasertape-sketch-desktop.png](docs/images/lasertape-sketch-desktop.png)
![lasertape-sketch-desktop.png](docs/images/lasertape-sketch-desktop.png)
![lasertape-sketch-mobile.png](docs/images/lasertape-sketch-mobile.png)
![lasertape-sketch-mobile.png](docs/images/lasertape-sketch-mobile.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
