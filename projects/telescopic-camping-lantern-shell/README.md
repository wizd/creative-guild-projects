# #37 伸缩折叠户外露营灯与三脚架套件（CampMast） / CampMast: Telescopic Outdoor Camping Lantern & Tripod Kit

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![CampMast: Telescopic Outdoor Camping Lantern & Tripod Kit](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/folded.png" alt="折叠收纳形态" width="420" /><br/><code>收纳态</code> <sub>折叠收纳形态</sub> | <img src="docs/images/head.png" alt="3D 模型与成品视图（Head）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Head）</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/exploded.png" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：伸缩折叠户外露营灯与三脚架外壳套件：三条开槽支腿收折于手柄弧面槽内，配合三节交错旋锁灯杆与三瓣可调光灯头，收纳轮廓仅 Ø62 × 210 mm，兼顾应急手电与营地桌灯模式。
- **English**：Telescopic outdoor camping lantern and tripod enclosure kit folding three slotted legs into a Ø62 × 210 mm cylindrical body, with three twist-lock telescoping poles and a three-petal adjustable lantern head for flashlight or camp-table lighting.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 3D 打印 / 3D Print (`3d-print`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥137 |
| 当前状态 / Status | 完整交付 (CadQuery 伸缩露营灯与三脚架壳体套件 + 20 件 STL/STEP + 3MF 分盘 + 展开/收纳 GLB) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 结构耗材 | 深绿及深灰 PETG / 按用量预留 | 300 | g | 0.065 | 19.50 | 国内耗材零售估算含试片及部分支撑 |
| 强调色耗材 | 橙色 PETG / 腿旋钮压圈接口框 | 65 | g | 0.070 | 4.55 | 国内耗材零售估算 |
| 透光耗材 | 乳白透光 PETG / 三片实心 | 6 | g | 0.090 | 0.54 | 国内耗材零售估算 |
| 双槽电池盒 | 1S2P 并排带引线 ≤39×20×76 mm | 1 | 个 | 3.80 | 3.80 | 淘宝电子散件参考预算 / 先量外廓及引线 |
| 18650 电芯 | 同批配对 2500 mAh 平头 / 由电池商装配 | 2 | 节 | 14.00 | 28.00 | 电池专业渠道估算 / 含配对要求 |
| 电池保护 | 1S 过充过放过流短路保护及保险 / 包内集成 | 1 | 套 | 5.00 | 5.00 | 电池商装配预算 / 需计入电池盒包络 |
| Type-C 电源板 | 1S IP5306 类 5 V 升压充放电 / ≤24×16×6 mm | 1 | 块 | 6.80 | 6.80 | 淘宝模块零售预算 / 核低负载维持及插座朝向 |
| 模式开关 | SPDT ON-OFF-ON 微型开关配 Ø12 卡套 / 埋深≤14 mm | 1 | 套 | 5.50 | 5.50 | 电子元件散买估算 / 端子和绝缘也要计入 |
| 柔光 COB 圆板 | 5 V 自带限流 Ø20×≤3 mm / 每片≤0.3 W | 3 | 片 | 2.50 | 7.50 | 淘宝灯珠散件预算 / 勿用裸芯片直连 |
| 轴向光源 | 5 V 限流 LED 配聚光透镜 / 总包络 Ø16×8 mm 以内≤0.5 W | 1 | 套 | 9.50 | 9.50 | 光学散件估算 / 可用小板与独立 TIR 组合 |
| 微型伸缩线 | 高柔三芯共负 / 卷外径≤4.6 mm 自由长≤80 mm 工作长≥275 mm | 1 | 根 | 18.00 | 18.00 | 线束打样预算 / 核伸长力和压降或定制 |
| 灯头引线 | 耐弯细软绝缘线及热缩管 | 1 | 套 | 3.00 | 3.00 | 电子散件用量估算 |
| 转轴螺钉 | M3×25 低圆头内六角 头径≤5.7 mm | 6 | 颗 | 0.28 | 1.68 | 国内紧固件散买预算 |
| 转轴螺母 | M3 对边5.5 普通薄型配低强度螺纹防松剂 | 6 | 颗 | 0.12 | 0.72 | 国内紧固件散买预算 |
| 摩擦片 | M3 纤维或尼龙垫片 Ø6×0.4 mm | 12 | 片 | 0.12 | 1.44 | 紧固件散买预算 / 按实测缝调厚度 |
| 支脚定位销 | Ø2×26 mm 可拔插光杆带防脱帽或挡圈 | 3 | 套 | 1.80 | 5.40 | 五金小件估算 / 展开后插入 |
| 底盘螺钉 | ST3×18 盘头自攻 头径≤6 mm | 3 | 颗 | 0.18 | 0.54 | 紧固件散买预算 |
| 旋锁螺钉 | M4×10 内六角圆柱头 Ø7×4 平端去毛刺 | 3 | 颗 | 0.32 | 0.96 | 紧固件散买预算 |
| 旋锁嵌件 | M4 热熔铜螺母 OD5.6×L4.5 mm | 3 | 颗 | 0.60 | 1.80 | 淘宝铜嵌件估算 / 先看供应商推荐底孔 |
| 相机螺母 | 1/4-20 UNC 对边11.11 厚≤5.6 mm | 1 | 颗 | 1.20 | 1.20 | 摄影紧固件散买预算 |
| 底磁铁 | 钕铁硼 N42 Ø10×3 mm 镀镍 | 3 | 颗 | 0.95 | 2.85 | 国内磁材零售估算 / 仅静态辅助定位 |
| 辅料 | 绝缘胶片及导热胶带和环氧胶与金属螺纹防松剂 | 1 | 份 | 6.50 | 6.50 | 按单套摊销估算 / 避免胶液进入运动副 |
| 挂绳 | 细织带或 Ø3 mm 安全绳 | 1 | 条 | 2.00 | 2.00 | 户外配件散件预算 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 58 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 4 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/folded.glb`](hardware/3d-models/folded.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/parts/bezel.step`](hardware/3d-models/parts/bezel.step)
- [`hardware/3d-models/parts/case.step`](hardware/3d-models/parts/case.step)
- [`hardware/3d-models/parts/crown.step`](hardware/3d-models/parts/crown.step)
- [`hardware/3d-models/parts/dial_1.step`](hardware/3d-models/parts/dial_1.step)
- [`hardware/3d-models/parts/dial_2.step`](hardware/3d-models/parts/dial_2.step)
- [`hardware/3d-models/parts/dial_3.step`](hardware/3d-models/parts/dial_3.step)
- [`hardware/3d-models/parts/hub.step`](hardware/3d-models/parts/hub.step)
- [`hardware/3d-models/parts/leaf_1.step`](hardware/3d-models/parts/leaf_1.step)
- [`hardware/3d-models/parts/leaf_2.step`](hardware/3d-models/parts/leaf_2.step)
- [`hardware/3d-models/parts/leaf_3.step`](hardware/3d-models/parts/leaf_3.step)
- [`hardware/3d-models/parts/leg_1.step`](hardware/3d-models/parts/leg_1.step)
- [`hardware/3d-models/parts/leg_2.step`](hardware/3d-models/parts/leg_2.step)

## 预览图集 / Gallery

![exploded.png](docs/images/exploded.png)
![folded.png](docs/images/folded.png)
![head.png](docs/images/head.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
