# HelioOrrery · 手摇日地月三球仪

**HelioOrrery: Hand-Crank Sun-Earth-Moon Mechanical Orrery**

Creative Guild · Batch 2 · #47 · `desk-planetarium-solar-orrery` · `mechanical`

![HelioOrrery](images/thumb.jpg)

[六秒展示 / Film](final.mp4) · [动态模型 / Animated GLB](model.glb) · [装配索引 / Assembly key](assembly.png) · [公差块 / Fit coupon](fit_test.stl) · [物料 / BOM](BOM.csv) · [检查报告 / Verification](REPORT.md)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/exploded.jpg" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="images/assembly.jpg" alt="装配指引图（Assembly）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly）</sub> |
| <img src="images/contact.jpg" alt="工程质检与多视图总览（Contact）" width="420" /><br/><code>Step 02</code> <sub>工程质检与多视图总览（Contact）</sub> | <img src="images/earth_gores.png" alt="零件排布与下料工艺图（Earth Gores）" width="420" /><br/><code>Step 03</code> <sub>零件排布与下料工艺图（Earth Gores）</sub> |
| <img src="images/qa_sheet.png" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 04</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |   |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

灵感来自黄铜与木质桌面天文仪的手摇体验。透过深蓝刻度盘能看见 112 齿年轮，反向伸出的红尖指针读出太阳黄经。月臂从地球下方独立转动，太阳和子午环一起转。整机无电路，中心柱有 Ø6 mm 预留通道，太阳的亮度来自渲染材质。所有专用结构均提供打印件，另用一只 608ZZ、五颗 M3×25 和胶粘剂。

**原型状态**　已做网格、传动和文件回读检查。尚未实机切片、打印、试装或测扭矩。先验证公差块与地月支路，再投入整盘打印。齿轮和小件有夹手、误吞风险，平放慢摇，勿让儿童单独操作。

### 尺度和运动

|项目|设计值|
|---|---|
|底座及刻度盘|底座含侧座 217 × 190 × 10 mm，刻度盘 Ø190 mm，12 月份、24 黄经、144 细分|
|球径及轨道|太阳 56、地球 32、月球 12.9 mm。地月轴距中心 102 mm，月臂半径 40 mm|
|外廓|初始姿态 283.60 × 190 × 181 mm，建议清空 Ø330 mm 桌面|
|驱动|侧置竖轴曲柄，曲柄半径 25 mm。俯视顺时针转 4 圈，悬臂逆时针 1 圈|
|齿形|20° 渐开线直齿。下层模数 1.5，上层模数 1。每轮分度圆齿厚减 0.125 mm，配对总切向侧隙 0.25 mm|
|演示倍率|每年相对悬臂月臂 12 圈、地轴 16 圈。相对底座月臂方向转 13 圈、太阳反转 5 圈|

地轴倾斜 23.5°，方位随悬臂改变。月球围绕导管竖轴转，地球球心随倾斜结构横向偏置约 12.7 mm。比例经过压缩，适合演示相对运动，不能用于推算四季日照、交食或真实日期。节气度数表示太阳视黄经，每 15° 一格，月份为等分近似。红色四格对应春分、夏至、秋分、冬至。

### 打印和试配

