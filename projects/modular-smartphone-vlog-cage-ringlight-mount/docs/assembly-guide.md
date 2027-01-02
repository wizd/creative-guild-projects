# CamRing Rig · 模块化双握把手机电影摄影提笼与补光支架

**Creative Guild · Batch 3 · #104**  
`modular-smartphone-vlog-cage-ringlight-mount`　·　`3d-print`　·　MIT　·　2026

![CamRing Rig](images/thumb.jpg)

[零件对照 / Parts key](renders/parts.png) · [空框 / Bare rig](renders/bare.png) · [背夹 / Rear carrier](renders/rear.png) · [物料 / BOM](BOM.csv) · [检验 / Verification](REPORT.md)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

![工程质检与多视图总览（Qa Sheet）](images/qa_sheet.png)

*工程质检与多视图总览（Qa Sheet）*
<!-- ASSEMBLY_VISUALS_END -->

## 中文

这个设计从沃尔玛、亚马逊手机拍摄套件的使用场景出发。双手握稳手机时，补光灯和麦克风需要各自的安装位。上脚架、换竖拍或接移动硬盘时，创作者还需要保留线缆空间。CamRing 用一个窄边主框承力，握把、镜框与背夹可以分别拆下。整套几何、造型、代码和文档均独立设计。环形补光灯须自备带锁紧冷靴脚的轻型款，正面圆环是滤镜座。

### 先量设备

|接口|设计尺寸与选用条件，单位 mm|
|---|---|
|手机|横放，短边 62–92，槽宽 12，建议含壳厚 7–11。主框净窗 188 × 113，角 R8，建议机长 ≤178 并预留插头余量。镜头凸起须另量。|
|夹紧|M6×1 平端丝杆，双 Ø4 导杆，42 × 11.8 × 2 的 TPU 垫。中间约 46 宽是夹持区，装夹前左右移动避开按键。侧窗 14 × 26.5，偏离窗口时用短弯头线。|
|握把|中心距 314，左右各两颗 M5，前面开口叉槽宽 5.6，底部穿绳槽约 16 × 6。|
|冷靴|主框三座，握把各一座。内宽 18.9、入口 12.9、底片净高 2.45、轨道长 21。用于有独立锁紧环的灯、枪麦或 #73 AirTally OBS 的冷靴版，纯机械连接。|
|三脚架|底部两孔，中心及偏右 55。两侧各一孔，轴心高 78。全部装 1/4″-20 UNC 金属嵌件。|
|背夹|两条 4.5 × 23 穿带槽，20 宽绑带。托台有效深约 16.8。先试宽约 50–60、厚 ≤15 的扁平设备，图示为 54 × 70 × 13.2 的 SSD。|
|滤镜|F01 为 Ø54.4 × 5.5 台阶孔，净光孔 Ø49。胶接带前缘的金属内牙圈，使用 M52×0.75 外牙滤镜。默认光轴位于主框中心左侧 64、距底 80。|

以上为设计值和数字检查。未逐款验证手机、补光灯或 #73 实物。夹口范围不能保证镜头、按键和插头同时适配。带套手机先测量最厚处。背夹会挡住部分屏幕，可在需要取景时卸下。

### 打印

![零件](images/parts.jpg)

`print/` 有四个独立毫米制 3MF，每盘配同名整盘 STL，`print/parts/` 提供单件。三种入口任选一种，避免重复打印。3MF 为通用网格容器，导入后选本机与材料配置。若出现“作为一个多零件对象导入”，选择保留各对象位置。使用 256 × 256 平台、原尺寸。小平台按单件重新排版，A01 至少需要 218 × 151 有效区域，另留裙边。请勿全局缩放补偿孔径。

|盘|零件|建议工艺起点|
|---|---|---|
|P01|A01 主框|PETG，0.4 喷嘴，0.16–0.20 层高，5–6 道墙，6 层顶底，35–45% 陀螺填充。检查横孔、冷靴和嵌件孔首层。|
|P02|B01 左、C01 右|叉臂大平面朝床，掌心弧面及悬伸处加局部可剥支撑，建议 6 道墙、40% 填充。橙环与深色握区可后上色。|
|P03|D01 下座、E01 上爪、F01 镜框、G01 背夹|PETG 同上。保留座孔，重点检查 G01 前挡唇悬挑及背面通槽。|
|P04|T01 下垫、T02 上垫|干燥 95A TPU，0.2 层高，3 道墙，满填充，20–30 mm/s。平放免支撑。|

先在废料上试装嵌件，并在切片软件中截取冷靴、夹槽、小孔局部试打。检查桥接、首层象脚、填充和支撑后再整盘打印。紧固点周围可设高填充。印字、金属件、绑带、展示手机和 SSD 不在打印盘内。

### 装配与使用

