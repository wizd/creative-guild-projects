# ZenSand Mini · 桌面双轴磁力沙画机

Creative Guild · Batch 2 · #60 · `desktop-2axis-kinetic-sand-table` · `hybrid` · MIT

![竹木饰面和暖白侧光下的沙盘](images/thumb.jpg)

[六秒演示 / Film](final.mp4) · [三维动画 / Animated GLB](model.glb) · [机芯 / Drive](renders/mechanism.png) · [微距 / Detail](renders/macro.png) · [自检 / Inspection](REPORT.md)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/contact.jpg" alt="工程质检与多视图总览（Contact）" width="420" /><br/><code>Step 01</code> <sub>工程质检与多视图总览（Contact）</sub> | <img src="images/mechanism.jpg" alt="内部机构与装配配合图（Mechanism）" width="420" /><br/><code>Step 02</code> <sub>内部机构与装配配合图（Mechanism）</sub> |
| <img src="images/qa_sheet.png" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 03</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |   |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

钢球滚过一层细沙，在十二瓣沙纹的中心留下一道渐开的螺旋。设计灵感来自桌面动能沙画这一产品品类。转盘决定方向，齿条决定半径，磁铁藏在盘底。竹纹桶身与磨砂白压环之间的细金线呼应了沙脊的亮边。全部结构、外观、轨迹和生成脚本均为本项目独立创作，与商业产品无隶属关系。

**当前发布为 Phase 1 机械原型。** 已完成数字建模、网格和运动抽检，尚未打印、通电或实测磁力。板卡、电机、接口及传感器在工程中按安装包络表达。电控布线、固件、切片参数及生产认证不在本版内。透明盖仅防尘，不能承放杯具、热物或其他载荷。

| 参数 | 设计值 |
|---|---|
| 外形与沙盘 | Ø240 × 76 mm，净沙面 Ø205 mm，非磁盘底 2 mm |
| 顶部 | Ø218 × 3 mm 透明 PMMA，独立压环，约 670 mm 暖白 COB 灯带 |
| θ 旋转轴 | 5 V 28BYJ-48，模数 1，20 齿带动 172 齿，608ZZ 轴承 |
| ρ 径向轴 | 另一个 28BYJ-48，24 齿小轮、33 齿齿条，名义半径 0–88 mm |
| 耦合 | Ø12 × 5 mm 轴向 N52，盘下名义空气间隙 0.75 mm，Ø10 mm 轴承钢球 |
| 底舱 | 85 × 55 mm 板，78 × 48 mm 孔距，4 × M2.5，后置 USB-C，双霍尔零点 |
| 文件 | [17 个 STL](stl/) 与 [3MF 零件库](model.3mf) 用 mm，Blender 和 GLB 用 m |

### 先确认采购件，再打印

1. 在 [接口表](MECHANICAL_INTERFACE.json) 查尺寸，用卡尺核对电机耳片、偏心轴、双扁位有效长度和插口。特别确认 **8 路短体滑环本体 ≤Ø12.5 × 14 mm**，转子引线需穿过内径 5 mm 的轴管。滑环是待配样件，普通长体型号可能装不下。先确认引线弯曲半径和实际电流。详见 [BOM](BOM.csv)。
2. 整圈件需要有效打印范围至少 240 × 240 mm，建议 256 mm 级或更大，检查机型禁打区。3MF 为分散排放的 17 个独立对象，导入时保持独立、按实际热床分盘。不要把整个零件库缩放到一张热床。可直接逐件导入 STL。建议 0.4 mm 喷嘴，0.16–0.20 mm 层高，齿轮优先用 0.25–0.3 mm 喷嘴。先打印双扁孔、齿条和轴承座试配。去象脚、去毛刺，保持盘底平整。P01 用 TPU，其余推荐 PETG。P13 桥板倒置打印，P04 槽口和 P15 压边视设备加局部支撑。
3. [底座 A3](templates/base.pdf) 和 [转盘 A4](templates/rotor.pdf) 均以 100% 原寸打印，量取标尺后再转印定位点。以盘心桌面为原点，后置电源口为 +Y，向上为 +Z。铜色框标出胶接脚位，避免照图钻穿底盘。

### 装配与使用

