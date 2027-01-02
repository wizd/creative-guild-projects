# SwitchLab 9

**机械键盘九轴试轴与 24 位润轴精密机械工作台**  
**Mechanical Keyboard 9-Switch Tester, Dual Opener & 24-Slot Lubing Station**

Creative Guild · Batch 3 · #106 · `mechanical`  
`mechanical-keyboard-switch-lubing-tester-station` · MIT · CAD prototype

![SwitchLab 9 with example switches and keycaps](images/thumb.jpg)

[中文工程报告](REPORT.md) · [材料表 / BOM](BOM.csv) · [四盘 / 4 plates](parts.3mf) · [装配 / Assembly STEP](assembly.step) · [3D preview](assembly.glb) · [License](LICENSE)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/sheet_2.png" alt="多视角与结构工程表（Sheet 2）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet 2）</sub> | <img src="images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 02</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

把同批轴的底壳按拆解顺序放回原位，润好一组就拿到旁边试手感。这个工作台把这两个动作放在一起，减少轴体、弹簧和上盖混放。灵感来自大众机械键盘和维护套件的使用场景，几何、外观、代码和说明独立设计，无第三方标志或专有外观。封面键帽、示例轴、胶圈、销及填色文字用于展示，[空台图](renders/empty.png) 展示未装轴时的状态。

### 结构与边界

| 模块 | 规格与用途 |
|---|---|
| 主台 | 180 × 126 × 24 mm，含底裙。装齐打印件、压臂放平时高 48 mm。 |
| 底壳位 | 6 × 4，中心距 17.8 mm，板厚 1.5 mm。方孔名义 14.00 mm，加 0.15 mm 总宽放量。 |
| 磁吸试轴盒 | 62 × 62 × 15 mm，3 × 3，中心距 19.05 mm。常规全高 MX 板装轴，1u DSA/OEM 十字键帽，底边建议 ≤18.5 mm。 |
| 托盘和工具位 | 可提起双仓盒、两孔 Ø7 mm 向右倾 16°、Ø31.6 × 10 mm 罐座。 |
| 开轴 | 左 MX 四齿，右 BOX 双宽齿，各有带观察窗的独立压臂，后方共用限位块。 |
| 旋转 | 固定 24 位批处理板，另用 16 齿旋钮驱动四爪夹头，每格 22.5°。 |

只有机械手感测试，无电路、供电或按键扫描。已完成数字量规和几何检查，未实打。个别轴的外壳宽度、卡窗和压肩高度不同。低矮轴、光轴、磁轴和专用灯罩须单独验证。详见 [检查数据](validation.json)。

### 从第一片到整台

