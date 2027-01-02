# #100 口袋折叠三合一差旅无线充电立架（EarPod Valet） / EarPod Valet: Pocket Fold-Flat 3-in-1 Phone, Watch & Earbuds Travel Charging Stand

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![EarPod Valet: Pocket Fold-Flat 3-in-1 Phone, Watch & Earbuds Travel Charging Stand](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/sheet-folded.png" alt="多视角与结构工程表（Sheet Folded）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet Folded）</sub> | <img src="docs/images/sheet-linked.png" alt="多视角与结构工程表（Sheet Linked）" width="420" /><br/><code>Step 02</code> <sub>多视角与结构工程表（Sheet Linked）</sub> |
| <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 03</code> <sub>多视角与结构工程表（Sheet）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：出差时，床头最难找的是放下三块充电盘、线材和小转接头的地方。这个设计从热销折叠充电站的使用场景出发，让手机板、后撑和底座形成三角形。橙色表托从后撑中翻出，耳机盒从背后滑入，四格抽屉从右侧拉出。前面五条圆头长孔兼作退盘口。无第三方 CAD 或品牌装饰。 这是供自备成品充电盘使用的开源机械架。 磁力、充电协议和电源保护由所配产品提供。项目已完成 CAD 检查，尚未实物打印、带电或做寿命试验。下表单位为 mm。
- **English**：The starting point was a crowded hotel nightstand. A folding triangular frame holds the phone at 65°, a rear shelf swings out for a watch and the case slides under the brace. A removable four-cell drawer keeps the small travel items together. A shallow annular recess takes a short length of slack underneath. This open mechanical stand accepts separately supplied, fully enclosed charging pucks.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 3D 打印 / 3D Print (`3d-print`) |
| 难度 / Difficulty | ★★☆☆☆ (2/5) |
| 估算成本 / Est. Cost | ¥228 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| PETG 耗材 | 1.75 mm 含试打及局部支撑余量 可单色 | 0.125 | kg | 72.00 | 9.00 | 淘宝国产 PETG 整卷按用量摊算 |
| 非金属轴材 | 直径 1.75 mm 校直尼龙实芯圆丝 前轴43.8 mm 其余三轴各70.8 mm | 1 | m | 1.50 | 1.50 | 1688或淘宝尼龙单丝剪裁 余料作退销杆 |
| 结构胶 | 适合实际打印材料的绝缘双组分胶 小包装 | 1 | 套 | 3.00 | 3.00 | 淘宝手工模型辅料 先测粘接和耐温 |
| 固定辅料 | 耐温薄型可移除绝缘胶片及少量弹性止滑胶 | 1 | 份 | 4.00 | 4.00 | 淘宝电子装配辅料 按用量估算 避开感应面 |
| 收纳束带 | 扁平硅胶环 适配约188 mm包围周长 | 1 | 条 | 2.00 | 2.00 | 淘宝便携收纳配件 外套束带不在尺寸内 |
| 手机磁吸盘 | 完整封装带线 磁吸兼容 目标外径56 mm 厚5.5 mm 右侧出线 | 1 | 个 | 39.00 | 39.00 | 淘宝第三方成品估值 查实磁力和保护功能 自备可省 |
| 手表盘 | 与手表协议匹配的完整带线盘 目标外径28 mm 厚6 mm | 1 | 个 | 49.00 | 49.00 | 淘宝配件估值 首选自有原配 先核尺寸和认证 |
| 耳机充电盘 | 成品带线低功率 Qi 盘 目标外径40 mm 厚5.5 mm 含控制与绝缘 | 1 | 个 | 32.00 | 32.00 | 淘宝小型成品估值 此尺寸可得性待确认 不用裸板替代 |
| 多口电源 | 合规隔离限流 USB 电源 三口同时输出满足各盘协议与功率预算 约65 W等级 | 1 | 个 | 89.00 | 89.00 | 国内品牌零售估值 中国内地选有效CCC认证 按实际接口选型 自备可省 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 45 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/variants/folded.glb`](hardware/3d-models/variants/folded.glb)
- [`hardware/3d-models/variants/print-in-place/assembly.glb`](hardware/3d-models/variants/print-in-place/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/print-in-place/linked.3mf`](hardware/3d-models/print-in-place/linked.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/folded.step`](hardware/3d-models/folded.step)
- [`hardware/3d-models/parts/bridge.step`](hardware/3d-models/parts/bridge.step)

## 预览图集 / Gallery

![sheet-folded.png](docs/images/sheet-folded.png)
![sheet-folded.png](docs/images/sheet-folded.png)
![sheet-linked.png](docs/images/sheet-linked.png)
![sheet-linked.png](docs/images/sheet-linked.png)
![sheet.png](docs/images/sheet.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