1. **辨认朝向。** 从镜头面看，三座冷靴向上，背夹位于另一面。清除毛刺与支撑。按下表安装嵌件，用恒温压头保持垂直，先验证嵌件厂家要求的预孔、深度和拉脱强度。切勿把 M6 与英制螺纹混用。
2. **装下座和上爪。** 两颗 ST3×16 自底部沉孔进入 D01，先手紧。T01、T02 贴在相向的平面。将两根 Ø4×55 导杆胶固在 E01 两个外侧 Ø4.2 盲孔内，插入 5，利用主框 Ø4.56 孔校直，避免胶流入滑道。待固化后，从框内将导杆向上穿过顶梁。M6 丝杆由上旋下，平端落在 E01 中心浅窝。退丝杆时需手托上爪，它没有弹簧回位或防脱卡环。
3. **装握把。** 四颗 M5×16 带大垫片预旋入前面四角，留出约 9.5 间隙。左右叉口朝框心滑入，确认两叉根同时到位，交替锁紧。拆卸时先托住框，松两颗再向外滑。开口叉槽依靠预紧力防滑，每次开拍前检查。
4. **装手机。** 先拆镜框、背夹并松开丝杆。手机上边先入上爪，抬起越过下唇后就位。极限宽度装入困难时先拆 D01，托住设备后再装回，禁止撬压屏幕。检查侧键、充电口与镜头避让，转至防滑即可。每转移动约 1 mm。不要用工具加力。
5. **装滤镜。** 先试配金属圈，筒身 Ø54，前肩 Ø57。仅在外壁施胶，让后端贴实台阶，勿污染细牙。固化后用 M4×14、薄垫片通过长槽锁到左柱前面。移动镜框调高，横向微移手机对准主摄。手旋滤镜并拍白墙查四角，超广角、闪光或多镜头切换受挡时卸掉镜框。
6. **装背夹。** 先把绑带穿过 G01 两侧竖槽。在下梁背面预装两颗 M4×12 及薄垫，从上方放下背夹，使下开槽骑在螺杆上后锁紧。设备靠背板坐在托台，扎带绕回粘合，保持散热与端口畅通。卸载时托住附件、松旋钮、向上提。
7. **装附件与换向。** 沿前后方向推入冷靴脚，拧紧附件自带压环并系保险绳。先检查相邻灯体、麦克风与导杆之间的空间。横拍用底孔，竖拍先卸对应握把，优先用右侧孔，左侧若干涉再卸镜框。检查脚架螺柱伸出量并加合适垫片，防止顶底。切换时托住整机。

|A01 位置|嵌件 × 数量|标称预孔 Ø × 深度|
|---|---|---|
|前四角|M5 × 4|7.2 × 8.4|
|顶中|M6 × 1|8.08 × 9.4，下有 Ø6.7 通孔|
|左前与底梁背面|M4 × 3|5.6 × 6.4|
|底、侧|1/4″-20 × 4|9.6 × 10.4，末端另有让位孔|

**安全。** 先用同重假件在软垫上方低位试夹、试摇、换向，确认嵌件、胶接、叉口和绑带无位移。使用独立手机防坠绳，勿悬吊、车外安装或在人群上方使用。高温、裂纹、螺纹松动或塑料蠕变时立即停用。本项目仅为无源机械支架，无电路，无额定载荷。灯与电源限用合规、绝缘且带限流保护的安全特低电压成品，禁止挤压电池或夹损线缆。

---

## English · CamRing Rig — Modular Dual-Handle Smartphone Cinema Vlog Cage & Accessory Mount

The design addresses a common problem in smartphone filming kits seen in large retail categories. Two hands steady the camera while lights, a microphone and a drive all need space. A narrow chassis carries removable grips, a filter carriage and a strap cradle. The front ring is for a filter. A compact light or ring light mounts on a locking shoe foot and is supplied separately.

**Fit before printing.** The landscape clamp targets phones 62–92 mm across the short edge with a 12 mm jaw channel. Start with a 7–11 mm case thickness, a length up to 178 mm and a clear 46 mm central contact area. The opening is 188 × 113 mm with 8 mm corner radii. Check button locations, lens protrusion and cable bend radius in the 14 × 26.5 mm side windows. The illustrated device is 156 × 78 mm. Physical compatibility across all handsets has not been tested.

|Feature|Dimensions in millimetres|
|---|---|
|Motion|M6×1 flat-tip screw, twin Ø4 × 55 guides at 32 centres, 42 × 11.8 × 2 TPU pads|
|Support|314 grip spacing, two open 5.6 forks per grip, lanyard slots near the heel|
|Accessory feet|Three on the bridge, one per grip. Clear base 18.9 × 2.45, throat 12.9, length 21. Use locking feet for a light, microphone or shoe-equipped #73 AirTally OBS. No electrical contacts.|
|Tripod|Two underside and two side 1/4″-20 UNC inserts. Remove the relevant grip for portrait mounting.|
|Media|20 wide hook-and-loop strap, 16.8 usable tray depth. Start with devices 50–60 wide and at most 15 thick. The holder covers part of the screen.|
|Filter|Ø54.4 × 5.5 recess and Ø49 clear stop. Bond a metal M52×0.75 female cell into F01. Optical centre starts 64 left of centre and 80 above the base.|

