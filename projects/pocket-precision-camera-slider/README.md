# #38 口袋级齿轮微距摄影滑轨与手机云台（MacroRail） / MacroRail: Pocket Geared Macro Photography Slider & Phone Rig

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![MacroRail: Pocket Geared Macro Photography Slider & Phone Rig](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/drive.png" alt="局部细节与结构特写（Drive）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Drive）</sub> | <img src="docs/images/extended.png" alt="展开与使用形态（Extended）" width="420" /><br/><code>使用态</code> <sub>展开与使用形态（Extended）</sub> |
| <img src="docs/images/joint.png" alt="3D 模型与成品视图（Joint）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Joint）</sub> |   |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/exploded.png" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="docs/images/assembly.png" alt="装配指引图（Assembly）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly）</sub> |
| <img src="docs/images/guide-small.png" alt="装配指引图（Guide Small）" width="420" /><br/><code>Step 02</code> <sub>装配指引图（Guide Small）</sub> | <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 03</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：口袋级斜齿齿轮微距摄影滑轨与手机云台：单段 220 mm（行程 140 mm）且支持双段拼接至 440 mm（行程 360 mm），转动侧置手轮通过斜齿小齿轮沿一体齿条平滑微调焦距，附侧刻度尺与快装手机夹。
- **English**：Pocket geared macro photography slider and phone rig (220 mm single-rail / 140 mm travel, extendable to 440 mm / 360 mm) driven by a helical pinion and integrated rack with side scale markings and a quick-slide phone clamp.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 3D 打印 / 3D Print (`3d-print`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥47 |
| 当前状态 / Status | 完整交付 (CadQuery 斜齿齿轮微距滑轨 + 延长轨方案 + 17 件 STL/STEP + 3MF + 装配 GLB) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 打印耗材 | PLA 1.75 mm 预估含支撑 240 g | 240 | g | 0.060 | 14.40 | 国内耗材按60元每公斤分摊；切片后修订 |
| 摄影螺纹嵌件 | 1/4-20 UNC 黄铜直纹热熔 外径9 长10 mm | 2 | 只 | 2.50 | 5.00 | 淘宝摄影五金散件估算；上下各一；核实推荐底孔 |
| M4热熔螺母 | M4 外径5.6 长7 mm | 6 | 只 | 0.45 | 2.70 | 淘宝铜件小包分摊；轨底4和夹座2 |
| M5热熔螺母 | M5 外径7 长8 mm | 5 | 只 | 0.60 | 3.00 | 淘宝铜件小包分摊；调脚4和立柱1 |
| 挡钉 | M3×8 内六角圆柱头 头径5.5 | 2 | 只 | 0.20 | 0.40 | 不锈钢标准件散买估算；导轨先攻牙 |
| 脚架固定螺钉 | M4×20 内六角圆柱头 全牙 | 4 | 只 | 0.35 | 1.40 | 国内标准件散买估算 |
| 活动钳口拉紧螺钉 | M4×22 内六角圆柱头 全牙 | 2 | 只 | 0.50 | 1.00 | 标准件散买估算；也可将25 mm螺钉修短并倒角 |
| 调脚螺栓 | M5×16 外六角 全牙 对边8 头高不超4 mm | 4 | 只 | 0.40 | 1.60 | 国内标准件估算；六角头装入脚轮底面 |
| 传动穿轴 | M5×45 外六角 全牙 对边8 头高不超4 mm | 1 | 只 | 0.85 | 0.85 | 国内标准件散买估算 |
| 手机夹调节螺杆 | M5×65 外六角 全牙 对边8 头高不超4 mm | 1 | 只 | 1.30 | 1.30 | 标准件散买估算；需全牙 |
| 防松螺母 | M5 尼龙圈 对边8 高约5 mm | 1 | 只 | 0.35 | 0.35 | 五金店估算；手轮调阻尼 |
| 平垫片 | M5 内径5.3 外径10 厚1 mm | 1 | 只 | 0.10 | 0.10 | 五金店估算；防松螺母下 |
| 下止推垫 | PTFE 内径12.5 外径15.5 厚1 mm | 1 | 片 | 1.20 | 1.20 | 淘宝板材冲切分摊估算 |
| 上摩擦垫 | 纤维摩擦片 内径12.5 外径18 厚1 mm | 1 | 片 | 1.00 | 1.00 | 耐磨薄板冲切分摊估算；不可卡住轴颈 |
| 低摩擦胶带 | 背胶 PTFE 56×6×0.30 mm 含胶 | 2 | 条 | 0.80 | 1.60 | 淘宝卷材裁切分摊估算 |
| 导向光轴 | 不锈钢 Ø5×60 mm 两端倒钝 | 2 | 根 | 3.50 | 7.00 | 淘宝光轴定尺估算 |
| 手机软垫 | 背胶硅胶或EVA 32×17×2 mm | 2 | 片 | 0.65 | 1.30 | 淘宝片材裁切分摊估算 |
| 防滑底垫 | 背胶硅胶 Ø16×2 mm | 4 | 片 | 0.35 | 1.40 | 国内橡胶脚贴小包分摊估算 |
| 固持胶 | 双组分环氧少量用于导杆上端及调脚螺栓头 | 1 | 份 | 1.50 | 1.50 | 常备耗材用量分摊估算；远离滑动面 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 60 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 7 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/extension/assembly.glb`](hardware/3d-models/extension/assembly.glb)
- [`hardware/3d-models/calibration/fit.3mf`](hardware/3d-models/calibration/fit.3mf)
- [`hardware/3d-models/extension/extension.3mf`](hardware/3d-models/extension/extension.3mf)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/calibration/parts/fit_sample.step`](hardware/3d-models/calibration/parts/fit_sample.step)
- [`hardware/3d-models/calibration/parts/guide_sample.step`](hardware/3d-models/calibration/parts/guide_sample.step)
- [`hardware/3d-models/extension/assembly.step`](hardware/3d-models/extension/assembly.step)
- [`hardware/3d-models/extension/parts/bridge.step`](hardware/3d-models/extension/parts/bridge.step)
- [`hardware/3d-models/parts/beam0.step`](hardware/3d-models/parts/beam0.step)
- [`hardware/3d-models/parts/beam1.step`](hardware/3d-models/parts/beam1.step)
- [`hardware/3d-models/parts/cradle.step`](hardware/3d-models/parts/cradle.step)
- [`hardware/3d-models/parts/crown.step`](hardware/3d-models/parts/crown.step)
- [`hardware/3d-models/parts/dial.step`](hardware/3d-models/parts/dial.step)
- [`hardware/3d-models/parts/foot0.step`](hardware/3d-models/parts/foot0.step)

## 预览图集 / Gallery

![assembly.png](docs/images/assembly.png)
![drive.png](docs/images/drive.png)
![exploded.png](docs/images/exploded.png)
![extended.png](docs/images/extended.png)
![guide-small.png](docs/images/guide-small.png)
![joint.png](docs/images/joint.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
