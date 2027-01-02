# #90 自托管厨卫漏水与低温防冻传感告警系统（AquaGuard Hub） / AquaGuard Hub: Self-Hosted Wi-Fi Water Leak & Pipe Freeze Detector System

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![AquaGuard Hub: Self-Hosted Wi-Fi Water Leak & Pipe Freeze Detector System](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/aquaguard-sensor-pcb__3d_top.png" alt="PCB 3D PCBA 正面渲染（56×56mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（56×56mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/aquaguard-sensor-pcb__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（56×56mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（56×56mm · 2层）</sub> |
| <img src="docs/images/pcb-assembly.png" alt="PCB 2D 正面 / 布局图（Pcb Assembly）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Assembly）</sub> | <img src="hardware/pcb/aquaguard-sensor-pcb/preview/aquaguard-pcb-assembly.svg" alt="PCB 2D 正面 / 布局图（Aquaguard Pcb Assembly）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Aquaguard Pcb Assembly）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/desktop-alarm.png" alt="告警与异常状态界面（Desktop Alarm）" width="420" /><br/><code>Desktop</code> <sub>告警与异常状态界面（Desktop Alarm）</sub> | <img src="docs/images/desktop-normal.png" alt="软件与控制台界面（Desktop Normal）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Desktop Normal）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：厨卫软管爆裂、洗衣机排水倒灌与冬季地下室水管结冰往往发生在隐蔽角落。本项目汲取亚马逊/沃尔玛热销家庭安防品类（Wi-Fi 漏水与防冻传感器）的用户痛点与使用场景，打造 100% 独立原创、完全可自托管、无云端月费订阅 的 MIT 开源软硬件全栈方案： 机械套件（已交付于上游 Rev A）：Ø68 × 21 mm 厨卫防泼溅探测圆饼（底面 3 枚 316L 不锈钢探针 0.30 mm 离地 + 顶部集水斗双镀金针 + 60×1.5 mm 硅胶 O 圈 + 疏水 ePTFE 声膜 + 全封闭水滴电容静音区）及可选桌立声光网关壳体。
- **English**：Hidden leaks under kitchen sinks, behind washing machines, and freezing basement pipes cause severe property damage. Inspired by popular home-safety water leak & freeze detectors, AquaGuard Hub is a 100% original, MIT-licensed, fully self-hosted open-source stack with zero cloud subscriptions: See hardware/README.md, firmware/aquaguard-node/README.md, and software/aquaguard-server/README.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 联网服务 / Online Service (`online-service`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥158 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| M01 深蓝底壳材料 | 海军蓝 PETG 圆饼底托和网关背壳含余量 | 70 | g | 0.08 | 5.60 | 国内常规线材按 80 元每公斤分摊（结构设计 沿用） |
| M02 白色面壳材料 | 瓷白 PETG 两面壳和灯罩面片含余量 | 55 | g | 0.08 | 4.40 | 国内常规线材按 80 元每公斤分摊（结构设计 沿用） |
| M03 透光材料 | 半透明青色 PETG 灯窗和触控贴片 | 8 | g | 0.10 | 0.80 | 国内透光耗材按 100 元每公斤分摊（结构设计 沿用） |
| M04 底面接触探针 | 316L M3×0.5 头下长6 薄平头Ø6×0.70 外露面光洁 | 3 | pcs | 12.00 | 36.00 | 淘宝车件店小批试车估价 需核实离地 0.30±0.05mm |
| M05 探针紧固 | 不锈钢 M3 六角螺母 对边5.5 高2.4 | 3 | pcs | 0.18 | 0.54 | 淘宝不锈钢标准件散装 |
| M06 引线端片 | 镀锡铜环形端片 M3 孔3.4 外径6 厚0.4 带细引线 | 3 | pcs | 0.70 | 2.10 | 电子辅料店压接 引线绕开底层电池投影区 |
| M07 顶部滴水柱 | 镀金黄铜直针 Ø2×5 平端 双针密封粘接 | 2 | pcs | 2.00 | 4.00 | 淘宝镀金测试针或车件店 按长度截制并保护端面 |
| M08 支承脚 | 硬硅胶自粘圆垫 Ø5 含背胶受载厚1.00 | 3 | pcs | 0.30 | 0.90 | 1688 胶垫散买 到货按受力厚度筛选 |
| M09 密封环 | 硅橡胶 O 圈 内径60 线径1.5 约40 Shore A | 1 | pcs | 1.50 | 1.50 | 淘宝密封件店 压缩率约 22.67% |
| M10 声膜 | 疏水透声 ePTFE 带周边胶 裁成17×12 R1 厚约0.16 | 1 | pcs | 3.50 | 3.50 | 淘宝防水透声膜样片 按 puck_eptfe.dxf 裁切 |
| M11 网关防尘网 | 黑色声学网布 背胶周框55×27 厚约0.16 双让位（可选网关） | 1 | pcs | 1.50 | 1.50 | 淘宝音箱网布散料 按 gw_mesh.dxf 裁切 |
| M12 圆饼盖螺钉 | 不锈钢塑料用成形螺钉 M2.5×10 90°沉头 头径≤5 | 3 | pcs | 0.30 | 0.90 | 淘宝紧固件店 长度含头 锁入三柱 |
| M13 网关背螺钉 | 不锈钢塑料用成形螺钉 M2.5×16 盘头≤Ø4.8×1.8（可选网关） | 4 | pcs | 0.35 | 1.40 | 淘宝紧固件店 长度不含头 |
| M14 密封与固定 | 电子级中性密封胶及适配塑料的绝缘封孔涂料 小样分摊 | 1 | set | 6.00 | 6.00 | 淘宝电子胶 避开外露探头和透声膜中心 |
| M15 胶层与绝缘 | 0.05和0.10转移胶膜及0.25绝缘垫与聚酰亚胺固定带 | 1 | set | 3.00 | 3.00 | 淘宝胶带分摊 含电池仓底 0.25mm 绝缘垫 |
| E01 圆饼节点 PCB 裸板 | FR4 双面 Ø56.0×1.0mm 无铅喷锡/沉金 对齐 sensor_pcb.dxf | 1 | pcs | 5.00 | 5.00 | 嘉立创 5 片起订小批拼单分摊（含 6 处 NPTH 机械孔） |
| E02 无线主控模组 U1 | ESP32-C3-MINI-1-N4 4MB Flash RISC-V Wi-Fi 深度睡眠~5µA | 1 | pcs | 10.50 | 10.50 | 立创商城 LCSC C2838502 散买参考价 |
| E03 超低功耗升降压 U2 | TPS63900DSKR 75nA 静态电流 1.8-5.5V→3.3V WSON-10 | 1 | pcs | 9.80 | 9.80 | 立创商城 LCSC C2891358 兼容 2×AAA 与 14500 |
| E04 硬件漏水比较器 U3 | TLV3691IDCKR 75nA 纳安级比较器 SC70-5 (<50ms硬唤醒) | 1 | pcs | 2.80 | 2.80 | 立创商城 LCSC C2913202 散买参考价 |
| E05 防冻温湿度传感器 U4 | SHT40-AD1B-R2 ±0.2°C I2C DFN-4 休眠 80nA | 1 | pcs | 6.20 | 6.20 | 立创商城 LCSC C2975567 置板边缘减少热滞后 |
| E06 蜂鸣器升压驱动 U5 | PAM8904EJER 3×电荷泵 ~18Vpp BTL 驱动 QFN-12 | 1 | pcs | 3.60 | 3.60 | 立创商城 LCSC C2935912 关断<1µA 驱动百dB目标压电 |
| E07 电容触控芯片 U6 | TTP223-BA6 低功耗电容触控 SOT-23-6 测试/静音键 | 1 | pcs | 0.35 | 0.35 | 立创商城 LCSC C80757 配合固件湿手误触锁定 |
| E08 保护与采样半导体 | AO3401A×2 + PESD5V0S1BA×2 + 250mA PTC + 2.2µH电感 + 青色LED | 1 | set | 2.65 | 2.65 | 立创商城 C15127/C117513/C70096/C408335/C72043 散买汇总 |
| E09 阻容与电池座套包 | 0402/0603 电阻15颗(含10M/1M/200k)+电容9颗+JST-GH 2P卧贴座 | 1 | set | 3.10 | 3.10 | 立创商城基础库+C160390 散买汇总（详见 jlcpcb/BOM_JLCPCB.csv） |
| E10 圆饼压电蜂鸣器 BZ1 | 无源外驱压电蜂鸣器 Ø12×7.5mm以内 出声面朝 Ø7.0mm板孔 | 1 | pcs | 3.50 | 3.50 | 立创商城 LCSC C95297 背装避开电池投影 |
| E11 桌立声光网关电子套件(可选) | 62×68×1.6 PCB+ESP32+Ø23蜂鸣器+RGB灯+USB-C母座+5V1A隔离SELV电源 | 1 | set | 55.00 | 55.00 | 可选扩展：探测节点可 Wi-Fi 直连自托管服务 网关仅用于本地干区声光中继 |
| A01 默认电池方案 | 工厂制 2×AAA 碱性串联预接线包(带JST-GH插头 包络≤Ø10.5×45.5) | 1 | pack | 12.00 | 12.00 | 电池组店样品估价 首版推荐（到裸PCB净空4.30mm） |
| B01 备选电池方案 | 单节 14500 带外置保护板预接线包(包络≤Ø14.5×52.5 替代A01) | 1 | pack | 29.00 | 29.00 | 电池组店小批估价 与 A01 互斥 严禁壳内充电或超尺寸装配 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 65 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 20 个嵌入式固件源码与测试文件
- `software/` — 23 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/parts/hub_back.step`](hardware/3d-models/parts/hub_back.step)
- [`hardware/3d-models/parts/hub_face.step`](hardware/3d-models/parts/hub_face.step)
- [`hardware/3d-models/parts/light_lens.step`](hardware/3d-models/parts/light_lens.step)
- [`hardware/pcb/aquaguard-sensor-pcb/gerber/aquaguard-sensor-pcb-gerber-jlcpcb.zip`](hardware/pcb/aquaguard-sensor-pcb/gerber/aquaguard-sensor-pcb-gerber-jlcpcb.zip)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![desktop-alarm.png](docs/images/desktop-alarm.png)
![desktop-alarm.png](docs/images/desktop-alarm.png)
![desktop-normal.png](docs/images/desktop-normal.png)
![desktop-normal.png](docs/images/desktop-normal.png)
![pcb-assembly.png](docs/images/pcb-assembly.png)
![pcb-assembly.png](docs/images/pcb-assembly.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
