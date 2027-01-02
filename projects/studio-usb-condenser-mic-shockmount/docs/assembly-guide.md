# QuadMic USB

**桌面 USB 电容麦克风与四点防震架 · Studio USB-C Condenser Streaming Microphone with Tap-to-Mute & Shockmount**

Creative Guild · Batch 3 · #87 · `hybrid` · `studio-usb-condenser-mic-shockmount` · R1 · MIT

![QuadMic USB assembled](images/thumb.jpg)

## 中文

直播时，敲键盘的振动、够不到的静音键和挡住插头的支架都会打断操作。QuadMic 把静音面放在顶部，把增益轮放在底端，把两个插口留在后下方。香槟色格栅内是黑色开孔棉，四组橙色双绳把麦身悬在深蓝色外环内。四点指四个悬挂区，图中装有一颗 25 mm 侧向拾音头。

本版交付 **结构设计 机械原型与外观设计**。可查看装配、制作结构样件、规划电子模块空间。主板、接插件和触控电极是尺寸模型。USB 音频、增益、静音状态切换及耳机硬件直通需后续电路与固件支持。未做声学测试、认证或实体打样。

### 从哪里开始

- 直接打开 [scene.blend](scene.blend) 可编辑分件和影棚，按 F12 渲染整机。[model.glb](model.glb) 适合网页预览，不含摄影棚。
- 先对照 [拆解图](renders/assembly.png)、[后接口](renders/monitor.png)、[触控面](renders/touch.png) 与 [装配连接表](source/CONNECTIONS.md)。[机械契约](MECHANICAL_INTERFACE.json) 给出坐标、尺寸和配合。[主板 DXF](templates/I06_board_mm.dxf) 仅含板框和四个安装孔。
- [分盘索引](print/index.csv) 把每个零件映射到 `print/parts/` 里的 STL 及 `print/plates/` 里的成组 STL 和 3MF。相同盘号两种格式任选一种。3MF 采用毫米，含独立对象和摆放变换。STL 按毫米导入。两者都需在切片软件中配置材料、支撑与机器。
- [BOM](BOM.csv) 为 25 mm 版本单台散料预算，约 ¥365.60。采购前先用供应商尺寸图校核连接器、螺纹、轴长与板孔。金属加工、透声、粘接及电路选型说明见 [REPORT](REPORT.md)。

### 参数与加工

|项目|名义值|
|---|---|
|裸麦及整机|Ø52 × 168 mm，含旋钮与灯环。展示姿态后仰 12°，整机 145.88 × 136 × 245.17 mm|
|网罩|Ø51.68 × 65，60 列 × 27 行贯穿孔，壁厚 1.22。内衬厚 2.27 mm|
|电子件|100 × 36 × 1.6 mm 立板，四个 Ø2.3 孔，孔距 30 × 92 mm。后部 USB-C、3.5 mm TRS 的中心距 15 mm|
|悬架|四区共八段 Ø3 弹力绳，外环名义 Ø106，内夹环内径 52.8，0.4 mm 衬层含粘胶|
|底座|外径 136，8 mm 厚钢配重约 0.88 kg。5/8″-27 金属母座，带 3/8″-16 BSW 转接套|

**先打试片**。A、B、C、G 盘可用 PETG 试样，建议从 0.4 mm 喷嘴、0.16–0.20 mm 层高、4 道外壁开始。U 形叉已平放，检查轴孔桥接。H 盘小支架优先用韧性树脂。J 盘网罩细筋约 0.6 mm，适合精细树脂或金属加工评估。清除孔内残液，完全后固化。K 盘建议用扩散透明材料。D 为不同软料的形状参考，E 为钢件，F 为装饰与导眼，L 为选装件，R 为成品件、电子件、绳路与表面标识参考。请勿用 R 盘的几何体代替能工作的零件。分盘净距 5 mm，使用大裙边时重新排版。

### 组装和使用

1. **空壳试配。** 对照后孔选可分离的面板接口，先穿线。M06 固定在底板上，轴朝下。将 I07、I17 与四颗 I08 铜柱组为板架，先在壳外锁板，整组从顶端滑入，检查 z29 的两个窗口。再固定面板头及曲面脚，确认绝缘和线束应力释放。装阻尼垫与旋钮，转动时不得磨壳。
2. **声学舱。** 在托板上固定 I13，使用 I16 配 25 mm 头。换用 16 mm 头时改装 V01。V02 可容纳不超过 20 × 12 mm 的小型 MEMS 板。拾音面朝字标，避开声孔布线。套上开孔棉和格栅，端面点胶。电极贴在绝缘顶盘下，确认导光环均匀后再收口。
3. **悬挂。** 固定内衬和麦身后按四区交替穿绳。每段从内环上端出发，穿过一对外导眼，再回到内环下端。模型中单段路径约 101.18 mm，含两端各 9 mm。真实裁长需按负载、材料伸长率和锚固试验决定。用兼容底涂和胶固化，先以等重假件测试滑移及断绳保护。
4. **底座。** 贴底垫，叠放钢件和上盖。用金属法兰套和低头螺柱夹紧支座及叉架。将摩擦垫置于外环平面与叉臂之间，两侧 M5 旋钮对称锁紧。换悬臂时托住机身，拆下台座螺柱、盘和配重，保留支座，按悬臂牙型装卸变径套。先验牙和承重，再加防坠绳。
5. **通电前。** 使用合规隔离的 5 V 安全特低电压 USB 电源，配置限流、ESD 防护和绝缘片。不得接入市电、48 V 幻象电源或高压 PD 档。耳机从最低音量开始。电路实现后让字标朝向说话人，线缆留软弯防止跨接减震环。按顶盖静音后应在录音端复核，不能仅凭灯色判断隐私状态。

