# Creative Guild 06 · 手摇发电机 / Hand-crank dynamo

两级 **72→12、72→12** 正齿轮让手柄每转一圈，电机理论转 **36 圈**。两片开窗透明支架夹住轮系，转动幅度为 57 mm 的摇臂能折到距输入轴心 5 mm 的位置。130 版用 17 个打印件，RF-300 版省去一个衬套。采用打印轴、M3 螺钉和滑动轴承孔，无需 608。按 [BOM.csv](BOM.csv) 估算材料费 **¥17.67**。全部打印件通过数字装配检查。尚未试印、实装或测得发电电压，**先核对电机绕组和轴伸**。高速玩具电机在普通手速下可能无法点亮 LED。

Two 6× stages give **36 motor turns per crank revolution**. The handle folds from a 57 mm radius to 5 mm. Print 17 parts for a 130 motor or 16 for an RF-300. Printed shafts run in plain bores and use M3 fasteners. Estimated materials cost **CNY 17.67**. The digital fit checks passed. Printing, assembly and electrical output remain untested. Check the winding and shaft projection before printing. A fast toy motor may produce too little voltage at hand speed.

[<!-- removed broken legacy image ref: renders/hero_small.png -->](renders/hero.png)

| 打开文件 / Open | 内容 / Contents |
|---|---|
| [130 装配体](assembly.glb) · [RF-300 装配体](RF300.glb) | Y 向上，米制 glTF。含电机、灯、端子、示意走线、紧固件。`ref_` 为外购件示意，非加工图。 / Y-up, metres. Nodes prefixed `ref_` show purchased items and illustrative wiring. |
| [多色总盘](parts.3mf) · [前架](plates/01_front.3mf) · [后架](plates/02_rear.3mf) · [深蓝件](plates/03_navy.3mf) · [传动件](plates/04_gears.3mf) | 总包 4 盘 5 色，含 3MF 基础材质和分盘、料槽元数据。**建议优先逐盘打开**，尤其是不同切片器忽略盘位或料槽时。 / Four beds, five colours. Use individual files if the slicer ignores plate or spool metadata. |
| [零件](parts/) · [源码](src/model.py) · [参数](src/params.json) · [MIT](LICENSE) | 每个文件名对应同名 STL 和 STEP。STL 已转到打印方向，STEP 使用装配坐标，单位 mm。 / STLs sit on the bed. STEP solids share the assembly origin in mm. |
| [背面](renders/reverse.png) · [爆炸](renders/exploded.png) · [折叠](renders/folded.png) · [传动](renders/train.png) · [检查总图](renders/sheet.png) | 点击图片可看大图。自动检查图仅含打印件，透明件在该图中显示为实色。 / Open the full-resolution views. The inspection sheet shows prints only, with opaque shading. |

![多视图与剖面 / CAD inspection sheet](images/sheet.png)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/exploded.png" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 01　零件与打印 / Parts and printing

下表每行 1 件。尺寸为 STL 方向的包围盒，单位 mm。重量按实体体积 × 1.24 g/cm³，便于复核模型。壁厚为采样最小值 / 第 5 百分位，悬垂为超过 45° 的面面积（mm²）。默认全部关闭支撑，* 表示先看局部桥接预览。 / One per row. Sizes are print-oriented bounds in mm. Mass uses solid volume × 1.24 g/cm³. Walls show sampled minimum / 5th percentile in mm. Overhang is area above 45° in mm². Start without supports. Check bridges marked * in the slicer.

