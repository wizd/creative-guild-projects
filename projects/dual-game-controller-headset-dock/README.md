# #97 双游戏手柄与头戴耳机一体化充电展示座（DualCharge Rig） / DualCharge Rig: Dual Gamepad & Gaming Headset Desktop Charging Tower

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![DualCharge Rig: Dual Gamepad & Gaming Headset Desktop Charging Tower](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/hero.jpg" alt="整机外观主视觉渲染" width="420" /><br/><code>主视图</code> <sub>整机外观主视觉渲染</sub> | <img src="docs/images/desk.jpg" alt="3D 模型与成品视图（Desk）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Desk）</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/sheet_4.png" alt="多视角与结构工程表（Sheet 4）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet 4）</sub> | <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 02</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：手柄充电座和耳机架经常占用两块桌面，接收器又容易混进线堆。这个项目从 Walmart 与 Amazon 游戏配件品类获得灵感，把两副弧叉、一处宽头梁托、四格抽屉和三路走线集中在一个可拆底座上。橙色导座可以单换，换手柄或充电线时可单独重打。图片中的手柄、耳机、卡带、配重和供电器都是原创摆放示意，打印内容以 空架图 为准。 版本边界 已做数字装配、实体相交、网格和静态重心检查。尚未进行实物试印、真机插接或通电测试。DualSense、Xbox Series 和 Switch Pro 是适配目标，需核对裸机握把、背键、保护壳和充电端位置。Xbox 手柄的普通 AA 电池不能通过 USB-C 充电，须使用设备明确支持的可充电电池包。耳机使用第三路短线手接。
- **English**：This independent design takes inspiration from gaming accessory categories at Walmart and Amazon. It frees desk space by placing two controller cradles in front of a wide headphone saddle. A split hollow spine conceals the leads. A four-bin drawer keeps receivers and game cards apart from two ballast pockets and a rear power bay. Replaceable orange guides let each level use a different connector position.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 3D 打印 / 3D Print (`3d-print`) |
| 难度 / Difficulty | ★★☆☆☆ (2/5) |
| 估算成本 / Est. Cost | ¥210 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 深灰 PLA | 1.75 mm 底壳和两段立柱 含支撑余量 | 0.50 | kg | 55.00 | 27.50 | 国内通用线材按消耗折算 |
| 浅灰 PLA | 1.75 mm 两层托架及耳机鞍座 含支撑余量 | 0.38 | kg | 55.00 | 20.90 | 国内通用线材按消耗折算 |
| 浅灰 PETG | 1.75 mm 弹扣顶盖 | 0.16 | kg | 62.00 | 9.92 | 国内通用线材按消耗折算 |
| 橙色 PETG | 1.75 mm 抽屉和四销及两导座 含可选试配盘余量 | 0.16 | kg | 62.00 | 9.92 | 抽屉也可单独用 PLA 打印 |
| 外置电源 | 合规隔离固定 5 V 3 A 具短路及过流保护 匹配分配器输入 | 1 | 件 | 39.00 | 39.00 | 国内品牌散买估价 已有可复用 |
| 封装三路供电分配器 | 5 V 输入 独立限流并有总保护 本体不大于 80x26x17 mm 柔性引出线 | 1 | 件 | 45.00 | 45.00 | 询价前确认含线尾尺寸及充电识别 禁用被动并联线 |
| 磁吸 USB-C 弯头线组 | 带配套设备端 防短路 5 V 圆筒 10 mm 颈 7.4 mm 约 0.3 至 0.5 m | 2 | 套 | 23.90 | 47.80 | 先核实接口与头部台阶尺寸 需按到货件调导座 |
| 耳机充电短线 | 与耳机及分配器匹配 5 V 约 0.5 m | 1 | 根 | 9.90 | 9.90 | 有原装线优先用原装线 |
| 绝缘小扎带 | 尼龙 2.5x100 mm | 6 | 根 | 0.10 | 0.60 | 两导座和线束固定 |
| 配重 | 普通钢螺母或垫片 两包各约 125 g | 0.25 | kg | 20.00 | 5.00 | 可用自备硬币替代 按称重值装填 |
| 绝缘袋 | 可封口 适合 56x34x21 mm 配重包 | 2 | 个 | 0.50 | 1.00 | 分包密封避免散落 |
| 防磨绝缘护套 | 薄壁硅胶开口护线套 适配过线口 | 1 | 份 | 3.00 | 3.00 | 按线径选配 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 61 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/fit-test/fit.3mf`](hardware/3d-models/fit-test/fit.3mf)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/plates/01_hull.3mf`](hardware/3d-models/plates/01_hull.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/fit-test/ear_test.step`](hardware/3d-models/fit-test/ear_test.step)
- [`hardware/3d-models/fit-test/socket_test.step`](hardware/3d-models/fit-test/socket_test.step)

## 预览图集 / Gallery

![hero.jpg](docs/images/hero.jpg)
![hero.jpg](docs/images/hero.jpg)
![sheet.png](docs/images/sheet.png)
![sheet_4.png](docs/images/sheet_4.png)
![sheet.png](docs/images/sheet.png)
![desk.jpg](docs/images/desk.jpg)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