1. P01 防滑环贴于 P02 底面。先攻好螺柱孔，校准 P08 轴承塔中心，走线槽朝前。定位 P09 和 θ 霍尔。先穿滑环定子线，再固定外壳及 608 外圈。空心轴穿内圈，顶部加 1 mm 内圈隔套，别让胶进入滚道。
2. 将 θ 电机输出轴对准 `(96.25, 0)`，P10 和两颗 M3 低头螺钉压住耳片，装 P11。把 Ø4 × 2 归零磁铁胶固于 P12 底部。干装 P12，检查端跳和一整周啮合，再同心固定轴管。装控制板，利用 P03 后孔对位 P07 与电源座后固定。留出上盖灯带插拔余量。
3. 先将 ρ 电机固定在 P13 下方，让机身进入 P12 窗口。引线走空心轴和 P15 底面线槽，在 P15 槽内装霍尔。用定位图校正导轨和平行度，再薄胶固定 P13、P15。把小归零磁铁和驱动磁铁分别嵌入 P16 底孔及顶杯，胶固待干。由开口端插入齿条，最后装 P14。手推检查全程，使用薄滑片调整实际间隙。
4. **先装盘再固定下承圈。** 倒置 P04，装入灯带、柔光条和引线。从底部放入 P05，沿外缘密封，再将 P17 胶接至台肩。装好上组件，确认主磁铁不擦盘。对齐后置线槽，P04 与桶身用可拆胶点固定。
5. 断电手动测试。先空盘，再铺约 40–55 g 洗净干燥的低尘细沙，摆入钢球，最后放 PMMA 并以 P06 压住。确认沙堆、翘曲和球高不碰盖板。完成独立电控后先限流低速归零，测霍尔触发与释放，再逐步增加半径。ρ 无机械硬限位，控制器必须设置越界与超时停机。若丢球、卡齿或发热，立即断电。

`spiral.csv` 记录演示的 145 个位姿，螺距 9.25 mm，3.25 圈。`petals.csv` 为额外的六圈十二瓣几何路径，可用于将来的插补。两者都要按电机实际步数、背隙、扭矩和允许加速度重新定时。短片为加速展示，外围花纹预先造型，88 mm 以外可手工耙平或做边纹。不要按六秒时钟直接下发电机脉冲。

**安全**　强磁体、钢球与细小配件需远离儿童、宠物和植入式医疗器械。避免吸入石英粉尘，勿吹扫。只使用合规低压电源，验证 USB-C 电流宣告与输入保护。切勿在运转时打开机芯。

## English

A polished steel ball opens a spiral inside a twelve-lobed sand field. A geared turntable sets the angle while a rack controls the radius. A hidden magnet couples the two axes to the ball through a thin floor. The inspiration is the broader category of desktop kinetic sand art. The geometry, artwork, trajectories and scripts were independently designed for this project.

**Phase 1 is a digital mechanical prototype.** A physical build, magnetic coupling, electrical operation and wear remain untested. The electronics are clearance models. PCB manufacturing data, firmware and machine-specific slicing profiles are outside this release. The transparent dust cover is not load rated. Keep drinks and hot objects off it.

| Interface | Nominal specification |
|---|---|
| Body and bed | Ø240 × 76 mm, Ø205 mm inner field, 2 mm nonmagnetic floor |
| Optical stack | Ø218 × 3 mm PMMA, removable retainer, warm 2700–3000 K side light |
| Azimuth | 5 V 28BYJ-48, module 1, 20T to 172T external mesh, 608ZZ |
| Radius | Second 28BYJ-48, 24T pinion, 33-tooth rack, 0–88 mm range |
| Coupling | Ø12 × 5 mm axial N52 magnet, nominal 0.75 mm air gap, Ø10 mm bearing ball |
| Control bay | 85 × 55 mm board, 78 × 48 mm hole pattern, four M2.5 posts, rear USB-C, two Hall references |

### Build and use

