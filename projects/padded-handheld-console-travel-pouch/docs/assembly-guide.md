# DeckCozy Sleeve · 绗缝掌机旅行软包

Creative Guild · Batch 3 · #111 · `plush` · `padded-handheld-console-travel-pouch` · MIT

![青绿色菱格软包、橙色双拉头和外网兜 / Quilted shell, twin pulls and mesh pocket](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/assembly_guide.jpg" alt="装配指引图（Assembly Guide）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly Guide）</sub> | <img src="images/qa_sheet.png" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 02</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 选码与开工

通勤时，散落的卡带、外露的拉链牙和挤到摇杆的配件很容易碰到屏幕。DeckCozy 用一块可翻动的绒面隔板把设备和卡带分开，把耳机等小件留在包外。灵感仅来自 Walmart 与 Amazon 的掌机旅行收纳品类，设计从空白参数模型开始。

**本版按设备净容纳目标解释题给尺寸**。请先量含摇杆、扳机、外壳的最大包络。表中缝线框不含绗缝鼓量、扣具和腕带。各型号均待实样确认。

| 尺码 / Size | 目标净包络 / Target capacity, mm | 缝线框 / Seam box, mm | 选择 1:1 纸格 / Print | 用途 / Intended fit |
|---|---|---|---|---|
| S | 155 × 105 × 32 | 171 × 121 × 60 | [10 页 / sheets](patterns/S/patterns_a4_1to1.pdf) | 复古掌机，PocketBit 需实量 / compact retro |
| M | 260 × 125 × 42 | 276 × 141 × 70 | [16 页 / sheets](patterns/M/patterns_a4_1to1.pdf) | 原版 Switch 级 / standard handheld |
| L 加配 / extra | 310 × 135 × 55 | 326 × 151 × 83 | [18 页 / sheets](patterns/L/patterns_a4_1to1.pdf) | Steam Deck 级试装 / larger handheld |

1. 只打印所选尺码的横向 A4，选“实际大小”或 100%。每页校对 100 mm 标尺，按同组 TILE 编号横拼，十字对齐，重叠 12 mm。红线裁、蓝线缝、绿线转印、青线绗缝。CAD 选 mm，批量裁剪见各码 `by_material/`。
2. 面布用 210D 防泼尼龙，正反大面各配 8 mm 铺棉。先绗面、装弹网，再加短绒内里。隔板背面车六格，卡槽朝外，光滑绒面朝屏幕。小 TF 卡先装适配卡套。
3. 双头反装拉链沿三边开启。折绒护唇包住内侧链牙，后脊固定翻片和 D 扣。包好内缝，经打开的拉链翻正，再扣腕带。详见[六步图](renders/assembly_guide.png)、[工程单](REPORT.md)及[散买预算](BOM.csv)。
4. 先用等尺寸软模试装，装满卡槽复测。凡有压键、勾链或需用力合包的情况，先改版。清洁绒面，避免砂粒划屏。外兜只临时放轻薄物，充电宝须断电、冷却、端口隔离，装入后不得挤压掌机。包内禁止充电或运行设备。腕带不可用于悬吊或防坠。

<!-- removed broken legacy image ref: renders/interior.png -->

## Build and use

DeckCozy is an original passive sleeve inspired by the travel-storage category at Walmart and Amazon. A soft divider keeps loose media away from the display. Each broad face combines water-repellent 210D nylon, 8 mm polyester batting and fine microfleece. A reverse-coil two-slider zipper, folded tooth guard, stretch pocket and detachable wrist loop complete the construction.

Use the **target capacity** column above, including sticks, triggers and any case. The seam box is larger. M is too short for a Steam Deck. L is a separate trial pattern. PocketBit dimensions and model-specific fit have not been verified. Start with a dummy of the same size.

1. Choose one landscape A4 file. Print at actual size, verify each 100 mm ruler and overlap matching tile crosses by 12 mm. Red is cut, blue is stitch, green is registration, purple is grain, teal is quilt, orange is zip or binding. Main seams include 7 mm. See the [illustrated key](renders/assembly_guide.png) and [cut list](renders/qa_sheet.png).
2. Quilt A and B to D from the center out. Turn three sides of G under 6 mm and stitch to A, leaving the bound edge open. Add C liners. Attach J on one H only, sewing the bottom and seven vertical lines at 22 mm centers. Bind H / I / H together. Use a carrier for microSD cards. Face the smooth side toward the screen.
3. Sandwich the zipper tapes between matching E layers, leaving 8 mm between the folds. Catch folded K behind the lower tape. Attach N through the D-ring over stay T, and join the divider to F with L, leaving 24 mm free. Close the rail ends to F. Join the two rims to the body panels, match the marks, bind the seams and turn through the open zipper. Overlap Q ends by 25 mm around the swivel clip and reinforce.
4. Check all controls and the zipper with the pockets loaded. Never force the closure. Clean grit off the lining. Carry only light accessories outside. Disconnect and cool power banks, protect the terminals and never charge or run electronics inside. The loop is not a fall arrest device. No waterproof, impact, scratch or drop rating has been tested.

## 工程入口 / Project files

- [总版 CAD](patterns/patterns_aama.dxf) · [HPGL](patterns/patterns.plt) · [SVG](patterns/patterns.svg) · [A4](patterns/patterns_a4_1to1.pdf) · [JSON](patterns/pattern_manifest.json). Each size folder also contains cut-only DXFs sorted by material and quantity. Only layer 1 is a cut path. Check units before machining.
- [闭合 / Closed](model.glb) · [打开 / Open](model_open.glb) · [Blender](scene.blend) · [Physics proxy](model_inflated.glb). The product views show M. The simple pressure shell tests shape trends only. It cannot predict padding response or physical fit.
- [复现 / Rebuild](src/BUILD.md) · [QA readback](qa/readback.json). Source dimensions use millimeters. `BOM.csv` lists estimated CNY purchases separately by size. Choose one prefix.

## 许可 / License

本项目的几何、图样、建模脚本、外观和文档独立原创，按 [MIT](LICENSE) 开放。商标名称仅说明适配方向，不代表品牌合作或背书。没有第三方标志、角色或专有造型，也没有内置供电或电路。保留版权和许可声明即可按许可使用、修改与再分发。

Copyright © 2026 Creative Guild Contributors. The original patterns, geometry, scripts, product styling and documentation are released under the [MIT License](LICENSE). Retain the copyright and license notice. Product names identify intended use only. There is no brand affiliation or endorsement. External software remains under its own licenses.