1. 使用毫米、100% 比例。`plates/` 是 256 × 256 mm 打印床的通用 3MF 几何分盘，每盘一次。`stl/` 是等价单件，含重复件，每文件一次。第 08 盘和根目录 `fit_test.stl` 是同一个测试件。`parts.csv` 中 `REF` 是五金和弯曲装配状态，勿再打印。编号 40 已并入 38。
2. 先打印 08 盘。左侧大孔 Ø22.25 试 608 外圈。按 STL 原始 XY 朝向，右侧靠 +Y 一排从左到右为 Ø2.58、3.50、3.75、4.00、8.00，靠 −Y 一排为 Ø6.25、6.50、8.25、10.50 mm。先试螺纹底孔、轴和轴套，按本机实测做孔补偿，保持齿轮中心距。Ø2.58 孔先用 M3×0.5 丝锥手攻。
3. 01 底板、02 手柄和主柱、03 年轮、04 刻度盘、05 上部传动和地月、06 太阳用低翘曲 PLA+。建议 0.4 mm 喷嘴、0.15 mm 层高、4 圈壁。底板 18–25% 填充，齿轮和悬臂 45–65%，细轴实心，球体 8–12% 减重。43 垫片厚 0.45 mm，建议首层及后续均 0.15 mm。细字可用 0.25 mm 喷嘴。球体赤道面向下，50 平放。对 04、09、47 的轴肩根据预览局部支撑，长杆加裙边或防翘边，导管孔道内禁止生成支撑。
4. 07 盘的 42 是 Ø3.5 × 91.914 mm 的 TPU 95A 直条，横放、实心，建议 0.10–0.15 mm 层高，低速打印，清理接缝与首层毛边。先穿入 41 试转，检验在弯道中的滑动与回弹。不得用刚性 PLA 代替。所有漆膜和胶水都要避开轴孔、齿面与止推面。

### 组装与使用

参照 [编号爆炸图](assembly.png) 和 [啮合表](src/CONNECTIONS.md)。下文以底板下表面为 Z=0，单位 mm。先干装，分组固化。胶接同转零件，滑动副留干净。

1. **底座与曲柄**　将 02 垂直胶固在 01，底面齐平。H1 外圈放入左侧台阶孔，内圈与 04 的 Ø7.75 段配合，轴肩支在内圈。少量胶分别固定内外圈到轴和座，避免渗入防尘盖。03 套在主柱底部。05 放在 03 上，06 放在 04 上，齿面均从 Z12 起。05、10 同轴胶合，06、07 与 04 胶合。先留出装盘空间。
2. **刻度盘与悬臂**　将 110–114 五柱放在底板孔上，12 的 285° 朝向手柄轴，五颗 M3 从上穿入，交叉轻拧。装 08、09。将 13 胶在 10 顶端，底面 Z55，保持主柱滑动。14 对中贴在短端下侧，15、16 在上侧，指针朝外。将 22 仅胶到 02，底面 Z64，与 13 隔 3 mm。用临时等高垫片定位，固化后抽出。
3. **传动轴**　沿悬臂长端从中心量 45、81、102 mm 分别为 A、B、E。170、171 底端与悬臂底面齐平并固定。A 自下而上套 `180 / 23 / 190 / 29`，B 套 `181 / 24 / 191 / 30 / 32 / 35`。每组各自同转，胶合相邻轮毂和隔套，不粘轴。顶帽 330、331 只粘到固定轴顶，点缀 340、341。保留 A、B 的轴向活动量。齿相按下面的表定位后再固化。
4. **地月套轴**　将 20 对准 E 孔，21 位于 E 向侧边凸耳 17 mm 处。将 25 与 42 下端胶合，轴底从齿轮下端伸出 9 mm，穿 20 和 13。沿软轴装入 27，桥板底面 Z70，只粘 21。先将 31、36、37 和 46 组为同转套筒，放到 27 上。**由上向下把 41 的直端穿过月臂和套筒**，弯头朝 21 一侧，软轴穿过导管。41 的底面仅胶固到 27，勿粘 31。确认月臂自由转过 B 轴帽。
5. **球体**　软轴上端依次装 43、44S、44N、45，软轴与地球固定，43 靠在导管端面自由旋转。47 插入 46 远端，装 48S、48N、49。主轴上装 26、28、38、39 为太阳转子，26 与 22 之间必须能滑动。把两半 52 套上 51，从侧面送入 50，装 53、54，子午环底面居中粘至 39。用附送的 `earth_gores.png` 按 **120 × 60 mm 整页**打印，沿轮廓裁 12 瓣，赤道对齐贴球，并修剪极孔。
6. **验收**　每叠一层就慢转，优先检查 25 与 27、46 与 341 的间距及 42 摩擦。清除象脚和齿间毛刺，干膜润滑。若出现卡滞，停转并逐组排查。从指针对齐 285° 起，顺时针慢摇四圈，指针应回到 285°，月臂相对悬臂应完成 12 圈。视频中的速度只用于展示。