1. Check the [mechanical interfaces](MECHANICAL_INTERFACE.json) against the actual motors, plugs and leads before printing. Source the short eight-circuit capsule first. The body must fit Ø12.5 × 14 mm and its rotating leads must pass through a 5 mm bore. Verify bend radius and current ratings. The [BOM](BOM.csv) contains estimates in CNY.
2. Import the [STLs](stl/) or [3MF](model.3mf) in millimetres. Separate the 17 objects and arrange them across multiple beds at 100% scale. Check for a clear 240 mm diameter build area, preferably on a 256 mm or larger bed. Start with 0.16–0.20 mm layers, a 0.4 mm nozzle and a finer nozzle for gear teeth. Print the TPU foot and PETG rigid parts. Check shaft and bearing fits on test pieces. Print P13 upside down and support the recesses of P04 and P15 as needed.
3. Print the [A3 base](templates/base.pdf) and [A4 rotor](templates/rotor.pdf) templates at actual size and measure their 100 mm reference lines. Rear is +Y. Bond P01 under P02, tap the posts, align P08 and P09, route the stationary slip ring leads and seat the bearing. Fit the hollow tube and 1 mm inner spacer. Keep adhesive out of the bearing.
4. Clamp the fixed motor under P10, install P11 and bond the underside index magnet to P12. Check runout and mesh for a full turn before bonding the hub. Align the control board and P07 socket support with P03. Put the radial motor below P13, dropping its body through the wheel aperture. Route the rotating wires through the shaft and guide chase. Fit the second Hall switch, align and bond P13 and P15. Secure both magnets to P16. Slide the rack in from the end and fit P14 last. Check motion by hand.
5. Invert P04 and fit the COB strip and diffuser. Insert P05 from below, seal the outer perimeter and **only then bond P17** to the shoulder. Align both cable ducts and use removable adhesive at the upper seam. Check the running gap before powering anything.
6. Test dry, then start with 40–55 g of washed, dry, low-dust sand. Add the ball, PMMA and P06. Check that the ball clears the lid on piled sand. With an independently developed controller, home slowly with current limiting, test both sensor edges and enforce radial limits plus a timeout. Disconnect power if motion stalls, the ball slips or the assembly overheats.

`spiral.csv` contains 145 demonstration poses over 3.25 turns. `petals.csv` adds a six-turn, twelve-lobed path within the working radius. Retime both for measured motor speed and acceleration. The film compresses time. Its decorative outer bed is pre-shaped and the region beyond 88 mm can be raked by hand. Keep small magnets and steel balls away from children, pets and implanted medical devices. Avoid airborne quartz dust. Use a protected, correctly rated low-voltage supply.

## 从源码复现 / Reproduction

将发布目录复制到可写文件夹，在副本内运行。脚本会重建同名文件，并在上一级创建 `work/`。需要 Blender 5.3、系统 Python 3、NumPy、Pillow 和 FFmpeg。先执行主图命令，它同时生成影片的静态底片。重渲修改后的影片时先移走旧的 `../work/layers/`，以免复用先前帧。

Run from a writable **copy** of the release folder. Scripts replace outputs and write intermediates into a sibling `work/` directory. Blender 5.3 uses its bundled Python. The external steps require Python 3 with NumPy and Pillow, plus FFmpeg. Render the hero before composing the film. Move the old `../work/layers/` cache aside when changing the design.

```sh
blender -b --factory-startup --python-exit-code 1 -P source/build.py
blender -b scene.blend --python-exit-code 1 -P source/export.py
blender -b scene.blend --python-exit-code 1 -P source/sweep.py
python3 -I source/verify.py
python3 -I source/petals.py
python3 -I source/templates.py
```

`source/print_pdf.py` 可选用系统 librsvg 和 Cairo 将定位 SVG 输出为 PDF。 / Optionally use the system librsvg, GObject and Cairo libraries with `source/print_pdf.py` for PDF templates.

```sh
release=$(basename "$PWD")
blender -b scene.blend --python-exit-code 1 -P source/render.py -- "A,2160,48,$release/renders/hero" "C,1920,32,$release/renders/macro" "D,1600,24,$release/renders/mechanism"
cp renders/hero.png thumbnail.png
blender -b scene.blend --python-exit-code 1 -P source/film.py -- 0 -1 1
blender -b scene.blend --python-exit-code 1 -P source/film.py -- 1 144
python3 -I source/compose.py
ffmpeg -framerate 24 -i ../work/frames/frame_%04d.png -i ../work/grains.wav -c:v libx264 -crf 15 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart rebuilt.mp4
ffmpeg -v error -xerror -i rebuilt.mp4 -f null -
```

## 开源声明 / License

本项目的原创设计文件、模型、代码和文档按 [MIT](LICENSE) 许可发布。仅借鉴产品类别与交互理念，无第三方品牌标志或专有设计。标准采购件的名称仅用于说明兼容尺寸。

Original project files, designs, scripts and documentation are released under the [MIT License](LICENSE). Component designations identify compatible hardware. No third-party branding or proprietary product geometry is included. Copyright © 2026 Creative Guild Contributors.