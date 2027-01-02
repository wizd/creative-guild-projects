# NeoRamen Nook · 夜麺

**Creative Guild · Batch 2 · #36**  
`cyberpunk-ramen-alley-booknook` · `3d-print` · [MIT](LICENSE)

![NeoRamen Nook, a warm noodle bar opposite a cold blue vending machine](images/thumb.jpg)

[正面 Front](renders/front.png) · [45°](renders/quarter.png) · [俯视 Plan](renders/plan.png) · [拆解 Exploded](renders/exploded.png) · [吧台 Detail](renders/broth.png) · [6 秒展示 Film](final.mp4)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/exploded.jpg" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="images/contact.jpg" alt="工程质检与多视图总览（Contact）" width="420" /><br/><code>Step 01</code> <sub>工程质检与多视图总览（Contact）</sub> |
| <img src="images/plan.jpg" alt="内部机构与装配配合图（Plan）" width="420" /><br/><code>Step 02</code> <sub>内部机构与装配配合图（Plan）</sub> | <img src="images/qa_sheet.png" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 03</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 中文 · 从打印到点灯

这件书架摆件把午夜面摊、售货机和远处的城市压缩在 185 mm 深的巷子里。四道缩小的拱门把视线带到巷尾。侧板阴刻、圆招牌和暖帘使用同一套蒸汽与碗的图形语言。灵感来自众筹书立和微缩展示盒这一品类。几何、字形、结构、低压灯带布置、代码与文档独立创作，未使用其他产品的模型、商标或素材。

**先选文件。** 逐盘打印请从 `plates/01_street_roof.3mf` 开始，依次到 06，每盘一份。每盘 STL 是同一批零件，二选一即可。`parts/` 可补打单件。`assembly.3mf` 保留装配坐标，用来核对位置。`model.glb` 供彩色预览，`scene.blend` 含可编辑的零件、材质、灯光和运镜。打印文件不含切片参数、AMS 颜色、G-code 或支撑。先在切片器中选自己的设备并逐层检查。

|项目|设计值|
|---|---|
|外包络|宽 115 × 深 185 × 高 225 mm，含顶盖、底板与检修条，不含后方电线和弯线空间|
|打印|28 件，6 盘，按照 256 × 256 mm 平台排布，保持 100% 比例，单位 mm|
|上下插接|3.0 mm 榫宽，3.5 mm 槽宽，4 mm 插入深度，4.3 mm 槽深|
|透明前片|107.4 × 212.5 × 1.5 mm，双侧 2.1 mm 导槽，另购，见 `window.svg`|
|后板|基板厚 3 mm，立面总深 23.3 mm，导槽宽 3.6 mm|
|顶盖|中央 7 × 2.5 mm 腔，长 175 mm，三处 5.6 × 20 mm 透光口，后端出线|
|灯带|带开关的成品 USB 5 V 暖白 COB，宽 5 mm，厚不超过 1.8 mm，10 mm 一剪，使用 160 mm|

**试配与打印。** 用平整热床和干燥 PLA+。先在切片器截取一对榫槽或打印局部，确认油漆前能滑入。大件建议 0.4 mm 喷嘴、0.16–0.20 mm 层高、3 壁、4–5 层顶底、12–18% 填充。B/C 放平时外侧刻纹朝下，注意凹槽跨桥与伸出榫下方的支撑。D 的检修槽朝床面，检查桥接和支撑可拆性，可单独翻面。大板如需宽裙边请减小单盘件数。第 05、06 盘优先用 0.2–0.25 mm 喷嘴、0.08–0.12 mm 层高，尤其是 0.84 mm 风扇网、1.26 mm 筷子、英文笔画。查看层预览，为屋檐、座垫、锅把和灯笼托臂加局部支撑，避开夹在窗格里的支撑。先清除象脚与拉丝再上色，榫槽、胶合面留白。路面只在石板顶薄涂亮光清漆。

### 装配