**装配齿相**　将长臂指向 +X，取各轮在自身中心朝 +X 的径向线作基准。05、22、24、29、35、36 为齿顶居中，06、23、25、28、30 为齿槽居中。两个 21 齿轮在同一朝向时，一方的 +X 齿顶对着另一方的 −X 齿槽。所有层先试啮合再胶固。允许整套转动后的位置与静帧不同。

## English

**HelioOrrery** is an independently designed hand-cranked tabletop orrery inspired by the exposed movements of brass and walnut astronomical instruments. A pointer opposite the Earth arm reads solar longitude. The outboard crank drives an open year wheel, a rotating solar meridian, a tilted terrestrial spindle and a separate lunar sleeve. No electronics are fitted. The central post has a 6 mm service bore. The warm glow is a rendered finish.

This is a digitally checked engineering prototype. Physical slicing, printing, load testing and wear tests remain outstanding. The dedicated parts are printable. Supply one 608ZZ bearing, five M3 × 25 low-head screws and adhesives separately. Keep fingers clear of the gears and small parts away from children. Run slowly on a level surface.

**Specifications.** The 217 × 190 mm base carries a 190 mm dial. The assembly is 181 mm tall. Allow a 330 mm clear circle. Sun, Earth and Moon diameters are 56, 32 and 12.9 mm. The Earth station is 102 mm from the centre with a 40 mm lunar arm. A 25 mm throw and four clockwise input turns advance the carrier one turn counterclockwise, viewed from above. Spur gears use a 20° pressure angle, modules 1.5 and 1.0 in separate stages and 0.25 mm total circular backlash. In the carrier frame the Moon takes 12 turns and the globe 16 axial turns. The Sun makes five reverse turns in the base frame. The tilted 23.5° guide follows the carrier, offsetting the globe centre about 12.7 mm from the lunar pivot. The compressed demonstration does not predict dates, insolation or eclipses.

### Print and assemble

1. Open the eight Core 3MF plates on a 256 mm square bed at 100% in millimetres, or print each individual STL once. Plate 08 duplicates the separate fit coupon. The 22.25 mm hole tests the bearing. From left to right the upper row is 2.58, 3.50, 3.75, 4.00 and 8.00 mm and the lower row is 6.25, 6.50, 8.25 and 10.50 mm. Adjust hole compensation first. Tap the pilot holes M3 × 0.5. Ignore `REF` rows when printing.
2. Start with PLA+, a 0.4 mm nozzle, 0.15 mm layers and four walls. Use 18–25% infill for the plinth, 45–65% for gears and arm, solid pins and 8–12% for hemispheres resting on their equators. Use three 0.15 mm layers on washer 43. Inspect overhangs at shoulders 04, 09 and 47. Keep the guide bore clear. Print shaft 42 flat and solid in 95A TPU, 3.5 × 91.914 mm, and test it in guide 41. Avoid paint or adhesive on running surfaces.
3. Bond 02 flush with the underside of 01. Seat the 608 in the side recess and seat 04 on its inner race. Retain each race separately. Fit 03, then pair 05 with 06 at Z12. Bond 05 to 10, and 06 and 07 to 04. Use pillars 110–114 and five screws to mount 12 with 285° towards the crank. Fit 08 and 09. Attach 13 to 10 at Z55, fit counterweight 14 below the short end and pointer 15–16 above. Bond 22 only to the stationary post at Z64.
4. With the long arm along +X, centre a tooth on the local +X radius of 05, 22, 24, 29, 35 and 36. Centre a gap on 06, 23, 25, 28 and 30. Fit fixed arbors 170 and 171 flush to the bottom of 13 at radii 45 and 81 mm. Stack `180 / 23 / 190 / 29` on A and `181 / 24 / 191 / 30 / 32 / 35` on B from bottom upwards. Bond each rotating stack together, leaving the arbor free. Attach 330/331 only to the arbor ends, then 340/341.
5. At radius 102 mm install 20 and offset pier 21 on the side lug 17 mm away. Bond 25 to shaft 42 with 9 mm protruding below. Insert into 20 and 13. Slide 27 down the shaft and bond only to 21 at Z70. Join 31, 36, 37 and 46 as one lunar rotor. Lower the straight end of guide 41 through that rotor from above while feeding 42 through its bore. Point the bend towards the pier. Bond the guide foot to 27 only. Verify clearance over cap 341.
6. Fit 43, 44S, 44N and 45 on the flexible spindle. Keep the bearing face free. Assemble 47, 48S, 48N and 49 on the lunar hand. Join 26, 28, 38 and 39 around the post without bonding to 22. Insert the 52 hemispheres on pin 51 sideways into frame 50. Fit 53 and 54 and centre the frame on 39. Print the whole gore sheet at 120 × 60 mm, trim and align the twelve strips along the equator. Test after each layer. Stop if binding occurs. A four-turn cycle should return the red pointer to 285°.