|盘 Plate · 文件 Part|尺寸 Size|材料及贴床面 Material & bed face|实心 g|壁厚 Wall|悬垂 OH|
|---|---|---|---:|---:|---:|
|01 `front` 前架|209×137.4×5.6|透明 PETG 内面 / inner*|75.6|1.30 / 5.60|115.9|
|02 `rear` 后架|209×137.4×5.6|透明 PETG 内面 / inner*|78.7|1.32 / 5.60|115.9|
|03 `plinth` 底座|220×84×6|PLA 底面 / bottom*|119.0|0.36 / 4.60|201.0|
|03 `deck` 演示座|58×36×4|PLA 底面 / bottom|9.9|3.57 / 4.52|0|
|03 `socket` 压环|32×46.2×8|PLA 环面 / ring face*|4.1|0.77 / 2.90|7.1|
|03 `drive_D` 输入轴|16×16×40.25|PLA 大帽 / cap|4.5|1.75 / 3.25|0|
|03 `idler_pin` 中轴|16×16×28.3|PLA 大帽 / cap|2.2|2.60 / 2.75|0|
|03 `tie_1` 左拉柱|10.8×10.8×18|PLA 端面 / end|1.9|4.15 / 4.15|0|
|03 `tie_2` 右拉柱|10.8×10.8×18|PLA 端面 / end|1.9|4.15 / 4.15|0|
|03 `crank` 内臂|62×19×9.8|PLA 沉孔朝上 / recess up|12.2|2.70 / 3.97|0|
|03 `grip_pin` 握把轴|13.2×13.2×33.9|PLA 大帽 / cap|2.0|2.30 / 2.30|0|
|04 `wheel` 72T 输入轮|110.64×110.64×16.25|PLA 橙黄，大面 / broad face|38.9|1.25 / 1.95|0|
|04 `cluster` 12T+72T 复合轮|110.64×110.64×16.15|PLA 青绿，大轮朝下 / large gear down|40.7|1.44 / 2.41|0|
|04 `pinion` 12T 电机轮|20.13×20.13×6.6|PLA 朱红，端面 / end|1.9|1.55 / 2.08|0|
|04 `liner_130` 扁壳衬套|24.28×24.3×11.35|PLA 橙黄，端面 / end|2.4|0.43 / 1.75|0|
|04 `lever` 外臂|43.6×17.6×8|PLA 朱红，宽面 / broad face|6.7|6.57 / 7.13|0.2|
|04 `roller` 转握套|15.86×16×30|PLA 橙黄，端面 / end*|5.1|2.83 / 3.25|22.9|

**切片建议**　A1 / P1S，256³，0.4 mm 喷嘴。基础层高 0.20 mm，齿轮 0.16 mm，Arachne 可变线宽，外墙 35–45 mm/s。框和底板 3 道墙、上下各 4 层、15–20% 填充。齿轮和曲柄 4 道墙、30–40%，轴、握把销和小轮 5 道墙或实心。首层象脚补偿先试 0.15 mm，轴件可加 3 mm 外沿，去净毛边。透明 PETG 先干燥，同向实心线可提升透视度但增加用料，层纹通常仍可见。大窗承担主要观察功能。先试打小轮、衬套和轴，核对孔缩。第 4 盘可按颜色拆打，无需 AMS。多色打印请自行映射耗材、放置擦料塔并检查碰撞。RF-300 版在第 4 盘删去 `liner_130`。

**Slicing**　Use an A1 or P1S with a 0.4 mm nozzle. Start at 0.20 mm layers, 0.16 for gears, variable line width and 35–45 mm/s outer walls. Use three walls, four top and bottom layers and 15–20% infill for the frame and base. Use four walls and 30–40% for gears and arms. Use five walls or solid fill for shafts and the motor pinion. Try 0.15 mm elephant-foot compensation and a 3 mm brim on tall pins. Dry clear PETG first. Aligned solid lines can improve clarity at higher cost. Layer lines will remain visible. Test the pinion, liner and shaft fits first. Plate 4 can be split by colour for a single spool. Check spool mapping, purge tower space and the sliced preview. Remove `liner_130` for the RF-300 version.

**预算 / Budget**　17 件实心折算约 407.7 g。估计正常填充耗材 297 g，按透明 PETG ¥45/kg、PLA ¥38/kg，约 ¥12.12，另计一只电机 ¥3 和五金电料 ¥2.55。价格按散件分摊，未询价或实际切片，不含运费、电费、工具、换色冲刷和失败重印。 / The 407.7 g solid equivalent differs from the estimated 297 g with infill. Allow CNY 12.12 for filament, 3 for one motor and 2.55 for hardware and electronics. These are estimates before slicing, shipping, electricity, tools, purging and reprints.

## 02　尺寸、参数与检查 / Dimensions, parameters and checks

[<!-- removed broken legacy image ref: renders/train_small.png -->](renders/train.png)

