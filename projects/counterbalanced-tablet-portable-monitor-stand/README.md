# #108 齿轮阻尼平板与便携显示器悬臂支架（VesaTilt Arm） / VesaTilt Arm: Geared Friction-Clutch Cantilever Stand for Tablets & Portable Monitors

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![VesaTilt Arm: Geared Friction-Clutch Cantilever Stand for Tablets & Portable Monitors](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/hero.jpg" alt="整机外观主视觉渲染" width="420" /><br/><code>主视图</code> <sub>整机外观主视觉渲染</sub> | <img src="docs/images/clamp.jpg" alt="局部细节与结构特写（Clamp）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Clamp）</sub> |
| <img src="docs/images/ratchet.jpg" alt="局部细节与结构特写（Ratchet）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Ratchet）</sub> |   |


### 组装与结构图解

![工程质检与多视图总览（Qa Sheet）](docs/images/qa_sheet.jpg)

*工程质检与多视图总览（Qa Sheet）*
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：这套桌面支架专为平板和有 75 mm 安装孔的便携屏设计。灵感来自沃尔玛、亚马逊同类产品的三个使用问题：调高时屏幕跟着翻转、长时间放置后点头、换设备要拆整条臂。左右两套平行杆保持三角板姿态，独立俯仰叉调节屏幕角度。橙色内轮套住六角长螺母，深色手轮通过端面棘齿调预紧。角度由摩擦片连续保持。底部钢块提供抗倾覆力矩，抬臂时需用手托住设备。 kg 是设计和假载验证目标。尚无实体额定载荷。 先完成防坠、夹持、抗倾覆、蠕变与循环试验。15.6 英寸是目标对角线，安装前还须确认孔距、重心、设备厚度、接口和实际外形。
- **English**：counterbalanced-tablet-portable-monitor-stand · mechanical · MIT This independent design addresses three problems in the portable display category seen at Walmart and Amazon. A paired parallelogram keeps the distal plate upright as the arm rises. A second clutch sets pitch. Both heads share the same keyed rotor. The steel ballast resists tipping. Support the unit by hand during adjustment.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 机械结构 / Mechanical (`mechanical`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥490 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| P01–03 底座耗材 | PETG 1.75 mm 含支撑损耗预算 | 0.88 | kg | 55.00 | 48.40 | 淘宝耗材 按使用量摊销 |
| P05–15 承力件耗材 | 低蠕变 PA-CF 1.75 mm 含损耗 | 1.1 | kg | 179.00 | 196.90 | 国产工程料 需烘干与耐磨喷嘴 |
| P04 线夹耗材 | TPU 95A | 0.015 | kg | 88.00 | 1.32 | 单独打印 |
| 配重 | Q235 120×104×22 mm 四角 R2 去毛刺防锈 | 1 | 块 | 36.00 | 36.00 | 本地钢板切割 约 2.15 kg |
| 衬片及脚垫 | 119×103×2 压缩泡棉及 Ø17×2 防滑贴四枚 | 1 | 套 | 5.00 | 5.00 | 淘宝胶垫 复核压缩后螺帽离桌 |
| 底盖拉紧螺钉 | M4×35 超薄内六角 头高≤1.75 | 6 | 支 | 0.95 | 5.70 | 标准件店 |
| M4 热熔铜螺母 | 适配底孔 Ø5.6 长7 外径按供应商选 | 11 | 只 | 0.52 | 5.72 | 底座6 保险1 导轨4 先试熔 |
| 塔座螺钉 | M5×15 内六角 头高≤5 外径≤10 | 4 | 支 | 0.60 | 2.40 | 从面板下方安装 |
| 塔座嵌件 | M5 热熔 长11 配 Ø6.9 底孔 | 4 | 只 | 0.80 | 3.20 | 黄铜 |
| 线夹粘接 | 19×34×1 mm 丙烯酸双面贴 | 1 | 片 | 1.20 | 1.20 | 清洁后固化 |
| A/E 主轴 | M6×75 8.8级 内六角 半牙 光杆≤58 | 2 | 支 | 1.80 | 3.60 | 主轴两端需可相向紧固 |
| B/C/D 从轴 | M6×70 8.8级 内六角 半牙 | 3 | 支 | 1.60 | 4.80 | 孔内优先光杆 |
| 主动摩擦环 | 无石棉纤维 Ø36/6.6×1.5 mm | 4 | 片 | 2.80 | 11.20 | 摩擦片店 定裁 干摩擦系数须测 |
| 从动摩擦环 | 无石棉纤维 Ø30/6.6×1.5 | 6 | 片 | 2.20 | 13.20 | 摩擦片店 定裁 |
| 主轴分压片 | 淬硬钢 Ø34/6.6×3 | 4 | 片 | 1.90 | 7.60 | 机加工垫片 |
| 从轴分压片 | 钢 Ø27/6.6×2 | 6 | 片 | 1.25 | 7.50 | 大平垫 |
| 从轴弹垫及螺母 | M6 弹垫压后约2 配尼龙锁母高6 | 3 | 套 | 0.80 | 2.40 | B C D |
| 主轴碟簧 | Ø18/6.6 工作高约2 按实测力位移曲线选 | 2 | 片 | 3.50 | 7.00 | 弹簧店 目标约850 N 不可压平 |
| 主轴压力垫 | 硬钢 Ø20/6.4×1.5 | 2 | 片 | 0.60 | 1.20 | 碟簧外侧 |
| 主轴加长螺母 | M6 对边10 长18 8级钢 | 2 | 只 | 1.60 | 3.20 | P11 六角驱动 |
| 回程波簧 | 内径13.2 外径19.3 装高3 压至1.2仍可用 | 2 | 只 | 6.50 | 13.00 | 弹簧厂 按啮合力选型或定制 |
| 手轮防脱 | M6×8 圆头及 Ø21/6.5×1.5 钢垫 | 2 | 套 | 0.95 | 1.90 | 锁在加长螺母外端 |
| 云台中心轴 | M6×22 低头内六角及对边10厚5薄螺母 | 1 | 套 | 2.20 | 2.20 | 可将25修至22 去毛刺 |
| 云台垫片 | POM Ø28/6.6×1 | 1 | 片 | 1.60 | 1.60 | 低摩擦止推 |
| 分度柱塞 | M6×1 螺纹体长10 球Ø4 伸出1.6 可全缩 | 1 | 只 | 10.00 | 10.00 | 标准件店 核对行程 不符需定制 |
| 快装挂钉 | M5×16 小圆头外径9.1 高≤4 | 2 | 支 | 0.90 | 1.80 | 头下留8.3 |
| 挂钉嵌件 | M5 长8 配 Ø6.9 底孔 | 2 | 只 | 0.75 | 1.50 | 黄铜 |
| 防脱保险 | M4×14 低圆头外径≤7.9 高≤3.3 | 1 | 支 | 0.80 | 0.80 | 两头共用 |
| 屏幕安装 | M4×20 配调长垫片 实际长度依屏厂盲孔 | 4 | 套 | 0.80 | 3.20 | 仅供有75孔位的设备 |
| 屏幕隔离套 | 硬尼龙 Ø14.6/4.9×6 加 Ø11.2/4.8×0.65 垫片 | 4 | 套 | 1.40 | 5.60 | 避开挂钉头 |
| 滑块限位螺钉 | M4×20 圆头 高≤3.2 加 Ø12/4.3×1 平垫 | 4 | 套 | 0.80 | 3.20 | 导向限位 |
| 滑块间隔套 | 铝 Ø8/4.3×6 | 4 | 只 | 0.90 | 3.60 | 小外径避让挂钉 |
| 滑动轴套 | 不锈钢 Ø6/4.3×7.4 去毛刺 | 4 | 只 | 1.80 | 7.20 | 车件或精切管 |
| 夹爪拉簧 | 线径0.98 中径6.4 约108有效圈 两钩同向 自由钩距约126 | 2 | 根 | 16.00 | 32.00 | 弹簧厂 钩距工作144–244 需核力与疲劳 |
| 弹簧挂轴 | M3×40 圆头 配薄锁母和 Ø5.38/3.04×4 套 | 4 | 套 | 1.65 | 6.60 | 两侧各两套 |
| 平板软垫 | 硅胶 19×15×8 背垫 64×21.8×1 托垫 56×8×1 唇垫 各二 | 1 | 套 | 7.00 | 7.00 | 背胶计入厚度 薄设备另加软垫 |
| 防松与标记 | 金属用可拆螺纹胶 少量 色漆笔 | 1 | 份 | 5.00 | 5.00 | 避开聚合物及摩擦面 |
| 独立保险绳 | 单独锚固至桌架 额定工作载荷≥5 kg 含适配连接件 | 1 | 套 | 16.00 | 16.00 | 试验防坠 依设备选型 不在模型内 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 51 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/model.glb`](hardware/3d-models/model.glb)
- [`hardware/3d-models/model.3mf`](hardware/3d-models/model.3mf)
- [`hardware/3d-models/plates/bed_01.3mf`](hardware/3d-models/plates/bed_01.3mf)
- [`hardware/3d-models/plates/bed_02.3mf`](hardware/3d-models/plates/bed_02.3mf)

## 预览图集 / Gallery

![hero.jpg](docs/images/hero.jpg)
![hero.jpg](docs/images/hero.jpg)
![qa_sheet.jpg](docs/images/qa_sheet.jpg)
![qa_sheet.jpg](docs/images/qa_sheet.jpg)
![clamp.jpg](docs/images/clamp.jpg)
![ratchet.jpg](docs/images/ratchet.jpg)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
