# MailGuard · 自托管智能信箱与快递传感枢纽

**MailGuard: Self-Hosted Smart Mailbox Sensor & Parcel Alert Hub**  
Creative Guild · Batch 2 · #64 · Phase 1 · `selfhosted-smart-mailbox-package-guard` · `online-service` · MIT

![MailGuard sensor and raised desk flag](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

![多视角与结构工程表（Sheet）](images/sheet.png)

*多视角与结构工程表（Sheet）*
<!-- ASSEMBLY_VISUALS_END -->

## 中文

灵感来自免订阅投递提醒器的使用场景。把传感盒吸在钢制信箱内，桌上则保留一面能从远处看见的小红旗。旗帜提供持续可见的状态，前门的琥珀色投信口兼作灯窗。两机共用原创的信封刻纹。

本阶段提供**机械原型**。自动升旗、亮灯、按键清除是为后续控制板与自托管服务预留的交互。仓库不含已布线的 PCB、固件、服务器或防护等级证书。产品图展示可选填漆、标准五金与灯亮效果。

|部位|默认尺寸，毫米|安装要点|
|---|---|---|
|室外盒|72 × 48 × 24，磁座间距 44 × 24|4 枚 Ø10 × 3 磁铁背胶固封，适合可吸磁钢板|
|盒盖|外裙下探 1.6，密封槽 1.55 × 0.95|Ø1.2 硅胶圈，中心线长约 210，独立密封四颗盖钉|
|室外板及供电|60 × 38 × 1.0，孔距 55.2 × 33.2|两节裸 AA 串联，元件朝下，电池正上方仅 1.15 净高|
|感应窗|23 × 11 × 1.5，R4.8|选透 940 nm 光学片，薄型 VL53L0X 子板或干簧管|
|室内坞|固定机身 64 × 64 × 38，立旗 69 × 64 × 59|右侧另留螺钉和转动空间，后方留 USB 线空间|
|室内板|48 × 48 × 1.6，孔距 42 × 42|后口 15 × 8，插座需伸至 Y=31 或用短接线支承|
|翻旗与复位|舵机本体按 XYZ 19 × 20 × 9 校核，键顶 Ø10|核轴位、舵盘、安装耳和线束，默认不适配标准 SG90|

### 打样、装配与使用

1. 用 [接口数据](MECHANICAL_INTERFACE.json) 和 [参考装配](validation/fit_reference.step) 核对器件，尤其是板厚、舵机轴距与电池弹片。两份板形 DXF 只有外形和 Ø2.4 非金属化安装孔。`window_pattern` 仅作试配，下料见 `patterns/window.dxf`。普通打印塑料不能代替光学片。
2. 载入 `field.3mf` 或 `dock.3mf`，按材料分盘。0.4 喷嘴，0.16–0.20 层高，至少 4 道壁，密封区局部实心。外盒可用耐候 ASA 与适用的封闭打印机，A1 开放机优先用 PETG 做试件，室内用 PLA/PETG。给磁座、窗顶和拱壳内悬空结构局部支撑。去毛刺并干装。
3. 胶封磁铁和窗片，装遮光隔断或干簧管。固定四片电池触点，检查串联极性与绝缘，试装双 AA，主板元件朝下。将闭环硅胶圈置于盖内槽中，四钉对角渐紧，另封钉头。先用纸巾替代电子件做空盒防溅检查，再装电池。磁吸和开门冲击需在目标箱体上实测。
4. 室内板锁到底座。键帽从外穿入，止退圈从内套上，仅粘杆，验证开关回弹。在右导轨垫片定位并固定舵机，接好灯板和短接 USB-C。将灯窗和前面板粘合到拱壳，底部四钉锁合。舵盘先校零再装旗，确认向后平放，通电从小角度逐步扩大行程。
5. 目标逻辑为收到事件后立旗并亮灯，短按顶部键放旗并清灯。验证实际有效距离、舵机堵转电流和金属箱内的无线信号。IP54 为设计目标，需在整机上完成防尘与溅水测试。勿让儿童接触磁铁，远离植入式医疗设备。仅支持双 AA，不得强装 18650。

详见 [工程报告](REPORT.md)、[用料估算](BOM.csv)、[背面](renders/rear.png)、[开盖](renders/inside.png) 和 [盖内](renders/covers.png)。

## English

Inspired by subscription-free parcel alerts, MailGuard combines a small magnetic sensing unit with a physical desktop reminder. A red flag stays visible across the room. The amber mail slot doubles as a light diffuser. Both enclosures carry an original engraved envelope motif.

**Phase 1 covers the mechanical prototype.** The event, indicator and reset sequence is an integration target for a future local controller. Routed electronics, firmware, hosting software and ingress certification are outside this release. Rendered fasteners, enamel and illumination illustrate the intended finish.

|Interface|Nominal dimensions in mm|Integration detail|
|---|---|---|
|Sensor|72 × 48 × 24, four Ø10 × 3 magnets|Bond magnets on 44 × 24 centres to mount on ferromagnetic steel|
|Seal|1.6 skirt, 1.55 wide × 0.95 deep gland|Ø1.2 silicone loop, approx. 210 centreline length, seal screw heads separately|
|Sensor PCB|60 × 38 × 1, 55.2 × 33.2 hole pitch|Components face down, only 1.15 clearance above bare AA cells|
|Window|23 × 11 × 1.5, R4.8|940 nm transmitting sheet for a slim VL53L0X carrier or use a reed switch|
|Dock|64 × 64 × 38 body, 69 × 64 × 59 with raised flag|Allow extra room for screws, flag motion and rear cable|
|Dock PCB|48 × 48 × 1.6, 42 × 42 hole pitch|15 × 8 rear opening, use a supported extension to Y=31|
|Actuator|19 × 20 × 9 XYZ servo body limit, Ø10 key|Check shaft offset, mounting tabs, horn and cable before buying|

### Fabrication and operation

1. Check purchased hardware against [the interface](MECHANICAL_INTERFACE.json) and [fixture STEP](validation/fit_reference.step). The PCB DXFs define outlines and Ø2.4 mounting holes only. Cut a real optical pane from `patterns/window.dxf`. The STL named `window_pattern` is a fit gauge.
2. Split the plate by material. Start with a 0.4 nozzle, 0.16–0.20 layers, four perimeters and solid sealing lands. Use weather-resistant ASA on a suitable enclosed printer or PETG for trial parts. Use PLA/PETG indoors. Support pocket roofs, window and internal hood overhangs as required. Deburr and dry-fit.
3. Bond the magnets, pane and optical separator. Fit contacts and two opposite-facing AA cells wired in series. Fit the board face down. Seat the silicone loop in the lid, tighten four screws diagonally and seal their heads. Test the empty enclosure with dry paper before installing live electronics. Verify retention on the actual mailbox. Keep magnets away from children and implanted medical devices. The enclosure accepts two AA cells only.
4. Screw the dock PCB to its base. Insert the key from above and bond the keeper to the stem from below. Check spring return. Shim and secure the servo, support the USB-C extension and wire the LED carrier. Bond the diffuser and door, then fit the four underside screws. Set the horn datum, attach the flag and approach the two endpoints in small steps.
5. Intended behavior is to raise the flag and latch the light on delivery, then lower toward the rear and clear the light on a keypress. Test the optical response, peak servo current and radio range inside the steel box. IP54 remains a design target pending dust and splash tests on the complete assembly.

## 复现 / Reproduction

Python 3.11 · tested package versions in `src/requirements.txt`. Run from this release directory with those libraries available. Use a fresh destination. The portable build recreates the meshes, CAD, plates, DXFs and fixture tests. Rendering is optional.

```sh
python -B src/rebuild.py build src/params.json
python -B src/studio.py build hero 2496
python -B src/studio.py build rear 2496
python -B src/studio.py build inside 2496
python -B src/studio.py build covers 2496
```

可选的 Opus CAD 环境命令如下。`cad run` 会生成剖面检查图，默认版再用 `verify.py` 重排热床。若修改尺寸，需同步改占位、验收阈值与渲染中五金坐标，再重做验证。修改版构建默认只输出单件 STEP/STL、GLB 和 DXF。  
Optional Opus CAD route for the contact sheet and wall/overhang checks. The verifier repacks the default plates. After a parameter change, adapt the fixtures, validation limits and illustrative hardware positions before revalidation. A modified portable build emits individual STEP/STL files, GLB and DXFs only.

```sh
cad run src/model.py --out checked --bed a1
cadpython -B src/verify.py checked
cad run src/model.py --set magnet_d=10.5 --out trial --bed a1
```

## 开源 / License

Copyright © 2026 Creative Guild Contributors. [MIT](LICENSE). 本项目仅借鉴海外众筹的品类方向和交互理念。所交付的几何、外观、源码与文档均为独立原创，未使用第三方 Logo、商标图案或专有设计。第三方型号仅说明器件兼容目标。再分发请保留许可与版权声明。  
The geometry, appearance, code and documentation were created independently. Product categories and interaction ideas were the only inspiration. Component identifiers describe compatibility. Retain the MIT license and copyright notice when redistributing.