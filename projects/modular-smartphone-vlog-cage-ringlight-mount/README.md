# #104 模块化手机电影摄影提笼与补光支架（CamRing Rig） / CamRing Rig: Modular Dual-Handle Smartphone Cinema Vlog Cage & Accessory Mount

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![CamRing Rig: Modular Dual-Handle Smartphone Cinema Vlog Cage & Accessory Mount](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/hero.jpg" alt="整机外观主视觉渲染" width="420" /><br/><code>主视图</code> <sub>整机外观主视觉渲染</sub> | <img src="docs/images/bare.jpg" alt="3D 模型与成品视图（Bare）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Bare）</sub> |
| <img src="docs/images/parts.jpg" alt="3D 模型与成品视图（Parts）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Parts）</sub> |   |


### 组装与结构图解

![工程质检与多视图总览（Qa Sheet）](docs/images/qa_sheet.png)

*工程质检与多视图总览（Qa Sheet）*
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：这个设计从沃尔玛、亚马逊手机拍摄套件的使用场景出发。双手握稳手机时，补光灯和麦克风需要各自的安装位。上脚架、换竖拍或接移动硬盘时，创作者还需要保留线缆空间。CamRing 用一个窄边主框承力，握把、镜框与背夹可以分别拆下。整套几何、造型、代码和文档均独立设计。环形补光灯须自备带锁紧冷靴脚的轻型款，正面圆环是滤镜座。 以上为设计值和数字检查。未逐款验证手机、补光灯或 #73 实物。夹口范围不能保证镜头、按键和插头同时适配。带套手机先测量最厚处。背夹会挡住部分屏幕，可在需要取景时卸下。
- **English**：modular-smartphone-vlog-cage-ringlight-mount · 3d-print · MIT · 2026 The design addresses a common problem in smartphone filming kits seen in large retail categories. Two hands steady the camera while lights, a microphone and a drive all need space. A narrow chassis carries removable grips, a filter carriage and a strap cradle. The front ring is for a filter.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 3D 打印 / 3D Print (`3d-print`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥130 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| PETG结构件 | P01–03 深灰 1.75 mm 约0.46kg含支撑余量 | 0.46 | kg | 58.00 | 26.68 | 淘宝国产耗材整卷折算 以切片为准 |
| TPU防滑垫 | P04 橙色 95A 1.75 mm 含试挤 | 0.01 | kg | 108.00 | 1.08 | 淘宝软料整卷折算 |
| 脚架铜嵌件 | 1/4-20 UNC 通孔 L10 适配底孔9.6 外滚花约10 | 4 | 个 | 2.80 | 11.20 | 淘宝摄影螺纹热熔件 按底孔图选购 |
| 握把铜嵌件 | M5×0.8 L8 适配底孔7.2 | 4 | 个 | 0.65 | 2.60 | 1688热熔铜螺母散买估值 |
| 握把手拧螺钉 | M5×16 头径约18 带内六角 | 4 | 个 | 3.80 | 15.20 | 淘宝铝合金滚花手拧螺丝 |
| 握把垫片 | 内径5.6 外径15 厚1 | 4 | 片 | 0.25 | 1.00 | 五金店加大平垫 |
| 主丝杆嵌件 | M6×1 L9 适配底孔8.08 | 1 | 个 | 1.20 | 1.20 | 淘宝热熔铜螺母 核实滚花尺寸 |
| 平端手拧丝杆 | M6×1 头下55 头径22 平端去毛刺 | 1 | 个 | 6.50 | 6.50 | 淘宝长柄手拧螺钉 可锯短60规格 |
| 夹爪导杆 | 不锈钢光轴直径4 长55 双端去毛刺 | 2 | 根 | 2.30 | 4.60 | 淘宝直线光轴切段 |
| 下座螺钉 | ST3×16 塑料用盘头 头径不超6.2 | 2 | 枚 | 0.18 | 0.36 | 五金店塑料自攻钉 |
| 附件嵌件 | M4×0.7 L6 适配底孔5.6 | 3 | 个 | 0.50 | 1.50 | 1688热熔铜螺母散买估值 |
| 滤镜锁紧螺钉 | M4×14 头径不超14 | 1 | 个 | 2.80 | 2.80 | 淘宝滚花手拧螺钉 可锯短16规格 |
| 背夹锁紧螺钉 | M4×12 头径不超14 | 2 | 个 | 2.80 | 5.60 | 淘宝滚花手拧螺钉 |
| 附件垫片 | 内径4.4 外径12 厚0.6 | 3 | 片 | 0.20 | 0.60 | 五金店薄平垫 |
| 滤镜母座 | M52×0.75 内牙 筒外径54 长7 前缘外径57 厚0.75 | 1 | 个 | 36.00 | 36.00 | 国内车加工单件估价 或实测空镜圈后按外径改F01 |
| 背夹绑带 | 20×250 mm 双面自粘魔术扎带 可剪短 | 1 | 条 | 2.50 | 2.50 | 淘宝理线带 |
| 结构胶 | 耐冲击双组分环氧 少量用于光轴及镜座 | 1 | 份 | 3.00 | 3.00 | 五金店小包装耗用估值 |
| 薄型背胶 | TPU相容 厚度不超0.1 mm | 1 | 份 | 1.00 | 1.00 | 淘宝转移胶带耗用估值 |
| 防坠腕带 | 窄绳穿孔型 另加手机独立安全绳 | 2 | 条 | 3.50 | 7.00 | 淘宝相机手绳 使用前做拉脱测试 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 35 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/model.glb`](hardware/3d-models/model.glb)
- [`hardware/3d-models/print/P01_Chassis.3mf`](hardware/3d-models/print/P01_Chassis.3mf)
- [`hardware/3d-models/print/P02_Grips.3mf`](hardware/3d-models/print/P02_Grips.3mf)
- [`hardware/3d-models/print/P03_Modules.3mf`](hardware/3d-models/print/P03_Modules.3mf)

## 预览图集 / Gallery

![hero.jpg](docs/images/hero.jpg)
![hero.jpg](docs/images/hero.jpg)
![qa_sheet.png](docs/images/qa_sheet.png)
![qa_sheet.png](docs/images/qa_sheet.png)
![bare.jpg](docs/images/bare.jpg)
![parts.jpg](docs/images/parts.jpg)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