|参数 Parameters|默认值与作用 / Default and purpose|
|---|---|
|`module`, `driver`, `driven`|1.5 mm，72、12。两对分度圆 Ø108 / Ø18，中心距 63，三轴 X = −63 / 0 / +63，Z = 75。 / Pitch diameters 108 and 18 mm. Both centres are 63 mm apart.|
|`pressure`, `tip`, `dedendum`, `backlash`|25°、1.32、1.80、0.25 mm。每轮分度圆齿厚减 0.125 mm，合计侧隙 0.25 mm。 / Each pitch-circle tooth loses 0.125 mm for 0.25 mm total tangential backlash per mesh.|
|`inside`, `side_t`, `layer`, `face`|内宽 18、侧架 5.6、两级中心面 Y = ±4.5、齿宽 6.6。相邻大轮轴向相隔 2.4。 / 18 mm inside span, 5.6 mm sides, 6.6 mm faces with a 2.4 mm axial gap.|
|`shaft`, `nose`, `journal`, `slide`, `fit`|Ø11 阶梯 D 轴、Ø9 小端、Ø8 中轴。轴承孔单边 0.22，D 孔单边 0.20。 / Stepped D drive and plain idler. Radial running clearance 0.22, keyed clearance 0.20 mm.|
|`motor_d`, `flat_motor_d`, `flat_motor_h`, `pinion_id`|Ø24.4 圆壳、Ø20.4 扁壳、平面距 15.4、名义压配孔 Ø1.95。 / Round can, flattened can diameter, across flats and pilot press bore.|
|`reach`, `hinge`, `lock`, `led`, `terminal`|摇距 57、铰点半径 31、定位孔距铰点 12、灯孔 Ø5.3、两接线柱中心相距 30。 / Throw 57, pivot 31, lock offset 12, LED bore 5.3 and post pitch 30 mm.|
|`window_pts`, `feet`, `ties`, `labels`|窗口控制点、底脚孔、横柱和刻字独立可调。改齿数或模数要联查窗、轴心、毂间隙与刻字。 / Recheck the windows, shaft supports, hub clearances and lettering when changing gear sizes.|

**验证结果**　[CAD 检查](checks/cad.json) 为 17 件、0 错误、0 警告。独立回读 [STEP 与 STL](checks/step_stl.json) 均为有效单体，最大体积差 0.069% 以内。五份 3MF 均回读成功，单盘包围盒间距大于 4 mm，各自落在 256 mm 热床内。未在 Bambu Studio 实际切片。`parts.3mf` 是四盘布局，按普通单床场景导入会显示盘外对象，请用 `plates/` 中独立文件。

[运动检查](checks/motion.json) 使用同形两级的齿轮轮廓。大轮一个齿距 5° 取 361 个相位，小轮反向转 30°，交叠面积为 0，理论端面重合度约 1.285。大轮外廓额外膨胀 0.085 mm 再检仍无交叠。装配静态最近面距约 0.12 mm，和分度圆切向总侧隙定义不同。摇臂转一圈取 180 个位置，折叠半圈取 91 个位置，未见打印件穿插，距底座上表面最低约 3.2 mm。该间隙不适合手指伸入。全程按名义中心和刚体计算，未模拟打印偏差、轴挠曲、摩擦、疲劳及负载。`ref_` 件另做[相交检查](checks/reference_contacts.json)，在 0.02 mm³ 以上检测到的打印件与参考件相交均为螺钉大径进入 Ø2.5 底孔。压配按实轴试配，预览轴简化至孔径。

**局部细节**　采样不能覆盖每个齿尖。大小齿轮齿顶弧宽约 0.96 / 0.79 mm，先检查切片是否保留齿顶。底板刻字边、压环横孔出口和衬套开缝边的局部射线值偏小，见表中最小值。底槽下名义厚 4.6 mm，压环径向主壁 3.6 mm，衬套圆弧主壁约 1.75 mm。侧板横孔和压环横孔为 Ø2.5，底板沉台为 Ø6.6 短桥，转握套底边有小圆角。出现下垂时可局部加支撑或修孔，勿在齿面加支撑。

**Verification**　All 17 parts passed with zero CAD errors or warnings. Each STEP and STL reopens as one valid body. Maximum volume deviation was under 0.069%. All five 3MF files were reloaded and checked for bed placement, with over 4 mm between part bounds on each bed. Actual slicing in Bambu Studio is pending. Use separate plates if the combined file opens as one oversized scene.

Both stages use the same profile. Across 361 phases per tooth pitch, the large gear turned 5° and the small gear turned −30° without overlap, including a second pass with 0.085 mm outward offset on the large gear. The theoretical transverse contact ratio is 1.285. A nearest static flank distance of about 0.12 mm is consistent with a total 0.25 mm tangential backlash at pitch. The handle cleared the printed structure in 180 rotation positions and 91 folding positions. Minimum clearance above the base was about 3.2 mm. Keep fingers clear. This rigid model excludes wear, flex, printer tolerances and electrical loading. Reference intersections above 0.02 mm³ came from screw major diameters in tapping holes. The motor shaft preview uses the pilot diameter.

