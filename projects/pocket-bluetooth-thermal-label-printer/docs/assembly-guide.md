# LabelSnap BT

口袋蓝牙无线热敏标签打印机 · Pocket Wireless Bluetooth Thermal Label & QR Maker  
Creative Guild · Batch 3 · #86 · `hybrid` · `pocket-bluetooth-thermal-label-printer` · Rev A · MIT

![LabelSnap BT](images/thumb.jpg)

[开仓视图 / Open](renders/open.png) · [外观 / Enclosure](renders/shell.png) · [装配 / Assembly](model.glb) · [机械契约 / Interface](MECHANICAL_INTERFACE.json) · [工程检查 / Inspection](REPORT.md)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

![工程质检与多视图总览（Qa Sheet）](images/qa_sheet.jpg)

*工程质检与多视图总览（Qa Sheet）*
<!-- ASSEMBLY_VISUALS_END -->

## 中文

### 设计与范围

为整理工具、线缆和小件库存设计。灵感来自沃尔玛与亚马逊便携热敏标签机这一品类的换纸、纸宽和误触问题。原创的圆角双壳采用暖白、深海蓝与橙色。橙色侧钮负责释放仓盖，顶部前区的单键用于走纸与电源，灯环提供状态提示。开盖后压辊随盖抬起，整根纸轴可向上取出。样张上的 QR 内容为本地示例编号 `LS-086`。

**结构设计 交付机械设计与数字样机。** 机芯、主板、触点及电芯是空间参考件。FTP-628MCL、PT48D 是目标系列。采购前需拿到具体后缀的供应商图纸，校核压印线、电机和齿轮空间、排线出口、轴端及孔位，按实际机芯改 D02 和关联支座。本包没有可通电的电路、蓝牙协议栈或打印固件。灯环展示点亮状态，呼吸节奏由后续固件控制。

| 接口 | Rev A 标称值 |
|---|---|
| 合盖外廓 | 106 × 84 × 44 mm，X 沿胶辊，前方为 −Y |
| 翻盖 | 铰链轴 Y39、Z22，X 旋转 0 至 −90°，右侧按压解锁，手动提盖 |
| 耗材 | 最大 Ø40 × 58 mm，标签宽 15–50 mm，展示宽 50 mm。58 mm 整卷另设全宽档 |
| 纸路 | Ø8 mm 胶辊、双压簧、60 mm 不锈钢撕纸片，40 齿。纸宽与有效打印宽度需分开确认 |
| 底部板舱 | 92 × 68 × 1.2 mm，必须开 65 × 29 mm 卷纸窗。4 个 M2.5 螺柱，孔距 84 × 60 mm |
| 电池与接口 | 1S 18650，2000 mAh，USB-C 5 V 充电入口，单键环灯 |

### 打样与装配

1. **先验尺寸。** `PCB_template_A4.pdf` 用 100% 实际大小打印，先量 50 mm 标尺。`PCB_outline_mm.dxf` 按 mm 导入，分别识别 BOARD、WINDOW 和 NPTH。板框保留贯通窗，整片矩形 PCB 会侵入满卷。
2. **分材打样。** 用 `model.3mf` 选择零件，或用 `STL/` 下同名毫米文件。`model.stl` 是分散排版。默认无支撑、无机型参数。上下壳建议 PA12，薄小件另做精细打样，透明件和弹性件分材，软垫可裁切。先试印轴孔、锁片与灯环，按工艺修正配合。禁止将 STL 中的塑料件当成金属刃、电芯或发热元件。
3. **底壳。** 精修 A01 的四个 Ø2.05 盲底孔，按螺钉有效长度限深攻 M2.5，不钻穿底面。以空白开窗板试装，装好右侧 USB-C 支承 U01–U05 及开盖机构 U06–U08，确认按压和回弹；用 E02 锁板。固定 E03 绝缘托架，先用惰性量棒检查电池空间与极耳。R01 左右托架装在板面，核对轴心 Y12、Z22。
4. **纸路与上盖。** 装 D01、D02 和实测适配的机芯。把 D05/D06 夹在 D07 滑块中，配 D08 弹簧、D09 压盖、D10 限位。左右弹簧安装高度不同，按原厂要求配预压力并检查压印均匀度。将齿条从 C06 的上部刀槽装入并固定，齿尖内缩。装入 C01–C05 和 A03。胶接面先干配，校准后再按材料选用绝缘胶、压敏片或定位衬套。
5. **合装与换卷。** 把两片上盖轴节与三片底壳轴节交错，用 H01 穿轴并做端部防脱。侧钮向内按住，手提开仓。取出 R02，套上纸卷和导盘，导盘内侧放在 X = ±(纸宽/2 + 0.30) mm，外侧用弹性圈锁定。芯孔偏大时另配同心衬套。确认热敏面朝向机头，牵出纸头后合盖，先断电手动检查卡纸与偏斜。实际驱动、短按走纸与长按开关机要在后续电气调试后验证。

### 安全与开源

只用合格的安全特低电压电源。电池须有合适的单节充电、过充过放、短路过流、熔断、温度保护和两端绝缘。外置保护板要预留空间，勿挤压长保护电芯、直接焊电芯或把 USB 5 V 直连电芯。热敏头必须限流、限脉宽、限温，并联锁开盖断热。刀片内藏、去毛刺、防松。断电并冷却后再维护，远离儿童。未做实物温升、跌落、认证或寿命试验。

