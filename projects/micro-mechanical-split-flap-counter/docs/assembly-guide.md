# SPLIT / 03 · 三位纯机械翻页计数牌

**SplitFlap Counter · 3-Digit Mechanical Split-Flap Desk Counter**  
Creative Guild · Batch 2 · #50 · `mechanical` · `micro-mechanical-split-flap-counter`

![SPLIT / 03 机械计数牌，展示读数 328](images/thumb.jpg)

[装配图 / Assembly guide](Assembly-guide.pdf) · [三维预览 / GLB](assembly.glb) · [整机 / STEP](assembly.step) · [分盘 / Plates](plates/) · [自检报告 / Engineering report](REPORT.md) · [BOM](BOM.csv) · [MIT](LICENSE)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/exploded.png" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="images/guide_01.png" alt="装配指引图（Guide 01）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Guide 01）</sub> |
| <img src="images/guide_02.png" alt="装配指引图（Guide 02）" width="420" /><br/><code>Step 02</code> <sub>装配指引图（Guide 02）</sub> | <img src="images/guide_03.png" alt="装配指引图（Guide 03）" width="420" /><br/><code>Step 03</code> <sub>装配指引图（Guide 03）</sub> |
| <img src="images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 04</code> <sub>多视角与结构工程表（Sheet）</sub> |   |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

机场翻页牌把一张卡的正反面用在两个相邻读数上。SPLIT / 03 把这种交替露字的动作做进一台桌面计数器。按下右侧橙色拨杆，再手动抬起。每个完整动作的设计目标是增加一格。前窗左侧的拨边可以直接调整对应位，适合记录习惯、里程碑或完成次数。

**状态为可打印工程原型。** 已完成 CAD、网格和指定运动路径的计算机检查，未做实物打样。棘爪回弹、实际咔嗒声、连续进位和寿命有待试装验证。建议先打印个位组件，测试合格后再打整机。

| 规格 | 设计值 |
|---|---|
| 整机与读数 | 165 × 78 × 92 mm，000–999，示例为 328 |
| 滚筒 | 三位独立转动，每位 10 片，步距 36° |
| 字卡 | 板宽 35 mm，含耳宽 39.9 mm，高 27.8 mm，厚 1.8 mm，双面各凹 0.30 mm |
| 进位 | 单拨销、五槽轮、16∶32 外啮合齿轮，9 → 0 触发 |
| 打印 | 0.4 mm 喷嘴，A1 级 256 mm 平台。PLA 结构件、PETG 弹性件，少量粘接固定 |
| 电改 | 底盖有 28BYJ-48 外置安装孔，未配置电机、减速联接或控制电路 |

### 打印、组装及归零