Inspect the 0.96 / 0.79 mm tooth tips in the slicer. Local thin readings occur at lettering, the radial screw opening and the split liner edges. Nominal material under the base grooves is 4.6 mm, the ring wall is 3.6 mm and the curved liner wall is about 1.75 mm. Check the 2.5 mm transverse holes, 6.6 mm counterbores and roller fillet for sag. Add local support only if needed. Keep gear flanks clean.

## 03　选电机与拼装 / Motor selection and assembly

[<!-- removed broken legacy image ref: renders/exploded_small.png -->](renders/exploded.png)

**开工前**　用卡尺、电表、M3 丝锥、手钻或铰刀、内六角扳手及焊接工具。将模型正面朝向自己，左侧输入，右侧电机，底板刻字在前。优先选低转速、高反电势的有刷永磁电机，如空载约 6 V / 5000 rpm 或更慢的绕组。型号只描述外壳系列。若铭牌为 3 V / 15000 rpm，手摇 90 rpm 时按空载比例粗估仅 0.65 V，通常不够。先测现有电机更可靠。

|核对位置 / Check|适用参考尺寸 / Reference fit|
|---|---|
|RF-300|圆壳 Ø24.4 × 12.4，直接装入 Ø24.8 卡位。 / Round can, Ø24.4 × 12.4, in the Ø24.8 seat without a liner.|
|130|Ø20.4 × 25，平面距 15.4，衬套内腔 Ø20.8 / 15.8。 / Ø20.4 × 25, 15.4 across flats. Liner opening Ø20.8 / 15.8.|
|前端盖 / Nose|轴 Ø2，自机壳端面伸出建议 8–10 mm，前凸台 Ø≤14、高≤2.5。小轮近电机端距端面 3.2 mm，建议套入轴至少 4.8 mm。 / Ø2 shaft projecting 8–10 mm from the can face. Boss ≤14 diameter and ≤2.5 high. Leave 3.2 mm from can face to nearest gear face and at least 4.8 mm shaft engagement.|
|紧固件 / Hardware|见 [BOM](BOM.csv)。建议 M3 低圆头 Ø≤6、高≤2 mm，轴端加大垫片厚≤0.7。底孔 Ø2.5 先攻 M3×0.5 或选适用塑料的成形螺钉。 / Low heads ≤6 diameter and ≤2 mm high, shaft washers ≤0.7 thick. Tap Ø2.5 pilots M3×0.5 or use compatible thread-forming screws.|

1. **清孔并干装。** 先去除首层毛边，轻修 Ø8.44、Ø11.44 滑孔和 D 孔。中间轴固定，复合轮绕轴转。套入时应无明显卡点。轴端、底脚、顶板、压环耳、拉柱、摇臂和压环径向孔的 Ø2.5 底孔先攻丝。注意盲孔深度，勿把通孔和轴承孔也攻丝。
2. **从后板装电机。** 后架内面朝上。电机从背面插入，130 加开缝套，平面上下、开缝向左，RF-300 直接装。用两颗 M3×12 将 `socket` 从背面压在后架上，右侧 M3×6 平端顶丝轻压。按实际松紧对称加薄胶带垫，检查同轴。小轮从板内安装，托住轴尾或用压齿器，逐步修整 Ø1.95 孔至轻压入，禁止锤击。小轮应位于 Y=1.2 至 7.8。凸台过高或短轴型需换合适电机或重设轮位。
3. **摆放两级轮。** 两根带帽轴从后板背面穿入，轴帽在外。中轴套入青绿复合轮，大轮靠后、小轮朝前，缓转使其与红色电机轮啮合。左侧 D 轴套橙黄输入轮，长毂朝后，大齿面靠前，配入青绿小轮。两根 18 mm 拉柱先用两颗 M3×12 从后面固定。避免侧板压紧齿轮。
4. **合前架和底座。** 对准两轴，前架大观察圆孔在右，中轴沉孔朝外。用另外两颗 M3×12 锁住拉柱，Ø10 垫片配 M3×10 固定中轴。把两片底脚同时落入 1.4 深槽，从底部用八颗 M3×10 交替拧紧。先手拨测试，确认两对轮都能顺畅转过一圈，轴帽和大轮不刮板。
5. **装折臂与握套。** 内臂沉孔朝外，对准小 D 端，M3×10 配 Ø12 垫片锁到轴肩。红色外臂靠输入轴的一孔是枢轴，中孔是定位孔，两处各用 M3×16。将握套套到 `grip_pin`，帽朝操作者，M3×40 从帽端贯穿拧入外臂末端，握套应能自由旋转。收纳时停转，取下中间定位螺钉，略松枢轴，将外臂翻转 180°，定位螺钉拧回另一预留孔。折叠改变摇距，握套仍朝前伸出。使用前恢复展开并锁紧。
6. **预接顶板。** 从下往上穿入 5 mm LED，凸缘贴板底，少量胶固定。两颗导电 M3×16 同样从下穿入，底部压好预接引线，上面各用一颗螺母固定，垫片与第二颗螺母夹电机线。立柱间距 30 mm。先接好下方元件并绝缘，再用四颗 M3×10 将顶板固定于两架。线沿背面走，离开齿轮。顶板左正右负，先按下一节判定极性。

