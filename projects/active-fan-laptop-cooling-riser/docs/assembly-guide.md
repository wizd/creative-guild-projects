# AeroCool Stand · 六档折叠双风扇笔记本架

Creative Guild · Batch 3 · #95 · `active-fan-laptop-cooling-riser` · `3d-print` · MIT

![AeroCool Stand at 25 degrees](images/thumb.jpg)

**工程样机设计，尚未实物定载。** 适合先打样再验证。折叠态与 25° 工作态的全装配 CAD 实体求交均为 0 mm³。5 kg 是试验目标，只有计算估值。切勿直接用贵重设备试载。

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="assembly/assembly_00_exploded_master.png" alt="00 总成分解与物料索引（17 打印件 + 23 采购件 ¥148.40 · HOLD）" width="420" /><br/><code>爆炸图</code> <sub>00 总成分解与物料索引（17 打印件 + 23 采购件 ¥148.40 · HOLD）</sub> | <img src="assembly/assembly_step_01_frame_hinges.png" alt="01 主框铝条补强、前后 M5 转轴、双孔挡爪与 Ø3×20 落销" width="420" /><br/><code>Step 01</code> <sub>01 主框铝条补强、前后 M5 转轴、双孔挡爪与 Ø3×20 落销</sub> |
| <img src="assembly/assembly_step_02_dual_fans_filters.png" alt="02 双 8015 风扇减振安装、四角磁座与前后抽洗滤轨" width="420" /><br/><code>Step 02</code> <sub>02 双 8015 风扇减振安装、四角磁座与前后抽洗滤轨</sub> | <img src="assembly/assembly_step_03_cable_routing_power.png" alt="03 底部走线、硅胶脚垫与 5V/1A 隔离限流供电拓扑" width="420" /><br/><code>Step 03</code> <sub>03 底部走线、硅胶脚垫与 5V/1A 隔离限流供电拓扑</sub> |
| <img src="assembly/assembly_step_04_folding_ergonomics.png" alt="04 0° 折叠收纳、15°–35° 六档展开与 55° 磁吸手机侧翼" width="420" /><br/><code>Step 04</code> <sub>04 0° 折叠收纳、15°–35° 六档展开与 55° 磁吸手机侧翼</sub> | <img src="assembly/assembly_step_05_dimensions_qc_sheet.png" alt="05 外包络三视图与 H0–H5 试制停检门禁（5 kg 待验证目标）" width="420" /><br/><code>Step 05</code> <sub>05 外包络三视图与 H0–H5 试制停检门禁（5 kg 待验证目标）</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

灵感来自热销电脑配件常见的三个问题——支架挡进气、清灰要拆螺丝、出门随身带太厚。本项目独立设计双臂一体框、外置锯齿座和可从上方取出的风盒。移除风盒后仍可使用两条承力臂。横向伸出的手机翼带落桌脚和折叠磁吸背板。

|项目|规格|
|---|---|
|适配目标|13–16 英寸，承托条中心距 198 mm，先比对脚垫、重心和底部进气位置|
|档位|从前往后 15°、21°、25°、29°、32°、35°，左右必须同档|
|尺寸|含所建五金的收纳外廓约 274 × 231 × 25.5 mm，25° 展翼约 448.5 × 218.1 × 103.1 mm|
|风道|两只 80 × 80 × 15 mm，5 V 并联，71.5 mm 安装孔距，滤网 177 × 87.4 × 1 mm|
|打印|17 件、4 盘，220 × 220 mm，有效面积需覆盖 212 × 206 mm，0.4 喷嘴，0.2 层高，PETG|
|预算|[BOM_P2.csv](assembly/BOM_P2.csv) 共 23 项，估算 ¥148.40 含电源，未计运费及工时|

### 从文件到样机

1. **打印**　按 `plates/01-Frame.3mf` 至 `04-Links.3mf` 逐盘导入，保留坐标、100% 比例、关闭生成支撑。也可试用带分盘信息的 `parts.3mf`。软件若把四盘显示在一个平面上，改用四个单盘文件。五道外墙、六层顶底，框架 45–60% 填充，齿根、销孔和撑杆局部实填。先试孔径与翘曲。
2. **架体**　在主臂底槽胶入两根 3 × 12 × 135 mm 铝条。M5 前轴从内向外穿过挡爪、摩擦垫、主臂、摩擦垫、齿座，拧上防松螺母。后轴贯穿主臂、13 mm 隔套和撑杆。Ø3 钢销从撑杆内侧伸出 10 mm。粘好脚垫和防滑贴，检查挡爪锁紧后不转动。
3. **风盒**　从下方胶入四个磁座，成对装磁铁。按[分层图](images/cassette.png)安装减振圈、向上送风的风扇和两条向内开口的滤轨。前轨缺口走线。滑入有边框的透气滤网，插好绝缘低压接头，把四个耳位落入横梁缺口。
4. **手机翼**　右后底座下穿 M4 沉头轴。背板前缘及撑片后缘用布铰连接，锁进槽内约 55°。磁环粘在正面。翼端必须落桌，手机横放并先检查磁力和下缘间隙。空间不足时不要装手机。
5. **使用**　空架调档，双销齐落到底后再逐级放配重。收纳时断电、卸载、拔掉外线，先放平背板和撑片，趁主架升起时从后方转入侧翼，再提起撑杆脱齿并贴臂收回，挡爪向前转平。滤片需取下单洗、全干后复装。

