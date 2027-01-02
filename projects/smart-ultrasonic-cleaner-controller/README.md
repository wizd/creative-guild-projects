# #79 智能除气定时超声波清洗机控制模组（CleanTimer Ultra） / CleanTimer Ultra: Smart Degas/Sweep Digital Ultrasonic Cleaner Controller

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![CleanTimer Ultra: Smart Degas/Sweep Digital Ultrasonic Cleaner Controller](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/cleantimer-ultra__3d_top.png" alt="PCB 3D PCBA 正面渲染（96×48mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（96×48mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/cleantimer-ultra__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（96×48mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（96×48mm · 2层）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/desktop-fault-drill.png" alt="告警与异常状态界面（Desktop Fault Drill）" width="420" /><br/><code>Desktop</code> <sub>告警与异常状态界面（Desktop Fault Drill）</sub> | <img src="docs/images/desktop-running.png" alt="软件与控制台界面（Desktop Running）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Desktop Running）</sub> |
| <img src="docs/images/mobile-view.png" alt="移动端界面预览（Mobile View）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Mobile View）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：市售入门级超声波清洗机常存在三大痛点：① 仅支持粗放机械定时，缺少脉冲除气（Degas）模式，导致清洗槽内形成驻波盲区与微气泡屏障，PCB 芯片底部助焊剂与喷嘴深孔难以洗净；② 温控粗放或无干烧保护，易损坏光学镀膜、引发 SLA 酒精洗液隐患或烧毁换能器；③ 高低压混装在廉价单面板上，DIY 改装风险高。 CleanTimer Ultra 采用「SELV 5V 低压智能控制面板 + 100% 物理光耦隔离驱动外置成品 SSR」架构，让创客与实验室安全、低成本地将任意不锈钢超声清洗槽升级为专业级智能除气恒温清洗系统：
- **English**：CleanTimer Ultra: Smart Degas/Sweep Digital Ultrasonic Cleaner Controller: 100% original MIT open-source maker project inspired by Amazon Best-Seller Magnasonic & LifeBasis digital ultrasonic jewelry/glasses/PCB cleaners, complete with interactive 3D models, engineering source files, standardized BOM, and step-by-step build guide.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥123 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| ESP32-C3-MINI-1-N4 模组 | RISC-V 160MHz 4MB Flash Wi-Fi/BLE 5.0 PCB天线 | 1 | pcs | 11.50 | 11.50 | 立创商城 C2838502 / 淘宝散买 |
| CleanTimer Ultra 2层控制板 PCB | 96x48mm FR-4 1.6mm 沉金/有铅喷锡 含隔离槽 | 1 | pcs | 4.00 | 4.00 | 嘉立创 5片打样¥20 折合单片成本 |
| 光耦隔离芯片 TLP185 / PC817C | SOP-4 3750Vrms 隔离耐压 驱动外置SSR控制口 | 2 | pcs | 0.85 | 1.70 | 立创商城 C6646 / 嘉立创SMT基础库 |
| ME6211C33M5G-N LDO稳压器 | SOT-23-5 5V转3.3V 500mA 低压差稳压 | 1 | pcs | 0.45 | 0.45 | 立创商城 C82942 / 嘉立创SMT基础库 |
| USB-C 16P 供电与调试母座 | TYPE-C-31-M-12 含5.1kΩ CC下拉与TVS防静电 | 1 | pcs | 0.90 | 0.90 | 立创商城 C165948 |
| 500mA 自恢复保险丝 + ESD二极管 | 1206 500mA PTC + USBLC6-2SC6 + SMBJ5.0A | 1 | set | 1.80 | 1.80 | 立创商城/淘宝电子配单 |
| 外置双路低压固态继电器模块(DC-AC) | 3-32VDC 触发控制 25A 过零型 SSR（驱动外置换能器与加热片） | 2 | pcs | 14.50 | 29.00 | 淘宝/1688 成品UL/CE认证隔离SSR |
| 1.3寸 OLED 显示屏模块 | SH1106/SSD1306 128x64 I2C 4Pin 白色/冰蓝 | 1 | pcs | 13.50 | 13.50 | 淘宝/优信电子 |
| 防水型 EC11 旋转编码器带按压开关 | 20定位 梅花柄 15mm + 硅胶防溅密封圈与铝合金旋钮帽 | 1 | set | 6.50 | 6.50 | 淘宝/1688 |
| 无源/有源电磁蜂鸣器 | 5V 12x9.5mm 2.7kHz 含SS8050 NPN驱动三极管 | 1 | pcs | 1.20 | 1.20 | 立创商城/淘宝 |
| 防水不锈钢 DS18B20 温度探头 | 1米硅胶线 6x50mm 304不锈钢封装 -55~125°C(兼容NTC 10K接口) | 1 | pcs | 7.80 | 7.80 | 淘宝/1688 |
| PP/304不锈钢 侧装液位浮球开关 | 常闭/干烧保护浮球开关 100VDC 0.5A | 1 | pcs | 9.50 | 9.50 | 淘宝/1688 工业液位传感器 |
| 插拔式接线端子与排针套件 | KF2EDGK 5.08mm 2P隔离输出端子x2 + XH2.54 3P/2P传感器接口x3 | 1 | set | 4.80 | 4.80 | 立创商城/淘宝 |
| 贴片阻容感基础套包 | 0603 电阻/电容 4.7k/10k/330R/100nF/10uF + LED指示灯 | 1 | set | 3.20 | 3.20 | 嘉立创SMT基础库/淘宝样书 |
| 3D打印防溅水斜面前控制面板外壳 | PETG/ABS 黑色哑光 96x48mm 20°倾角 含滴水檐与硅胶垫槽 | 1 | set | 12.00 | 12.00 | 自打耗材约45g PETG 或嘉立创三维猴代打 |
| M3x8 不锈钢沉头螺丝与热熔铜螺母 | M3x8 304螺丝x4 + M3x4x5 滚花铜螺母x4 + 2mm防水胶条 | 1 | set | 3.50 | 3.50 | 淘宝标准件 |
| 5V 2A USB-C 电源适配器与数据线 | 3C认证 5V/2A 控制板独立SELV低压供电 | 1 | set | 12.00 | 12.00 | 淘宝/京东自购或利旧手机充电头 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 24 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 17 个嵌入式固件源码与测试文件
- `software/` — 19 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/cleantimer-front-panel.glb`](hardware/3d-models/cleantimer-front-panel.glb)
- [`hardware/3d-models/enclosure/cleantimer-front-panel.glb`](hardware/3d-models/enclosure/cleantimer-front-panel.glb)
- [`hardware/pcb/manufacturing/gerbers/cleantimer-ultra-gerbers.zip`](hardware/pcb/manufacturing/gerbers/cleantimer-ultra-gerbers.zip)

## 预览图集 / Gallery

![desktop-fault-drill.png](docs/images/desktop-fault-drill.png)
![desktop-fault-drill.png](docs/images/desktop-fault-drill.png)
![desktop-running.png](docs/images/desktop-running.png)
![desktop-running.png](docs/images/desktop-running.png)
![mobile-view.png](docs/images/mobile-view.png)
![mobile-view.png](docs/images/mobile-view.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
