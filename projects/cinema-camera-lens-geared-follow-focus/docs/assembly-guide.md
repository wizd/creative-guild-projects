# FollowFocus Gear · 电影镜头行星齿轮跟焦器

Creative Guild · Batch 3 · #107 · `mechanical` · `cinema-camera-lens-geared-follow-focus` · MIT

![带示意镜头与导管的手动跟焦器 / Follow focus with illustrative lens and rod](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="assembly/assembly_00_exploded_master.png" alt="00 轴向爆炸总图与 12 组机构索引（H0–H5 HOLD）" width="420" /><br/><code>爆炸图</code> <sub>00 轴向爆炸总图与 12 组机构索引（H0–H5 HOLD）</sub> | <img src="assembly/assembly_step_01_planetary_gearbox.png" alt="01 四行星 4:1 齿轮箱、双 608 轴承与 100T 输出盘" width="420" /><br/><code>Step 01</code> <sub>01 四行星 4:1 齿轮箱、双 608 轴承与 100T 输出盘</sub> |
| <img src="assembly/assembly_step_02_handwheel_dshaft_stops.png" alt="02 Ø70 波纹手轮、不锈钢 D 轴、薄毡阻尼与 A/B 双限位" width="420" /><br/><code>Step 02</code> <sub>02 Ø70 波纹手轮、不锈钢 D 轴、薄毡阻尼与 A/B 双限位</sub> | <img src="assembly/assembly_step_03_rod_clamp_swing_arm.png" alt="03 单 Ø15 导管开缝管夹、摆臂与微调锁紧机构" width="420" /><br/><code>Step 03</code> <sub>03 单 Ø15 导管开缝管夹、摆臂与微调锁紧机构</sub> |
| <img src="assembly/assembly_step_04_lens_ring_engagement.png" alt="04 模数 0.8 镜圈啮合、三尺寸选型与行程换算" width="420" /><br/><code>Step 04</code> <sub>04 模数 0.8 镜圈啮合、三尺寸选型与行程换算</sub> | <img src="assembly/assembly_step_05_dimensions_qc_sheet.png" alt="05 三视图包络尺寸（160.1×155.9×54.5 mm）与 H0–H5 停检表" width="420" /><br/><code>Step 05</code> <sub>05 三视图包络尺寸（160.1×155.9×54.5 mm）与 H0–H5 停检表</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

这套跟焦器面向需要重复拉焦的单人拍摄。灵感来自零售市场常见的迷你跟焦器和单导管支架。手轮与镜头光轴平行，手轮每转一圈，四行星机构让输出盘转 90°。在默认 Ø72 mm 对焦筒上，镜圈反转约 91.84°。两枚拨块各配一枚手拧螺钉，可在环槽内单独滑动、锁紧，触碰橙色指针即止。

**状态**　已经完成 CAD 设计、导出和数值验证，尚未打印或上机。建议先在空载夹具和替代筒上试装。测量实际旋转对焦段外径，滤镜螺纹标称值不能代替这项测量。

| 项目 | 设计值 |
|---|---|
| 导管与摆臂 | 单根 Ø15 mm，按 LWS 光轴横移 30、竖直高差 85 mm，臂长 100 mm，m1 的 18T 调节轮和 48T 臂根齿轮 |
| 齿轮箱 | m0.8、20° 渐开线，20T 太阳轮，4 × 20T 行星，60T 固定内齿圈，4∶1 减速 |
| 输出与镜圈 | 100T 一体行星架，9 mm 齿宽，TPU 95A，Ø67 / 72 / 77 对应 92 / 98 / 104 齿 |
| 操作 | Ø70 手轮，两只 608，60 格可覆膜白环，默认 A/B 行程 188°，Ø72 时可拉约 47.96° |
| 适配范围 | Ø55–85 为按实测筒径重新生成镜圈的设计范围。m0.8 相当于 31.75 DP，精确 32 DP 为 m0.79375，混配需试啮合 |

### 制作与使用

1. 打开 [六盘 3MF](parts.3mf) 或分别导入 [独立打印盘](plates/)。按 01–05 盘用 PETG，06 盘用 TPU 95A。齿轮宜用 0.2 mm 喷嘴和 0.10 mm 层高。齿向竖直，先核对切片中每颗齿尖是否连续。去除首层外扩，用量规核对孔径。
2. 按 [物料清单](BOM.csv) 准备两只 608、四根销、[金属 D 轴](machining/input_shaft.step)、螺钉及摩擦垫。D 轴两端攻 M4×0.7，图中是底孔。加工及装配顺序见 [工程报告](REPORT.md)。
3. 先装固定臂、内齿圈和轴承。滑靴要在粘接白环和外唇之前放进槽里。把手轮放在毛毡上，先从背面锁好指针，再从输出侧穿入带太阳轮、隔套和行星架的轴组。检查转动后贴干擦膜，填黑刻度，装 A/B 手拧件。
4. 先套好镜圈，再把夹座从导管端部滑入。锁住横向手拧螺杆，松橙色摆臂锁钮，旋青色调节齿轮到齿面轻啮合，复锁并手转全程。手轮阻尼由毛毡厚度设定。阻力突升时退开，不可压紧镜筒消除回差。
5. 在目标焦点 A 和 B 分别把相应拨块滑到指针两侧并拧紧。以同一方向逼近目标，用细头干擦笔标注距离。两端都要早于镜头自身止挡。无限电子对焦环的重复性取决于镜头模式。

仅用于轻载手动跟焦。保持手指、衣物和线缆远离裸露齿轮。切勿用跟焦器提起摄影机或承载镜头，禁止带动力强推止挡。项目无电气部分。整套几何、源程序、产品外观和说明为独立设计，未采用商品商标、标识或专有外观。MIT 授权详见 [LICENSE](LICENSE)，再分发须保留声明。

## English

**FollowFocus Gear: 0.8-Mod Cinema Camera Lens Geared Follow Focus with A/B Hard Stops**

This manual follow focus addresses two common needs on compact camera rigs, fine control and repeatable endpoints. Retail mini follow focuses and single-rod supports inspired the use case. The handwheel axis is parallel to the lens. One turn advances the carrier by 90° and turns the 72 mm lens ring about 91.84° in the opposite direction.

**Prototype status**　The exported geometry has passed digital checks. Printing, physical tolerances, wear, drag and camera operation still need bench testing. Measure the rotating focus barrel directly. A filter thread size alone cannot determine the ring diameter.

| Feature | Specification |
|---|---|
| Clamp | One 15 mm rod, 30 mm lateral and 85 mm vertical LWS offsets, 100 mm arm, module 1 trim gears with 18 and 48 teeth |
| Reduction | Module 0.8, 20° involute, 20T sun, four 20T planets, fixed 60T internal gear, 4 to 1 reduction |
| Drive | 100T carrier gear, 9 mm face width, 95A TPU sleeves for 67, 72 and 77 mm barrels with 92, 98 and 104 teeth |
| Controls | 70 mm wheel, two 608 bearings, 60 divisions, dry-erase film, separate sliding stops with a default 188° sweep |
| Fit | Regenerate sleeves for 55–85 mm barrels. Module 0.8 equals 31.75 DP. Check mesh before using an exact 32 DP part |

### Build and operation

1. Import the [project](parts.3mf) or use [one file per bed](plates/). Use PETG for plates 01–05 and 95A TPU for 06. A 0.2 mm nozzle and 0.10 mm layers are recommended for the fine teeth. Inspect tooth continuity in the slicer and gauge all bores after printing.
2. Order the [hardware](BOM.csv). Machine the [8 × 37 mm D shaft](machining/input_shaft.step) with a 28.4 mm flat starting at the wheel end, 3.30 mm from the axis. Tap both pilot holes M4 × 0.7 to 8 mm effective depth. Seat each 608 centrally in its 9 mm plate with 1 mm recess per side.
3. Fasten the stator to the arm with four M3 × 12 screws. Bond the four steel pins into the output carrier with 8.5 mm projecting toward the arm. Fit the planets freely. Before joining the carrier, trap both tapped shoes under the bonded dial and bezel, lay the wheel on the felt and fasten the pointer from behind. Insert the shaft from the output side. The axial stack comprises the output bearing, 2 mm spacer, sun, 2 mm spacer, arm bearing, 2 mm spacer and wheel. Mesh all planets before applying gentle axial restraint. Keep glue off moving parts.
4. Fit thin dry-erase film and two M3 × 10 thumbscrews. Choose felt thickness to set drag. Assemble the clamp journal, friction washers, trim gear and arm lock. Slide the clamp on from the end of the rail. Tighten the transverse screw, release the orange lock, adjust mesh with the teal knob and relock.
5. Set focus at each target, slide its block against the appropriate side of the pointer, then finger-tighten. Mark the dial using a fine dry-erase pen. Approach each mark from the same direction. Set both stops inside the lens travel. The default setting covers about 47.96° on the 72 mm ring. Some focus-by-wire lenses cannot repeat positions reliably.

Keep hands and cables away from exposed gears. Support the camera and lens independently. Stop if resistance rises, and never power through the stops. This is a purely mechanical design. Geometry, code, styling and documentation are original. No vendor logos or proprietary product surfaces are used. Released under the [MIT License](LICENSE). Retain its notice when redistributing.

## 重建 / Rebuild

使用空目录名运行，默认参数在 `src/model.py` 的 `PARAMS`，`src/params.json` 保存本版参数。以下命令在项目根目录运行。Use a fresh build directory and a prepared Python 3.11 environment with the versions listed in `src/requirements.txt`. Run from the release root.

```sh
python src/export.py build
python src/verify.py build
python src/motion.py build
python src/plates.py build release
python src/show.py build release
cp -r build/parts release/
python src/readback.py release
python src/shaft.py release/input_shaft.step
```

`build/assembly.glb` 是供计算的毫米中间件。`release/assembly.glb` 为米制、Y 向上的展示模型。The staging GLB uses millimetres internally. The web GLB uses metres and includes simplified hardware. The CAD front end can also run `cad run src/model.py --out build_cad --bed a1` to generate the diagnostic contact sheet and sampled wall report. The portable path rebuilds solids and checks interference without that front end. For another barrel use `python src/export.py build_80 lens=80` and review the resulting part names, mounting clearances and plate layout. The accessory scene and regression checks are calibrated to the supplied hardware and default tooth counts.

[装配 / Assembly](renders/assembly.png) · [拆解 / Exploded](renders/exploded.png) · [行星级 / Planetary stage](renders/planetary.png) · [拨块 / Stops](renders/controls.png) · [数值结果 / Check records](checks/)