**安全**　只用隔离稳压 5 V USB 电源，额定 1 A，串入 0.75 A 限流保护。风扇各 ≤0.18 A，核实双扇启动电流。不要接 12 V 或触发快充升压。线束绝缘、固定并避开转轴和叶轮。断电停转后再维护。磁铁须固封，远离儿童、磁敏设备与植入医疗器械，先测试笔记本合盖感应器。手指避开齿槽和铰链。完整装配定位、风险和验证条件见 [中文装配指南](assembly/ASSEMBLY_GUIDE.md)。

## English

**AeroCool Stand — Foldable 6-Angle Laptop Riser with Dual 80 mm Fan Plenum**

This independent, MIT-licensed design addresses blocked air intakes, hard-to-clean cooling pads and bulky travel stands. Two rigidly linked rails carry the laptop. The magnetic cassette lifts out for filter service. A separate side wing swings out and opens into a 55° magnetic landscape phone rest.

**Prototype status.** The nominal folded assembly measures 274 × 231 × 25.5 mm. The deployed assembly at 25° measures approximately 448.5 × 218.1 × 103.1 mm with the wing open. Both poses passed solid intersection checks. The 5 kg target needs physical load, creep and slip testing. Cooling performance, noise and magnetic retention remain unmeasured.

- **Fit** — Intended for 13–16 inch laptops. Check the underside, vent locations and centre of mass against the 198 mm rail spacing. The six seats run from 15° to 35° in the order 15, 21, 25, 29, 32, 35. Always seat both sides together.
- **Print** — Use the four individual files in `plates/` on a clear 220 × 220 mm bed or open `parts.3mf` in a multi-plate aware slicer. Keep the supplied orientation and scale. Use PETG, a 0.4 mm nozzle, 0.2 mm layers, five walls, six top and bottom layers and 45–60% infill on the frame. Use dense pivot and tooth regions. The geometry is designed to print without generated supports. Inspect the sliced toolpaths first.
- **Assemble** — Bond the two 3 × 12 × 135 mm aluminium bars into the lower rail slots. Install each front M5 bolt through the lip, friction washer, rail, washer and rack. Fit the rear bolts through the rails, 13 mm sleeves and links. Bond each 3 × 20 mm pin into a link, leaving 10 mm pointing inward. Add non-slip pads. Fit the four magnet keys from below. Check polarity before bonding.
- **Cool** — Fit two upward-blowing 80 × 80 × 15 mm 5 V fans on 71.5 mm hole centres with silicone washers. Bond the filter guides facing inward. Route the leads through the front notch. Slide in a washable, framed 177 × 87.4 × 1 mm mesh. Lift the cassette out before sliding the filter sideways. See the [service view](images/cassette.png).
- **Dock and fold** — Fit the wing below the right rear foot with an M4 countersunk screw. Tape-hinge the front of the magnetic plate and the rear of the short prop. Insert the prop into the plate slot. Support the outer disk on the desk. Check phone clearance and retention over a soft surface. Unplug and unload, flatten the phone rest, swing the wing around the rear while the frame is raised, disengage the links, lower the frame and rotate the lips forward.
- **Safety** — Use an isolated regulated 5 V / 1 A USB supply with 0.75 A current limiting. Wire two protected fans rated at most 0.18 A each in parallel. Check startup current. Never apply 12 V. Insulate and strain-relieve every connection. Keep wiring and fingers away from blades, teeth and pivots. Disconnect power before maintenance and fully dry the filter. Secure all magnets away from children, implanted medical devices, laptop lid sensors and magnetic media. Test with dummy weights before using electronics.

## 源码与复现 · Rebuild

Python 3.11.2 and the package versions in `src/requirements.txt` were used for the release. Run from this directory with the dependencies already available. Use a fresh destination. `--render` requires working offscreen VTK. The two `sheet` inspection sheets are generated separately by the hosted `cad run` tool.

```bash
python src/rebuild.py build --params src/params.json --render
python src/service.py build
python src/load.py > build/checks/load.json
```

快速重建打印件可使用 `python src/rebuild.py print-build --parts-only`。改 `src/model.py` 的 `PARAMS` 后运行时省略 `--params`，或另存一份 JSON 参数传入。修改尺寸后需复核外购件 `src/hardware.py`、排盘 `src/plates.py` 及载荷假设。Geometry changes can require new stock parts, plate packing and load assumptions. Both assembly STEP files include reference hardware. Only `parts/` and the print plates are intended for fabrication.

## License · 授权

Copyright © 2026 Creative Guild Contributors. [MIT License](../LICENSE). 本项目的几何、结构、低压接线方案、源码、渲染和说明均独立创作，仅借鉴品类需求。未使用第三方商标图形、专有外观或模型。The project contains original geometry, wiring guidance, code and documentation. Purchased items are generic reference envelopes. Third-party tools, products and marks retain their own rights. Keep the MIT copyright and permission notice when redistributing.
