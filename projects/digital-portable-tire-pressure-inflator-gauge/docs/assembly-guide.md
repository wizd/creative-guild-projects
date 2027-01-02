# AirGauge Tire | 无线数显定压停机胎压表与充气控制器

**Creative Guild · Batch 3 · #88 · hybrid · 结构设计 · MIT**  
`digital-portable-tire-pressure-inflator-gauge`

![AirGauge Tire 机壳概念渲染，屏显和金属快接为使用情境示例 / Enclosure with illustrative display and coupler](images/thumb.jpg)

## 中文

### 这个版本可以做什么

本项目取材于 Amazon 与 Walmart 便携充气工具的使用场景。夜间接管、戴手套调压、低头看屏和收纳软管是造型的出发点。此版交付可打印的分舱外壳、可编辑的机械模型与机电接口，适合做外形样机、板框定位和器件试装。无线、测压、充气与定压停机是后续系统目标。未包含可工作的电路、固件、额定气路或实测压力数据。

| 机械特性 | 标称值，单位 mm |
|---|---|
| 机身高 × 宽 × 厚 | 136 × 78 × 46，含侧肋、护角、斜框与管夹。另购接头与气管在外廓外 |
| 外部操作 | 1.54 英寸方屏，12° 朝握持端倾斜。四键各 23.8 × 16.8，单边游隙 0.30 |
| 上舱 | 78 × 52 × 1.6 PCB，M2.5 级塑料成形螺钉 4 颗，孔距 70 × 44 |
| 下舱 | 3S1P 18650 平包 66.8 × 58 × 20，12 V 微泵 60 × 22 × 22，均为待选型包络 |
| 顶端 | Ø10.6 光孔，M10×1 金属穿板快接。1/8-27 NPT 选配外置金属转接头。21 × 9 扩散灯窗，Ø8 软管收尾卡槽 |
| 防护与散热 | 4 个 TPU 护角，两侧各 12 道肋，底端及背面各 9 孔。开孔机壳无密封等级 |

### 快速试装

1. 用 [装配 STEP](assembly.step) 叠加 [留位实体](checks/envelopes.step)，先核对手头实物的最大外形、接头和线束。按 [接口契约](MECHANICAL_INTERFACE.json) 对准 [板框 DXF](pcb_layout.dxf)。`REFERENCE_ONLY` 是按键中心，不要钻孔。
2. 在切片软件打开 [打印套件](parts.3mf)。按材料分盘，面盖凹座加局部支撑。0.4 mm 喷嘴，0.2 mm 层高，先试壳柱、键孔和管夹。PLA 仅供冷样，最终壳材需按温升另选。透明屏窗建议用精切 PC。
3. 不接电、不接气，装穿板接头和灯窗，放入绝缘假件，固定隔板上的控制板。由盖内装四键，从外侧安装斜框、屏窗和管夹。背面四颗 ST3×30 对角锁合，再贴软垫。按键、回弹、屏幕视线及软管收纳均需手检。
4. 拟定交互为 `M` 选择单位或模式，`−` 和 `+` 调目标，电源符号键启停。封面数字仅演示读数，实际胎压遵照车辆铭牌。详细装配、余隙、假设及支撑见 [工程报告](REPORT.md)。

### 安全与授权

壳体不得承压。使用额定金属气路、独立泄压和过温保护。只采用合规的安全特低电压隔离电源或带保护的成品电池包，设计限流、熔断、绝缘、防磨及失效断电。勿在车内暴晒、淋雨或遮住格栅。未验证前只做无源试装。此阶段的几何、源码、外观和文档均为独立原创，未使用第三方品牌图形或专有外形。按 [MIT](LICENSE) 开源，保留版权与许可声明。依赖与外购器件遵循各自条款。

## English

### AirGauge Tire · Digital Auto-Shutoff Portable Tire Pressure Gauge & Inflator Controller

