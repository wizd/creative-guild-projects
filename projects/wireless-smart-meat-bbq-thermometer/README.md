# #85 无线双探针智能烤肉烹饪温度计底座（RoastProbe BLE） / RoastProbe BLE: Wireless Dual-Probe Smart Meat & BBQ Thermometer Hub

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![RoastProbe BLE: Wireless Dual-Probe Smart Meat & BBQ Thermometer Hub](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/roastprobe-ble__3d_top.png" alt="PCB 3D PCBA 正面渲染（103.4×51.4mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（103.4×51.4mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/roastprobe-ble__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（103.4×51.4mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（103.4×51.4mm · 2层）</sub> |
| <img src="docs/images/pcb_preview.png" alt="PCB 2D 正面 / 布局图（Pcb Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Preview）</sub> | <img src="hardware/pcb/roastprobe-pcb/manufacturing/pcb_preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Preview）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/dashboard_desktop_dark_alert.png" alt="告警与异常状态界面（Dashboard Desktop Dark Alert）" width="420" /><br/><code>Desktop</code> <sub>告警与异常状态界面（Dashboard Desktop Dark Alert）</sub> | <img src="docs/images/dashboard_desktop_light.png" alt="桌面端浅色界面（Dashboard Desktop Light）" width="420" /><br/><code>Desktop</code> <sub>桌面端浅色界面（Dashboard Desktop Light）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：本项目灵感源自亚马逊热销的智能无线烤肉温度计品类（如 MEATER+、ThermoPro 等产品的常见厨房痛点：灶台空间局促、双探针通道易混淆、肉芯熟度难以把握且出炉余温极易烤老），采用 100% 独立原创 MIT 开源架构，完整交付 机械结构接口 + 电子硬件 KiCad 8 硬件电路 + ESP32-C3 固件 + 浏览器智能烹饪仪表盘 全栈工程： % 机械-电子精准对齐：PCB 外形严格按 机械结构 MECHANICAL_INTERFACE.json 生成（103.4 × 51.4 × 1.6 mm，四角 R4，配合 104 × 52 mm 腔体留 0.30 mm 间隙），4 × M2.5 固定孔（96 × 44 mm）、3 颗轻触按键、顶部双 2.5 mm 探针母座（±25 mm）、右侧 US。
- **English**：Dual-Mode 0–300 °C (±0.5 °C) Sensor Front-End: Populated baseline uses an ADS1115 16-bit I2C ADC + REF3025 2.500 V ±0.2% reference + 0.1% bridge resistors for dual food-contact PT1000 probes (exact IEC 60751 Callendar-Van Dusen inversion).

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥221 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| M01 硬件打印料 | PETG 石墨绿与米白 含支撑及试模预算 | 0.16 | kg | 65.00 | 10.40 | 淘宝常规国产线材按耗用量估算（结构设计 壳体与支架） |
| M02 窗片 | 透明硬化 PC 63×42×2.2 R6.8 背印遮光 | 1 | 片 | 14.00 | 14.00 | 淘宝小件 CNC 试切估值 丝印可改贴膜 |
| M03 磁铁 | 防腐镀层 N52 轴向充磁 Φ10×3 | 4 | 颗 | 1.50 | 6.00 | 1688 磁材零售折算 需验实吸力并环氧封固 |
| M04 热熔铜螺母 | M2.5 外径3.6 长4 直纹或斜纹 | 4 | 颗 | 0.30 | 1.20 | 淘宝小规格嵌件 对应 PCB 96×44mm 孔距 |
| M05 机螺钉 | M2.5×5 低圆头不锈钢 | 4 | 颗 | 0.15 | 0.60 | 淘宝不锈钢紧固件 |
| M06 支架轴 | 不锈钢光轴 Φ2×42 去毛刺 | 1 | 支 | 1.80 | 1.80 | 淘宝模型轴 可切料 |
| M07 轴向阻尼垫 | 硅胶平垫 内2.2 外4.8 厚0.55 试配 | 2 | 片 | 0.50 | 1.00 | 淘宝薄片冲切或手工制片 |
| M08 键膜与胶塞 | 耐油硅胶试料 40A 含配胶损耗 | 0.035 | kg | 160.00 | 5.60 | 淘宝模具胶按实际消耗分摊（配合 结构设计 seals/mold.3mf） |
| M09 结构粘接 | 双组份环氧 用于轴座及磁铁 | 1 | 份 | 3.50 | 3.50 | 淘宝小包装分摊 |
| M10 密封材料 | 电子级中性密封胶及硅胶底涂和镜片胶 | 1 | 份 | 6.50 | 6.50 | 淘宝分摊 先做材料相容性试片 |
| M11 束线件 | 硅胶束带 固定针柄和余线 | 2 | 条 | 0.75 | 1.50 | 1688 或淘宝散买 |
| M12 模具定位 | M3×20 配螺母及垫片 | 4 | 套 | 0.45 | 1.80 | 淘宝试模用 可复用 |
| E01 食品级双探针 | 食品接触级 304/316 不锈钢 PT1000 Φ3×100mm 耐高温线 0.8m 2.5mm 细肩插头 (0–300°C) | 2 | 支 | 36.00 | 72.00 | 淘宝定制食品级测温探头 需温限与食品接触认证 |
| E02 双层 PCB 裸板 | 103.4×51.4×1.6mm R4 FR4 双层板 (匹配 104×52mm 腔体) | 1 | 片 | 10.00 | 10.00 | 嘉立创 5片小批打样均摊（含 Gerbers/Drill） |
| E03 主控无线模组 (U1) | ESP32-C3-MINI-1-N4 Wi-Fi + BLE 5.0 4MB Flash (LCSC C2838502) | 1 | 颗 | 11.50 | 11.50 | 立创商城散买单价 兼容 ESP-IDF v5.x |
| E04 精密测温 ADC (U2) | ADS1115IDGSR 16位 4通道 I2C ADC (VSSOP-10 LCSC C37593) | 1 | 颗 | 9.80 | 9.80 | 立创商城散买（可选改贴双 MAX31855K C51624 走 K 型热电偶） |
| E05 精密电压基准 (U5) | REF3025AIDBZR 2.500V ±0.2% 低漂移基准 (SOT-23 LCSC C34987) | 1 | 颗 | 3.80 | 3.80 | 立创商城散买 用于 PT1000 精密分压桥 |
| E06 稳压与输入保护 | ME6211C33M5G(C82942) + USBLC6-2SC6(C7519) + SS34(C8678) + 500mA PTC(C369159) | 1 | 套 | 4.50 | 4.50 | 立创商城散买 SELV 5V 0.5A 限流与 ESD 保护 |
| E07 90dB 蜂鸣器与驱动 | MLT-8530 8.5×8.5mm 4kHz ≥90dB SMD 蜂鸣器(C94599) + MMBT3904 + 1N4148WS | 1 | 套 | 3.20 | 3.20 | 立创商城散买（BZ1/Q1/D2） |
| E08 2.13 英寸显示屏与座 | 2.13 英寸高对比 OLED/LCD 模组 (56×30×5mm) + 12P FPC座(C2856806) + 8P 排针 | 1 | 套 | 48.00 | 48.00 | 淘宝打样屏 + 立创连接器（J4/J5） |
| E09 双 2.5mm 探针母座 | PJ-207 低矮 2.5mm TRS 插座 Φ5 鼻端 (LCSC C2906127) | 2 | 只 | 2.20 | 4.40 | 立创商城（J2/J3 精确对齐顶部 ±25mm 开孔） |
| E10 USB-C 受电数据座 | TYPE-C-31-M-12 16Pin USB2.0 贴片母座 (LCSC C165948) | 1 | 只 | 1.20 | 1.20 | 立创商城（J1 精确对齐右侧 +u 开口） |
| E11 轻触按键 (SW1–SW3) | PTS526 5×5×2.5mm 贴片轻触开关 行程≤0.2mm (LCSC C318884) | 3 | 只 | 0.65 | 1.95 | 立创商城（对齐硅胶三键中心） |
| E12 精密基准电阻 (R10–R13) | 2.00kΩ / 1.00kΩ 0.1% 25ppm 0603 薄膜电阻 (C2897156 / C4410) | 4 | 颗 | 0.45 | 1.80 | 立创商城 保障 0–300°C ±0.5°C 测温精度 |
| E13 阻容与状态灯包 | 0603/0805 电容(C1–C9) + 1%电阻(R1–R9/R14–R15/R18–R19) + 0Ω跳线(JP1–JP4) + LED1 | 1 | 包 | 4.50 | 4.50 | 立创商城常规基础库 SMT 散件打包估值 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 68 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 16 个嵌入式固件源码与测试文件
- `software/` — 17 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/variants/seals/assembly.glb`](hardware/3d-models/variants/seals/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/seals/mold.3mf`](hardware/3d-models/seals/mold.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/checks/reference_only.step`](hardware/3d-models/checks/reference_only.step)
- [`hardware/3d-models/parts/bearing_L.step`](hardware/3d-models/parts/bearing_L.step)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![dashboard_desktop_dark_alert.png](docs/images/dashboard_desktop_dark_alert.png)
![dashboard_desktop_dark_alert.png](docs/images/dashboard_desktop_dark_alert.png)
![dashboard_desktop_light.png](docs/images/dashboard_desktop_light.png)
![dashboard_desktop_light.png](docs/images/dashboard_desktop_light.png)
![pcb_preview.png](docs/images/pcb_preview.png)
![pcb_preview.png](docs/images/pcb_preview.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
