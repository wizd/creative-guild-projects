# #109 手摇行星齿轮黑胶唱片湿洗机与晾干架（VinylSpin Clean） / VinylSpin Clean: Hand-Cranked Geared Vinyl Record Wet-Washer & Folding Drying Rack

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![VinylSpin Clean: Hand-Cranked Geared Vinyl Record Wet-Washer & Folding Drying Rack](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/hero.jpg" alt="整机外观主视觉渲染" width="420" /><br/><code>主视图</code> <sub>整机外观主视觉渲染</sub> | <img src="docs/images/bath.jpg" alt="3D 模型与成品视图（Bath）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Bath）</sub> |
| <img src="docs/images/drive.jpg" alt="局部细节与结构特写（Drive）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Drive）</sub> |   |


### 组装与结构图解

![工程质检与多视图总览（Qa Sheet）](docs/images/qa_sheet.jpg)

*工程质检与多视图总览（Qa Sheet）*
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：面向希望一次清洗多张唱片、又不想在桌面常放一个大晾架的收藏者。灵感取自沃尔玛、亚马逊唱片护理品类的操作痛点。固定唱片轴高，操作者可以在槽外夹好纸标再垂直装入。曲柄转四圈，唱片同向转一圈。两面绒刷独立可换，晾架通过平行连杆错动收窄。所有外形、机械结构、代码、场景与文档由本项目独立设计。纯手动，无电源、泵或电路。 状态为数字工程样机。 已做网格、尺寸和运动抽检，尚未制造或实测防水。纸标须居中且直径建议 ≤101 mm，直径 103.4–111.4 mm 的整圈接触带必须平整、干净且没有纸边或要播放的音槽。先以废片和纸巾验证。异形片、翘曲片、虫胶片、水敏涂层及超大标请勿直接使用。
- **English**：manual-gear-vinyl-record-cleaner-stand · mechanical · MIT VinylSpin Clean is an original manual wet washer and folding air rack for record collectors. It responds to the need for two-sided cleaning and compact batch drying in the record-care category. A removable gearbox carries the label clamp, so records load outside the bath. One revolution of the carrier takes four turns of the crank.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 机械结构 / Mechanical (`mechanical`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥385 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 耐水PETG线材 | 1 kg/卷 1.75 mm 盆体及结构件 | 3 | 卷 | 52.00 | 156.00 | 国内耗材店散买估价 按整卷备料 可用单色 |
| 滚轮软料 | TPU 95A 100 g 小卷 | 1 | 卷 | 15.00 | 15.00 | 淘宝耗材分装估价 可换同尺寸软质成品轮 |
| 透明护盖 | 4 mm 透明PMMA 120×120 毛坯含切割打孔 | 1 | 片 | 16.00 | 16.00 | 国内板材加工估价 按E05或模板加工 与透明打印二选一 |
| 钕铁硼磁铁 | N42 轴向充磁 Ø12×5 mm 镀镍 | 16 | 颗 | 1.35 | 21.60 | 国内磁材零售估价 每侧8颗 必须密封 |
| 密封垫片 | 超软闭孔硅胶泡棉 1.5 mm 150×300 mm | 1 | 张 | 15.00 | 15.00 | 淘宝密封材料估价 裁内径103.4外径111.4两环 验证压缩力 |
| 超细纤维刷芯包覆料 | 无硬缝绒布及软泡棉 15×98 mm 自由厚约9 mm | 2 | 条 | 5.50 | 11.00 | 唱片护理耗材估价 按绒面实际回弹修厚 |
| 滚轮轴销 | 304光轴 Ø4×24 mm | 2 | 根 | 1.50 | 3.00 | 五金店截短去毛刺 |
| 轴端止退帽 | 适配4 mm轴 可拆式外夹端帽 | 4 | 件 | 0.65 | 2.60 | 五金店估价 夹板外侧锁紧 |
| 行星销 | 304圆柱销 Ø4×13.5 mm | 3 | 根 | 1.50 | 4.50 | 标准销裁短或定长加工 |
| 太阳轮轴 | 304光轴 Ø8×25 mm | 1 | 根 | 3.00 | 3.00 | 五金散件估价 两端粗化胶接 |
| 手柄轴 | 304光轴 Ø5×49 mm | 1 | 根 | 2.50 | 2.50 | 五金散件估价 一端与摇臂粘固 |
| 手柄限位及垫片 | Ø5轴用薄型挡圈与低摩擦垫圈各一 | 1 | 套 | 3.00 | 3.00 | 五金散件估价 依实测轴向间隙选配 |
| 对中销 | 抛光非磁性POM Ø7×16 mm | 1 | 根 | 2.50 | 2.50 | 工程塑料棒裁切估价 前盘固定 后盘滑配 |
| 护盖螺钉 | 304 M3×25 低头 头高不超过1.65 mm | 4 | 颗 | 0.50 | 2.00 | 五金零售估价 预攻背板螺纹 |
| 折架铰轴 | Ø5外套对锁螺丝 有效夹厚22 mm 低底头配手拧帽 | 4 | 套 | 4.00 | 16.00 | 国内五金店估价 底头高须小于2 mm |
| 防滑脚垫 | 2 mm 自粘硅胶 30×32及19×17各四 | 1 | 套 | 6.00 | 6.00 | 家居五金估价 可裁切 |
| 结构胶及封装胶 | 适配PETG及不锈钢的耐水低收缩双组分环氧 80 g | 1 | 套 | 24.00 | 24.00 | 胶材店估价 须按说明试粘并完全固化 |
| 防渗涂层 | 适配PETG且固化后与清洗液相容 100 g | 1 | 套 | 22.00 | 22.00 | 防水材料散买估价 先做浸泡试片 |
| 硅胶专用背胶 | 带底涂处理的薄型硅胶粘接胶 | 1 | 套 | 12.00 | 12.00 | 密封材料估价 胶线连续无露胶 |
| 防静电碳纤维刷 | 120×17×30 mm级 外廓小于125×21 mm | 1 | 把 | 22.00 | 22.00 | 黑胶护理配件估价 保持干燥 |
| 水位标识及外观辅料 | 耐水转印标记及自粘饰片 含翼脚Ø6.7定位柱 | 1 | 套 | 9.00 | 9.00 | 印刷与五金散件估价 装饰可省 |
| 刷座可移胶 | 薄型可移防水胶条 100×8 mm | 1 | 片 | 1.50 | 1.50 | 文具五金店估价 收折前拆座 |
| 首次试洗耗材 | 蒸馏水2 L及适合PVC唱片的清洁剂小样 | 1 | 套 | 15.00 | 15.00 | 护理用品估价 依清洁剂说明配比 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 86 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/model.glb`](hardware/3d-models/model.glb)
- [`hardware/3d-models/model.3mf`](hardware/3d-models/model.3mf)
- [`hardware/3d-models/print/01_bath.3mf`](hardware/3d-models/print/01_bath.3mf)
- [`hardware/3d-models/print/02_base.3mf`](hardware/3d-models/print/02_base.3mf)

## 预览图集 / Gallery

![hero.jpg](docs/images/hero.jpg)
![hero.jpg](docs/images/hero.jpg)
![qa_sheet.jpg](docs/images/qa_sheet.jpg)
![qa_sheet.jpg](docs/images/qa_sheet.jpg)
![bath.jpg](docs/images/bath.jpg)
![drive.jpg](docs/images/drive.jpg)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