结构设计 provides the enclosure, editable solids, fit gauges and mechanical handoff for a future cordless controller. The project draws on use cases in the portable inflator category at Amazon and Walmart. The tilted screen helps when viewed from the handle end, the four large keys accommodate gloves, and a top clip captures the end of a coiled hose. The screen graphics and brass fitting in the cover image illustrate the intended use. Wireless control, pressure measurement and automatic shutoff require separate electronics, firmware and testing.

| Feature | Nominal specification in mm |
|---|---|
| Height × width × depth | 136 × 78 × 46 including guards, ribs, bezel and clip. External fitting and hose excluded |
| Display and keys | 1.54 in square display, 12° tilt, 32.6 × 34.6 aperture, four 23.8 × 16.8 caps with 0.30 clearance per side |
| Upper bay | 78 × 52 × 1.6 PCB with four M2.5-class screw bosses on a 70 × 44 pattern |
| Lower bay | Assumed 66.8 × 58 × 20 flat 3S1P 18650 pack and 60 × 22 × 22 micro compressor rated for 12 V |
| Top end | Ø10.6 clearance hole for an M10×1 metal bulkhead fitting. Use an external rated adapter for 1/8-27 NPT. Diffuser 21 × 9 and hose clip for Ø8 tubing |
| Protection and cooling | Four TPU guards and twelve ribs per side. Two banks of nine vent slots. No ingress or drop rating |

### Fit and use

1. Overlay `assembly.step` and `checks/envelopes.step` at their common origin. Measure the actual pump, insulated pack, hose bends and cable exits before ordering. Import `pcb_layout.dxf` in mm. The crosses on `REFERENCE_ONLY` indicate switch centres. Drill only the four circles on `NPTH`.
2. Open `parts.3mf` and split jobs by material. Start with a 0.4 mm nozzle and 0.2 mm layers. Support the cover pockets locally. Use PLA for a cold fit check, heat-qualified material for service, flexible TPU for pads and keys, and optical PC for the window.
3. With air and power disconnected, fit the bulkhead and lamp, check inert lower-bay dummies, and screw the board to the divider. Insert caps from inside the cover. Fit the angled bezel, window and hose keeper from outside. Tighten four ST3×30 screws from the back in a cross pattern, bond the pads and test key return and hose retention.
4. The proposed interface uses `M` for units or mode, `−` and `+` for target adjustment, and the power symbol for start and stop. The numbers shown are illustrative. Follow the vehicle placard for tyre pressure.

### Safety and licence

Keep all pressure inside rated hardware. Provide independent pressure relief, thermal cutout and fault shutdown. Use an isolated SELV supply or a protected battery pack, current limiting, a correctly rated fuse, insulation and abrasion protection. Keep vents clear and protect from heat and water. Only unpowered dry fitting is supported at this stage. The original mechanical design, source, appearance and documents are released under the [MIT License](LICENSE). Retain the copyright and licence notices. Third-party dependencies and purchased hardware retain their own terms.

## 复现 / Rebuild

已验证 Python 3.11 和 `src/requirements.txt` 所列版本。以下命令在项目根目录运行，目标目录须为新路径。`build.py` 可独立生成几何、接口与复核文件。可选渲染使用 Linux DejaVu Sans Bold，路径在 `studio.py` 中。  
Use Python 3.11 and the versions recorded in `src/requirements.txt`. Run in the project root and supply a new destination. The standalone build creates geometry, checks, DXF and JSON. Optional rendering expects DejaVu Sans Bold at the path in `studio.py`.

```sh
python -I src/build.py rebuilt --params src/params.json
python -I src/studio.py rebuilt hero 2048
python -I src/studio.py rebuilt layers 1920
python -I src/studio.py rebuilt back 1600
```

有 `cad` 工具时，可另生成标准多视图检查页。若修改参数，用新路径重新生成并检查布局。  
The optional host CLI also produces the contact sheet. Recheck placement, clearances and prints after changing any parameter.

```sh
cad run src/model.py --out trial --bed a1 --set slide=0.35
cadpython -I src/verify.py trial
cadpython -I src/interface.py trial
```

<!-- removed broken legacy image ref: renders/layers.png -->

绿色为板框，青色为电池，灰色为微泵预留体。 / Green, teal and grey blocks represent board, battery and pump envelopes.
