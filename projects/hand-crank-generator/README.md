# #06 手摇发电机教学模型 / Hand-Crank Generator Educational Model

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![Hand-Crank Generator Educational Model](docs/images/hero.png)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/hero.png" alt="整机外观主视觉渲染" width="420" /><br/><code>主视图</code> <sub>整机外观主视觉渲染</sub> | <img src="docs/images/folded.png" alt="折叠收纳形态" width="420" /><br/><code>收纳态</code> <sub>折叠收纳形态</sub> |
| <img src="docs/images/reverse.png" alt="3D 模型与成品视图（Reverse）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Reverse）</sub> | <img src="docs/images/train.png" alt="3D 模型与成品视图（Train）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Train）</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/exploded.png" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：两级 72→12、72→12 正齿轮实现 36 倍增速传动，摇臂可由 57 mm 折叠至 5 mm，兼容 130 与 RF-300 直流电机，免 608 轴承全 3D 打印结构，附透明开窗观察架与红灯负载演示。
- **English**：Two-stage 72:12 × 72:12 spur-gear train delivering a 36× step-up ratio with a folding crank handle, dual 130/RF-300 motor compatibility, bearing-free printed shafts, transparent inspection frames, and LED output demo.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 3D 打印 / 3D Print (`3d-print`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥18 (耗材 + 130/RF-300 电机与 LED 负载) |
| 当前状态 / Status | 完整交付 (CadQuery 参数化两级 36× 增速齿轮 + 3MF 分盘 + STL/STEP + 装配 GLB) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| ID | 部件 | Item | 规格 Specification | 数量 Qty | 单位 Unit | 估计单价 CNY | 估计小计 CNY | 备注 Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | 透明支架耗材 | Clear PETG | front + rear | 120 | g | 0.045 | 5.40 | 含两侧框 / Both sides |
| 02 | 深蓝结构耗材 | Navy PLA | plinth + deck + crank + pins + socket + ties | 97 | g | 0.038 | 3.69 | 第3盘 / Plate 3 |
| 03 | 橙黄耗材 | Amber PLA | wheel + roller + liner_130 | 38 | g | 0.038 | 1.44 | 使用 RF-300 可省衬套 / Omit liner for RF-300 |
| 04 | 青绿耗材 | Teal PLA | cluster | 34 | g | 0.038 | 1.29 | 一体复合轮 / Compound gear |
| 05 | 朱红耗材 | Vermilion PLA | lever + pinion | 8 | g | 0.038 | 0.30 | 第4盘 / Plate 4 |
| 06 | 有刷电机 | Brushed motor | 130 OR RF-300 low speed winding Ø2 shaft | 1 | pc | 3.00 | 3.00 | 二选一 / Choose one only |
| 07 | 低圆头螺钉 | Low button screw | M3x10 | 14 | pc | 0.05 | 0.70 | 底8 顶4 轴2 / Base 8 deck 4 shafts 2 |
| 08 | 低圆头螺钉 | Low button screw | M3x12 | 6 | pc | 0.05 | 0.30 | 拉柱4 卡座2 / Ties 4 socket 2 |
| 09 | 低圆头螺钉 | Low button screw | M3x16 | 2 | pc | 0.06 | 0.12 | 枢轴和定位 / Hinge and lock |
| 10 | 握把长螺钉 | Grip screw | M3x40 | 1 | pc | 0.16 | 0.16 | 穿过 grip_pin / Through grip_pin |
| 11 | 径向紧定螺钉 | Flat tip set screw | M3x6 | 1 | pc | 0.08 | 0.08 | 勿压瘪机壳 / Tighten gently |
| 12 | 加大垫片 | Fender washers | M3 OD12 + OD10 ≤0.7 thick | 1 | pair | 0.12 | 0.12 | 输入轴和中轴各1 / Drive and idler |
| 13 | 接线柱螺钉 | Terminal bolts | M3x16 conductive | 2 | pc | 0.08 | 0.16 | 从下向上 / From below |
| 14 | 接线柱螺母 | Nuts | M3 | 4 | pc | 0.03 | 0.12 | 每端2只 / Two per terminal |
| 15 | 接线柱垫片 | Terminal washers | M3 OD7 | 2 | pc | 0.03 | 0.06 | 每端1只 / One per terminal |
| 16 | 高亮红灯 | High efficiency red LED | Ø5 mm low Vf 20 mA rated | 1 | pc | 0.15 | 0.15 | 有极性 / Polarized |
| 17 | 限流电阻 | Series resistor | 330 ohm 0.25 W | 1 | pc | 0.03 | 0.03 | 实测选值 / Recheck against voltage |
| 18 | 反向保护二极管 | Reverse protection diode | 1N4148 | 1 | pc | 0.05 | 0.05 | 与LED反并联 / Antiparallel to LED |
| 19 | 导线和辅料 | Wire and sundries | 2 x 160 mm flexible insulated wire + sleeve + tape + solder | 1 | set | 0.50 | 0.50 | 调紧垫片另按需要剪裁 / Shim to suit |
| TOTAL | 估算合计 | Estimated total | 130 configuration | 1 | set |  | 17.67 | 不含运费工具电费 / Excludes delivery tools and electricity |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 54 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/RF300.glb`](hardware/3d-models/RF300.glb)
- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/parts/cluster.step`](hardware/3d-models/parts/cluster.step)
- [`hardware/3d-models/parts/cluster.stl`](hardware/3d-models/parts/cluster.stl)
- [`hardware/3d-models/parts/crank.step`](hardware/3d-models/parts/crank.step)
- [`hardware/3d-models/parts/crank.stl`](hardware/3d-models/parts/crank.stl)
- [`hardware/3d-models/parts/deck.step`](hardware/3d-models/parts/deck.step)
- [`hardware/3d-models/parts/deck.stl`](hardware/3d-models/parts/deck.stl)
- [`hardware/3d-models/parts/drive_D.step`](hardware/3d-models/parts/drive_D.step)
- [`hardware/3d-models/parts/drive_D.stl`](hardware/3d-models/parts/drive_D.stl)
- [`hardware/3d-models/parts/front.step`](hardware/3d-models/parts/front.step)
- [`hardware/3d-models/parts/front.stl`](hardware/3d-models/parts/front.stl)
- [`hardware/3d-models/parts/grip_pin.step`](hardware/3d-models/parts/grip_pin.step)
- [`hardware/3d-models/parts/grip_pin.stl`](hardware/3d-models/parts/grip_pin.stl)
- [`hardware/3d-models/parts/idler_pin.step`](hardware/3d-models/parts/idler_pin.step)

## 预览图集 / Gallery

![exploded.png](docs/images/exploded.png)
![folded.png](docs/images/folded.png)
![hero.png](docs/images/hero.png)
![reverse.png](docs/images/reverse.png)
![sheet.png](docs/images/sheet.png)
![train.png](docs/images/train.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