## 节气索引 / Solar longitude key

|月 / Month|第一格 / First|第二格 / Second|
|---|---|---|
|JAN|285° 小寒 · Minor Cold|300° 大寒 · Major Cold|
|FEB|315° 立春 · Start of Spring|330° 雨水 · Rain Water|
|MAR|345° 惊蛰 · Awakening of Insects|000° 春分 · March Equinox|
|APR|015° 清明 · Clear and Bright|030° 谷雨 · Grain Rain|
|MAY|045° 立夏 · Start of Summer|060° 小满 · Grain Buds|
|JUN|075° 芒种 · Grain in Ear|090° 夏至 · June Solstice|
|JUL|105° 小暑 · Minor Heat|120° 大暑 · Major Heat|
|AUG|135° 立秋 · Start of Autumn|150° 处暑 · End of Heat|
|SEP|165° 白露 · White Dew|180° 秋分 · September Equinox|
|OCT|195° 寒露 · Cold Dew|210° 霜降 · Frost Descent|
|NOV|225° 立冬 · Start of Winter|240° 小雪 · Minor Snow|
|DEC|255° 大雪 · Major Snow|270° 冬至 · December Solstice|

## 从源码重建 / Rebuild from source

在交付目录的副本内执行。使用 Blender 5.3 内置 Python、系统 Python 3、NumPy、Pillow、FFmpeg。`src/atlas.png` 已附，只有重绘地球时需要先运行 `art.py`。`annotate.py` 使用 Noto Sans CJK 字体，其他系统可改字体路径。临时文件写到同级 `../work/`。Blender Studio 的额外装配辅助检查为可选项。

Run in a writable copy of this directory. Blender 5.3 includes its own Python. The image and audio utilities use system Python 3 with NumPy and Pillow, plus FFmpeg. The atlas is included. Adjust the Noto Sans CJK path in `annotate.py` if necessary. Temporary checkpoints and PNG frames go into `../work/`. The studio assembly helper is optional outside the original environment.

```sh
python3 -I src/art.py
blender -b --factory-startup --python-exit-code 1 -P src/build.py
blender -b scene.blend --python-exit-code 1 -P src/print.py
python3 -I src/verify.py
blender -b scene.blend --python-exit-code 1 -P src/sweep.py
blender -b scene.blend --python-exit-code 1 -P src/web.py
for shot in hero dial exploded
do
  blender -b scene.blend --python-exit-code 1 -P src/shoot.py -- "$shot"
done
cp renders/hero.png thumbnail.png
python3 -I src/annotate.py
blender -b scene.blend --python-exit-code 1 -P src/shoot.py -- film 1 144
python3 -I src/encode.py
ffmpeg -v error -xerror -i final.mp4 -f null -
```

## 开源 / License

Copyright (c) 2026 Creative Guild Contributors. [MIT](LICENSE). 几何、机构组合、外观、原创示意地图、代码与文档独立制作，未引用众筹项目专有设计、商标或标志。保留许可证及版权声明即可使用、修改、分发和商用。The design, illustrations, code and documentation are original contributions released under MIT. Retain the copyright and permission notice with copies or substantial portions. No third-party product assets or brand marks are included.