## English

A streamer's desk couples keystrokes into the stand. QuadMic separates the barrel from the fork with four pairs of orange elastic cords. A shallow dish locates the mute control by touch, a fluted drum adjusts gain, and two low rear openings keep cables away from the front controls. The default assembly uses one side-address 25 mm capsule. The four stations describe the suspension.

**结构设计 is a mechanical prototype.** The editable assembly, print geometry and board outline support fit checks. The board, ports and touch stack represent integration volumes. A functioning USB audio device, direct monitor, gain control, mute logic and status display require further electrical and firmware work. No physical or acoustic qualification has been performed.

|Feature|Specification in mm unless noted|
|---|---|
|Barrel and desk assembly|Ø52 × 168 including the dial and diffuser. At 12° tilt the assembly measures 145.88 × 136 × 245.17.|
|Grille and head|1,620 through cells in a 65 high sleeve, 2.27 radial foam lining. Choose a 25 mm electret, the 16 mm insert or a MEMS daughterboard up to 20 × 12.|
|Controller|100 × 36 × 1.6 upright PCB, four M2 supports on a 30 × 92 pattern, Ø2.3 holes. Rear USB-C and 3.5 mm TRS centres are 15 apart.|
|Mount|Eight nominal Ø3 cords, Ø106 outer halo, M5 tilt locks, Ø136 foot with approximately 0.88 kg steel ballast. Metal 5/8-27 socket with a 3/8-16 BSW reducer.|

### Build and use

1. See [plate map](print/index.csv) and [interface contract](MECHANICAL_INTERFACE.json). Import either grouped STL in mm or metric 3MF, keep the scale at 100% and select your printer settings. Use A/B/C/G for structural trials, H for the inner carrier, J for the fine grille and K for the diffuser. D/E/F mix material-specific blanks and trims. L contains options. R holds reference envelopes, purchased parts and artwork. Start with fit coupons. Allow extra space for brims. The narrow grille webs favour fine resin or specialist metalwork.
2. Fit the gain encoder, preassemble the board on its four spacers, lower the carrier into the barrel, then install detachable panel noses and secure the curved feet. Insulate metalwork. Fit the damping washer and dial. Mount one capsule option facing the wordmark. Route wires clear of sound ports. Fit the foam, grille, electrode, diffuser and insulated dish.
3. Bond the sleeve into the collar. Lace opposite stations in pairs. Each cord runs through the outer guide pair and returns to the same inner bore. The installed path is about 101.18 mm including 9 mm at each end. Establish cut length and preload with a weighted dummy. Proof-test the anchors and fit a safety tether before suspension.
4. Clamp the steel disc, top cover, pedestal and fork with metal hardware. Fit friction pads and both M5 knobs. For boom mounting, support the mic, remove the desk stud and weighted disc, retain the socket and pedestal, and select the matching reducer. Gauge the actual thread before loading.
5. Use an isolated, current-limited 5 V USB supply with ESD protection. Keep mains, 48 V phantom power and higher PD voltages away. After electronics integration, face the wordmark toward the speaker, leave a slack cable loop, start with low headphone volume and verify mute at the recording endpoint.

### Rebuild / 独立重建

将 `source/` 和 `MECHANICAL_INTERFACE.json` 复制到一个新目录的 `output/` 下。在新目录运行以下命令，防止改写已有作品。使用 Blender 5.3 自带 Python，无需联网或安装依赖。第一条命令从空场景开始，检查点写到 `work/`。最后一条把 `A` 换为 `B`、`C`、`D` 可分别输出后视、顶盖及拆解图。

Copy `source/` and `MECHANICAL_INTERFACE.json` into `output/` under a fresh working directory. Run there with Blender 5.3 on your path. Rebuilding writes new product files and checkpoints. Substitute B, C or D for A to render the rear detail, touch crown or disassembly. The original distribution includes additional inspection records and the review sheet.

```sh
blender -b --factory-startup --python-exit-code 1 -P output/source/quadmic.py -- --deliver
blender -b output/scene.blend --python-exit-code 1 -P output/source/measure.py
blender -b --factory-startup --python-exit-code 1 -P output/source/verify.py
blender -b output/scene.blend --python-exit-code 1 -P output/source/render.py -- A
```

### 原创与许可 / License

设计灵感来自大众零售市场常见的直播音频使用场景。外形、结构、标识图形、脚本和文档独立制作。未采用第三方品牌标志、商品网格或专有外观素材。依据 [MIT License](LICENSE) 发布，允许修改、分发和商用，请保留版权与许可声明。采购件自身的知识产权归各权利人所有。

The use cases came from consumer streaming audio. All supplied geometry, graphics, scripts and documentation were authored independently. No third-party product meshes or brand artwork are included. Use, modify and redistribute these files under the [MIT License](LICENSE), retaining its copyright and permission notice. Third-party components remain subject to their respective rights.

Copyright (c) 2026 Creative Guild Contributors
