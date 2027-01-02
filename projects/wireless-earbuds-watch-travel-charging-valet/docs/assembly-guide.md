# EarPod Valet · 口袋折叠三合一差旅无线充电立架

**Pocket Fold-Flat 3-in-1 Phone, Watch & Earbuds Travel Charging Stand**  
Creative Guild · Batch 3 · #100 · `3d-print` · MIT  
`wireless-earbuds-watch-travel-charging-valet`

![EarPod Valet with the travel drawer pulled out](images/thumb.jpg)

[中文工程报告](REPORT.md) · [FDM 3MF](parts.3mf) · [三轴连印 / Linked 3MF](print-in-place/linked.3mf) · [Open GLB](assembly.glb) · [Folded GLB](folded.glb) · [BOM](BOM.csv) · [MIT](LICENSE)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/sheet-folded.png" alt="多视角与结构工程表（Sheet Folded）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet Folded）</sub> | <img src="images/sheet-linked.png" alt="多视角与结构工程表（Sheet Linked）" width="420" /><br/><code>Step 02</code> <sub>多视角与结构工程表（Sheet Linked）</sub> |
| <img src="images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 03</code> <sub>多视角与结构工程表（Sheet）</sub> |   |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

出差时，床头最难找的是放下三块充电盘、线材和小转接头的地方。这个设计从热销折叠充电站的使用场景出发，让手机板、后撑和底座形成三角形。橙色表托从后撑中翻出，耳机盒从背后滑入，四格抽屉从右侧拉出。前面五条圆头长孔兼作退盘口。无第三方 CAD 或品牌装饰。

**这是供自备成品充电盘使用的开源机械架。** 磁力、充电协议和电源保护由所配产品提供。项目已完成 CAD 检查，尚未实物打印、带电或做寿命试验。下表单位为 mm。

|项目|规格与适配边界|
|---|---|
|收纳 / 展开|空架长×宽×高 96 × 72 × 22 / 110.99 × 72 × 103.42。前板 65°，后撑 55.18°，表托水平。顶部须穿可拔锁销。|
|手机|盘径 56、座孔 56.6、深 4.6。右侧出线。适配有足够吸力的 MagSafe 兼容盘。横屏占位 160 × 78 × 9。StandBy 取决于手机和系统设置。|
|表 / 耳机|表盘径 28、座孔 28.6、深 4.05。耳机盘径 40、座孔 40.6、深 4.25。两者向后出线。耳机盒示例 61 × 45 × 22，需有无线接收功能。|
|随身小物|抽屉已校核 24 × 18 × 4.8 的超薄 USB-C 转接头、两张 15 × 11 × 1 的 microSD 和 30 × 5.5 × 1.2 的细柄 SIM 针。底面环槽仅收短段余线。|

**先量盘体、出线护套和手机壳，再打印。** 示例工作盘厚度分别为 5.5 / 6 / 5.5，会高出座面。要得到 22 mm 的收合厚度，默认先拆下盘、线和锁销。另有 4.6 / 4.0 / 4.2 厚的无引线薄盘包络通过闭合检查，未确认市售件及其折线能满足这个条件。

### 制作与使用

1. 普通 FDM 使用 `parts.3mf` 单盘七件。建议 PETG、0.4 喷嘴、0.16–0.20 层高、4 道外墙、25–35% 填充，轴耳加密。底部绕线槽、圆轴耳按需加局部易拆支撑，禁在抽屉通道内留下支撑。先测 Ø2.55 孔与 Ø1.75 轴。独立 STL 已按打印方向放平。
2. 将 `bridge` 薄胶粘在底座前部开口的三边台阶上，半圆缺口朝右。胶固化后从右插入 `drawer`。将 `halo` 背法兰从手机板背面嵌入，对齐右侧线口，仅在法兰定位面薄粘。不要粘住抽屉或盘体。
3. 用 43.8 长的非金属轴穿前板与底座。另用两根 70.8 轴分别穿表托和后撑、后撑和底座，固定前轴于底座外耳、另两轴于后撑外耳，保持中间件自由。余下一根 70.8 轴留作可退锁销。锁销外端用可剥止滑胶防窜，试推确认不会自行滑出。
4. 需要三轴一体打印时改用 `print-in-place/linked.3mf`，适合能释放 0.40 间隙的 PA12 粉末床工艺。保留 `chassis` 四个活动壳体的相对位置，清粉确认三轴转动后再装盖、盘座、抽屉及锁销。先向工厂确认最小轴、清粉和间隙能力。此版本无需三根固定轴。

<!-- removed broken legacy image ref: renders/opening.png -->

5. 扶稳底座，前板向外翻到约 125°，抬后撑至约 55°，从中间将表托翻至横梁托住，再把前板收回 65°，对准上部四个轴耳穿锁销。按反顺序收合。**不可在锁销未退时压平**。抽屉可完全抽出，携行时用束带压住抽屉口并收好锁销。
6. 断电装盘，出线避开所有转轴，按盘厂说明固定盘背和线尾。盒子从后方在两臂间滑入，朝外一端抬约 5°，越过后轴再放平。手表带打开，手机横向居中，托住手机先验证磁力。图中的设备均为尺寸示意。

<!-- removed broken legacy image ref: renders/fit.png -->

**安全**　选用完整绝缘、具过温与限流保护的合规安全特低电压 USB 成品及支持异物保护的发射器。核对三口同时使用时的供电协议。禁止接入裸线圈、裸板或在支架内接市电。通电前把余线放开，清走卡针、转接头等金属物，勿遮孔。发现异响、滑移、反复断充、发热异常或塑料软化应立即断电。未完成实测前不要无人值守或整夜充电。磁体和小件远离儿童及受影响的医疗器械。

