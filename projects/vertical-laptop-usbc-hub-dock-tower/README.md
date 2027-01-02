# #103 立式双槽笔记本与 USB-C 扩展坞集成塔（DeskHub Tower） / DeskHub Tower: Weighted Vertical Dual-Laptop & USB-C Hub Integration Dock

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![DeskHub Tower: Weighted Vertical Dual-Laptop & USB-C Hub Integration Dock](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/hero.jpg" alt="整机外观主视觉渲染" width="420" /><br/><code>主视图</code> <sub>整机外观主视觉渲染</sub> | <img src="docs/images/in_use.jpg" alt="展开与使用形态（In Use）" width="420" /><br/><code>使用态</code> <sub>展开与使用形态（In Use）</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/assembly.jpg" alt="装配指引图（Assembly）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly）</sub> | <img src="docs/images/qa_sheet.jpg" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 02</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：本项目从沃尔玛和亚马逊常见的合盖支架、条形扩展坞两类产品出发，解决合盖设备占桌、插卡要摸到背面、桌上散线三个问题。中央立板固定，两块外板各用一对燕尾脚和两颗旋钮独立调节。双钢块置于底层两侧，线缆从中间通过。三块阶梯立板各有 15 道斜向贯穿通风槽。 先量设备再打印。 这是可复现的无源机械原型。工程中的扩展坞、两台合盖电脑、触控笔与线缆用于展示适配关系。需自备成品电子设备。打印文件不含电路、采购件及表面印字。
- **English**：DeskHub Tower combines two closed-laptop bays, a front-facing hub cradle and a rear cable path. The idea came from the everyday problems addressed by vertical stands and bar-shaped docks in popular Walmart and Amazon categories. The middle blade is fixed. Each moving blade runs on two dovetail feet and locks with two thumb screws. Three rows of 15 slanted through-vents leave the contact areas clear.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 3D 打印 / 3D Print (`3d-print`) |
| 难度 / Difficulty | ★★☆☆☆ (2/5) |
| 估算成本 / Est. Cost | ¥198 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 石墨蓝 PETG | 1.75 mm 常规级 A1+B1+B2 | 160 | g | 0.06 | 9.60 | 国内耗材按60元每公斤分摊 预计用量含少量损耗 |
| 暖白 PETG | 1.75 mm 常规级 A2+C1+C2+C3 | 205 | g | 0.06 | 12.30 | 国内耗材按60元每公斤分摊 按实际切片修正 |
| 深色 TPU | 95A 1.75 mm T1+T2+T3 | 24 | g | 0.13 | 3.12 | 国内柔性线材按130元每公斤分摊 |
| 配重钢条 | Q235 70×32×12 mm 四周去毛刺 R0.6 防锈封涂 | 2 | pcs | 7.50 | 15.00 | 五金切料店小批锯切 含倒角预估 |
| 黄铜热熔嵌件 | M4×0.7 长5.7 mm 滚花外径约6.0 mm 适用5.6 mm底孔 | 4 | pcs | 0.45 | 1.80 | 五金散件 以供应商开孔表为准 |
| 滚花手拧螺钉 | M4×0.7×10 平端 头径不超过12.5 mm 修至头下8.5 mm | 4 | pcs | 2.30 | 9.20 | 五金散件 头部橙色可选 去毛刺后量规复核 |
| 圆片磁铁 | 轴向充磁 N35 镀镍 D6×2 mm | 2 | pcs | 0.65 | 1.30 | 磁材零售 小件必须封固 |
| 自粘脚垫 | 防滑硅胶 D12×2 mm 含背胶 | 4 | pcs | 0.30 | 1.20 | 五金散件 |
| 结构胶 | 适配 PETG 和金属的双组分环氧 约15 g 小包装 | 1 | set | 8.00 | 8.00 | 胶粘剂零售 先试粘 |
| 弹性胶 | TPU 与 PETG 相容的柔性聚氨酯胶 约10 g | 1 | tube | 6.50 | 6.50 | 胶粘剂零售 先试粘 |
| 选配 成品 USB-C 扩展坞 | 130×28×15 mm 前读卡后置低压接口 需按实物试配 | 1 | pcs | 139.00 | 139.00 | 已有可复用 未指定品牌与型号 单列预算占位 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 29 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/model.glb`](hardware/3d-models/model.glb)
- [`hardware/3d-models/plates/01_Base.3mf`](hardware/3d-models/plates/01_Base.3mf)
- [`hardware/3d-models/plates/02_Details.3mf`](hardware/3d-models/plates/02_Details.3mf)
- [`hardware/3d-models/plates/03_Blades.3mf`](hardware/3d-models/plates/03_Blades.3mf)

## 预览图集 / Gallery

![hero.jpg](docs/images/hero.jpg)
![hero.jpg](docs/images/hero.jpg)
![qa_sheet.jpg](docs/images/qa_sheet.jpg)
![qa_sheet.jpg](docs/images/qa_sheet.jpg)
![assembly.jpg](docs/images/assembly.jpg)
![in_use.jpg](docs/images/in_use.jpg)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