坐标原点为正面左下角，X 向右、Y 向后、Z 向上，以下均为 mm。`PARTS.csv` 列出每件装配包围盒的最小坐标以及三向尺寸。`up` 是排盘时朝上的原装配轴，`bed_x/y` 仅为热床定位。上胶前先空装。小件使用兼容 PLA 的慢干模型胶。

1. **先做左墙 B。** 平放内侧朝上。按最小坐标贴 L 店面（Y 25.5 / Z 47.4）、S 楼窗（34 / 122）、N 招牌（10.83 / 121）。M1、M2 的灯笼中心分别为 (18,17.8,86)、(18,146,74)，支架末端贴墙。正面两条导槽保持通畅。
2. **再做右墙 C。** 贴 Q 设备墙（Y 64 / Z 7.4）、R 空调（26.18 / 174）、P 圆牌（16.72 / 119）。M3 中心为 (89,128,96)，托臂贴在 Q 窗格横档 X 99.7 处。灯笼为实心涂装件。
3. **组装街面 A。** 吧台 G 左前下界 (5.5,25,7.4)，售货机 J 为 (79,31.55,7.4)。三张凳中心 X 49，Y 40 / 74 / 108。台面 Z 47，三只碗中心 X 30，Y 39 / 76 / 111，筷子斜向右后。锅中心 (19.5,52.2)，调料底座中心 (30.5,61) 和 (30.5,95)。
4. **合箱。** 两墙沿 Z 落入底板榫槽，留出 104 mm 内宽。背板 E 从后导槽上方滑下，拱门朝前。T1、T2 从上方装入，左端靠 S 的檐口，右端分别贴 C 和 Q。前沿 Y 55 / 105，最高点 Z 217 / 216。按实测片厚和槽距检查透明前片，去毛刺后自上而下插入，勿用瞬干胶接触透明片。
5. **装灯。** 拔掉 USB，沿厂家剪切标志保留带原线的 160 mm，绝缘裁口。将背胶贴到 F 底面中心，发光面向下，覆盖约 Y 12–172，细尾线向后。三窗中心 Y 27 / 84 / 153。尾线及焊点加绝缘后应能自由通过 7 × 2.5 mm 腔，接头与开关留在箱外。先试盖，不得夹线，在线出口外做应力释放。F 两边薄胶带可拆固定，D 垂直盖入。只接合规的 5 V 隔离电源。按 ≤4 W/m 选型，160 mm 对应 ≤0.64 W、约 ≤128 mA。首次点亮现场观察温升，发现异常立即断电。勿接市电、12 V 或快充诱骗模块。保持干燥，远离幼儿。摆件不用于承重。

**验收边界。** 网格和数字装配经过检查，未做实体试印、温升测试或光度标定。实物由顶部三窗投光。画面中的招牌、灯笼、月轮、拱门等采用艺术化自发光与辅助光源。单条灯带不会让各部位分别亮起。详见 [报告](REPORT.md) 与 [采购预算](BOM.csv)。

## English · Print and assemble

This shelf insert stages the last serving of noodles on a rainy night. Four successively smaller arches lead past the counter and vending machine to a relief skyline. Steam marks repeat in the shop curtain, round sign and recessed side panels. Crowdfunded book nooks inspired the category. All shapes, lettering, wiring layout, source and documents were designed independently. No third-party model, logo, font outlines or footage is required.

**Choose one print set.** Print plates 01–06 in `plates/` once, either 3MF or STL, at 100% in millimetres. Each 3MF is a generic geometry file with separate objects. Select the printer, material and supports in your slicer. `parts/` contains individual replacements. Use `assembly.3mf` to review placement. The 28-part kit occupies **115 W × 185 D × 225 H mm** with the lid closed. Allow extra room for the rear cable. The layout assumes a 256 mm square bed. A side panel spans 221 mm with its tabs.

