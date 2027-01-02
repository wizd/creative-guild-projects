# BrickTidy Dock

**模块化免打孔桌下排插与电源砖理线笼**  
**Modular No-Drill Under-Desk Power Strip & Brick Management System**

Creative Guild · Batch 3 · #99 · `3d-print` · `modular-underdesk-power-strip-cable-tray` · [MIT](LICENSE)

![BrickTidy Dock, rear view](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/sheet_4.png" alt="多视角与结构工程表（Sheet 4）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet 4）</sub> | <img src="images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 02</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

灵感来自沃尔玛、亚马逊常见的办公理线产品。排插和适配器分层摆放容易挡住散热口，这套设计让它们并排放置。两个 C 夹从桌沿悬挂，底臂托住两节篮体。后沿给电源砖，前沿留给可单独抽换的线缆。桌腿竖槽可以单独取下。

| 选型前请量 | 标准版设计值，单位 mm |
|---|---|
| 实心平桌边 | 厚 15–48，夹中心距 284，夹入 60，桌后外伸 22，桌下向内需约 194 深 |
| 排插 | 篮外 340 × 98 × 44，内长 332，内宽 90。已验壳体包络 320 × 76 × 40。6/8 孔仅指常见布局，须另量插头、开关和出线弯曲空间 |
| 电源砖 | 两个滑挂架，每个测试包络 142 × 64 × 35。小充电头也要用带固定 |
| 理线 | 3 × 5 槽，孔 Ø6，入口 3.6，适合先试 Ø4.5–5.5 软线。竖槽 36 × 28 × 190，配四颗 Ø12 × 3 磁铁或双束带 |
| 接口 | 单头右旋自定义梯形牙，外径 20、导程 5、牙型角 30°。三道燕尾沿 Z 插入，单边法向 0.25。可选加长 120 后总长 460 |

### 打印与安装

1. 下载 [六盘 3MF](parts.3mf) 或逐盘打开 [plates/](plates/)。机型参考 A1，0.4 喷嘴。前五盘为 PETG，第六盘用 TPU 95A。切片时按 [工程报告](REPORT.md) 设支撑。先印一对夹具与顶丝试配，清除残丝，手拧须全程顺畅。
2. 在台面上将左榫从上方落进右槽，四颗 M5×20 沉头螺栓从篮内穿过底部桥板，平垫和锁母在下。需要加长时把 [选配中段](optional/plus120/) 插在两篮之间，两道接缝各配一块桥板。先断电，排插暂不入篮。
3. 顶垫粘在上夹臂，顶丝从活动空间向上拧进下颚，套上圆压鞋。两夹平行贴住桌边，轮流用手拧紧。**先紧夹具再装篮**，48 厚板处手轮下缘与篮沿仅差 6。将空篮由桌下内侧推到两底臂上，四颗 M5×30 从篮内向下穿，装垫圈和锁母，用短内六角扳手配合拧紧。
4. 后架自上挂入，空载移位，穿带固定适配器，另加防脱约束。前梳扣到外沿，从侧面压入软线。排插靠两条窄带固定，避开插孔和开关。磁铁胶固并充分固化后贴钢腿，穿两根扎带保险。非钢腿只用束带。用空载和无电假负载先试稳。

![桌沿安装示意 / Installed example](images/installed.png)

**安全**　这是机械原型，尚无额定载荷。禁止夹在玻璃、空心蜂窝、脆裂或斜边桌板上。确认桌板承载，避免头顶及膝部碰撞区域，设备应有独立防坠措施。不要用工具加力拧手轮。磁铁远离儿童和植入式医疗器械。只放完好的成品绝缘设备，不改接市电、串接排插或覆盖散热口。按电器说明留散热间距与弯曲余量。线缆受夹、发热、部件下垂或松动时立即断电卸载。安装图中桌子、电器、线缆为示意道具。

## English

This independent design takes inspiration from office cable organizers sold by Walmart and Amazon. A pair of padded edge clamps carries a two-piece ventilated basket. Two sliding rear shelves keep adapters beside the strip with their vents exposed. Three removable five-way combs organize the front runs. The leg duct mounts separately.

**Fit in millimetres.** Use a solid flat desk 15–48 thick, 284 between clamp centers, with 60 of clear top surface, 22 behind the edge and about 194 underneath in depth. Basket OD is 340 × 98 × 44. Its 332 × 90 opening accepted a 320 × 76 × 40 rectangular strip envelope in CAD. Measure your six- or eight-outlet model including plugs and strain reliefs. Each shelf was checked with a 142 × 64 × 35 block. Try flexible Ø4.5–5.5 cords in the Ø6 seats with 3.6 throats. The 36 × 28 × 190 duct takes four Ø12 × 3 magnets and two ties. The custom right-hand trapezoidal pair has a 20 major diameter, 5 lead and 30° included angle. Dovetail flank clearance is 0.25 per side.

**Print and install**

1. Use [parts.3mf](parts.3mf) or open the [six individual plates](plates/) separately on a 256 mm bed. Use PETG for plates 1–5 and 95A TPU for plate 6. With a 0.4 nozzle, start at 0.2 layers and 6–8 walls with 55–70% infill for the side-printed clamp. Print the screw knob down at 0.12–0.16 layers, 6 walls and 85–100% infill. Support the upper half of horizontal bores and the two hanging hooks on each shelf. Clean threads and test a pair first. Files contain geometry. Set materials and supports in your slicer.
2. Lower the left dovetails into the right sockets. Secure the underside splice with four M5×20 countersunk screws from above, washers and locknuts below. For 460 overall, insert the [optional 120 extension](optional/plus120/) and use a second splice with four more sets of fasteners.
3. Bond each liner to the top jaw. Start the spindle from below the threaded jaw and place the round shoe on its tip. Hand-tighten both clamps evenly **before fitting the empty basket**. At maximum thickness the knob ends just 6 above the rim. Slide the basket onto the arms from under the desk. Fit four M5×30 screws from inside using a short hex key, washers and locknuts.
4. Hang both shelves over the rear rim, adjust unloaded and strap the adapters down. Fit the combs over the front rim. Hold the strip with two narrow straps clear of outlets and switches. Bond the magnets in their pockets, allow full cure and secure the duct with ties. Use ties alone on nonferrous legs. Check stability with inert loads before use.

**Safety.** This is an unrated mechanical prototype. No physical load, thermal or creep testing has been performed. Avoid glass, hollow, chamfered or damaged edges. Use independent drop protection, check for slip regularly and keep magnets away from children and medical implants. Disconnect power before fitting. Use intact enclosed commercial electrical equipment only. Do not modify wiring or daisy-chain strips. Leave vents, plugs and bend radii clear. Disconnect and unload if there is heat, pinching, cracking, sag or movement. Desk and devices in the installation render are illustrative.

## 复现 / Rebuild

Python 3.11 · [tested packages](src/requirements.txt) · [parameters](src/params.json) · [BOM](BOM.csv) · [CAD assembly](assembly.step) · [web preview](assembly.glb)

在已具备所列依赖的环境中，从项目根目录运行。以下命令写入新目录。Run from the project root in an environment with the listed packages. Use a new output directory for each variant.

```sh
python src/export.py rebuilt --params src/params.json
python src/plates.py rebuilt
python src/verify.py rebuilt
python src/hardware.py rebuilt
python src/studio.py rebuilt reverse 2880 12
python src/studio.py rebuilt installed 2400 12
python src/export.py extended --set extension=120 --set desk=48
```

`export.py` 默认读取 `model.py` 的 `PARAMS`，可用 JSON 文件覆盖，命令行 `--set` 优先。六盘排版、测试量规和场景道具按标准版固定。`export.py` reads `PARAMS`, then optional JSON, then command-line overrides. Plate layouts, test gauges and scene props target the stock geometry. Recheck changed dimensions and re-slice before use. STL uses millimetres in print orientation. STEP uses assembly coordinates. GLB uses Y-up with numeric millimetre coordinates for preview.

## 开源 / License

Copyright © 2026 Creative Guild Contributors. [MIT](LICENSE). 本项目提供的结构、外观、代码与说明均为独立原创，无第三方品牌图形，无电路。允许修改、再分发和商用，须保留版权及许可声明。Original geometry, appearance, source and documentation. No third-party branding or electrical circuitry is included. Retain the copyright and permission notices when redistributing. Third-party tools retain their own licenses.
