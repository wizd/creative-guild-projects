# #93 零云端局域网隐私母婴与宠物看护仪（NurseryGuard Local） / NurseryGuard Local: Zero-Cloud LAN Privacy Baby & Pet Video/Cry Monitor

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![NurseryGuard Local: Zero-Cloud LAN Privacy Baby & Pet Video/Cry Monitor](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/nurseryguard-main__3d_top.png" alt="PCB 3D PCBA 正面渲染（62×62mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（62×62mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/nurseryguard-main__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（62×62mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（62×62mm · 2层）</sub> |
| <img src="hardware/pcb/renders/pcb-preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Preview）</sub> |   |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/desktop-cry-alert.png" alt="告警与异常状态界面（Desktop Cry Alert）" width="420" /><br/><code>Desktop</code> <sub>告警与异常状态界面（Desktop Cry Alert）</sub> | <img src="docs/images/desktop-dark.png" alt="桌面端深色界面（Desktop Dark）" width="420" /><br/><code>Desktop</code> <sub>桌面端深色界面（Desktop Dark）</sub> |
| <img src="docs/images/desktop-light.png" alt="桌面端浅色界面（Desktop Light）" width="420" /><br/><code>Desktop</code> <sub>桌面端浅色界面（Desktop Light）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：本项目汲取大众零售热销母婴/室内看护品类（如 Infant Optics DXR-8 Pro、Wyze Cam Pan 的桌面云台与本地监护体验方向）的真实家庭痛点：市面主流看护摄像头强制绑定云端服务器与月费订阅，且软件“关闭镜头”无法让家长肉眼确认是否真正遮挡。 NurseryGuard Local 提供 100% 独立原创、MIT 开源的软硬一体方案（机械结构 + 电子硬件 硬件电路、离线固件与自托管家长 Web 控制台）：
- **English**：Inspired by popular retail baby and indoor security monitor form factors (such as Infant Optics DXR-8 Pro and Wyze Cam Pan), NurseryGuard Local solves the biggest parent privacy pain points — mandatory cloud subscriptions and software-only privacy toggles — with a 100% original, MIT-licensed, zero-cloud LAN open-source system: % LAN-Only, Zero Cloud: Both ESP32-S3 firmware and the Node 22 + SQLite web console en.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 联网服务 / Online Service (`online-service`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥342 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 主体耗材 | 奶油白及薄荷绿 PLA 含支撑余量 | 145 | g | 0.08 | 11.60 | 机械｜淘宝零售约80元/kg按耗用量 |
| 前脸耗材 | 深蓝黑 PLA 含试印 | 16 | g | 0.09 | 1.44 | 机械｜淘宝小卷折算 |
| 拨片及轴耗材 | 珊瑚色 PLA 实心 | 3 | g | 0.10 | 0.30 | 机械｜淘宝分装折算 |
| 扩散环耗材 | 乳白半透 PLA | 4 | g | 0.12 | 0.48 | 机械｜淘宝分装折算 |
| 防滑圈耗材 | TPU 95A 或同尺寸硅胶冲切 | 5 | g | 0.16 | 0.80 | 机械｜淘宝耗材折算 |
| 压载钢环 | 外43内20厚5去毛刺约44.7克 | 1 | 件 | 9.00 | 9.00 | 机械｜淘宝钢板激光切割小单估算 |
| 相机螺母 | 1/4-20 UNC 对边11.11厚5.56 | 1 | 颗 | 1.20 | 1.20 | 机械｜淘宝英制标准件 |
| 主板螺丝 | M2.5×6 塑料成型螺钉 | 4 | 颗 | 0.12 | 0.48 | 机械｜1688紧固件小包分摊 |
| 模组螺丝 | M2×6 塑料成型螺钉 | 4 | 颗 | 0.10 | 0.40 | 机械｜1688紧固件小包分摊 |
| 左轴热熔螺母 | M3 外径4.2长4.0 | 1 | 颗 | 0.45 | 0.45 | 机械｜淘宝黄铜嵌件 |
| 左轴螺丝 | M3×8 低头头径≤6.4头高≤2.2 | 1 | 颗 | 0.35 | 0.35 | 机械｜淘宝不锈钢紧固件 |
| 摩擦垫 | 左右各一片 外10内4及外12内8.6 厚0.4 | 1 | 组 | 2.00 | 2.00 | 机械｜淘宝耐磨纤维或尼龙片冲切 |
| 转盘止推垫 | PTFE 外42内18厚0.4 | 1 | 片 | 2.50 | 2.50 | 机械｜淘宝薄片裁切 |
| 遮光与阻尼辅材 | 绝缘遮光铝复合膜总厚≤0.05及薄滑轨毡 | 1 | 组 | 2.80 | 2.80 | 机械｜淘宝相机维修材料分摊 |
| 绝缘及粘接材料 | 绝缘膜双组份环氧柔性胶和防尘网 | 1 | 组 | 6.00 | 6.00 | 机械｜淘宝小包装按耗用量 |
| 主控PCB空板 | Ø62×1.6mm 双层FR-4 绿油白字 单面贴片(含Gerber) | 1 | 批 | 20.00 | 20.00 | 电子｜嘉立创5片样单均摊预算 |
| 主控模组(U1) | ESP32-S3-WROOM-1-N16R8 (16MB Flash + 8MB PSRAM) | 1 | 颗 | 24.50 | 24.50 | 电子｜立创商城 C2913202 |
| DVP摄像头与排线(J_CAM) | OV2640广角无IR截止模组 + 24Pin 0.5mm FPC座与延长排线 | 1 | 套 | 28.00 | 28.00 | 电子｜淘宝模组 + 立创 C2856812(可升级OV5640) |
| 数字麦克风(J_MIC) | INMP441 I2S MEMS 数字麦克风小板及6Pin线束 | 1 | 套 | 8.50 | 8.50 | 电子｜淘宝/立创散买 装于球顶拾音孔 |
| 功放芯片与扬声器(U5/J_SPK) | MAX98357AETE+T QFN-16 I2S功放 + 8Ω 1W腔体小喇叭 | 1 | 套 | 14.50 | 14.50 | 电子｜立创商城 C910544 + 淘宝小喇叭 |
| 温湿度传感器(J_SHT40) | SHT40-AD1B 传感器小板(10×6mm)及4Pin线束 | 1 | 套 | 14.00 | 14.00 | 电子｜立创商城/淘宝 装于+Y独立通风隔舱 |
| 近红外补光灯(J_IR) | 940nm Ø5mm 无红曝红外LED 4颗 + 隔光套 + GL5528光敏电阻 | 1 | 套 | 4.20 | 4.20 | 电子｜立创商城 含JP_IR_EN安全跳线(默认断开) |
| 物理隐私微动开关(J_PRIVACY) | 超薄贴片行程微动开关及2Pin线束(闭合拉低GPIO45) | 1 | 套 | 2.20 | 2.20 | 电子｜立创商城/淘宝 联动Phase1实体滑盖 |
| 电源与保护芯片(U2/U3/U4/D1/F1/D2) | SY8089AAAC 3.3V/2A降压 + XC6206 2.8V/1.2V + USBLC6 ESD + 1.5A PPTC + SMBJ5.0A TVS | 1 | 套 | 7.80 | 7.80 | 电子｜立创商城散件(见jlcpcb-bom.csv) |
| USB-C座与无源件(J_USBC/Q1/Q2/R/C) | TYPE-C-31-M-12 16Pin母座 + AO3400A×2 + JST-SH座×7 + 0603/0805阻容电感按键 | 1 | 套 | 9.50 | 9.50 | 电子｜立创商城散件(见jlcpcb-bom.csv) |
| 暖白夜灯灯带(J_LIGHT) | 5V 2700K 窄柔性暖白灯条(宽≤3mm 长约220mm) | 1 | 段 | 7.50 | 7.50 | 电子｜淘宝窄条灯 装于halo扩散环内 |
| 合规外置电源 | 3C/UL认证隔离5V 2A SELV适配器 + 细头USB-C线(≥1.5m) | 1 | 套 | 28.00 | 28.00 | 电子｜正规零售渠道 严禁引入市电入壳 |
| 外置夹臂 | 额定承载标明的1/4-20摄影夹臂配独立防坠绳 | 1 | 套 | 48.00 | 48.00 | 选配｜淘宝摄影夹臂 仅限远离婴儿床≥1m台架 |
| 水平与俯仰电驱套件 | Ø10微步进/减速电机及驱动反馈预算 | 1 | 套 | 85.00 | 85.00 | 选配｜淘宝微电机 须另行设计支架与限流保护 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 63 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 16 个嵌入式固件源码与测试文件
- `software/` — 16 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/interface-fit.step`](hardware/3d-models/interface-fit.step)
- [`hardware/3d-models/parts/base.step`](hardware/3d-models/parts/base.step)
- [`hardware/pcb/manufacturing/nurseryguard-gerbers.zip`](hardware/pcb/manufacturing/nurseryguard-gerbers.zip)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![desktop-cry-alert.png](docs/images/desktop-cry-alert.png)
![desktop-cry-alert.png](docs/images/desktop-cry-alert.png)
![desktop-dark.png](docs/images/desktop-dark.png)
![desktop-dark.png](docs/images/desktop-dark.png)
![desktop-light.png](docs/images/desktop-light.png)
![desktop-light.png](docs/images/desktop-light.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
