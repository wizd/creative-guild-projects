# #63 联网手冲咖啡流速称与云端风味日志（BrewFlow） / BrewFlow: Connected Pour-Over Coffee Flow Scale & Brew Journal

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![BrewFlow: Connected Pour-Over Coffee Flow Scale & Brew Journal](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![内部结构透视与开盖视图](docs/images/interior.jpg)

*内部结构透视与开盖视图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/brewflow_main__3d_top.png" alt="PCB 3D PCBA 正面渲染（70×45mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（70×45mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/brewflow_main__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（70×45mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（70×45mm · 2层）</sub> |
| <img src="docs/images/software-pcb-overview.png" alt="PCB 2D 正面 / 布局图（Software Pcb Overview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Software Pcb Overview）</sub> |   |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/mould.png" alt="零件排布与下料工艺图（Mould）" width="420" /><br/><code>Step 01</code> <sub>零件排布与下料工艺图（Mould）</sub> | <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 02</code> <sub>多视角与结构工程表（Sheet）</sub> |


### 软件与控制台界面

![软件界面与硬件总览（Software + PCB Overview）](docs/images/software-pcb-overview.png)

*软件界面与硬件总览（Software + PCB Overview）*
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：BrewFlow 联网手冲咖啡流速称与云端风味日志：132 × 132 × 21 mm 防滴溅波纹硅胶秤盘配 25° 烟色斜面操作台与 1 kg 平行梁传感器，ESP32-S3 实时计算克重/流速/粉水比并通过 WebSocket 同步至自托管风味日志与冲煮曲线 Web 应用。
- **English**：BrewFlow connected pour-over coffee flow-rate scale (132 × 132 × 21 mm splash-resistant deck, 25° angled display, 1 kg load cell) with ESP32-S3 KiCad PCB, real-time weight/flow firmware, and self-hosted brew curve & tasting journal web app.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 联网服务 / Online Service (`online-service`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥283 |
| 当前状态 / Status | 完整交付 (CadQuery 132mm 防滴溅秤体外壳 + ESP32-S3/HX711 KiCad PCB + 实时流速固件 + 自托管云端风味日志 App) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 底壳材料 | 耐热级 ASA 预留打印损耗 100g (Phase 1 chassis) | 1 | 份 | 9.00 | 9.00 | 淘宝耗材按 90 元/kg 折算 自有封闭设备打印 |
| 刚性承载盘 | 6061-T6 3mm 铝板 CNC 双面铣削留凸台及2×90度沉孔 (Phase 1 bridge) | 1 | 件 | 85.00 | 85.00 | 本地机加工或嘉立创 CNC 小件估算 未含表面处理 |
| 套盘浇注料 | 耐温加成型硅胶 40A 含损耗按40g计 (Phase 1 ripple) | 1 | 份 | 7.20 | 7.20 | 淘宝小包装按 180 元/kg 折算 按供应商耐温报告选型 |
| 模具材料 | PLA 型腔与模芯打印材料预算 180g (Phase 1 tooling) | 1 | 份 | 11.70 | 11.70 | 按 65 元/kg 折算 模具可复用 |
| 模具定位紧固件 | M4×25 螺栓含螺母和垫片 | 4 | 组 | 0.65 | 2.60 | 五金散买 模具工装专用 |
| 模具辅助耗材 | 兼容加成硅胶的封孔剂和脱模剂 | 1 | 份 | 4.00 | 4.00 | 淘宝模型耗材 按单次用量分摊 |
| 烟色透光面盖 | PC 110×22×1.2 R4 雕刻填色及背面遮光 (Phase 1 lens) | 1 | 片 | 22.00 | 22.00 | 本地图文或 CNC 加工 询价时注明光学透过率 |
| 触控电极 | 背胶铜箔圆片 Ø12 带引线 (左TIMER/右TARE) | 2 | 片 | 0.80 | 1.60 | 淘宝铜箔手工裁切 绝缘封装 |
| USB软塞 | TPU 85A 试配件含数次试打 (Phase 1 stopper) | 1 | 件 | 1.20 | 1.20 | 自打 按 2-3 个尺寸试样估算 |
| 面盖与屏幕粘结 | 0.20mm 连续密封胶带及 0.15mm 屏用胶框 | 1 | 组 | 4.00 | 4.00 | 淘宝电子维修胶带 按使用量计 |
| 电池固定与走线 | 0.4mm 电池胶和 PI 绝缘胶带及线扣 | 1 | 组 | 3.00 | 3.00 | 淘宝电子装配耗材 |
| 梁式传感器 | 1kg 平行梁 80×12.7×12.7 两端各2个M4 孔距10距端5 | 1 | 只 | 28.00 | 28.00 | 淘宝称重传感器 先索取尺寸图确认全M4牙型 |
| 梁端紧固件 | M4×10 不锈钢 90度沉头 头径≤8.6mm | 4 | 枚 | 0.45 | 1.80 | 五金散买 核对牙深和头高 |
| 主板紧固件 | M2×5 塑料用自攻螺钉 | 4 | 枚 | 0.20 | 0.80 | 淘宝五金 锁付 70×45mm 主板 |
| OLED裸屏 | 0.96英寸 128×64 26.7×19.26×1.55 30Pin FPC (SSD1306 I2C) | 1 | 片 | 14.00 | 14.00 | 淘宝裸屏 核对30Pin FPC排线方向 |
| 电池 | 1S 3.7V 1000mAh 含保护板成包外廓≤48×30×6mm (603048参考) | 1 | 只 | 23.00 | 23.00 | 选带合规保护板软包 含JST-PH 2P插头 |
| USB-C充电母座 | 5V输入 9×3.3低外形 带6线尾线及独立固定结构 | 1 | 组 | 6.00 | 6.00 | 淘宝连接器 含D+/D-/CC1/CC2/VBUS/GND尾线 |
| BrewFlow主板裸板 | 70×45×1.6mm 双层FR4 PCB 打样一批5片 (对齐MECHANICAL_INTERFACE.json) | 1 | 批 | 20.00 | 20.00 | 嘉立创常规双层板打样 见 production/brewflow_main_gerbers.zip |
| 主控无线模组(U0) | ESP32-C3-MINI-1-N4 4MB Flash BLE5.0+WiFi (LCSC C2838502) | 1 | 只 | 13.50 | 13.50 | 立创商城散买 对齐 production/jlcpcb_bom.csv |
| 24位称重ADC(U4) | HX711 SOP-16 支持JP1跳线80Hz高速模式 (LCSC C43656) | 1 | 只 | 2.80 | 2.80 | 立创商城散买 |
| 模拟低噪LDO与激励管(U3/Q1) | RT9013-33GB SOT-23-5 (C47773) + S8550 PNP (C2146) | 1 | 套 | 2.20 | 2.20 | 立创商城散买 独立AVDD模拟供电与AGND隔离 |
| 数字3.3V LDO(U2) | ME6211C33M5G-N SOT-23-5 500mA (LCSC C82942) | 1 | 只 | 0.80 | 0.80 | 立创商城散买 独立数字供电 |
| 锂电充电与电源路径(U1/Q2/D1) | TP4056 SOP-8 (C16581) + AO3401A P-MOS (C15127) + SS14 (C2480) | 1 | 套 | 2.60 | 2.60 | 立创商城散买 500mA安全充电+USB/电池自动切换 |
| USB ESD防护(U7) | USBLC6-2SC6 SOT-23-6 (LCSC C7519) | 1 | 只 | 0.90 | 0.90 | 立创商城散买 USB-C数据线浪涌静电保护 |
| 双通道电容触摸IC(U5/U6) | TTP223-BA6 SOT-23-6 (LCSC C80757) | 2 | 只 | 0.80 | 1.60 | 立创商城散买 左TIMER/右TARE独立电容按键 |
| OLED 30P FPC座(J_OLED_FPC) | 0.5mm间距 30Pin 卧贴 ZIF (LCSC C2856812) | 1 | 只 | 1.80 | 1.80 | 立创商城散买 直插裸屏排线 |
| 板载接插件与按键套装 | JST-PH 2P/4P 卧贴 + JST-GH 4P/6P 卧贴 + 轻触按键×2 | 1 | 套 | 5.50 | 5.50 | 立创商城散买 对应J_BAT/J_LC/J_USB/J_OLED_I2C/SW1-2 |
| 0603阻容与LED被动件套装 | 1%分压/反馈电阻+C0G抗混叠电容+OLED电荷泵电容+0Ω星形地桥(共48颗) | 1 | 套 | 6.80 | 6.80 | 立创商城散买 详见 production/jlcpcb_bom.csv |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 55 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 31 个嵌入式固件源码与测试文件
- `software/` — 29 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 4 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/checks/raw.glb`](hardware/3d-models/checks/raw.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/plates/core.3mf`](hardware/3d-models/plates/core.3mf)
- [`hardware/3d-models/plates/lens.3mf`](hardware/3d-models/plates/lens.3mf)
- [`hardware/3d-models/plates/matrix.3mf`](hardware/3d-models/plates/matrix.3mf)
- [`hardware/3d-models/plates/rigid.3mf`](hardware/3d-models/plates/rigid.3mf)
- [`hardware/3d-models/plates/soft.3mf`](hardware/3d-models/plates/soft.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/parts/bridge.step`](hardware/3d-models/parts/bridge.step)
- [`hardware/3d-models/parts/chassis.step`](hardware/3d-models/parts/chassis.step)
- [`hardware/3d-models/parts/lens.step`](hardware/3d-models/parts/lens.step)
- [`hardware/3d-models/parts/ripple.step`](hardware/3d-models/parts/ripple.step)
- [`hardware/3d-models/parts/stopper.step`](hardware/3d-models/parts/stopper.step)
- [`hardware/3d-models/tooling/core.step`](hardware/3d-models/tooling/core.step)
- [`hardware/3d-models/tooling/matrix.step`](hardware/3d-models/tooling/matrix.step)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![interior.jpg](docs/images/interior.jpg)
![mould.png](docs/images/mould.png)
![sheet.png](docs/images/sheet.png)
![software-pcb-overview.png](docs/images/software-pcb-overview.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
