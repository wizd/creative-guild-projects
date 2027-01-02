# PipoCube · 无线姿态感应音乐魔方控制器

**Wireless IMU Gesture & Motion MIDI/OSC Controller**  
Creative Guild · Batch 2 · #59 · `wireless-midi-gesture-cube` · `hybrid` · Phase 1 · MIT

![PipoCube · 机械设计渲染 / enclosure render](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

![多视角与结构工程表（Sheet）](images/sheet.png)

*多视角与结构工程表（Sheet）*
<!-- ASSEMBLY_VISUALS_END -->

## 中文

PipoCube 的出发点是让表演者在手腕、乐器与支架之间切换同一个小型动作控制器。Crowd Supply 上的无线姿态音乐设备提供了品类灵感。本项目独立设计了圆角八边形、分段握槽、七道波形触纹和自绘字标。橙色软帽将压力集中到中央传感器，半透环夹在两片硬壳之间，前侧接口和按键都低于外轮廓。

本次发布覆盖**机械外壳及电子接口约束**。可下载打印、装入占位件核对接口，并据此设计 PCB。无线、IMU、充电、MIDI/OSC 和固件仍待电子阶段实现。主图中的光效与字槽填色为外观示意。实物耐摔、固定强度和光学均匀度尚待测试。

|接口|规格，单位 mm|
|---|---|
|外壳与压感|54 × 54 × 24，含 35 × 35 TPU 软帽，适配头部外径 Ø18 FSR|
|腰环与绑带|半透 PETG 高 2，左右直通孔各 2.3 × 22.4，20 宽单层薄带|
|支架|内装 1/4″-20 UNC 薄螺母，对边 11.11，厚 ≤4，安装螺杆从底面伸入 ≤5|
|PCB|42 × 42 × 1.6，四孔 Ø2.4，中心距 36 × 36，板底 Z12.9|
|电池|1S 约 500 mAh，带保护板成品 ≤30 × 35 × 5，上方名义余量 0.7|
|前面板|USB-C 开口 13.2 × 5.8，母座前端内退 5.6，按键面内退 0.7|

### 打印、装配与使用

1. 下载 `plates/rigid.3mf`、`plates/lens.3mf`、`plates/soft.3mf` 分材料切片。`parts.3mf` 是全套排版。使用 0.4 mm 喷嘴、0.16–0.20 mm 层高，保留导出方向。优先试印按键、绑带槽和自攻孔，支撑位置见 [报告](REPORT.md)。
2. 从下壳内放入薄螺母，用短螺杆试配。取出螺杆，在两条托轨和螺母座环面粘隔板，待胶固定后装电池。先用绝缘假件试装，勿挤压电芯。
3. 套导光环，装 PCB，四颗 M2×6 固板。将开关帽从上盖内侧推入。贴 FSR，柔性尾朝后穿入槽内，接至板上。仅在触发帽外围贴胶，避开尾线、中央压头和环形挠曲区。
4. 沿 Z 方向合盖，由底部对角轻锁四颗 M2×14。用细头 USB-C 线试插，检查按键回弹、软帽静置零点和按压响应。未配电子板时仅检验机械行程。
5. 用单层带穿过两孔并在底部走带，绕手腕或带保护垫的乐器固定。上支架时让开中心孔，用垫片限制螺杆伸入量。切勿将其作为悬吊或人身防护件。

[机械接口](MECHANICAL_INTERFACE.json) · [物料估算](BOM.csv) · [整机 STEP](assembly.step) · [含电子占位体的参考 STEP](checks/fit_reference.step) · [网页装配预览](assembly.glb) · [多视图](renders/sheet.png)

## English

PipoCube is a palm-sized enclosure for a motion controller that can move from a wrist to an instrument or stand. Wireless performance controllers on Crowd Supply inspired the product category. The octagonal housing, interrupted corner grips, seven tactile grooves and custom lettering were designed independently. A flexible pad concentrates force over a central FSR. The two shells capture a continuous diffuser and protect a recessed front key and USB-C opening.

**Phase 1 delivers the mechanical design and interface constraints.** The radio, IMU, charging circuit, PCB design, MIDI/OSC implementation and firmware are future work. The cover illustrates an illuminated lens and optional paint-filled lettering. Drop resistance, mount strength and light uniformity require physical testing.

|Interface|Nominal dimensions in mm|
|---|---|
|Housing and trigger|54 × 54 × 24 including a 35 × 35 TPU pad, Ø18 FSR head|
|Lens and strap|2 high translucent PETG ring, two 2.3 × 22.4 slots for 20 wide single-layer webbing|
|Mount|1/4″-20 UNC jam nut, 11.11 across flats, ≤4 thick. Limit stud projection to 5 from the base.|
|PCB|42 × 42 × 1.6, four Ø2.4 holes on a 36 × 36 square, underside at Z12.9|
|Cell|Protected 1S pack around 500 mAh, maximum 30 × 35 × 5 including protection, nominal gap above 0.7|
|Front|13.2 × 5.8 USB-C opening, receptacle set back 5.6, button face recessed 0.7|

### Print, assemble and use

1. Slice the separate rigid, lens and soft plates in `plates/`. The combined layout is `parts.3mf`. Start with a 0.4 mm nozzle and 0.16–0.20 mm layers. Keep the supplied orientations. Test bridge quality over the sensor recess, support the port locally as needed and add a brim around the small key.
2. Seat the thin hex nut from inside the tray. Test a short stud and remove it. Bond the shield to both rails and the socket rim. Dry-fit a dummy pack before attaching a protected cell. Never compress the pouch.
3. Fit the halo, then secure the board with four M2×6 plastic screws. Insert the button from inside the lid. Seat the FSR and route its flexible tail toward +Y through the slot. Bond only the outer pad perimeter, leaving the tail and flexible annulus free.
4. Lower the lid vertically and snug four M2×14 screws diagonally from below. Check plug clearance, switch return and zero-load pressure before use. Electrical testing requires a separate working PCB.
5. Thread thin webbing through the slots and under the base for wrist or instrument use. Protect instrument finishes. Clear the central bore for stand mounting and shim the stud to length. Do not suspend loads or rely on this part for personal safety.

### Rebuild · 源码复建

CPython 3.11 · [tested package versions / 已测依赖](src/requirements.txt). Run from the release folder with the dependencies available. Choose a new output folder each time. 从交付根目录运行，目标目录须为空。`model.py` 中的 `PARAMS` 为默认值，`src/params.json` 留存本版参数快照。

```sh
python -I src/rebuild.py build
python -I src/studio.py build 2048
python -I src/rebuild.py variant grip_cut=0.35
```

`rebuild.py` generates STEP, STL, GLB, 3MF and fit checks. `studio.py` generates the cover. In an Opus CAD environment, the following also produces the section sheet and print warnings. 若已配置 Opus CAD，可按以下顺序重建工程视图和打印检查，再重排热床。

```sh
cad run src/model.py --out cadbuild --bed a1
cadpython -I src/pack.py cadbuild
cadpython -I src/verify.py cadbuild
```

After changing mating parts, update the reference solids in `src/verify.py` and the interface JSON. 变更配合件时同步修订验证占位体与接口文件，重新核对装配。

### License · 许可

Copyright © 2026 Creative Guild Contributors. Original Phase 1 geometry, code, artwork and documentation are released under the [MIT License](LICENSE). Retain the notice when redistributing. This independent project has no affiliation with third-party brands. 本阶段几何、代码、外观及文档独立原创，以 MIT 许可发布，再分发请保留许可及版权声明。未使用第三方产品图纸、商标或标志作为模型素材。