## English

The starting point was a crowded hotel nightstand. A folding triangular frame holds the phone at **65°**, a rear shelf swings out for a watch and the case slides under the brace. A removable four-cell drawer keeps the small travel items together. A shallow annular recess takes a short length of slack underneath.

This open mechanical stand accepts separately supplied, fully enclosed charging pucks. The phone puck provides all magnetic retention. The design has passed digital geometry checks. Printing, magnetic holding force, electrical compatibility, simultaneous charging, heat and long-term wear still require physical tests.

|Feature|Nominal dimensions in mm|
|---|---|
|Bare stand, length × width × height|96 × 72 × 22 packed, 110.99 × 72 × 103.42 open. Rear brace 55.18°. Removable top locking pin.|
|Phone / watch / earbuds|Puck diameters 56 / 28 / 40. Seat diameters 56.6 / 28.6 / 40.6. Depths 4.6 / 4.05 / 4.25. Cable openings 4.8 wide.|
|Device fit examples|Landscape phone 160 × 78 × 9, watch body 38 × 44 × 11 without strap, wireless case 61 × 45 × 22. StandBy depends on the phone, charging state and settings.|
|Drawer test pieces|One thin 24 × 18 × 4.8 USB-C adapter, two 15 × 11 × 1 microSD cards and one narrow 30 × 5.5 × 1.2 SIM tool.|

Measure the pucks and moulded strain reliefs before ordering prints. The operating examples are 5.5 / 6 / 5.5 thick. **Remove these pucks, leads and the top pin for the stated packed size.** A separate closed-state test used cable-free 4.6 / 4.0 / 4.2 thick gauges. Availability of modules that thin and cable clearance while folding remain unverified.

### Build and operate

1. For FDM use the seven objects in `parts.3mf`. Start with PETG, a 0.4 mm nozzle, 0.16–0.20 mm layers, four walls and 25–35% infill. Reinforce the knuckles. Check bridges over the underside cable recess and add removable local support around curved ears as needed. Trial-fit a 1.75 mm nonmetallic axle in a 2.55 mm bore.
2. Bond the bridge to the three ledges above the drawer, with the thumb notch on the right. Insert the drawer after curing. Fit the phone insert from behind, align the right-hand exits and bond just its flange. Keep glue out of the moving joints.
3. Fit a 43.8 mm axle at the front and two 70.8 mm axles at the rear and watch pivots. Retain the front axle in the outer base ears and the other two in the outer brace rails. Keep the centre sections free. Use a fourth 70.8 mm removable rod as the top lock. Retain its ends with removable non-slip compound and test for drift.
4. For the linked alternative, send `print-in-place/linked.3mf` to a PA12 powder-bed service able to release 0.40 mm gaps. Keep the four interlocked shells of `chassis` together. Confirm axle size, powder removal and free motion before fitting the three loose parts and removable top lock. This option replaces all three permanent rods.
5. Follow the four views above. Hold down the base, open the front to 125°, lift the rear frame to about 55°, swing the shelf onto the crossbar, return the face to 65° and pass the lock through all four top ears. Reverse to pack. Remove the lock before applying any closing force. Strap the removable drawer shut for travel.
6. Fit pucks unpowered, with the phone lead to the right and the others to the rear. Secure them per the supplier's instructions. Keep wires away from pivots. Feed the case in from behind with the trailing edge about 5° higher, then level and lower it. Open the watch strap. Centre the phone horizontally and support it during the first retention test.

**Safety** — Use isolated, current-limited SELV USB supplies and complete compatible pucks with thermal and foreign-object protection. Verify the simultaneous port ratings. Keep mains, exposed boards and coils out of the stand. Unwind the cable and remove metal tools before charging. Keep vents clear. Disconnect if retention fails, charging cycles repeatedly, parts soften or the unit gets unusually hot. Avoid unattended or overnight testing. Keep small parts and magnets away from children and sensitive medical devices.

## 复现 / Rebuild

Python 3.11 · tested packages in `src/requirements.txt`. Edit `PARAMS` in `src/model.py`. The JSON is a record of the settings. The fixture sizes are independent in `verify.py` and `limits.py`. Update them when changing hardware. Run these commands from the project root in an environment with the listed dependencies.

```sh
python src/pack.py dist
python src/verify.py dist/validation
python src/limits.py dist/validation/limits.json
python src/sweep.py 0.5
python src/studio.py dist
python src/sequence.py dist
```

`pack.py` builds both configurations, reads back the exports and checks plate spacing. `sweep.py` writes `sweep.json` in the current directory. The CAD host can also run `cad run src/model.py --set folded=True --out build`. `pack.py` adds the hardware references, nested print layout and linked assembly. Mesh tessellation can vary slightly between exporters.

## 原创与许可 / Original work and licence

仅借鉴沃尔玛、亚马逊热销差旅充电品类的使用痛点。本项目所含几何、机构、代码、视觉和文档均为 100% 独立原创设计，按 [MIT](LICENSE) 发布。未复制第三方标志、专有外观、图纸或电路。外购模块由其制造商负责，相关商标仅说明兼容性，无合作或认证背书。

The project draws only on the travel-charging use case. All supplied geometry, mechanisms, code, visuals and documentation are original work released under the [MIT License](LICENSE). No third-party branding, proprietary housing, circuitry or drawings are included. External hardware and its certifications remain the manufacturer's responsibility. Product names describe compatibility only. No endorsement is implied.

Copyright © 2026 Creative Guild Contributors
