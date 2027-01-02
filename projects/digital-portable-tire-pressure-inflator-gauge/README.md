# #88 无线数显定压停机胎压表与充气控制器（AirGauge Tire） / AirGauge Tire: Digital Auto-Shutoff Portable Tire Pressure Gauge & Inflator Controller

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![AirGauge Tire: Digital Auto-Shutoff Portable Tire Pressure Gauge & Inflator Controller](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/airgauge_tire__3d_top.png" alt="PCB 3D PCBA 正面渲染（52×78mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（52×78mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/airgauge_tire__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（52×78mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（52×78mm · 2层）</sub> |
| <img src="docs/images/pcb-layout-preview.png" alt="PCB 2D 正面 / 布局图（Pcb Layout Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Layout Preview）</sub> | <img src="hardware/pcb/airgauge_pcb/pcb_preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Preview）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/airgauge-app-desktop-dark.png" alt="桌面端深色界面（Airgauge App Desktop Dark）" width="420" /><br/><code>Desktop</code> <sub>桌面端深色界面（Airgauge App Desktop Dark）</sub> | <img src="docs/images/airgauge-app-desktop-light.png" alt="桌面端浅色界面（Airgauge App Desktop Light）" width="420" /><br/><code>Desktop</code> <sub>桌面端浅色界面（Airgauge App Desktop Light）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：AirGauge Tire 汲取 Amazon 与 Walmart 车载电子畅销品类（便携式数显定压充气泵与胎压表）的真实用户痛点——夜间单手接管照明、戴手套盲操调压、低头直视斜角屏幕、消除微型气泵活塞脉动误停机、防止长时间空转过热烧泵，以及家庭多辆车/单车不同胎压快速切换——以 100% 独立原创 MIT 开源工程实现从 3D 分舱外壳到 KiCad 8/9 硬件电路、ESP-IDF 定压自动停机固件及浏览器多车型预设与校准工作台的完整闭环。
- **English**：Project Slug: digital-portable-tire-pressure-inflator-gauge AirGauge Tire addresses the top everyday usability gaps of portable digital tire inflators (inspired by the Amazon & Walmart Auto Electronics category): night-time illumination, glove-friendly controls, tilted readability, compressor piston-pulsation false shutoffs, continuous-duty thermal burnout, and managing multiple household vehicles/bicycles.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★★★ (5/5) |
| 估算成本 / Est. Cost | ¥411 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| A01 硬壳耗材 | ASA 1.75 mm 后壳面盖隔板斜框铭牌含支撑余量 | 0.15 | kg | 98.00 | 14.70 | 国内耗材零售分摊价 需封箱设备 冷样可改PLA |
| A02 软胶耗材 | TPU 95A 两握片四护角管夹和四键含余量 | 0.04 | kg | 128.00 | 5.12 | 国内耗材零售分摊价 |
| A03 屏窗 | 光学透明PC 37×38.5×1.5 R3.8 精切 | 1 | 片 | 8.00 | 8.00 | 淘宝板材小件加工预算 |
| A04 灯窗 | 扩散PC 21×9×1.8 R3.6 | 1 | 片 | 4.00 | 4.00 | 淘宝板材小件加工预算 |
| A05 壳螺丝 | 塑料用ST3×30 头径≤6 头高≤2.5 | 4 | 颗 | 0.35 | 1.40 | 1688五金散件折算 |
| A06 板螺丝 | M2.5规格塑料成形螺钉 长5 头径≤4.4 头高≤1.55 | 4 | 颗 | 0.45 | 1.80 | 淘宝小头五金 须核头型 |
| A07 粘贴耗材 | 0.15厚柔性背胶及中性PC相容边胶和遮光胶 | 1 | 份 | 6.00 | 6.00 | 小包装分摊 必做相容性试片 |
| A08 标记 | 白色填漆及细笔 | 1 | 份 | 2.00 | 2.00 | 刻字填色按用量分摊 |
| B01 穿板快接 | 金属M10×1穿板杆含螺母垫片 内螺母包络Ø18×5 | 1 | 套 | 19.00 | 19.00 | 淘宝气动件预算 复核有效夹距与额定压力 |
| B02 外部气管 | 外径8耐压软管带轮胎夹头及匹配插头 | 1 | 套 | 22.00 | 22.00 | 汽车工具零配件估价 按温压选型 |
| B03 内气路 | 耐温管及接头止回阀三通与微型泄压校准阀 | 1 | 套 | 32.00 | 32.00 | 气动件小批预算 含独立机械泄压与校准旁路 |
| B04 气泵 | 12V微型压缩泵 60×22×22以内（核实实测包络与温升） | 1 | 个 | 58.00 | 58.00 | 同级机芯预算 采购前须实测外形与工作周期 |
| B05 电池 | 成品3S1P 18650平排带保护板及温感 11.1V标称/12.6V上限 | 1 | 组 | 66.00 | 66.00 | 电池包打样估价 核实保护板和绝缘后外形 |
| B06 充电器 | 匹配成品电池组的隔离限流3S充电器 外置 | 1 | 个 | 26.00 | 26.00 | 合规成品估价 不在机身内直接大电流快充 |
| B07 安全辅料 | 线束 绝缘护套 抗振固定 隔热垫与防磨套 | 1 | 套 | 16.00 | 16.00 | 淘宝辅料预算 线径须按实测堵转电流复核 |
| B11 显示屏 | 1.54英寸240×240 ST7789方形TFT裸屏 12Pin 0.5mm FPC | 1 | 套 | 24.00 | 24.00 | 淘宝裸屏估价 31.4×33.4×2.2以内 |
| B13 应急灯 | 高亮白光LED灯珠模组 正面18×8以内 | 1 | 套 | 5.00 | 5.00 | 器件零售估价 需验证连续照明温升 |
| E01 控制板PCB | 52×78×1.6mm 双层FR4 2oz厚铜 沉金(ENIG) 4×Ø2.9 NPTH | 1 | 片 | 12.00 | 12.00 | 嘉立创2oz双层沉金打样单片分摊 严格匹配Phase1 DXF |
| E02 主控无线MCU | ESP32-C3-MINI-1-N4 RISC-V Wi-Fi/BLE 5.0 4MB (LCSC C2838502) | 1 | 颗 | 11.50 | 11.50 | 立创商城散片价 |
| E03 高精度气压传感器 | XGZP6847A1000KPG 0-1000kPa(0-145PSI) 0.5-4.5V带气嘴 (LCSC C2920046) | 1 | 颗 | 26.50 | 26.50 | 立创商城/原厂代理散买 |
| E04 16位精密ADC | ADS1115IDGSR VSSOP-10 I2C 16-bit ADC (LCSC C37593) | 1 | 颗 | 7.80 | 7.80 | 立创商城散片价 |
| E05 30A主泵MOSFET | IRL3803SPBF TO-263(D2PAK) 30V 140A 6mΩ (LCSC C109859) | 1 | 颗 | 6.20 | 6.20 | 立创商城大电流功率管 |
| E06 续流肖特基二极管 | MBRB1045CT/SS54 SMC 45V 10A 气泵续流保护 (LCSC C2480) | 1 | 颗 | 1.80 | 1.80 | 立创商城散片价 |
| E07 隔离光耦与门极驱动 | EL817S-C(C82315) + TC4427AEUA(C29085) 1.5A低边驱动组合 | 1 | 套 | 4.60 | 4.60 | 立创商城散片合计 |
| E08 3S硬件欠压保护IC | LM393DR(C7950) + TL431CDBZR(C181103) 9.3V硬件UVLO比较器 | 1 | 套 | 1.50 | 1.50 | 立创商城散片合计 |
| E09 电源管理IC | TPS54302DDCR 3A同步降压(C9196) + AMS1117-5.0模拟LDO(C6186) + 10uH电感(C167220) | 1 | 套 | 5.40 | 5.40 | 立创商城散片合计 |
| E10 I2C扩展与辅助驱动 | PCF8574T(C14141) + 2×AO3400A(C20917) 泄压阀与LED PWM驱动 | 1 | 套 | 3.20 | 3.20 | 立创商城散片合计 |
| E11 过流熔断与浪涌ESD | 25A 32V 6125贴片保险丝(C182442) + SMBJ15A(C78383) + SS34(C8678) + USBLC6-2SC6(C7519) | 1 | 套 | 4.80 | 4.80 | 立创商城防护器件合计 |
| E12 贴片轻触开关 | 6×6×2.5mm 贴片轻触开关 TS-1187A 行程≤0.5mm (LCSC C318884) | 4 | 颗 | 0.55 | 2.20 | 立创商城散买 1:1对齐Phase1四键中心 |
| E13 板载连接器套件 | USB-C 16P(C165948) + 12P 0.5mm FPC座(C2856799) + 2×JST-PH 2P(C157929) + 大电流焊盘端子 | 1 | 套 | 5.50 | 5.50 | 立创商城连接器散买合计 |
| E14 精密阻容无源套件 | 0.1%采样电阻(10k/15k) + 1%贴片电阻24颗 + MLCC电容13颗 + 磁珠BLM18AG601 | 1 | 套 | 6.80 | 6.80 | 立创商城基础库及精密电阻包 |
| C01 可选转接件 | M10×1转1/8-27 NPT外置额定金属转接头 | 1 | 个 | 12.00 | 12.00 | 仅NPT方案另购 先核对公母端和密封方式 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 76 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 18 个嵌入式固件源码与测试文件
- `software/` — 16 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/checks/envelopes.step`](hardware/3d-models/checks/envelopes.step)
- [`hardware/3d-models/parts/badge.step`](hardware/3d-models/parts/badge.step)
- [`hardware/pcb/airgauge_pcb/manufacturing/airgauge_tire_gerbers.zip`](hardware/pcb/airgauge_pcb/manufacturing/airgauge_tire_gerbers.zip)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![airgauge-app-desktop-dark.png](docs/images/airgauge-app-desktop-dark.png)
![airgauge-app-desktop-dark.png](docs/images/airgauge-app-desktop-dark.png)
![airgauge-app-desktop-light.png](docs/images/airgauge-app-desktop-light.png)
![airgauge-app-desktop-light.png](docs/images/airgauge-app-desktop-light.png)
![pcb-layout-preview.png](docs/images/pcb-layout-preview.png)
![pcb-layout-preview.png](docs/images/pcb-layout-preview.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
