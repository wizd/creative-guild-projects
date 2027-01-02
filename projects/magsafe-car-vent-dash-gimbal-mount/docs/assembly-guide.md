# MagVent Pro · 锁扣式磁吸车载支架

**Creative Guild · Batch 3 · #96**  
`magsafe-car-vent-dash-gimbal-mount` · `3d-print` · [MIT](LICENSE)

[中文](#中文) · [English](#english) · [3MF](parts.3mf) · [STEP](assembly.step) · [GLB](assembly.glb) · [BOM](BOM.csv) · [工程验证](REPORT.md)

![MagVent Pro with vent and dash bases](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/exploded.jpg" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

针对出风口夹易滑、手机下垂和换车不便三个问题，MagVent Pro 把手机端和车端分开。一个通风磁吸头可以在出风口夹和弧面胶粘座之间更换。灵感来自 Amazon 和 Walmart 的车载配件品类。几何、外观、代码及文档均为独立原创，未使用第三方产品模型、标志或专有造型。

**这是供打样的被动磁吸支架。** 采用 Ø56 mm 磁环方案，无线充电盘、电源和电路均不在设计中。侧夹可收纳外接线。八件均已通过数字几何校核，尚无实物承载、热浸或道路测试。

### 先量这几处

| 接口 | 默认设计 | 选配与调整 |
|---|---|---|
| 手机 | 磁心到下沿约 77 mm，含壳厚约 10 mm | 用 `drop` 和 `phone_t` 匹配实际手机。双托趾中间留 15 mm，快夹孔 Ø3.86，喉口 3.0，适合约 Ø3.5 软线 |
| 磁环 | 外 Ø56、内 Ø46、含胶总厚 2.20 mm | 槽外 Ø56.5、内 Ø45.5、深 2.25。采购与手机磁极匹配的多极磁吸组件，先试极性 |
| 球头 | Ø17 mm，带胶圈预紧的滚花锁母 | 参考球颈 Ø9.3。第三方底座还需复核颈径、颈长、球径和螺母退让空间 |
| 出风口 | 水平叶片，有效深度名义 14–26 mm，示例 20 mm | 尾轮每转 3 mm，建议为挂入预留 2–3 mm 余程。钩尖外包高 11.2 mm，需有进入路径和叶片后方净空 |
| 仪表台 | 57 × 50 mm 横向 R220 凹底 | 适配近似圆柱凸面前沿，手机下半部须悬出台边。曲率或贴合不符时改模 |

### 打印与安装

1. 打开 `parts.3mf`，按毫米读入八个独立对象。单件 STL 已摆好朝向。**车内高温件必须选 ASA、ABS 或经过工况验证的耐热 PETG，禁用 PLA。** 首选 ASA，0.4 mm 喷嘴、0.16 mm 层、5–6 圈壁、约 40% 填充。钩杆和球颈宜局部实心。ASA/ABS 用合适的封闭设备和安全排风。按报告配置局部支撑并先试印螺纹。
2. 去毛刺，空载试旋两副螺纹。将 02 从 01 背面以两颗 ST3×10 固定。检验手机下沿能坐进托脚。确认磁环正反与吸力后，依胶材说明贴入正面槽。
3. 出风口模式下，把 05 从 04 侧面送入靠后的两梁之间。用两颗 ST3×14 固定 07。06 钩尖向下，螺杆从 07 后侧穿入，转动 05 使其吃牙。贴上两翼及中央软垫。若用仪表台模式，直接选 08。
4. 让 03 的大螺纹口朝手机，从球顶穿过螺母并退向球颈。把硅胶圈拉过球头放入螺母内肩，球入 01，再旋 03 到所需阻尼。切勿硬拧到底，缺圈禁止使用。更换底座时卸下圈与螺母。
5. 停车操作。出风口先伸钩，越过叶片后缘再收紧至软垫贴实，两翼都要受支撑。仪表台先干试贴合，再清洁、按压并按胶厂规定静置至完全固化。用等重假机做静载、热浸、拉脱和振动试验后再考虑上车。

![拆解 / Exploded assembly](images/exploded.jpg)

避开气囊、驾驶视线、仪表、控制件与高温风口。老化、易碎或电动叶片不适用。磁体远离儿童和植入式医疗设备。高温停车卸下手机，发现松脱、热变形或胶层翘边立即停用。图中手机、车辆、磁环、胶圈、螺钉及软垫均作装配示意，不在打印盘内。材料和外购件估算约 **¥48.40**，详见 [BOM](BOM.csv)。

## English

**MagVent Pro · Locking-Hook MagSafe Car Vent & Dashboard Ball-Joint Phone Mount**

A single ventilated head transfers between a screw-driven vent clamp and an adhesive dashboard pedestal. The design addresses slipping clips, phone sag and the need to switch between cars. The inspiration came from the Amazon and Walmart car-accessory category. The geometry, styling, code and documentation were created independently, with no third-party product meshes or logos.

This is a **passive magnetic prototype**. It accepts a magnet array and parks an external cable. It contains no charger, power input or electronics. The CAD checks cover rigid geometry. Heat resistance, retention and road performance still need physical tests.

| Interface | Nominal dimensions in mm |
|---|---|
| Phone | 77 from ring centre to lower edge, 10 thick with case. Adjust `drop` and `phone_t`. Connector opening 15, cable seat Ø3.86 with 3.0 throat for soft Ø3.5 cable |
| Magnet array | Ø56 OD × Ø46 ID × 2.20 including adhesive. Recess Ø56.5 / Ø45.5 × 2.25 deep. Check polarity and temperature rating |
| Joint | Ø17 ball, Ø9.3 neck, fluted collar and silicone damping ring. Check third-party neck length, diameter and collar access individually |
| Horizontal vent | 14–26 nominal reach, 20 shown. Travel 12, lead 3 per turn. Allow 2–3 extra reach to engage the rear edge and a path for the 11.2 high hook |
| Dash | 57 × 50 footprint, concave across the width at R220. Keep the phone and feet clear of the dashboard edge |

### Print and fit

1. Import `parts.3mf` as eight separate objects in mm. Individual STL files are print-oriented. **Use ASA, ABS or heat-qualified PETG for a hot cabin. Do not use PLA.** Prefer ASA. Start with a 0.4 nozzle, 0.16 layers, 5–6 perimeter lines and 40% infill. Use local solid infill at the hook and neck. Provide safe extraction and an appropriate enclosure for ASA/ABS. Support the ball, stem, pedestal and toe overhangs selectively. Avoid trapping support in the threads or magnet pocket.
2. Clean and test both thread pairs by hand. Secure 02 behind 01 with two ST3×10 plastic screws. Dry-fit the phone and check magnet polarity before bonding the ring to the front recess.
3. Slide 05 sideways into the rear bay of 04. Fit 07 with two low-head ST3×14 screws. Feed the screw end of 06 through the rear guide with its barb down and turn 05 to engage. Fit three pads. For dashboard use, substitute 08 for this complete clamp.
4. With its threaded opening facing the phone, pass 03 over the ball. Stretch the silicone ring over the ball into the collar shoulder. Seat the ball in 01 and gently tighten 03 until friction holds the position. Never force the stop or use without the ring. Transfer both collar and seal when changing bases.
5. With the car parked, extend the hook beyond the blade and retract until both padded wings bear evenly. For the pedestal, test the curved contact first, then prepare the surface, apply automotive foam tape and allow full cure per its datasheet. Check pull-off, vibration and heat soak with a dummy mass before use.

Keep clear of airbags, sightlines, controls, gauges and hot air. Avoid powered or brittle louvers. Keep magnets away from children and implanted medical devices. Remove the phone when parked in heat. Stop use if the clamp loosens, the mount warps or the adhesive lifts. Vehicle, phone, magnets, screws, seal and pads in illustrations are reference items. Budget about CNY 48.40 for materials and bought parts, excluding shipping and labour.

<!-- removed broken legacy image ref: renders/vent.png -->
![Dashboard installation concept](images/dash.jpg)

## 复现 / Rebuild

Python 3 with CadQuery 2.8.0, trimesh 5.2.0, manifold3d 3.5.4, NumPy 2.4.6 and SciPy 1.17.1. Images additionally use Pillow 13, Numba 0.68.1 and DejaVu Sans. Run from the package root in an environment containing these dependencies. Use a new output directory for each rebuild.

```sh
python src/export.py build
python src/export.py fit-test --set drop=79 --set phone_t=11
python src/configurations.py build
python src/section.py build
python src/studio.py build hero 2560
python src/studio.py build exploded 2400
python src/studio.py build vent 2100
python src/studio.py build dash 2100
python src/studio.py build detail 2100
```

`src/model.py` 的 `PARAMS` 是几何默认值，`src/params.json` 记录本次取值。`export.py` 会调用 `verify.py` 回读零件并生成紧凑排版和检查记录。改动机构尺寸时，应同步调整验证脚本里的手机、叶片和运动范围。摄影场景按默认版布置。

`PARAMS` in `src/model.py` controls geometry. `src/params.json` records the released values. The exporter invokes `verify.py` to check the parts and pack the plate. Revisit the fixture dimensions, movement ranges and studio props when adapting this design. `assembly.step` and individual STEP files share assembly coordinates. GLB uses Y up and preserves numeric millimetres for the viewer. Apply a 0.001 scale when importing its coordinates as metres.

## 许可 / License

Copyright © 2026 Creative Guild Contributors. [MIT](LICENSE). 保留许可及版权声明即可依 MIT 使用、修改及分发本项目。第三方商标归各自权利人所有，名称仅用于说明适配方向，项目未经品牌背书或认证。

Use, modify and redistribute under MIT with the notice retained. Third-party trademarks belong to their owners and identify compatibility targets only. No affiliation, certification or endorsement is implied.
