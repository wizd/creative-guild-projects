# MacroRail · 口袋级齿轮微距摄影滑轨与手机云台

**Pocket Geared Macro Photography Slider & Phone Rig**  
Creative Guild · Batch 2 · #38 · `pocket-precision-camera-slider` · `3d-print` · MIT

![MacroRail assembled product render](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/exploded.png" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="images/assembly.png" alt="装配指引图（Assembly）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly）</sub> |
| <img src="images/guide-small.png" alt="装配指引图（Guide Small）" width="420" /><br/><code>Step 02</code> <sub>装配指引图（Guide Small）</sub> | <img src="images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 03</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

MacroRail 的灵感来自便携桌面滑轨和微距对焦轨的手动操作方式。转动橙色手轮，斜齿小齿轮沿一体齿条推进滑车。拍摄手办细节时，可从同一方向逐步接近焦点。拍开箱镜头时，可用侧刻度记录起止位置。手机夹连同快装脚从后方滑出，方便分拆携带。

| 项目 | 设计值 |
|---|---|
| 轨长与建议行程 | 一段 220 mm，建议行程 140 mm。两段 440 mm，建议行程 360 mm |
| 传动 | 法模数 1，18 齿，螺旋角 9.83°，每圈 57.39 mm，36 格手轮每格约 1.59 mm |
| 导向 | 45° 燕尾，单边法向间隙 0.20 mm，双 PTFE 胶带槽 |
| 装夹 | 38 mm 级 Arca 型底脚、两处 1/4″-20 UNC 嵌件、60–92 mm 横夹、无电触点冷靴 |
| 调平 | 四只独立 M5 调脚，底贴硅胶，整轨底面可装三脚架 |

### 打印、组装与拍摄

1. 先用 [试片](calibration/fit.3mf) 检查燕尾滑配。再把 [单轨打印盘](parts.3mf) 以 100% 尺寸导入切片器，选择毫米、0.4 mm 喷嘴、PLA、0.16 mm 层高。单独打印齿轮时可用 0.12 mm。按 [工程报告](REPORT.md) 设置局部支撑并预览齿尖。3MF 只含零件与排版。
2. 按 [BOM](BOM.csv) 备料。安装各热熔嵌件，在导轨端部底面锁紧横脚架，嵌入调脚螺栓并贴防滑底垫。导轨两端 Ø2.5 孔攻 M3，暂时留空。
3. 在滑车槽内贴 PTFE 条。M5×45 从小齿轮底部穿入，依次装止推垫、滑车、摩擦垫、手轮、平垫与防松螺母。边转手轮边从轨端套入滑车，确认空行程顺畅后再装挡钉。
4. 用两颗 M4×22 装活动钳口。将两根 Ø5 光轴固定到上夹，插入下托导孔，用 M5×65 和顶部旋钮锁紧。先贴软垫，再从后方滑入快装脚并交替紧固两颗拉紧螺钉。先在桌面用假负载检查防脱。
5. 轻调防松螺母获得合适手感。调焦时保持同向逼近，反向先消除齿隙。冷靴只供轻型、可自锁附件使用。扩轨时另印 [增量盘](extension/extension.3mf)，移开内端脚架及挡钉，用四颗 M4×10 从下方装双燕尾键，校直后低速通过接缝。

**验证边界**　已完成 CAD、网格、齿相和开口检查。尚未试制或测试承载、匀速性、回差、抗倾覆和第三方接口。采用固定朝向手机架，具备手动平移和夹紧功能。请勿悬吊贵重设备。

![装配示意图 / Exploded assembly](images/assembly.png)

## English

This original design draws on the handling of pocket tabletop sliders and macro focusing rails. The orange dial turns a helical pinion along a rack built into the guide. Use the engraved scale for repeatable start and end positions. Approach focus from one direction for small adjustments. The phone holder slides out of the clamp for transport.

| Feature | Nominal design |
|---|---|
| Length and working travel | 220 mm rail with 140 mm recommended travel, or 440 mm with 360 mm travel |
| Drive | Normal module 1, 18 teeth, 9.83° helix, 57.39 mm per revolution, about 1.59 mm per dial division |
| Guide | 45° dovetail, 0.20 mm normal clearance per flank, two PTFE runners |
| Interfaces | 38 mm class Arca-style foot, two 1/4″-20 UNC inserts, 60–92 mm phone grip, passive cold shoe |
| Support | Four adjustable M5 feet with silicone pads, underside tripod socket |

### Print, assemble and use

1. Try [the fit coupon](calibration/fit.3mf) before printing [the full tray](parts.3mf). Use millimetres at 100%, PLA, a 0.4 mm nozzle and 0.16 mm layers. Use 0.12 mm layers for the pinion if printed separately. Support the underside key pockets, the projecting carriage arm, horizontal bores and shoe as needed. Inspect the tooth paths in the slicer. The 3MF files contain arranged geometry only.
2. Source [the hardware](BOM.csv). Heat-set the inserts before assembly. Fasten each beam with two M4×20 screws. Bond M5×16 heads into the levelling wheels, fit silicone pads and thread the feet into the beams. Tap the two Ø2.5 end holes M3 and leave the stops out for now.
3. Fit 0.30 mm adhesive PTFE strips in the two shallow channels. Stack the M5×45 bolt, pinion, thrust washer, carriage, friction washer, dial, flat washer and prevailing-torque nut from below. Engage the shaft flats. Roll the carriage onto one end while turning the dial. Check free movement before fitting both M3 stops.
4. Fit the moving jaw with two M4×22 screws. Bond two Ø5×60 rods 6 mm deep into the upper jaw. Guide them into the lower holder. Feed the M5×65 screw through the knob and upper jaw into the brass insert. Fit both pads. Slide the foot in from the rear and tighten the jaw screws evenly. Open the upper jaw manually after backing off the screw. Test retention on a low surface with a dummy load first.
5. Adjust drag lightly and approach each focus mark from the same direction. Use self-locking lightweight accessories in the shoe. For a longer run, print [the second tray](extension/extension.3mf), move the inner support and stop to the new outer end and fasten the underside key with four M4×10 screws. Align both rails on a flat surface and roll across the joint slowly.

**Validation** covers digital geometry, mesh integrity, meshing phases and jaw openings. Physical load capacity, motion quality, backlash, stability and fit with third-party hardware remain untested. The head holds a fixed orientation. Keep the rig low and tether valuable devices.

### Rebuild · 复现

Python 3.11, CadQuery 2.8.0 and DejaVu Sans Bold were used. The annotated layout additionally uses Noto Sans CJK on Linux. The source is in [src](src/). Run from the release root in an environment with the dependencies listed in [requirements.txt](src/requirements.txt).

```sh
python src/release.py --params src/params.json --out rebuilt
python src/release.py --params extension/params.json --out rebuilt/extension
python src/verify.py rebuilt
python src/coupon.py --params src/params.json --out rebuilt/calibration
python src/studio.py rebuilt/assembly.glb rebuilt/thumbnail.png 2400 88
python src/illustrate.py rebuilt
```

`model.py` defines CAD geometry. `release.py` exports STL, STEP, 3MF and GLB. `verify.py` measures the assembled meshes. Edit a copy of `src/params.json` and pass it with `--params`. Keep the two rails identical. Check the physical hardware, remaining wall thickness and tray layout after resizing. See [REPORT.md](REPORT.md) for inspection data. The per-part STEP files use assembly coordinates, STL files use print coordinates, GLB uses metres and Y up. Nodes prefixed `ref_` depict purchased hardware only.

### License · 开源声明

Copyright © 2026 Creative Guild Contributors. [MIT License](LICENSE). 本项目只借鉴众筹品类与交互思路。几何、结构、外观、代码和文档均为独立原创，无电子电路。接口名称仅说明安装形式。再分发时请保留版权及许可文本。

All project geometry, mechanisms, styling, code and documentation are original. No electronics are required. Interface names describe fit only. Redistribution and commercial use are permitted under the MIT terms with the copyright and license notice retained.