[<!-- removed broken legacy image ref: renders/reverse_small.png -->](renders/reverse.png)

**Before starting**　Gather callipers, a multimeter, M3 tap, pin vise or reamer, hex keys and soldering tools. Face the lettering with the crank on the left and motor on the right. Prefer a brushed permanent-magnet motor with a low-speed winding, for example around 5000 rpm at 6 V or slower. Can size alone cannot establish output. A 3 V, 15000 rpm toy motor might give only about 0.65 V at 90 crank rpm. Measure first.

1. **Prepare the bores.** Remove first-layer burrs. Clean the Ø8.44 and Ø11.44 running bores and D holes gently. The cluster rotates on a fixed pin. Tap the Ø2.5 pilots in shaft ends, frame edges, motor mount holes, ties, arms and radial clamp. Respect blind-hole depths. Leave clearance and bearing holes smooth.
2. **Fit the motor to the rear frame.** Insert from the back. For a 130, put the liner flats horizontal with the slit on the left as seen from the operator side. Omit the liner for RF-300. Fix the socket with two M3×12 screws and gently adjust the right-hand M3×6 flat-tip screw. Shim evenly as needed to centre the can. Press the small pinion on from inside, supporting the far shaft end. Open the Ø1.95 pilot gradually for a light press fit. Never hammer. Set the gear between Y=1.2 and 7.8. A short shaft or tall boss needs a suitable motor or revised gear position.
3. **Load the train.** Slide both headed pins in from the back. Put the teal cluster on the middle pin with its large gear at the rear and small gear facing you. Turn slightly to mesh with the motor pinion. Fit the amber wheel to the left D shaft with its long hub to the rear. Engage the front pair. Install the two 18 mm ties from the rear with two M3×12 screws.
4. **Close the frame.** Put the front frame over the shafts with its large round window on the right and centre recess out. Fit two more M3×12 screws to the ties. Retain the centre pin with an M3×10 and Ø10 washer. Seat both feet in the 1.4 mm grooves and tighten eight M3×10 screws from underneath in alternating order. Turn slowly to check both meshes and side clearances.
5. **Install the folding crank.** Put the inner arm on the smaller D end with the recess out. Use an M3×10 and Ø12 washer. Attach the red arm with an M3×16 pivot in the hole nearest the input and an M3×16 lock in the middle hole. Slide the roller over the grip pin, cap toward you. Pass an M3×40 through the cap into the tip of the red arm. Confirm the roller spins freely. To stow, stop, remove the lock, loosen the pivot slightly, swing the red arm 180° and secure it in the other hole. The grip still projects forward. Extend and lock before cranking.
6. **Prewire the deck.** Insert the LED from below until its flange seats, then tack it in place. Insert two conductive M3×16 bolts from below, trapping the internal leads under the heads. Use one nut above each hole and clamp the motor lead with a washer and second nut. Wire and insulate the underside before mounting the deck with four M3×10 screws. Route the leads behind the frame away from the teeth. The left post is positive from the operator side. Check polarity as described below.

[<!-- removed broken legacy image ref: renders/folded_small.png -->](renders/folded.png)

## 04　点灯实验 / Lighting experiment

先不接电机线。固定底板，万用表拨直流电压档，测电机两端。朝选定方向缓慢加速，检查 60、90、120 rpm 手速对应的 2160、3240、4320 rpm 电机转速下的开路电压。红笔读数为正时，红笔所在导线接左柱。先以 2.5–5 V 为演示目标。若低于约 1.8 V，先查轴打滑、摩擦和选型，优先换低速绕组。不要猛烈加速。换转向会反极性。

