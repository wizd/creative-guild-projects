# VinylSpin Clean · 手摇行星齿轮黑胶湿洗机与折叠晾干架

**Creative Guild · Batch 3 · #109**  
`manual-gear-vinyl-record-cleaner-stand` · `mechanical` · MIT

![VinylSpin Clean on a walnut listening bench](images/thumb.jpg)

[中文装配与使用](#中文装配与使用) · [English build guide](#english-build-guide) · [BOM](BOM.csv) · [工程自检](REPORT.md) · [连接表](source/CONNECTIONS.md)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

![工程质检与多视图总览（Qa Sheet）](images/qa_sheet.jpg)

*工程质检与多视图总览（Qa Sheet）*
<!-- ASSEMBLY_VISUALS_END -->

## 中文装配与使用

面向希望一次清洗多张唱片、又不想在桌面常放一个大晾架的收藏者。灵感取自沃尔玛、亚马逊唱片护理品类的操作痛点。固定唱片轴高，操作者可以在槽外夹好纸标再垂直装入。曲柄转四圈，唱片同向转一圈。两面绒刷独立可换，晾架通过平行连杆错动收窄。所有外形、机械结构、代码、场景与文档由本项目独立设计。纯手动，无电源、泵或电路。

**状态为数字工程样机。** 已做网格、尺寸和运动抽检，尚未制造或实测防水。纸标须居中且直径建议 ≤101 mm，直径 103.4–111.4 mm 的整圈接触带必须平整、干净且没有纸边或要播放的音槽。先以废片和纸巾验证。异形片、翘曲片、虫胶片、水敏涂层及超大标请勿直接使用。

### 参数与档位

坐标单位为毫米。以桌面为 Z0，机身中心为 X0，手柄朝前。轴高 176，内底高 20，槽口高 134。空盆外廓 341 × 79 × 120，翼脚展开深度 174。装 12 英寸片后总高 328.4。下表水位是装片静止后最高参考线，初次先少加水。

|规格|基准片径|两侧滚轮孔心 X / Z|距槽口向下|片缘浸深|水至夹盘下缘|
|---|---:|---:|---:|---:|---:|
|7″ 上孔|177.8|±63.57 / 100.24|32|14.9|18|
|10″ 中孔|254|±88.06 / 71.05|25|60|11|
|12″ 下孔|304.8|±104.39 / 51.59|18|92.4|4|

三档默认滚轮 Ø20。**先量真实外径**，唱片的商品尺寸与实测外径可能不同。保持相同档位，配对滚轮外径 = 20 + 基准片径 − 实测片径。`options/` 里有适配 175、250、300 mm 的替代滚轮，各印两只取代 C03。其他相近尺寸用 `python3 -I source/fit_roller.py 12 300 ./my-rollers`，末两参数为实测毫米值和新目录。工具只生成 Ø19.5–26 范围，需试装微调。中心小孔用 Ø7 对中销，大孔约 Ø38.1 加 F03，无需压入。示例片厚 1.8，偏厚或偏薄时重新配硅胶、绒垫与销长。

### 打印和装配

1. **选择文件。** `print/` 中每盘都有 3MF、整盘 STL 和同名文件夹内的单件 STL，三者选一。`model.3mf` 是全部 50 件的多对象总览，需按机器重新排版。单位 mm，比例 100%。A01 一体成型建议可用台面 ≥360 × 100 mm。初始建议 PETG、0.4 喷嘴、0.2 层高、5–6 圈壁、盆底至少 8 层、一般填充 25–35%。齿轮建议 0.12–0.16 层高、实心齿根。C03 单独用软料。E05 可按 [A4 模板](print/template_A4.svg) 用 4 mm 透明板加工，先核验 50 mm 校准线。模板黑色闭合线是护盖和密封圈轮廓，另有水位量规，未补偿切缝。所有件试配、清洗、去毛刺，尤其齿槽、绒刷口与唱片接触边。胶接前在边角料验证粘接与浸泡相容性。
2. **槽体。** 按 [连接表](source/CONNECTIONS.md) 粘 A02，四块 2 mm 防滑垫贴翼脚下。防渗层须完全固化。外侧和内侧刻度用耐水标记沿模板转印，文字与饰条独立于 STL。刷槽 B01 背贴内壁，X0，口朝中间。将 15 × 98 绒条粘在 B02 窄面并向下插入，工作厚约 8.4，绒面间隙用废片调至刚好轻触，两边阻力一致。
3. **支承。** C02 立粘在 C01 上，中心 Y±9，高孔朝槽中央，两板净距 12。C01 中心 X±84。C04 内边距中面 13.75，C05/C06 分别置于外侧与内侧，底座端部留约 0.4。只粘限位条和端挡，保留底座可提取。Ø4 × 24 销穿 Ø4.5 孔及 11.2 宽滚轮，外加止退帽。左右档位一致。
4. **传动。** 先粘 D01 和 D02，D01 顶面 Z90，左右导槽中心平面对称，内挡 X±37.35。D04 穿过 D03 的 Ø16.56 孔，两端同轴粘到 E02 背面与前夹盘盖中心，板与架留 1 mm。E02 上的三销中心半径 27，Ø4 销粘入 Ø4.06 孔，销上套 E03，确保可自由转动。太阳轮齿尖朝右，三颗行星轮均以齿谷朝右，内齿圈齿尖朝右。E04 固定在 Ø8 轴上，经 E05 中孔接 E07。各轮齿宽 8，工作面居中，前后各留 1 mm。将 E01、E05、E06 用四颗低头 M3×25 固定到已攻牙 D03，确认曲柄全周不擦螺头。E07 另一端固定 Ø5 销，装垫片、可转 E08 和端挡。干区用结构胶锁固指定静止配合，转动面不得进胶。
5. **夹盘。** F01 每侧放 8 颗 Ø12×5 磁铁，先做极性标记，面对面相吸。用胶封平两面空隙，外侧粘 F02，前盘固定 Ø7 销。两只硅胶环贴在朝片面，连续粘合无露胶。目标自由厚 1.5，装配厚约 1.1。检查销端不顶住后盖，不得靠增加磁力强压唱片。若压合不匀，换更软垫片或调整销长。夹盘下缘与刷顶间距只有 2 mm，勿让绒条超高。
6. **晾架。** G02 同向粘在 G01 上，槽根对齐，X±56、槽距 21，倾角约 6°。每端用 G03 在下连接，Y±117，四枚 Ø5 对锁螺丝有效夹厚 22，底头低于防滑垫。展开方正后锁紧，H01 用可移胶贴前连杆，存放干燥碳刷。取下唱片和刷座，再松开四轴、错动收窄，见 [收折图](renders/fold.png)。

### 首次试验及使用

- 在远离音响和插座的水平接水盘中，先做空盆最高刻度 24 h 静置检漏。试片盖干纸巾，低速正反转并静置，取出擦干夹盘外部再拆开，检查整圈压痕与纸巾。渗漏、掉色、打滑、夹边、轮不转或刮擦立即停用。推荐从曲柄约每 4 秒一圈开始，避免浪涌。未测试贵重唱片。
- 换档、装片和拆片均在槽外完成。仅抓片缘，双手托住模块，导入前滑轨和两绒面间，再核对最终水位。按 PVC 唱片专用液说明操作，避免液体进入齿轮箱。洗后先提起沥液，擦干夹具外缘再分离。洗净唱片逐张放入配对齿槽，先验证一张稳定，再逐步加至十张。完全干燥后才用碳刷或装袋。使用完倒空并冲洗绒刷，勿让水长期留在槽内。
- 磁铁封装前后均远离儿童、植入式医疗器械、磁卡和拾音头。注意夹手、吞咽及齿轮夹伤危险。不装护盖不操作。请勿用电动工具驱动。桌面音响仅作画面布景。

## English build guide

**VinylSpin Clean** is an original manual wet washer and folding air rack for record collectors. It responds to the need for two-sided cleaning and compact batch drying in the record-care category. A removable gearbox carries the label clamp, so records load outside the bath. One revolution of the carrier takes four turns of the crank. No electrical equipment is needed.

**Digital prototype.** No physical seal, cleaning, stability or load test has been performed. Use centred labels up to 101 mm across. The entire Ø103.4–111.4 mm sealing band must sit on flat, ungrooved vinyl clear of the paper. Avoid shellac, warped records and vulnerable finishes. Check your record first with a sacrificial disc and a dry paper witness.

|Station|Nominal OD|Roller centres X / Z|Below rim|Static clearance to clamp|
|---|---:|---:|---:|---:|
|7 in, upper|177.8|±63.57 / 100.24|32|18|
|10 in, middle|254|±88.06 / 71.05|25|11|
|12 in, lower|304.8|±104.39 / 51.59|18|4|

All dimensions are mm. Table Z0, crank toward the operator, spindle Z176, bath floor Z20, rim Z134. The bath is 341 × 79 × 120 and the two feet span 174. Measure the actual OD. For each station use a matched pair of rollers with OD = 20 + nominal OD − measured OD. Replacement examples for 175, 250 and 300 mm discs are in `options/`. For a different measured OD run `python3 -I source/fit_roller.py 12 300 ./my-rollers`, replacing 12 and 300 with station and measured OD. Check the fit before use. The model uses 1.8 mm media and a 7 mm pilot. Fit F03 only for a compatible large hole, about 38.1 mm.

1. Select one set from `print/` and print at 100% in mm. The root `model.3mf` is a combined object library. Rearrange by bed size. A01 needs an uninterrupted 341 mm footprint. Start with PETG, 0.4 mm nozzle, 0.2 mm layers, 5–6 perimeters and at least eight bottom layers. Use finer layers and solid tooth roots for gears, TPU for C03. Cut E05 from clear 4 mm sheet using the calibrated [template](print/template_A4.svg). Deburr, polish and clean all contact edges.
2. Bond feet at X±123 and add 2 mm pads. Seal and fully cure the bath. Transfer the fill lines from the rim gauge. Bond B01 to the inside walls at X0. Slide in B02 with two soft 15 × 98 pads. Adjust for light, even contact. Glue C02 cheeks to the sleds at Y±9, high holes inboard. Locate removable sleds at X±84 between bonded C04–06 stops. Use the same hole on both sides and retained 4 × 24 pins.
3. Fit the slide stops at Z90. Pass D04 through D03 and bond its ends to the carrier and front clamp cover. Leave 1 mm between carrier and bearing plate. Bond three 4 mm pins to E02 at radius 27. Fit free planets with gaps facing right, sun and ring teeth facing right. Bond the sun and handle to the 8 mm shaft through the guard. Keep adhesive off running surfaces. Fasten E01, E05 and E06 to tapped D03 with four low-head M3 × 25 screws. Fit the grip on the 5 mm pin with washer and retainer. Check a full turn by hand.
4. Place eight opposing pairs of axially magnetised discs in F01. Fully encapsulate the magnets, bond the covers and fix the pilot to the front only. Fit two 1.5 mm soft closed-cell silicone rings, targeting 1.1 mm compressed per side. Check even compression and pilot clearance. Keep magnets clear of children, medical implants, cards and phono cartridges. Never operate without the guard.
5. Bond the two combs in the same direction on G01. Link underneath at Y±117 using four 5 mm binding posts with 22 mm grip. Square and lock the rack with 112 mm between rail centres. Attach the dry brush dock with removable tape. Remove the dock and all records before loosening the joints and sliding the rack closed. The rack has ten 21 mm pitch positions at about 6°.
6. Leak-test the empty bath for 24 hours on a level tray away from electronics. Load a sacrificial disc outside the bath, slide the assembly into the two pads, and check the final static level. Use a PVC-safe solution as directed. Start slowly at one crank turn per four seconds. Stop if there is splash, binding, slip or any mark on the paper witness. Drain and dry the clamp exterior before opening it. Test the rack one record at a time. Let records dry completely before brushing or sleeving. Empty and rinse the bath and pads after use.

### Rebuild / 复现

在解压后的交付目录中运行下列命令。重建会覆盖同名生成文件，建议使用副本。`work` 建在交付目录旁。标准 Blender 5.3 自带 Python 和 NumPy 即可生成几何与渲染。工作室的额外装配和 Workbench 检查依赖相应的本地技能脚本。普通安装不含这些脚本时，`verify.py` 仍执行自交、传动、插槽与 GLB 检查。

Run from a writable copy of the package. Blender 5.3 regenerates geometry and images. Studio helper checks are optional outside the original environment. Keep the shipped reports as the reference run.

```sh
blender -b --factory-startup --python-exit-code 1 -P source/build.py
blender -b scene.blend --python-exit-code 1 -P source/verify.py
blender -b scene.blend --python-exit-code 1 -P source/folding.py
blender -b scene.blend --python-exit-code 1 -P source/shoot.py -- hero drive bath
```

### License / 许可

Copyright (c) 2026 Creative Guild Contributors. [MIT](LICENSE). 可复制、改造、制造和再发布，保留许可及版权声明。Original geometry, scripts, styling and documentation. No third-party product geometry, logos or external assets are included. No warranty or manufacturer affiliation.
