# HelixWave · 桌面螺旋视错觉动能雕塑

**Creative Guild · Batch 2 · #49**  
`kinetic-helix-optical-illusion-spinner` · `mechanical` · MIT · 2026

[循环短片](final.mp4) · [交互模型](model.glb) · [相位对照](renders/phase_guide.png) · [物料](BOM.csv) · [质检](REPORT.md) · [English](#helixwave-in-english)

![HelixWave](images/thumb.jpg)

从正面盯住任意一片翼尖，慢慢转动右侧手柄。每片都留在原来的轴向位置，两个波峰却会沿着金色到青色的弧线移动。把视线移到轴端，双波又合成一圈旋花。反转手柄，波就反向流动。

灵感来自手摇动能雕塑和桌面光学玩具。双叶外轮廓、偏心孔、双拱桥架、下置镂空飞轮和分层台座均为本项目独立绘制。设计将曲柄放在下轮，上方用直轴与偏心销建立各片的相位，让两端普通 608 轴承保持同轴。飞轮通过一根开式圆带带动上轴。手摇版本无需电源。

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/contact.jpg" alt="工程质检与多视图总览（Contact）" width="420" /><br/><code>Step 01</code> <sub>工程质检与多视图总览（Contact）</sub> | <img src="images/phase_guide.jpg" alt="装配指引图（Phase Guide）" width="420" /><br/><code>Step 02</code> <sub>装配指引图（Phase Guide）</sub> |
| <img src="images/qa_sheet.jpg" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 03</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |   |
<!-- ASSEMBLY_VISUALS_END -->

## 规格与文件

|项目|标称值或文件|
|---|---|
|占地与扫掠|台面 176 × 90 mm，含握柄与标饰的保守包络 199 × 90.06 × 174.02 mm，右侧另留约 50 mm 手指空间|
|转子|18 片，每片 7 mm 节距，3.6 mm 板厚，3.4 mm 凸台，背面平整，凸字高 0.6 mm|
|主轴|Ø8 × 165 mm，2 × 608ZZ，定位销 Ø2 × 125 mm，孔心半径 7 mm|
|传动|飞轮 Ø70 mm，摇臂半径 28.5 mm，轴距 70 mm，传动比 1∶1|
|手摇预算|约 ¥73.55，按用量分摊，详见 BOM。电机、工具、运费另计|
|打印件|`STL/` 30 件，各打一件。`plates/` 四个毫米制 3MF。`model.3mf` 汇总四组，跨床面排版，不能直接按单盘开打|
|演示|`scene.blend` 完整工程，`model.glb` 单动作，`final.mp4` 6 秒静音循环。在播放器开启重复播放|

## 打印和分色

优先使用 `plates/`，保持 100% 大小和原始朝向。01 为底板和台面，02 为桥架、腰线、舱盖和传动件，03 为 01–09，04 为 10–18。01、03、04 按 220 × 220 mm 床面排布，02 采用 256 × 256 mm。小床可直接拆用 STL。3MF 保存独立网格和位置，耗材与切片预设需在自己的设备上选择。

- 以 0.4 mm 喷嘴、0.2 mm 层高、4 道壁、5 层顶底起步。台面约 20% 填充，桥架和翼片 30–40%，飞轮和薄隔圈 80–100%。翼片保持同一设置。舱盖大面朝下、桥架沉孔和翼片编号朝上、飞轮带槽端朝上。大平面防翘可加外沿。各件按免支撑方向设计，圆角首层请检查切片预览。
- 先试打 01、02 和一侧轴承座。量孔后再调水平孔补偿。翼片两孔依次为 Ø8.21 和 Ø2.25 mm，轴承沉孔 Ø22.10 × 7 mm。确认能平顺套入再批量打印。轴孔轻修，不要扩大定位销孔。去除首层象脚，尤其注意轮毂端面。
- 单色机可将 01–04 用琥珀金、05–07 用浅金、08–10 用薄荷色、11–14 用青绿、15–18 用深青蓝，或逐片上色。渲染采用 18 档配色，金边和台座字标为可选表面装饰。相位图用深色标出凸字顶面，实体单色打印后可用漆笔轻扫。避开孔壁和带槽。

![按打印方向查看定位孔与编号](images/phase_guide.jpg)

## 装配与调试

1. **先干装。** 面对字标，飞轮在右。底板 `Keel`、腰线 `Reveal` 和台面 `Deck` 的中心对齐，电机开口朝后。粘合后贴四脚。上盖 `Bay_cover` 只压入，保留检修口。先别粘桥架。
2. **穿翼片。** 主轴左端量入 18 mm 做起点，依次装 01 到 18，所有凸台和号码均朝右。让 Ø2 销同时穿过小孔，每片自然多转 20°。定位销两端各退入约 0.5 mm。核对 126 mm 总长，01 与 10 的编号方向相反。以少量慢固胶固定轮毂和销，擦净余胶，水平固化。不要把端面的胶层堆厚。
3. **安装桥架。** 608 从左右桥架外面压至止肩，只对外圈施力。两侧各套 4.8 mm 隔圈，桥架连轴承分别套入轴端。把桥架双榫一起放进台面，试转后固定榫头。两端内隔圈设计合计留隙 0.4 mm，按实物选配薄垫并保持可感知的微小轴向游隙。若孔座略松，仅在外圈与座壁间少量点固。确认顺滑后粘左止环和右上带轮，两者的外端面均与轴端齐平。
4. **组下轮。** 铜套外壁固定在中心孔，两端齐平。从轮背穿入 M3×25，外侧依次为薄垫、握柄、锁母。握柄保留约 0.4 mm 总游隙。对孔安装 M3×16、五枚黄铜垫片和锁母。两只内侧螺钉头高均不超过 2.35 mm。M5×35 从右向左穿外止推垫、铜套、内止推垫、右桥架、背垫和锁母。调到飞轮约 0.2 mm 游隙，光杆承载铜套，锁母防松。不得把轮夹死。
5. **试平衡再套带。** 不挂带时从多个角度松手，若总是握柄下沉则加配重，反之减重，始终保证防松螺母啮合。低速整圈检查螺钉与架体。先将弹性圆带绕下轮背槽，再滚入上轮，保持两直边平行。若不好套，可在安装 M5 时先把带挂在下轮。带太紧会缩短滑行时间。轻拨手柄，检查擦碰、跑带和松动。
6. **可选舱。** 打开后盖，净腔约 34 × 16 × 12 mm，另有左向伸轴槽和后引线口。仅预留空间，须按具体 N20 的齿箱、端子及输出轴尺寸另配固定、传动、限速供电和防护。手摇版不含电路。

小零件与夹点请远离儿童。避免长发、衣袖和手指靠近带槽与叶间。勿高速驱动。尚未实物打样，滑行时间、磨损和公差须实装验证。

## HelixWave in English

**Kinetic Helix Optical Illusion Desktop Sculpture** · Creative Guild Batch 2, project 49

Turn the crank slowly and follow a single tip. It stays in one axial position while two crests appear to travel through the gold and teal leaves. Viewed end-on, the wave becomes a rosette. Reverse the crank to reverse the apparent travel. The design draws on the broad category of hand-driven kinetic art. The profiles, indexing system, frame, flywheel and plinth were drawn independently for this project.

The base measures **176 × 90 mm**. Allow **199 × 90.06 × 174.02 mm** for the rotating assembly including the grip and extra room for your hand. The lower crank drives a straight upper shaft through equal pulleys on 70 mm centers. A second, off-axis rod indexes eighteen leaves at 20° steps. Two 608ZZ bearings support the rotor. The silent six-second demo shows one revolution at 10 rpm. Set your GLB or video viewer to repeat.

### Build notes

1. Use the four `plates/` files or print each `STL/` once, in millimeters at 100%. `model.3mf` is a four-group overview spanning several beds. Plate 02 needs 256 mm square, the others fit 220 mm square. Orient as supplied with the numbered faces, counterbores and wheel pulley facing up. Start with a 0.4 mm nozzle, 0.2 mm layers and four walls. Use 20% infill for the plinth, 30–40% for the leaves and uprights, 80–100% for the wheel and spacers. Verify the first layers and bearing fit on your printer. The parts are designed to print without supports. Test leaves 01 and 02 before committing the set.
2. Center and bond the keel, accent layer and deck with the pocket at the rear. Fit four pads and the removable lid. Keep the uprights loose. Use amber, pale gold, mint, turquoise and deep teal in ascending order, or paint individual leaves to match the guide. Foil details are optional. The dark tips in the guide highlight real 0.6 mm raised numerals.
3. Start 18 mm from the left end of the 8 × 165 mm shaft. Feed leaves 01 through 18 over both the shaft and the 2 × 125 mm index rod. All bosses and numerals face right. The rod sits 0.5 mm inside each end of the 126 mm stack. Check the order, then bond sparingly. Keep adhesive off the bearing journals. Each leaf has an 8.21 mm bore and a 2.25 mm pin hole.
4. Seat a 608ZZ in each outward-facing 22.10 × 7 mm pocket using pressure on the outer race only. Fit one 4.8 mm spacer at each end, slide on the uprights and lower both pairs of tenons into the deck. Check alignment before bonding. Retain slight axial play within the nominal 0.4 mm total allowance. Bond the left stop and right pulley flush with the shaft ends.
5. Fit the 5 × 8 × 15 mm bronze bushing flush in the wheel. From the rear, fit the low-head M3×25 grip bolt with a washer, grip and locknut outside. Install the opposing M3×16 with five brass trim washers and a locknut. Keep both head heights at or below 2.35 mm. From the right, pass the M5×35 smooth-shank bolt through a thrust washer, wheel, second thrust washer, right upright, backing washer and locknut. Leave about 0.2 mm end float at the wheel and 0.4 mm at the grip. Before installing the belt, adjust the trim washers until the wheel has little tendency to settle in one position.
6. Roll the 2 mm section, 68 mm ID elastic belt onto both grooves without crossing it. Spin slowly and check alignment, clearance and fasteners. Avoid excess tension. The removable cover leaves about 34 × 16 × 12 mm for a possible N20 body with separate shaft and wiring slots. Motor retention, drive coupling, power, speed limiting and guards require a separate design. The manual build has no electronics.

Keep fingers, hair, loose clothing and children away from pinch points and small parts. Use at low manual speeds. This is a digitally checked prototype. Physical fit, run-down time and longevity remain untested. The estimated materials allowance is CNY 73.55 excluding shipping, tools and motorization.

### Rebuild / 开源复现

Use Blender 5.3, Python 3 and FFmpeg in a fresh writable copy of this directory. The scripts create `../work/` alongside it. The modeling script starts with an empty Blender session. Run it from the command line. The optional studio helper is unnecessary for the public build. `printpack.py` only needs the Python standard library.

在新的可写副本根目录执行以下命令。生成脚本会初始化独立 Blender 会话，重写同名产物，在上一级建立 `work/`。短片可把起止帧拆成 1–36、37–72、73–108、109–144 四批。

```sh
blender -b --factory-startup --python-exit-code 1 -P source/helix.py -P source/studio.py -P source/export.py
python3 -I source/printpack.py
blender -b scene.blend --python-exit-code 1 -P source/phase_guide.py
blender -b scene.blend --python-exit-code 1 -P source/render.py -- master
blender -b scene.blend --python-exit-code 1 -P source/render.py -- movie 1 144 6
ffmpeg -framerate 24 -start_number 1 -i ../work/frames/frame_%04d.png -frames:v 144 -an -c:v libx264 -preset slow -crf 15 -vf 'scale=out_color_matrix=bt709,format=yuv420p' -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart final.mp4
```

### License / 许可

Copyright © 2026 Creative Guild Contributors. [MIT](LICENSE). The original design files, scripts, documentation and rendered media may be used, modified, shared and sold under the included license. Keep the copyright and permission notice. No third-party brand endorsement is implied.

本项目原创设计、源文件、脚本、文档和渲染作品按随附 MIT 许可开放。可修改、分发和商用，请保留版权与许可声明。无第三方商标授权或背书。