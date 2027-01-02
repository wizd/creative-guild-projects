# VesaTilt Arm · 齿轮阻尼双关节悬臂支架

**Creative Guild · Batch 3 · #108**  
`counterbalanced-tablet-portable-monitor-stand` · `mechanical` · MIT

![VesaTilt Arm with 75 mm plate](images/thumb.jpg)

[两页装配图](assembly.pdf) · [平板夹装机图](renders/clamp.png) · [棘轮齿面](renders/ratchet.png) · [BOM](BOM.csv) · [工程报告](REPORT.md) · [English](#english)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

![工程质检与多视图总览（Qa Sheet）](images/qa_sheet.jpg)

*工程质检与多视图总览（Qa Sheet）*
<!-- ASSEMBLY_VISUALS_END -->

## 中文

这套桌面支架专为平板和有 75 mm 安装孔的便携屏设计。灵感来自沃尔玛、亚马逊同类产品的三个使用问题：调高时屏幕跟着翻转、长时间放置后点头、换设备要拆整条臂。左右两套平行杆保持三角板姿态，独立俯仰叉调节屏幕角度。橙色内轮套住六角长螺母，深色手轮通过端面棘齿调预紧。角度由摩擦片连续保持。底部钢块提供抗倾覆力矩，抬臂时需用手托住设备。

**1.5 kg 是设计和假载验证目标。尚无实体额定载荷。** 先完成防坠、夹持、抗倾覆、蠕变与循环试验。15.6 英寸是目标对角线，安装前还须确认孔距、重心、设备厚度、接口和实际外形。

|项目|设计值|
|---|---|
|装机外廓，VESA 主图姿态|约 272.65 × 206 × 311.7 mm，含脚垫、隔套|
|底座与配重|210 × 206 mm，仓口 122 × 106，深 24 mm。钢板 120 × 104 × 22，约 2.15 kg|
|四连杆|每侧两杆，轴距 164.84 mm，轴孔 Ø6.6，主图仰角 54.38°，转盘中心高 264 mm|
|升降 A、俯仰 E|M6×75，碟簧压紧双面摩擦副，24 齿手轮，15° 是手轮齿距|
|旋转快装|中心 M6，球头柱塞与 R22 上四窝相配。可转 360°，每 90° 一处手感定位。无电滑环|
|P13|VESA 75 × 75 mm，四个 Ø4.7 通孔，配 M4。背板厚 8 mm，加 6.65 mm 隔离层|
|P14 + P15|双侧拉簧与错位滑轨，软垫净夹距设计 130–230 mm，图示 174 mm。厚度净空约 13 mm，薄设备须增垫|
|线夹|TPU 双槽 Ø6.8 / Ø8 mm，喉宽 3.3 / 4 mm，夹线身，先检查实际线径|

### 打印与准备

1. 用 `plates/bed_01.3mf` 至 `bed_08.3mf` 逐盘打开，单位 mm，保持 100%。`model.3mf` 是八个盘区平铺的总览，整体大于一张热床。`stl/` 内 20 件按文件名各印一次，左右件和两组手轮已分别给出。零件编号、朝向后外包尺寸与盘号在 [parts.csv](checks/parts.csv)。3MF 使用 Core 几何，不含机型、温度或 G-code。
2. P01–03 建议 PETG，P04 单独用 TPU 95A，P05–15 优先低蠕变工程尼龙，烘干并使用匹配喷嘴。起点可用 0.4 mm 喷嘴、0.2 mm 层高、5–6 道壁、6 层顶底、35–45% 填充。主轴周围、爪根和棘齿局部加密，齿面用 0.12–0.16 mm 层。P09 桥面贴床，P11/P12 齿面朝上，在回程轮沉槽和爪唇下按预览补支撑。先验证材料与尺寸，再批打。不要缩放配合件。
3. 盘 01 最窄边仅余 5 mm，确认可用区和擦嘴线。盘 04–06 件间约 4 mm 起，需宽裙边就拆盘。先试打印孔、嵌件与一对棘齿。钻铰清孔、修去象脚，配对件按实测修配。铜嵌件孔为名义底孔，须按采购规格复核。配重板倒圆并绝缘包边，装配前称重。

### 装配与使用

对照 [assembly.pdf](assembly.pdf)，X 向屏幕，Z 向上，手轮在 −Y。以下长度均为 mm。

1. **底座**　P03 背面植入 6 个 M4，P05 底部植入 4 个 M5。先从 P03 下方拧入 M5×15 固定 P05。翻转后装压缩衬片、P02、钢块和 P01，6 枚 M4×35 交替收紧。脚垫中心在 (−72, ±48)、(101, ±46)，压实后底盖螺钉须离桌，必要时四脚等量加厚。后侧粘 P04。
2. **四连杆**　两侧 P07 均连 A–C，P08 连 B–D，P06 居中。B/C/D 用 M6×70，中心板两侧各放 1.5 厚摩擦环，外侧加分压片，螺钉头侧加弹垫，对侧用锁母。空载无卡滞后才调整预紧。
3. **主轴**　E 为 P09 跨 P06，A 为 P07 跨 P05。从 +Y 到 −Y 依次为 M6×75 头、大平垫、外臂、摩擦片、中心件、摩擦片、外臂、大平垫、碟簧和压力垫。P11 套对边 10 的长螺母，P12 齿面向 P11，外侧装波簧、防脱垫、M6×8。两端螺纹不得顶死。波簧装高约 3，须允许至少 1.65 轴向让位。握住主轴背面，试验陡面传力、缓面回程。卸载后退开外轮并转动内轮释放，必要时从背面用工具调整。碟簧按实测压缩曲线标定，不要硬拧塑料齿。
4. **云台**　P09 上方 Ø5.3 底孔用 M6×1 丝锥修攻，装球头柱塞。P09 与 P10 间放 1 厚止推片，中心穿 M6×22 并将薄螺母收入六角窝。调到球可缩回、旋转顺畅且无轴向晃动，金属螺纹防松。柱塞仅提供定位手感。每次转动要检查中心轴松动并给线缆留出弯曲空间。
5. **快装**　P10 正面装两枚 M5 嵌件和一枚 M4。M5 挂钉头下留 8.3，P13 或 P14 大孔套入后下移 10，装 M4×14 保险。卸载后按相反顺序拆。P13 应先锁保险再装屏幕，按屏厂规定选择 M4 长度，实际入屏深度约为螺钉有效长度减去 14.65 及附加垫片厚度，禁止顶穿盲孔。
6. **夹具**　P14 植入 4 个 M4，每处依次穿 6 长隔套、7.4 长导套及套在其上的 7 厚 P15、平垫和 M4×20。保留 0.4 轴向活动量。上下爪方向相反，挂轴为 M3×40，钩套位于横梁背面。按 BOM 贴三组软垫，戴护目镜对称挂两根拉簧。装夹时双手等量拉开，避开按键和玻璃边缘，确认托唇覆盖。两爪各自滑动，需手动居中。夹不住、过紧或需强弯时立即卸载。重屏优先用螺接头。
7. **假载试验**　水平硬桌，设置独立防坠和接物软垫，禁止悬于人身上方。臂角从 60–70°、俯仰中位开始，先空载再分级至目标，每级观察点头、下沉、翘脚和温升。检查稳定性与夹紧力后才可换设备。只夹已绝缘的成品低压线，不引入电源或裸导体。换向前断开绷紧的线，不能带线连续绕转。远离儿童和夹手区。

## English

**VesaTilt Arm — Geared Friction-Clutch Cantilever Stand for Tablets & Portable Monitors**

This independent design addresses three problems in the portable display category seen at Walmart and Amazon. A paired parallelogram keeps the distal plate upright as the arm rises. A second clutch sets pitch. Both heads share the same keyed rotor. The steel ballast resists tipping. Support the unit by hand during adjustment. The mechanism has no lift spring or gas strut.

**1.5 kg is a development target pending physical testing.** The 15.6-inch reference is diagonal size only. Check actual mass, centre of gravity, holes, cable exits, thickness and rotation clearance. The reference assembly measures about 272.65 × 206 × 311.7 mm. Pivot spacing is 164.84 mm. The roll centre sits 264 mm above the desk at 54.38° elevation. The 24-tooth ratchets adjust preload in 15° strokes. Friction holds continuously variable arm and pitch angles. A retractable ball indexes a full turn at four quarter points. There is no slip ring.

### Build and use

1. Load each of the eight `plates/` files separately at 100% in millimetres on a 220 mm square bed. The combined `model.3mf` is a multi-zone layout. The 20 STLs include every repeated part. Start with a 0.4 mm nozzle, 0.2 mm layers, 5–6 walls, six top/bottom layers and 35–45% fill. Reinforce pivots, jaw roots and teeth. Print tooth faces upward at 0.12–0.16 mm. Support lips and recesses as needed. Check the 5 mm minimum bed margin. Use PETG for the base, TPU 95A for P04 and dry, creep-resistant engineering nylon for the load path. Test holes, inserts and a ratchet pair first.
2. Fit the tower to P03 from below with four M5×15 screws. Trap a deburred 120 × 104 × 22 mm steel block of approximately 2.15 kg and a 2 mm liner inside P02. Close P01 with six M4×35 screws. Fit four feet clear of the screw heads. Bond the dual cable saddle to the rear deck.
3. Refer to [the illustrated assembly order](assembly.pdf). Pair P07 across A–C and P08 across B–D on each side. At B/C/D use M6×70, two 1.5 mm friction rings, spreaders, spring washers and locking nuts. At A/E insert M6×75 from the rear through a spreader, outer link, fibre ring, centre block, ring, link, spreader, disc spring and pressure washer. Fit the coupling nut in P11. Face P12 toward P11, then install the wave spring, retainer and M6×8. Allow at least 1.65 mm reset travel. Verify drive direction and backlash unloaded. Calibrate from measured spring load, never by forcing the printed grip.
4. Tap the upper pilot in P09 M6×1. Install the fully retracting ball plunger, 1 mm thrust washer, P10, M6×22 axle and thin nut. Adjust drag, secure the metal threads and check all four detents. Leave 8.3 mm below each M5 stud head. Fit either plate over the large openings, drop 10 mm and secure the M4×14 keeper. Remove the payload before releasing it. For P13 use four M4 screws at 75 × 75 mm. Subtract the 14.65 mm stack and any extra washers when checking blind-hole engagement.
5. For P14, place a 6 mm standoff and 7.4 mm sleeve at each of four guides. Capture the two opposed 7 mm slotted jaws with washers and M4×20 screws. Fit pads, M3 anchors and two matched extension springs. Open both sides evenly. The nominal padded gap is 130–230 mm with about 13 mm depth. Add shims for thin devices. Centre by hand and avoid buttons or fragile glass edges. Prefer the bolted head for heavy displays.
6. Test on a rigid level surface with an independent catch, safety tether and inert weights. Begin at 60–70° elevation and neutral pitch. Check grip, tipping, creep, cyclic wear and fastener retention before mounting valuable devices. Keep clear of pinch points. Route only insulated low-voltage cables with slack. Disconnect before repeated rotations. Never mount over a person.

### Rebuild / 复现

Run from a clean copy of the project root in Blender 5.3. The scripts create a sibling `work/` for checkpoints and replace generated files in the copy. `build.py` uses the studio helpers when available and provides a standalone geometry path. `printkit.py` validates STL and 3MF during export. `poses.py` tests discrete rigid poses. `load_cases.py` uses Python 3 standard library only. Studio QA scripts and presentation fonts are unnecessary for rebuilding the printable parts.

```sh
blender -b --factory-startup --python-exit-code 1 -P source/build.py -P source/inspect_mesh.py -P source/poses.py
blender -b ../work/02_raw.blend --python-exit-code 1 -P source/printkit.py
python3 -I source/load_cases.py
blender -b ../work/03_review.blend --python-exit-code 1 -P source/studio.py -- hero
blender -b ../work/03_review.blend --python-exit-code 1 -P source/studio.py -- clamp
blender -b ../work/03_review.blend --python-exit-code 1 -P source/studio.py -- gears
cp renders/hero.png thumbnail.png
```

## 开源与许可 / Licence

本项目仅借鉴同类产品的使用需求，支架几何、外观、建模代码与说明均独立原创。未使用第三方产品模型、商标图案、专有外观或电路。按 [MIT](LICENSE) 许可开放，分发时保留版权与许可声明。使用前由制造者验证安全性。

Original geometry, code, appearance and documentation by Creative Guild Contributors, 2026. No third-party product meshes or brand artwork are included. Released under the [MIT License](LICENSE). Retain the notice when redistributing. Provided without warranty. Builders are responsible for validating their own materials, hardware and application.