1. 直接切片请依次打开 `plates/01_shell.3mf` 至 `04_PETG.3mf`。`parts.3mf` 是四组并排的总览，超出单张 A1 热床。按材料和颜色拆批，先检查支撑、桥接和小销的裙边。`parts/` 中每个 STL 印一次，STEP 采用装配坐标。所有尺寸按毫米、100% 比例。
2. `H/T/U` 分别为百、十、个。每位依次装入 `leaf_0` 到 `leaf_9`。叶片 n 的一面刻 n 的上半字，反面刻下一数的下半字，9 的反面为 0 下半。填漆或用浅色膜切 `digits-A4.svg` 的 `digits` 组。红色校准线应为 50 mm，刻膜时关闭该组。每两行一套，三套自上而下用于 H、T、U。把同一数字的下半字贴在前一张卡的背面。先干试，勿在轴耳上涂胶。
3. 右视时机头在左。从前上方的显示卡起，沿顺时针每孔加一。每个右盘的十根小柱向内，套住 D 形毂，留出转动间隙。十位和个位左盘的小拨销向左露出 3.75 mm。后支架的五槽面朝右，16 齿面朝左。按[报告中的相位说明](REPORT.md#phase)对齐两级进位。
4. 固定后弹片的上端，装入拨臂和侧止销，依次套入隔套、三个轮组并穿轴。把两组后托架及复合轮放进底盖定位槽。先干装前框，让每张上卡的自由端落在挡唇后方，慢试后再固定外壳。
5. 正立使用，前方留 10 mm 净空。拨杆下压到底再抬起，卡住时先查看卡耳、剥离唇和进位相位。用每窗左侧拨边向下逐位推进，**按个、十、百的顺序归零**。跨过 9 时仍会带动高位。没有独立离合器、一键清零或反向倒扣机构。

## English

A split-flap sign uses both faces of each card for consecutive readings. This desk counter borrows that interaction from airport displays and tactile milestone trackers. A thumb lever drives a ten-tooth ratchet. Three printed leaf springs locate the drums. At rollover, a single pin indexes a five-slot wheel through a nominal 72°. The 16-tooth pinion then turns a 32-tooth wheel by 36° in the counting direction.

**Printable engineering prototype.** The CAD, meshes and prescribed poses have been checked digitally. No physical build has been tested. Click sound, spring return, carry reliability and wear still need bench tests. Start with the units drum.

- **Envelope** — 165 × 78 × 92 mm. Range 000–999. The reference assembly reads 328.
- **Cards** — three sets of ten. Width 35 mm, 39.9 mm over trunnions, height 27.8 mm, thickness 1.8 mm. Engraving depth is 0.30 mm per face. The base has an external 28BYJ-48 mounting pattern only.
- **Fabrication** — 0.4 mm nozzle, 256 mm bed, PLA for structure, PETG for the flexures and lever group. Allow a little adhesive for stationary joints. No electronics, purchased springs or metal axle are required.

### Build and operate

1. Import the four files in `plates/` separately. The overview `parts.3mf` spans four bed regions. Print each named part once. The STL files are in print orientation and the STEP files use assembly coordinates. Use millimetres at 100%. Check bridging on the reverse engraving and add brims to the three loose pins.
2. `H`, `T`, `U` mean hundreds, tens and units. The top half on card n pairs with the bottom half on the preceding card. Fill the recesses with paint or cut the `digits` group of `digits-A4.svg` in light vinyl. Exclude the red 50 mm calibration line. Each two rows form a complete set. Apply the lower half of zero to the back of card nine.
3. Looking from the right with the front on your left, install increasing card numbers clockwise from the upper display position. The pegs face inward on the right wheel. Dry-fit the D connector and leave both trunnions free. Set the two left-facing carry pins to project 3.75 mm. With the low drum showing nine, its pin points 18° below the rear horizontal. Put the star on the right of each rear post, pinion toward the left, with the two nearest slots straddling the forward line at ±36°.
4. Seat the rear springs and lever stop. Thread the shaft through the collars, drums and lever. Align the transfer towers in the base, then slip the upper card tips behind the front lips. Test 009 → 010, 099 → 100 and 999 → 000 before bonding. See the [three illustrated sheets](Assembly-guide.pdf).
5. Keep the counter upright with 10 mm clear in front. Push the lever down and lift it back manually. Roll each exposed edge downward for quick setting. Reset **units first, then tens, then hundreds**, as rollover still advances the next drum. There is no reverse drive, disconnect clutch or one-touch reset.

## 复现 / Rebuild

在已具备 `src/requirements.txt` 所列依赖的 Python 3.11 环境，从项目根目录运行。Use a fresh destination in a Python 3.11 environment with the listed dependencies.

```sh
python -I src/rebuild.py build
python -I src/test_carry.py build/raw
python -I src/rebuild.py build-zero readout=0
python -I src/lettering.py digits-copy.svg
```

`src/model.py` 中的 `PARAMS` 为建模入口，`src/params.json` 记录本版实参。`build/raw/` 含基础装配及轨迹测量，`build/export/` 含分件、分盘、填色 GLB 和装配 STEP。独立脚本会检查单实体及网格体积，原始 `cad run` 全套壁厚和配合检查保存在 `checks/geometry.json`。封面、标注和文字资料单独生成。修改主体尺寸时要同步检查相邻机构、装配相位和排盘坐标。

`PARAMS` in `src/model.py` holds the design settings. `src/params.json` records the released values. The standalone build exports the solids, print meshes, 3MF layouts and colored assembly under `build/export/`. It validates solids and mesh volumes and runs the prescribed motion samples. The full service-side thickness and fit audit is archived in `checks/geometry.json`. Render and annotation scripts are separate. When changing the envelope, check mating parts and the fixed plate layout again.

```sh
python -I src/studio.py build/export hero 2880 9
python -I src/studio.py build/export exploded 1920 6
python -I src/studio.py build/export drum 1920 6
python -I src/studio.py build/export open 1760 7
python -I src/guide.py build/export
```

标注程序默认使用 Linux Noto Sans CJK 字体目录，也可设置 `CJK_FONTS`。The guide uses the Linux Noto Sans CJK collection. Its leader positions refer to the supplied 328 configuration.

## 开源 / License

Copyright 2026 Creative Guild Contributors. [MIT License](LICENSE). 本项目仅参考翻页显示与手拨计数的品类理念，几何、字形、机构布局、源码、外观和文档均为独立原创，无第三方商标图样或专有设计复刻。All project geometry, numeral outlines, mechanism layout, code, appearance and documentation were independently created. The inspiration is the product category and interaction only. Retain the MIT notice when redistributing. Third-party tools retain their own licenses.