**Print settings to try.** Start with a locally cropped joint test. Tabs measure 3 × 4 mm across and deep, pockets 3.5 × 4.3 mm. For large PLA+ panels start with a 0.4 mm nozzle, 0.16–0.20 mm layers, three walls, 4–5 top and bottom layers and 12–18% infill. Check bridges under the side engravings and roof recess. Support the tabs where needed. For plates 05–06 use a 0.2–0.25 mm nozzle at 0.08–0.12 mm layers. Inspect the fan grille, lettering and chopsticks in layer preview. Paint supports under the eaves, stool seats, lantern brackets and handles. Split plates if brims or printer exclusions require more space. Remove burrs and dry-fit before painting. Keep glue faces and slots bare. Brush gloss varnish on the tile tops.

**Assembly** uses the front lower left corner as zero, X right, Y back and Z up. See `PARTS.csv` for the minimum corner of every part in assembly space. `bed_x` and `bed_y` only locate objects on a print bed.

1. Lay B flat, inside up. Bond L, S, N and lanterns M1/M2 to it. On C fit Q, R and P. The M3 bracket meets the Q rail at X 99.7. Preserve both vertical guide slots on each wall.
2. On A, set G at (5.5,25,7.4) and J at (79,31.55,7.4). Place stool axes at X 49 and Y 40, 74 and 108. On the 47 mm worktop set bowls at X 30 and Y 39, 76 and 111. Place the pot at (19.5,52.2) and condiments at X 30.5, Y 61 and 95.
3. Lower the side panels onto A. Keep 104 mm between their inner faces. Slide E down the 3.6 mm rear tracks with the arches facing forward. Fit T1 and T2 between S and the right wall or Q, with their front edges at Y 55 and 105 and tops at Z 217 and 216. Deburr and insert the separately cut **107.4 × 212.5 × 1.5 mm** acrylic pane into the 2.1 mm front tracks. Avoid cyanoacrylate fumes near acrylic.
4. With USB disconnected, use a prewired 5 V COB strip, 5 mm wide and up to 1.8 mm thick. Choose one with 10 mm cut intervals and ≤4 W/m. Keep 160 mm including the original wired end, insulate the cut pads and adhere to the underside of F, LEDs facing down, spanning Y 12–172. The three 5.6 × 20 mm apertures are centered at Y 27, 84 and 153. Route the insulated thin leads through the rear of the 7 × 2.5 mm channel. Keep connectors outside, leave strain relief and verify no wire is pinched. Secure F on its shoulders with thin removable tape and fit lid D. Use an isolated 5 V USB supply. At the design limit the load is 0.64 W or 128 mA. Monitor temperature on first use and disconnect if hot. Indoor display only. Keep small pieces away from children.

**Scope.** The digital kit passed mesh checks. No physical print, lighting measurement or thermal test was performed. Real illumination comes through three skylights. The vivid signs, arches and solid lanterns in the artwork use additional emissive shaders and studio lights. Paint those accents on a physical build.

## Rebuild / 复现

Run from the directory containing this README using Blender 5.3. The scripts write model outputs here and use a sibling `work/` directory for intermediates. Back up edited files first. Blender ships with NumPy. The alternative geometry helper in `src/portable.py` runs when the studio helper is absent.

```sh
blender -b --factory-startup --python-exit-code 1 -P src/build.py -- publish
blender -b --factory-startup --python-exit-code 1 -P src/verify.py
blender -b scene.blend --python-exit-code 1 -P src/render.py -- 1 48 Cover
blender -b scene.blend --python-exit-code 1 -P src/render.py -- 1 32 Front Quarter
blender -b scene.blend --python-exit-code 1 -P src/render.py -- 1 28 Broth
blender -b scene.blend --python-exit-code 1 -P src/render.py -- 1 24 Plan Exploded
```

Use `src/film.sh` in a POSIX shell with Blender, Python 3 + NumPy and FFmpeg for the 6 s shot. The `Orbit` camera is keyed at 24 fps. The saved cover camera shows the lit scene at frame 72. `Plan` hides the upper props to show the table positions. Render `Exploded` last in a batch because it separates the components in memory.

**MIT © 2026 Creative Guild Contributors.** The license covers the original project sources, geometry, images, synthetic audio, film and documentation. Keep the [license](LICENSE) and notice with copies or substantial portions. 本项目原创文件按 MIT 许可开放，允许修改和商用，分发时请保留版权声明与许可全文。