# #99 模块化免打孔桌下排插与电源砖理线笼（BrickTidy Dock） / BrickTidy Dock: Modular No-Drill Under-Desk Power Strip & Brick Management System

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![BrickTidy Dock: Modular No-Drill Under-Desk Power Strip & Brick Management System](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/hero.png" alt="整机外观主视觉渲染" width="420" /><br/><code>主视图</code> <sub>整机外观主视觉渲染</sub> | <img src="docs/images/installed.png" alt="展开与使用形态（Installed）" width="420" /><br/><code>使用态</code> <sub>展开与使用形态（Installed）</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/sheet_4.png" alt="多视角与结构工程表（Sheet 4）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet 4）</sub> | <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 02</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：灵感来自沃尔玛、亚马逊常见的办公理线产品。排插和适配器分层摆放容易挡住散热口，这套设计让它们并排放置。两个 C 夹从桌沿悬挂，底臂托住两节篮体。后沿给电源砖，前沿留给可单独抽换的线缆。桌腿竖槽可以单独取下。 下载 六盘 3MF 或逐盘打开 plates/。机型参考 A1，0.4 喷嘴。前五盘为 PETG，第六盘用 TPU 95A。切片时按 工程报告 设支撑。先印一对夹具与顶丝试配，清除残丝，手拧须全程顺畅。
- **English**：This independent design takes inspiration from office cable organizers sold by Walmart and Amazon. A pair of padded edge clamps carries a two-piece ventilated basket. Two sliding rear shelves keep adapters beside the strip with their vents exposed. Three removable five-way combs organize the front runs. The leg duct mounts separately. Fit in millimetres.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 3D 打印 / 3D Print (`3d-print`) |
| 难度 / Difficulty | ★★☆☆☆ (2/5) |
| 估算成本 / Est. Cost | ¥101 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 机架与竖槽用料 | PETG 1.75 mm 墨青 含桥板 | 0.75 | kg | 55.00 | 41.25 | 国内耗材零售按用量估算 含少量支撑 |
| 托篮用料 | PETG 1.75 mm 瓷白 | 0.27 | kg | 55.00 | 14.85 | 国内耗材零售按用量估算 |
| 散热架用料 | PETG 1.75 mm 青绿 | 0.15 | kg | 55.00 | 8.25 | 国内耗材零售按用量估算 含挂钩支撑 |
| 顶丝用料 | PETG 1.75 mm 橙色 | 0.12 | kg | 55.00 | 6.60 | 国内耗材零售按用量估算 含试打余量 |
| 软料 | TPU 95A 1.75 mm 三梳及四片护垫 可同色 | 0.06 | kg | 98.00 | 5.88 | 国内耗材零售按用量估算 |
| 托臂螺栓 | M5×30 全牙内六角沉头90° 头径约10且≤10.8 mm | 4 | 颗 | 0.65 | 2.60 | 淘宝五金小包装估价 含头全长 |
| 桥板螺栓 | M5×20 全牙内六角沉头90° 头径约10且≤10.8 mm | 4 | 颗 | 0.50 | 2.00 | 淘宝五金小包装估价 含头全长 |
| 平垫圈 | M5 内径5.3 外径10 厚1 mm | 8 | 片 | 0.10 | 0.80 | 淘宝五金小包装估价 装在螺母侧 |
| 锁紧螺母 | M5 尼龙圈锁紧 高5 mm 对边8 mm | 8 | 颗 | 0.28 | 2.24 | 淘宝五金小包装估价 |
| 磁铁 | 钕铁硼镀镍 N35 圆片 Ø12×3 mm | 4 | 枚 | 1.10 | 4.40 | 国内磁材店散买估价 非钢腿使用束带时可省 |
| 电源砖粘扣带 | 无扣背靠背 12×300 mm | 4 | 条 | 0.65 | 2.60 | 国内理线耗材估价 每托两条 |
| 排插粘扣带 | 无扣背靠背 6×400 mm | 2 | 条 | 0.70 | 1.40 | 国内理线耗材估价 只在无插孔处绕扎 |
| 竖槽保险带 | 尼龙扎带 3.6×300 mm | 2 | 条 | 0.20 | 0.40 | 国内五金散买估价 视桌腿周长选长度 |
| 胶粘剂 | 适合塑料和镀镍件的双组分环氧 约10 g | 1 | 套 | 6.50 | 6.50 | 国内五金小包装估价 固定磁铁 不接触桌面 |
| 薄型双面胶 | 适合 TPU 与 PETG 宽20 mm 长约0.2 m | 1 | 份 | 1.20 | 1.20 | 国内辅材分摊估价 仅粘夹具上垫 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 64 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/variants/optional/plus120/assembly.glb`](hardware/3d-models/variants/optional/plus120/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/plates/01_PETG_A.3mf`](hardware/3d-models/plates/01_PETG_A.3mf)
- [`hardware/3d-models/plates/02_PETG_B.3mf`](hardware/3d-models/plates/02_PETG_B.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/optional/plus120/extension.step`](hardware/3d-models/optional/plus120/extension.step)
- [`hardware/3d-models/optional/plus120/splice_extra.step`](hardware/3d-models/optional/plus120/splice_extra.step)

## 预览图集 / Gallery

![hero.png](docs/images/hero.png)
![hero.png](docs/images/hero.png)
![sheet.png](docs/images/sheet.png)
![sheet_4.png](docs/images/sheet_4.png)
![sheet.png](docs/images/sheet.png)
![installed.png](docs/images/installed.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