1. 先按 100% 打印 [五孔试片](calibration/fit_ladder.3mf)。从 14.15 孔试起，用一颗可替换的轴检查松紧，再调切片器孔补偿。0.4 mm 喷嘴可做主体，齿尖建议 0.2 mm 喷嘴和 0.08–0.10 mm 层高。不得将全套等比缩放来校孔。
2. 使用 [四张独立盘](plates/) 或总 3MF。01 主板，02 底裙与两块定位板，03 两个磁吸模块主体，04 PETG 机构。确认切片器的支撑、桥接与耗材设置。分色可按 STL 重排。
3. 干装后粘合底裙与主板，薄胶固定两块定位板。四对 Ø6 × 2 mm 磁铁先标极性，分别埋入主板和两只可拆模块，胶固化后再吸合。
4. 按定位槽安装铰链、左右开轴座、止挡。两臂标记朝上、握纹朝后，从右侧穿入 Ø3 × 56 mm 销，仅在外耳端固定。棘爪只粘方根，装旋钮与 ST4 × 16 螺钉，保留转动余量。装上夹头及弹性圈。详见 [装配与试验顺序](REPORT.md#装配与试验顺序)。
5. 抬臂、拔掉键帽、对正卡窗，让引脚朝下悬空。扶正后轻压到卡扣松开，随即停止。上盖和弹簧分仓，底壳按顺序入位。将轴心十字端倒插在四爪间，轻转旋钮薄涂导轨，避开金属触点。装回后在九轴盒内对比。

**安全**　戴护目镜防弹簧飞出，避开铰链夹点。遇阻、泛白、裂纹或销松动立即停用。小磁铁和零件需远离儿童、宠物、植入式医疗器械及磁敏器材。切勿带电拆键盘。磁铁脱胶不得继续使用。先在废轴上校验卡窗，严禁靠加力补偿不匹配。

## English

The bench keeps lower housings in disassembly order while caps and springs go into separate wells. A detachable pad lets you compare nine finished switches without moving the whole batch. Popular keyboard maintenance kits inspired the workflow. All project geometry, code, styling and documentation are original. The hero shows sample switches, caps, hardware and paint-filled lettering. See the [empty bench](renders/empty.png) for the unloaded layout.

### Specifications

- The base measures **180 × 126 × 24 mm** including its plinth. The closed printed assembly is 48 mm tall. The 6 × 4 matrix has 17.8 mm pitch. Both 1.5 mm plates use a 14.00 mm square plus 0.15 mm total width allowance.
- The 62 × 62 × 15 mm magnetic tester has 19.05 mm pitch. It targets full-height plate-mount MX switches with 1u DSA/OEM cross-mount caps up to 18.5 mm wide. No electronics or power are required. It tests feel only.
- The magnetic bin has two compartments. Two Ø7 mm brush sockets lean 16° from vertical. The jar recess is Ø31.6 mm and 10 mm deep.
- Independent levers operate four narrow MX ramps and two wide BOX ramps. A 16-tooth indexed dial turns a four-finger stem holder in 22.5° increments. The 24 housing positions remain stationary.

### Print, assemble and use

1. Print the [fit ladder](calibration/fit_ladder.3mf) at 100%. Start at 14.15 mm and check retention with a spare switch. Calibrate hole compensation. Use a 0.4 mm nozzle for the main parts and preferably 0.2 mm with 0.08–0.10 mm layers for the ramp tips.
2. Open [individual plates](plates/) if your slicer combines the master project. Plate 01 is the deck, 02 holds the plinth and both plates, 03 the removable bodies, and 04 the PETG mechanisms. Check supports under the dial socket, hinge key and horizontal pivot bores. Print settings and toolpaths are machine-specific.
3. Dry-fit first. Bond the plinth to the deck and the thin plates to their corresponding ledges. Mark magnetic polarity before bonding four pairs of Ø6 × 2 mm magnets into the deck and the two removable modules. Cure separately.
4. Fit the hinge, dies and stop into their keyed pockets. MX goes on the left viewed from the engraved front. Insert a Ø3 × 56 mm pin through the two levers, grip grooves to the rear. Secure only the outer pin ends. Bond only the square anchor of the pawl. Install the dial with an ST4 × 16 pan-head screw and allow slight axial play. Seat the square collet and fit a soft 6.5 mm ID × 1 mm O-ring into its grooves.
5. Remove the keycap. Raise the correct arm, align the clip windows with the ramps and keep pins pointed down. Stop at release. Sort lids and springs, then park the housings in order. Grip the inverted stem by its cross, rotate gently and apply a thin film to the rails. Keep electrical contacts clean. Reassemble and compare on the tester.

**Safety and validation.** Disconnect the keyboard. Wear eye protection, keep fingers away from hinges and stop if a latch resists or the plastic whitens. Keep magnets and small parts away from children, pets, medical implants and magnet-sensitive equipment. Retire loose magnets or damaged tools. The checks cover digital gauges and sampled unloaded travel. A physical build, opening force, fatigue and compatibility across switch variants remain unverified. Use sacrificial switches first.

## 参数化重建 / Rebuild

Python 3.11 · [tested package versions](src/requirements.txt) · DejaVu Sans Bold. Use an environment with these dependencies available. Run from this folder with a **new** output directory. The portable script regenerates STEP, STL, GLB, 3MF and calibration geometry. The hosted print audit and contact sheet are separate records of the original build.

```bash
python src/rebuild.py rebuilt
python src/verify.py rebuilt
python src/studio.py rebuilt hero 2560 136
```

`python src/rebuild.py trial allowance=0.10` changes both plates. `src/model.py` defines dimensions in `PARAMS`. `src/params.json` records the shipped settings. `verify.py` targets the default closed geometry. For alternate views use `plain`, `dock`, `press`, `dies` or `index` in place of `hero`. The studio props illustrate the default design. For major dimensional changes review placements and `src/pack.py` before printing.

## 许可 / License

Copyright © 2026 Creative Guild Contributors. [MIT License](LICENSE) covers the original CAD, meshes, source, renders and documentation. Retain the copyright and permission notice when redistributing. Third-party software and hardware remain subject to their own terms. References to switch or keycap standards indicate intended fit only. No affiliation or endorsement is implied.
