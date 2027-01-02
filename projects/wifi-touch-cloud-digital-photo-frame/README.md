# #92 零订阅家庭 Wi-Fi 云端电子相框（MemoFrame WiFi） / MemoFrame WiFi: Zero-Subscription Self-Hosted Family Wi-Fi Digital Photo Frame

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![MemoFrame WiFi: Zero-Subscription Self-Hosted Family Wi-Fi Digital Photo Frame](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![整机外观主视觉渲染](docs/images/hero.jpg)

*整机外观主视觉渲染*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/memoframe-carrier__3d_top.png" alt="PCB 3D PCBA 正面渲染（90×60mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（90×60mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/memoframe-carrier__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（90×60mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（90×60mm · 2层）</sub> |
| <img src="docs/images/07-pcb-top.png" alt="PCB 2D 正面 / 布局图（Pcb Top）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Top）</sub> | <img src="docs/images/08-pcb-bottom.png" alt="PCB 2D 背面图（Pcb Bottom）" width="420" /><br/><code>2D 背面</code> <sub>PCB 2D 背面图（Pcb Bottom）</sub> |
| <img src="hardware/pcb/renders/pcb-bottom.svg" alt="PCB 2D 背面图（Pcb Bottom）" width="420" /><br/><code>2D 背面</code> <sub>PCB 2D 背面图（Pcb Bottom）</sub> | <img src="hardware/pcb/renders/pcb-top.svg" alt="PCB 2D 正面 / 布局图（Pcb Top）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Top）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="docs/images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：本项目灵感源自 Amazon 与 Walmart 电子礼品类常年热销的 Wi-Fi 电子相框品类（如 Skylight Frame / Nixplay 等产品方向），针对家庭用户最关心的四大痛点提供 100% 独立原创、MIT 开源、零月费订阅、数据全归自己掌控 的完整软硬件方案： 拒绝永久月费：彻底脱离云厂商按年收费的订阅墙，家庭照片全部存在自家局域网 / NAS / 树莓派 SQLite 与本地目录中。
- **English**：Inspired by the popular Wi-Fi family digital photo frame category on Amazon and Walmart (such as Skylight Frame and Nixplay), MemoFrame WiFi is a 100% independently designed, MIT-licensed, zero-subscription, self-hosted hardware + software solution: Zero Monthly Fees & Full Privacy: All family photos stay on your own Raspberry Pi, home server, or NAS inside SQLite + local WebP storage—no cloud lock-in and no rec.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 联网服务 / Online Service (`online-service`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥497 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 01 外框 | 浅橡木色 PETG 1.75 mm 含余料（结构设计 3MF/STL） | 0.125 | kg | 68.00 | 8.50 | 淘宝耗材零切折算 可用木纹转印处理 |
| 02 卡纸 | 亚麻白 PETG 1.75 mm（结构设计 双层斜切嵌片） | 0.020 | kg | 60.00 | 1.20 | 淘宝耗材折算 |
| 03 背盖及 04 支架 | 桉叶绿 PETG 含支撑损耗（结构设计 旋扣结构） | 0.120 | kg | 65.00 | 7.80 | 淘宝耗材折算 |
| 触控显示组件 | 7 英寸 1024×600 IPS 电容触控 5V 低背 HDMI+USB 驱动一体或软排线折叠套件 | 1 | 套 | 169.00 | 169.00 | 淘宝小屏模组散买估价 须核对 165×100×5 mm 封装图 |
| 主控板 | Raspberry Pi Zero 2 W 无排针 512MB（或兼容 ESP32-S3/P4 显示主板） | 1 | 片 | 128.00 | 128.00 | 淘宝开发板零售估价；选配 P4 时移除此项与专用线材 |
| 系统存储卡 | 32 GB 高耐久 microSD（建议工业级/监控级） | 1 | 张 | 28.00 | 28.00 | 国内存储零售估价 |
| 扩展载板 PCB | MemoFrame 90×60 mm 2层 FR-4 1.2 mm 沉金/喷锡绿油（82×52 & 58×23 双孔距） | 1 | 片 | 12.00 | 12.00 | 嘉立创 5 片打样折算单片 详见 hardware/manufacturing/memoframe-carrier-gerber.zip |
| 扩展载板 SMT 物料 | 38 颗贴片器件（USB-C/3A PTC/TVS/SY6280/AP2112K/AO3400A/NS4150B/2×微动/40P低背座等） | 1 | 套 | 26.50 | 26.50 | 立创商城配单及经济型贴片摊销 详见 hardware/manufacturing/jlc-bom.csv |
| 远置 BH1750 探头组 | 3.3V BH1750FVI 小板配 4P JST-SH 1.0mm 软引线及 Ø4.8mm 透光片 | 1 | 套 | 7.50 | 7.50 | 立创商城/淘宝 接载板 J3 并贴装至后盖 [77 |
| 1W 提示音扬声器 | 8Ω 1W 超薄腔体喇叭（20×14×4 mm 带 JST-GH 1.25mm 2P 端子线） | 1 | 只 | 6.50 | 6.50 | 淘宝/1688 接载板 J5 NS4150B 功放输出 |
| 视频连接线 | Mini HDMI 转匹配屏端的短 FPC 低背接头 10–15 cm | 1 | 套 | 24.00 | 24.00 | 淘宝软排线定向选型 注意插头高度 ≤5.5 mm |
| 触控连接线 | Micro USB OTG 主机短软线转屏端 USB 触控接口 | 1 | 条 | 9.50 | 9.50 | 淘宝短线 按屏端定向选购 防 VBUS 反灌 |
| 背光调光线束 | 4P JST-SH 1.0 mm 10 cm 硅胶软线（载板 J4 至屏端背光 PWM 接口） | 1 | 条 | 3.50 | 3.50 | 淘宝/立创商城 |
| 外置电源适配器 | 认证隔离式 SELV 5 V 3 A 含额定 3 A USB-C 电源线 | 1 | 套 | 39.00 | 39.00 | 国内 3C 认证品牌电源零售估价 禁止使用高压 PD 诱骗 |
| 合盖螺钉 | 塑料用 2.5×10 mm 沉头螺钉（头径 ≤5.2 mm） | 6 | 颗 | 0.20 | 1.20 | 1688 五金小包折算 |
| 主板紧固组 | M2.5×8 沉头螺钉配 2 mm 尼龙绝缘隔柱和薄螺母 | 4 | 套 | 0.65 | 2.60 | 淘宝尼龙隔柱及五金 依 1.2 mm 板厚实配 |
| 旋座紧固组 | M3×10 低圆头螺钉（外径 5.5–6.0 mm）配内侧防转螺母 | 3 | 套 | 0.80 | 2.40 | 淘宝五金 头下长度 10 mm |
| 绝缘与粘接耗材 | 0.25 mm 屏幕泡棉胶带、绝缘麦拉片、中性固定胶、线夹与防尘塞 | 1 | 份 | 12.00 | 12.00 | 淘宝小包折算 避免胶液接触有效显示区 |
| 壁挂附件 | 按墙材选锚件与圆头螺钉 配 8 mm 垫块和防坠绳 | 1 | 套 | 8.00 | 8.00 | 本地五金店估价 按墙材和总重单独验算 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 50 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `software/` — 26 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/model.glb`](hardware/3d-models/model.glb)
- [`hardware/3d-models/3mf/01_Oak.3mf`](hardware/3d-models/3mf/01_Oak.3mf)
- [`hardware/3d-models/3mf/02_Passepartout.3mf`](hardware/3d-models/3mf/02_Passepartout.3mf)
- [`hardware/3d-models/3mf/03_Back.3mf`](hardware/3d-models/3mf/03_Back.3mf)
- [`hardware/pcb/manufacturing/memoframe-carrier-gerber.zip`](hardware/pcb/manufacturing/memoframe-carrier-gerber.zip)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![07-pcb-top.png](docs/images/07-pcb-top.png)
![07-pcb-top.png](docs/images/07-pcb-top.png)
![08-pcb-bottom.png](docs/images/08-pcb-bottom.png)
![08-pcb-bottom.png](docs/images/08-pcb-bottom.png)
![hero.jpg](docs/images/hero.jpg)
![hero.jpg](docs/images/hero.jpg)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