本项目交付的壳体、机构几何、图形、脚本和文档为独立原创，按 [MIT](LICENSE) 许可使用。仅借鉴品类需求，无第三方商标图案、专有外观或厂商 CAD。型号只用于适配说明。采购件、商标和外部软件权利归各自权利人。再分发时保留许可证与版权声明。

## English

### Concept and scope

LabelSnap BT is a pocket label maker for cable kits, tools and small stock bins. It draws on common paper loading and media alignment problems in the portable printer category sold through large retailers. The warm white lid carries the platen. The orange release and matching roll guides identify the parts to touch when changing stock. One forward control combines feed and power with an illuminated ring. The printed example encodes the local inventory string `LS-086`.

**结构设计 covers enclosure geometry and digital fit checks.** The controller, cell and print components are mechanical references. FTP-628MCL and PT48D identify target families. Obtain the drawing for the actual suffix and adapt D02, the bearings and the drive clearances to the print line, motor, gear train, cable exit and mounting pattern. Electronics, Bluetooth firmware, powered printing and a calibrated pressure mechanism remain future integration work. The render shows a lit moment of the proposed breathing LED.

| Interface | Nominal specification |
|---|---|
| Closed size | 106 × 84 × 44 mm, X parallel to platen, front at −Y |
| Lid | Side push release and manual lift. Hinge Y39 Z22. X rotation 0 to −90 degrees |
| Stock | Ø40 × 58 mm maximum. Sliding flanges for 15–50 mm labels and a separate 58 mm setting. Example width 50 mm |
| Feed | Ø8 mm platen with two springs and recessed 60 mm serrated stainless insert with 40 teeth. Printable width depends on the head |
| Controller | 92 × 68 × 1.2 mm frame with mandatory 65 × 29 mm relief. Four M2.5 bosses on 84 × 60 mm centres |
| Power | One 2000 mAh 18650 cell, USB-C 5 V input, single illuminated control |

### Prototype assembly and use

1. Print `PCB_template_A4.pdf` at actual size and measure the 50 mm check bar. Import `PCB_outline_mm.dxf` in millimetres. Route the WINDOW opening and drill the four NPTH holes. A full rectangular board would obstruct a full roll.
2. Select bodies in `model.3mf` or use `STL/`. `model.stl` contains the same parts laid out separately. Choose supports, orientation and material in the slicer. Prototype cases in PA12. Make optical, compliant and small precision pieces separately. Test bore fits, the catch and light pipe before the full build.
3. Finish the four Ø2.05 blind pilots in A01 and depth-limit the M2.5 tap. Trial fit the blank board, USB-C support and side catch. Secure the board, insulating cradle and roll supports. Check the tabbed cell envelope with an inert gauge first.
4. Install D01 and the adapted D02 bracket. Fit the platen, axle and sliding shoes to D08–D10. Match the unequal spring seats to the specified contact pressure. Secure the deburred tear bar inside C06. Fit the optical insert, switch, light pipe and perimeter strip. Dry fit the bond surfaces before selecting compatible insulating adhesive or shims.
5. Interleave the hinge knuckles, insert H01 and retain both ends. Press the release inward and lift by hand. Lift out the mandrel, centre the roll and set the two inner guide faces to X = ±(width/2 + 0.30) mm. Secure the collars and bush oversized cores. Lead the coated face toward the thermal line, draw out the leader and close the lid. Check tracking without power. Test feed and power functions only after electronics integration.

### Safety and licence

Use a qualified SELV supply and a protected 1S charging system with current, temperature, overcharge, discharge and short-circuit protection. Insulate both terminals. Never solder directly to cells or apply USB voltage to a bare cell. Limit head current, pulse duration and temperature. Interlock heating with the lid. Guard the blade, disconnect power and allow cooling before service. Keep away from children. Thermal, durability and compliance testing are outstanding.

Original design, artwork, scripts and documentation are released under the [MIT License](LICENSE). References identify target categories and parts only. No vendor CAD or proprietary trade dress is included. Retain the copyright and licence notice when redistributing.

## Rebuild / 复现

使用 Blender 5.3，在全新副本的项目根目录执行。脚本会写入同级 `../work/` 及当前副本的同名输出文件。四张源图已提供，常规重建无需安装包。  
Run in a fresh copy of this directory using Blender 5.3. Commands write intermediate data to a sibling `../work/` and replace generated files in the copy. The four source maps are included.

```sh
mkdir -p ../work
blender -b --factory-startup --python-exit-code 1 -P source/build.py
blender -b ../work/mechanism.blend --python-exit-code 1 -P source/check.py -- full
blender -b ../work/mechanism.blend --python-exit-code 1 -P source/studio.py -- deliver
blender -b ../work/mechanism.blend --python-exit-code 1 -P source/fabricate.py
blender -b ../work/mechanism.blend --python-exit-code 1 -P source/studio.py -- final hero open shell
cp renders/hero.png thumbnail.png
```

`source/check.py` writes `../work/mesh_audit.json`. Inspect `failed` and all `intersections` before fabrication. Optional studio-only flags `qa review` require the Blender QA skill files. The original results are in `verification/`. `graphics.py` and `drawings.py` optionally regenerate the artwork and template with Pillow and Liberation Sans/Mono on Linux. No downloaded models or network access are required.

在 Blender 内切换开仓视图时，隐藏 `08 Print example` 的视口与渲染，选择 `Lid • X 0 to -90 deg`，把 X 旋转改为 −90°，再切换至 `View • open`。工程中的姿态操作只旋转盖组，锁片释放位移由检查脚本单独模拟。  
To inspect the open pose, disable `08 Print example` in viewport and render, rotate the lid empty to −90° on X and select `View • open`. The collision script models latch release separately.