```text
Motor +  ──  (+) post  ── 330 Ω ──┬── A  LED  K ──┬── (−) post ── Motor −
                                  └── K 4148  A ──┘
```

LED 长脚为阳极 A，短脚或壳平边为阴极 K。1N4148 色环端 K 接到 LED 的 A 端，和灯反并联。电阻串在两支路外，保护二极管在预览中省略。以红灯压降 1.8 V、实测带载 3 V 举例，约 `(3−1.8)/330 = 3.6 mA`。用电表量电阻两端电压，除以 330 得电流。带载电压会下降。若测得高于 5 V，先停下，按实际最高电压及灯额定值重算电阻，建议目标 5–10 mA。学生可比较空载和点灯时的摇动阻力，记录光亮随手速的变化。

Measure open-circuit DC voltage before connecting the motor wires. Secure the base. Turn in a chosen direction and increase speed gradually. At 60, 90 and 120 crank rpm the motor turns at 2160, 3240 and 4320 rpm. With a positive meter reading connect the red-probe lead to the left post. Aim for 2.5–5 V initially. Below about 1.8 V, check slipping, drag and winding selection. Prefer a slower winding to excessive crank speed. Reversing direction reverses polarity.

The long LED leg is the anode A. The short leg or flat edge marks cathode K. Connect the striped end of the 1N4148 to LED A and the other end to LED K. Both branches share the series resistor. The protection diode is omitted from the render. At 3 V under load with a 1.8 V red LED, current is approximately 3.6 mA. Measure voltage across the resistor and divide by 330 for amperes. If output exceeds 5 V, stop and select a resistor using the highest measured voltage and LED rating, aiming for 5–10 mA. Compare crank effort open-circuit and under load, then observe brightness at different speeds.

**安全 / Safety**　观察窗开放，齿间、摇臂和底板附近有夹点。成人监督，扎好长发，手握转套中段，另一手按远离轮系的底板边缘或用夹具固定。卡滞立即停转。勿接市电、电池或外部电源，勿用电钻驱动。 / Exposed gears and the crank can pinch. Supervise children, secure hair, hold the middle of the roller and clamp the base or steady its outer edge away from moving parts. Stop on binding. Do not connect mains, batteries or external power. Do not drive with a drill.

## 05　复建和假设 / Rebuild and assumptions

在含 CadQuery、trimesh、manifold3d、NumPy、SciPy、Pillow、VTK 的 `cadpython` 和 `cad` 工具环境中，从本目录运行。首行生成默认模型，最后一行示范调孔。`src/model.py` 的 `PARAMS` 是建模入口，`params.json` 是本版快照。后处理脚本按本版布局与电机尺寸编写，改外形后同步校对分盘、示意件和相机。 / Run from this folder with the CAD tools and Python packages above. `PARAMS` controls the design. The JSON is a snapshot. The last command shows a bore adjustment. Recheck the fixed plate layout, hardware references and cameras after dimension changes.

```bash
cad run src/model.py --bed a1 --out build
cadpython src/verify.py build
mkdir -p rebuild/checks rebuild/renders rebuild/src
cp build/params.json rebuild/src/
cadpython src/plates.py build rebuild
cadpython src/preview.py build rebuild
cadpython src/hardware_check.py rebuild
cadpython src/render.py rebuild
cad run src/model.py --bed a1 --set pinion_id=2.0 --out fit-test
```

本任务只有文字，无概念图、实物公差或电机数据表。自定了开窗轮廓、25° 压力角、截短齿顶、M3 方案、双孔定位折臂、五色材料及参考电路。齿面用渐开线离散点生成，基圆以下简化过渡。透明效果为 GLB 材质示意，非光学承诺。按个人档案采用 CadQuery、A1 打印预检、STL/STEP/3MF 导出与水密核验。所有建模和检查在本任务 CAD 沙箱内完成，无实体打印机或电机测试数据。设计、源码和本项目文档按 [MIT](LICENSE) 发布，版权署名暂用 Creative Guild contributors。

The brief supplied text only, without drawings, tolerances or motor data sheets. Design assumptions include open frames, 25° pressure angle, shortened tooth tips, M3 hardware, a two-position folding arm, five colours and a reference circuit. Involutes use sampled points with a simplified transition below the base circle. GLB transparency illustrates the concept. The user's CAD workflow informed the CadQuery build, A1 preflight, STL/STEP/3MF exports and watertight checks. All work was digital in the CAD sandbox. No physical printer or motor measurements were available. The original design, code and documentation use the [MIT License](LICENSE), attributed to Creative Guild contributors.
