# HaloThermostat

**开源旋钮圆形屏智能温控器 · 外壳结构与机械接口**  
**Open-Source Rotary-Bezel Smart Wall Thermostat & Comfort Hub · 结构设计 Enclosure**

Creative Guild · Batch 3 · #91 · `open-smart-dial-thermostat-hub` · `online-service` · Rev A · MIT

![墙面主视图 / Installed view](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="assembly/assembly_00_exploded_master.png" alt="00 总装爆炸图与八层结构分解（HOLD 设计评审）" width="420" /><br/><code>爆炸图</code> <sub>00 总装爆炸图与八层结构分解（HOLD 设计评审）</sub> | <img src="assembly/assembly_step_01_bezel_dial_display.png" alt="01 前框、144 齿旋钮、止推片与 2.1&quot; 圆屏装入" width="420" /><br/><code>Step 01</code> <sub>01 前框、144 齿旋钮、止推片与 2.1&quot; 圆屏装入</sub> |
| <img src="assembly/assembly_step_02_pcb_encoder_sensor.png" alt="02 主控前板、96 极磁环双霍尔与热隔离传感仓" width="420" /><br/><code>Step 02</code> <sub>02 主控前板、96 极磁环双霍尔与热隔离传感仓</sub> | <img src="assembly/assembly_step_03_backplate_wiring.png" alt="03 背板四针磁吸接口、六位 HVAC 端子与供电警示（HOLD）" width="420" /><br/><code>Step 03</code> <sub>03 背板四针磁吸接口、六位 HVAC 端子与供电警示（HOLD）</sub> |
| <img src="assembly/assembly_step_04_snap_closure_mount.png" alt="04 合壳紧固、非对称导销防呆与磁吸上墙" width="420" /><br/><code>Step 04</code> <sub>04 合壳紧固、非对称导销防呆与磁吸上墙</sub> | <img src="assembly/assembly_step_05_qc_sheet.png" alt="05 三视图外形尺寸核对与 H0–H6 质检停检门禁表" width="420" /><br/><code>Step 05</code> <sub>05 三视图外形尺寸核对与 H0–H6 质检停检门禁表</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

### 从手感出发

设计取材于沃尔玛、亚马逊热销壁挂温控器这一品类。希望解决三个日常问题：夜间摸黑调温、设备发热影响室温读数，以及维护时反复拆线。手指只需接触香槟色直纹外环，中央屏和下方接近窗保持静止。主机拔出时接线座留在墙上。小型温湿度板置于底侧独立围挡内，通过周向槽接触环境空气。

本阶段交付可修改的三维外壳、组件包络、装配契约和效果图。屏上 22.5 °C 是静态设定值示例，室温示例 21 °C、湿度示例 46%。显示、接近唤醒、温控和通信均待电子设计与测试。无原理图、制板生产文件、固件或已认证的暖通控制回路。

### 规格与文件选择

|项目|规格|
|---|---|
|主机含圆背板|Ø86 × 28 mm。外圈 144 道直纹，固定面盖与转环之间单边 0.30 mm|
|显示与接近|2.1 英寸 480 × 480 圆形 IPS，Ø54 mm 通光孔。六点钟方向透红外窗开口 10.60 × 3.25 mm|
|内部|Ø72 × 1.60 mm 主板，96 极磁环和双霍尔方案，36 个周向贯通槽|
|快拆|4 对磁钢与导磁片，2 根非对称导销，4 针 2.54 mm 节距插接副|
|墙面|背板横向孔距 60 mm。T01 方饰板 90 × 90 mm，T02 单联转接板 78 × 120 mm、纵向孔距 83.34 mm。选装其中一块后总厚 32 mm|

- 打开 `scene.blend` 查看工程。A 至 E 为五个装配组，F 是摄影布景。T 组两件默认分别隐藏，预览时先隐藏 F，按需只显示一款 T。转动 D 组时以世界原点及 Y 轴为中心。`model.glb` 适合网页查看。
- `model.3mf` 保留 48 件的装配位置，供检查接口。`parts/` 下 50 个毫米 STL 共用原点，包括两件可选饰板与电子件外形，按文件名选用。`prototype.3mf` 与 `model.stl` 为同一套 13 件外壳及支撑件试配排版，最大范围约 269 × 259 mm，需按机器可用面积重新排件。整机 3MF 中的磁钢、玻璃、芯片等仅作装配参考。
- `MECHANICAL_INTERFACE.json` 是接口依据。`BOM.csv` 汇总参考物料和人民币样件估价。`REPORT.md` 含检测边界、各件尺寸、面数和风险。`validation/` 保存机器可读检查记录。

### 装配与试用顺序

1. 实测低压底盒、盖板、螺距及进线方向。Ø86 圆盘无法遮满方板四角或长形单联面板。需要遮边时选用 T01 或 T02。T02 的两个横向 Ø3.3 孔在金属件上后攻 M4×0.7，先将 T02 固定在适配的底盒上，再固定 A01。饰板不能替代法规要求的防护盖。
2. 断电后试装 A02/A03、定位销、磁钢。B01 装导磁片，检查销先导向、触点后接合。在台架上测拉脱力、剪切承载与拔插力，验证前增加独立防坠托持。
3. 安装 B02 风道环和 B03 读头，排线从内侧开口引出。将 B07/B08 小板装在 B06 内，排线经上缘缺口引出，再贴 B09。保持下方入口通畅。安装支柱和 B04。
4. 主板背面插座朝向墙，贴装到四个绝缘支柱。对齐 C03 的上方排线口及六点钟方向的 C05。先干装屏和盖板复核厚度，再做光学贴合。电子零件需按供应商实物另行适配。
5. 固定下止推片，将磁环粘入 D01 背槽，套上转环和上止推片。装 E01 前先核实磁极相位、0.5 mm 表面间隙和转动偏摆，最后只粘固定环带，防止溢胶锁死旋钮。配好盖片与红外窗，再检查整周无擦碰。
6. 先在无电状态下沿墙面法向拔插。完成独立电路验证后，才可在限流台架上测试顺时针升温、逆时针降温的预期交互。拆卸时断电，握住固定机身直拔，避免拉扯外环。不要以屏幕示例值作为实测温度。

**安全边界**　仅规划隔离、认证、限流的 5 V DC 安全特低电压电源，最大 1 A。预留引脚顺序须在实际电路中重新核对。禁带电拔插，禁止接市电、24 V AC、锅炉端子或负载。强弱电隔离、绝缘、防反接、过流保护及拉力释放须由合格人员验证。磁钢须可靠固定，远离儿童及受磁场影响的植入设备。圆屏外形、光学透过率、温升、吸力与寿命均需样机确认。

<!-- removed broken legacy image ref: renders/assembly.png -->

## English

### Design intent and scope

The category inspiration comes from popular wall thermostats at Walmart and Amazon. A fluted bezel lets the hand find the control in the dark while the display stays upright. A bottom air inlet and insulated sensor pocket aim to reduce heat bias. The wired dock stays on the wall during removal.

This release contains the mechanical enclosure, component envelopes, interface definitions and renderings. The display illustrates a 22.5 °C setpoint, 21 °C room temperature and 46% RH. Wake sensing, rotary decoding, thermal accuracy and HVAC control need separate development. Schematics, board fabrication files, firmware and certified control electronics are outside 结构设计.

### Specifications and files

- The dock and head measure Ø86 × 28 mm. A 144-flute bezel surrounds a fixed 2.1-inch circular 480 × 480 IPS envelope. The aperture is Ø54 mm. The IR port below it measures 10.60 × 3.25 mm.
- The Ø72 × 1.60 mm main board sits above the sensor island. The design reserves space for a 96-pole ring, quadrature Hall head, 36 radial vents, four magnetic interfaces, two asymmetric keys and a four-pin header on 2.54 mm centres.
- The 60 mm horizontal dock pattern fits suitable low-voltage fixing points. A round body cannot hide all corners of an 86 mm square or an elongated single-gang plate. Choose the 90 × 90 mm T01 or the 78 × 120 mm T02 with 83.34 mm vertical centres. Either adds 4 mm for a total depth of 32 mm. Check the actual site first.
- Edit `scene.blend` in Blender 5.3. A–E are product groups, F is the studio. Hide F and unhide one T mesh to preview a trim. Rotate group D around the world Y axis at the origin. Use `model.glb` for the web and `model.3mf` for the 48-part assembly. The 50 individual STLs in `parts/` share an assembly datum in mm. Two are alternative trims. `prototype.3mf` and `model.stl` share a 13-piece fit-check layout of about 269 × 259 mm. Rearrange on smaller beds. Use the component envelopes to check fit and buy the real electronics separately.

### Assembly and safe use

1. Check the box spacing, approved cover and cable clearance. For T02 tap the two Ø3.3 mm horizontal pilot holes M4×0.7 in metal. Attach the adapter before the dock. Keep all code-required protective covers in place.
2. With power disconnected install the terminal, keys, magnets and steel keepers. Check that keys engage before the contacts. Support the prototype independently until pull, shear and insertion forces have been tested.
3. Seat the Hall head in the vent collar. Route the flex inward. Fit the sensor daughterboard inside its U-shaped fence, route the tail over the notch and apply the insulating lid. Keep the inlet clear. Fit the posts and journal.
4. Position the board with its socket toward the wall. Align the screen flex exit at the top and the optical baffle at the bottom. Dry-fit the panel before bonding. Match all purchased module dimensions to the contract.
5. Fit the lower washer, bond the magnetic track under the rotor, then install the rotor and upper washer. Check signal phase, 0.5 mm surface gap and running clearance. Bond the fascia only on its stationary land. Fit the optics and confirm free rotation through a full turn.
6. Mate and withdraw axially with power off. After separate electrical validation, test the intended clockwise increase and counterclockwise decrease on a current-limited bench. Grip the stationary housing during removal.

**Safety** — Use only an isolated, certified, current-limited 5 V DC SELV source, maximum 1 A. Verify pin assignments independently. Never hot-plug or connect directly to mains, 24 V AC, a boiler or a load. Have a qualified professional check insulation, separation, strain relief, polarity and overcurrent protection. Secure small magnets away from children and magnet-sensitive implants. Physical fit, optical performance, thermal bias and service life remain untested.

## 复现 / Rebuild

在交付根目录运行以下命令，使用新的 `rebuild/out` 目录。需要 Blender 5.3 和 Python 3。工程附有原始屏幕贴图，重新绘制贴图或排版分解图才需要 Pillow 与 Liberation Sans。可用 `HALO_FONT_DIR` 指定字体目录。  
Run from this package root with Blender 5.3 and Python 3. Use a fresh output directory. The included artwork is ready to use. Pillow and Liberation Sans are only needed to regenerate artwork or compose the annotated plate. Set `HALO_FONT_DIR` to the directory containing the TTF files when needed.

```sh
mkdir -p rebuild/out/source
cp source/dial.png rebuild/out/source/
blender -b --factory-startup --python-exit-code 1 -P source/build.py -- rebuild/out
blender -b rebuild/work/01_assembly.blend --python-exit-code 1 -P source/inspect_mesh.py -- rebuild/out
blender -b rebuild/work/01_assembly.blend --python-exit-code 1 -P source/export.py -- rebuild/out
blender -b --factory-startup --python-exit-code 1 -P source/verify_exports.py -- rebuild/out
blender -b rebuild/work/01_assembly.blend --python-exit-code 1 -P source/studio.py -- rebuild/out
cp MECHANICAL_INTERFACE.json rebuild/out/
blender -b rebuild/out/scene.blend --python-exit-code 1 -P source/metrology.py -- rebuild/out
blender -b rebuild/out/scene.blend --python-exit-code 1 -P source/views.py -- rebuild/out main detail layers
python3 -I source/plate.py rebuild/out
cp rebuild/out/renders/hero.png rebuild/out/thumbnail.png
```

`python3 -I source/display.py` 可在建模前重绘屏幕。`assembly_helpers` 是制作环境的可选额外装配检查，普通 Blender 可独立构建。`qa_check.py` 和 `review_shots.py` 的原始检查结果随包交付，复测几何可直接用自带脚本。  
Run `python3 -I source/display.py` before building to redraw the UI. Studio-only helpers add seat checks when available. The included mesh, dimensional and export validators run in stock Blender. Rebuild commands leave the delivered originals in place.

## 开源 / License

本项目的几何、外观、屏幕图形、生成脚本与文档为 100% 独立原创设计，采用 [MIT](LICENSE) 许可。仅借鉴商品品类与使用痛点，未复用第三方标志、产品网格或专有造型。采购件及工具各自的商标、规格和许可归各自权利人所有。  
Original geometry, styling, display artwork, scripts and documentation are released under the [MIT License](LICENSE). Category references convey use cases only. No third-party product meshes, logos or proprietary industrial designs are included. Tools and purchased components remain subject to their own terms.

Copyright 2026 Creative Guild Contributors