**Print.** Choose either one Core 3MF per plate, its matching combined STL, or individual files under `print/parts`. Keep millimetres and 100% scale. Layouts target a 256 mm bed. The chassis alone needs 218 × 151 mm plus margin. Select your own printer profile and slice locally. Test a cropped shoe and an insert bore first. Use PETG for plates 01–03 with a 0.4 mm nozzle, 0.16–0.20 mm layers, 5–6 walls, 6 top and bottom layers and 35–45% gyroid. Support the grip undersides and tray lip where needed. Keep bores and rails clean. Print plate 04 in dry 95A TPU at 20–30 mm/s and 100% fill. Grip accents and ink are optional finishes.

**Assembly**

1. Face the lens side toward you. Deburr all mating surfaces. Pilot diameter × depth for M5 front inserts is 7.2 × 8.4, M6 top 8.08 × 9.4, M4 filter and rear 5.6 × 6.4 and UNC sockets 9.6 × 10.4. Verify the insert maker's pilot and retention requirements on scrap before pressing each insert square and flush.
2. Fix D01 from below with two ST3×16 screws. Bond T01 and T02 inside the two cups. Bond the twin pins 5 deep into E01, keep them parallel and keep adhesive out of the sliding holes. Feed them upward through the bridge and advance the M6 screw into the central dimple. Support the free jaw when loosening it.
3. Start four M5×16 knobs with broad washers. Slide B01 and C01 inward until both forks on each grip seat fully, then tighten alternately. The forks rely on friction. To remove, support the cage, loosen both knobs and slide outward.
4. Remove F01 and G01 for access. Lift E01, fit the upper edge first, then lower the phone into D01. Remove and refit the lower saddle if clearance is tight at maximum width. Avoid pressing controls. Tighten gently by hand. Each turn advances about 1 mm.
5. Dry-fit and bond the Ø54 × 7 cell with Ø57 front flange against the F01 shoulder. Keep adhesive off the threads. Lock the slotted ear with an M4×14 knob and washer. Adjust vertically and shift the phone horizontally. Fit the filter by hand and test for vignetting at each focal length.
6. Thread G01 before mounting. Slide its two open slots down onto M4×12 knobs and washers at the back. Seat the drive against the backplate, wrap the strap and check ventilation. Support the load before loosening and lifting the cradle off.
7. Insert shoe feet fore or aft and lock their own collars. Check clearance around the screw and neighbouring equipment. For portrait use, remove the selected grip and any obstructing filter carriage. Check screw protrusion before attaching the tripod.

**Safety.** A digital prototype with no certified load rating. Test a dummy load over padding first, use an independent phone tether and recheck the open forks and inserts regularly. Avoid overhead use, external vehicle mounting and heat. Stop at any creep, cracking or slip. This passive rig contains no electronics. Use insulated, current-limited SELV accessories only. Never compress a battery or pinch a cable.

## 源码复现 / Rebuild

保持目录结构，在包含 `source/` 的目录执行。脚本会在上一级新建或使用 `work/`，重建时请使用独立副本。Use a clean copy with Blender 5.3.0 and Python 3.10+. The following commands regenerate the editable scene, images, print files and geometry checks. Omit `-- hero rear bare` to save the studio without rendering.

```sh
blender -b --factory-startup --python-exit-code 1 -P source/rig.py
blender -b ../work/01_engineering.blend --python-exit-code 1 -P source/studio.py -- hero rear bare
blender -b scene.blend --python-exit-code 1 -P source/export.py
blender -b scene.blend --python-exit-code 1 -P source/gauges.py
python3 -I source/intersections.py
blender -b scene.blend --python-exit-code 1 -P source/parts_view.py
```

将 `renders/hero.png` 复制为 `thumbnail.png`。`scene.blend` 的 08 集合是展示用手机和硬盘。GLB 保留独立网格，省略摄影棚、印字和程序化微纹理。 `checks/qa.json` 与多视图质检图为本次工作室审查记录。Copy the hero to `thumbnail.png`. Collection 08 holds demonstration devices. GLB retains separate meshes, omitting the studio, ink and procedural grain. The studio review sheet and QA log are records of this release.

## 开源许可 / License

Copyright 2026 Creative Guild Contributors. [MIT](LICENSE). 此原创设计只借鉴品类方向和使用需求，无第三方品牌标识。允许修改、制作、销售与再分发，请保留许可和版权声明。All original geometry, artwork, documentation and scripts are licensed under MIT. Keep the copyright and license notice in copies or substantial portions. Third-party devices and names remain their owners’ property.
