# FindTag BLE · #65　装配评审指南 / Assembly review guide

**状态　HOLD · 仅限设计评审和分项试验。** 原壳无法容纳指定电池、主板和蜂鸣器的叠层。请先做空板试配与独立台架验证。未经结构修订和实测放行，禁止带电池强行扣壳或交付使用。

**Status — HOLD for design review and separate bench trials.** The current shell cannot house the specified cell, PCB and buzzer stack. Trial-fit a bare board and test the populated board separately. Do not force the enclosure over a cell or release the product until a revised design has passed physical checks.

项目 / Project `open-ble-item-tracker-tag` · `f3d6986e` · mm · [五页图集 / Five plates](Assembly_Plates.pdf) · [引脚核对 / Pin inspection](PIN_CHECK.csv) · [停检记录 / Hold points](QC_RECORD.csv)

## 00　分件与准备 / Parts and preparation

| 图号 ID | 零件 Part | 基准 Reference |
|---|---|---|
| 01 | 底壳 / Lower shell | Ø38.60，止口 / bore Ø34.40，双销 / pins Ø1.44 |
| 02 | 纽扣电池 / Coin cell | 一粒 / one CR2032, 3 V, Ø20 × 3.20 |
| 03 | 圆形主板 / PCB assembly | Ø34 × 1.00 FR-4，含背面 BT1 / rear holder |
| 04 | 压电蜂鸣器 / Piezo buzzer | BZ1 MLT-8530, 8.50 × 8.50 × 3.00，焊装 / SMT |
| 05 | 防尘圈 / Dust seal | 可选设计示意，非原 BOM / optional concept, absent from original BOM |
| 06 | 中心键帽 / Central cap | Ø11，橙色，硅胶外观示意 / orange, silicone appearance only |
| 07 | 上壳与挂耳 / Lid and eyelet | 四处卡块、六处声位凸台 / four clip blocks, six acoustic bosses |
| 08 | 钥匙环 / Split ring | Ø22，304 不锈钢 / stainless steel |

**H0**　记录样件编号、板号、壳体版本和固件版本。准备防静电垫、卡尺、深度尺、绝缘镊子、万用表、限流电源和 1.27 mm 五针弹簧夹具。清除支撑、毛刺和导电碎屑，检查壳体无裂痕，确认 PCB 贴装方向。每道门禁必须记录实测值、操作者和日期。未通过时隔离样件。

**H0**　Log the unit, PCB, shell and firmware revisions. Prepare an ESD mat, calipers, depth gauge, insulated tweezers, multimeter, current-limited supply and a five-pin 1.27 mm pogo fixture. Remove supports, burrs and conductive debris. Inspect for cracks and verify placement orientation. Record actual results, operator and date for each gate. Quarantine failures.

**电池安全**　CR2032 为一次电池。禁止充电、短路、挤压、加热或直接焊接。远离儿童，废电池绝缘后回收。如有吞咽或塞入身体的可能，立即就医，勿等症状出现。卡扣壳的防儿童开启能力未验证。

**Coin cell safety**　Never recharge, short, crush, heat or solder directly to a CR2032. Keep cells away from children. Insulate spent cells for recycling. Seek emergency medical care immediately for suspected ingestion or insertion, even without symptoms. Child resistance of this enclosure is unverified.

## 01　空板定位与台架通电 / Registration and bench power

1. **先试空板。** 令天线弧区朝向挂耳，元件正面朝上。将两个 Ø1.60 非金属化孔对准 X = ±14.60 的销，保持水平下落。名义孔距 29.20，单边间隙 0.08。若需压入或板翘起，取出复测。完成后取出空板。

   **Trial-fit a bare board first.** Face the antenna arc toward the eyelet and the component side up. Lower both Ø1.60 NPTH holes over the pins at X = ±14.60. Nominal pitch is 29.20 and radial clearance is 0.08. Remove and measure if the board bows or needs pressure. Lift out the bare board after this check.

2. **无电池贴装。** 核对器件原厂资料、贴装图与焊盘。BZ1 位于正面 (+8.00, −6.20)，1 脚 VDD，2 脚 BUZZ_DRV。保持出音口向上且无胶。确认 BT1 在背面 (0, −3.50)，弹片不触碰中心盘。图中蜂鸣器悬起仅示焊位，不能作为散件夹入壳内。

   **Populate without a cell.** Check vendor drawings, placement data and pads. BZ1 is at (+8.00, −6.20) on the front, with pad 1 on VDD and pad 2 on BUZZ_DRV. Keep its outlet facing up and free of adhesive. Confirm rear BT1 at (0, −3.50) and isolate the clip from the centre pad. The lifted buzzer marks its solder position. Never trap a loose buzzer in the case.

3. **核线再烧录。** 断电确认电源无短路，按 `PIN_CHECK.csv` 核线。板背如图 01 所示，J1 在下，1 至 5 自左向右依次为 VDD、SWDIO、SWCLK、NRESET、GND。先共地，再确认调试器参考电压与单一供电源。禁止多个电源并联反灌。上游 HAL 尚需真机适配，须使用经过目标硬件验证的固件。烧录后读回核对，断开外部供电与夹具。

   **Check nets before programming.** With power off, check for supply shorts and follow `PIN_CHECK.csv`. In the rear view on plate 01 with J1 at the bottom, pads 1 through 5 run left to right as VDD, SWDIO, SWCLK, NRESET and GND. Establish common ground and verify probe reference voltage and a single power source. Prevent backfeeding. The upstream HAL still needs hardware integration. Use target-validated firmware, verify readback, then disconnect supply and fixture.

4. **仅在台架装电池。** 对照实物座的正负标记。负面贴 BT1 中心 GND 盘，刻有 **+** 的大面朝外接弹片，整板正面朝上时 **+ 面朝底壳**。沿电池座开口滑入，勿用金属工具跨接两极。若极性标识相反，停止并核对料号。检查工作后取出电池，单独存放。

   **Fit the cell on the bench only.** Confirm the holder markings. Place the negative face against the centre GND pad. The broad face marked **+** contacts the outer clip and **faces the lower shell** with the board component side up. Slide in from the open side. Never bridge the terminals with a metal tool. Stop if markings disagree. After testing, remove the cell and store it separately.

**H1 机械停检**　以合缝为 Z = 0，止口承台 −1.40，内底 −2.40，主板正面 −0.40，壳内顶 +2.40。板背可用 1.00，电池单体超出 2.20。板正可用 2.80，BZ1 超出 0.20。即使移动 PCB，零间隙叠层 3.20 + 1.00 + 3.00 = 7.20，内腔只有 4.80，未计座、焊料、公差及安全余量。需重新分配器件或修改壳体后复测。

**H1 mechanical hold**　With the seam at Z = 0, the ledge is −1.40, floor −2.40, PCB front −0.40 and inner roof +2.40. The cell exceeds the 1.00 rear space by 2.20. BZ1 exceeds the 2.80 front space by 0.20. Shifting the board cannot fit a 7.20 stack into 4.80, even before the holder, solder, tolerances and safety margin. Revise placement or enclosure and measure again.

## 02　键帽与防尘圈 / Cap and dust seal

- 从正面看，板心为原点，挂耳为 +Y。SW1 在 (−7.50, −8.50)，D1 在 (−1.80, −12.40)。图 02 的橙色虚圆是键帽投影，距微动中心 11.34。原帽下方是完整壳壁，没有活动孔或传力件。禁止用力按压中心迫使 U1 受载。
- 修订后按批准图纸装入硅胶键帽或传动件。验证无预压、能回弹、一次按压只触发一次。检查 D1 光路。原壳没有独立透光窗。
- 原槽径向范围 17.85–18.60，槽深 0.60，上盖唇边下探 0.55。余深 0.05 不能视为胶圈槽。若修订版提供独立压槽，清洁后将已核规格的圈分四象限按入，检查无扭曲、拉伸或夹边。没有专槽时勿加圈。无防水或 IP 等级承诺。

**H2**　未验证按键传动、胶圈选用或明确取消选配前，保留停检。

- Viewed from the front, the origin is the PCB centre and +Y points to the eyelet. SW1 is at (−7.50, −8.50) and D1 at (−1.80, −12.40). The orange dashed circle on plate 02 shows the cap footprint, offset 11.34 from SW1. A solid wall lies below the cap, without a travel opening or actuator. Do not transfer force to U1.
- On a revised design, fit the silicone cap or linkage according to an approved drawing. Check for zero preload, positive return and one event per press. Verify the D1 light path. The original shell has no dedicated lens.
- The original recess spans radii 17.85–18.60 and is 0.60 deep. The lid lip enters 0.55, leaving only 0.05. If a revision adds a separate validated groove, clean it and seat the specified seal in quadrants. Check for twist, stretch or pinching. Omit the seal without a dedicated groove. No waterproof or IP claim is made.

**H2**　Hold until the actuator is verified and the seal is qualified or explicitly omitted.

## 03　合壳与挂绳 / Closure and attachment

**前提**　H0–H2 完成并签字。原卡块位于半径 16.85，四角块伸入 Ø34 板边。原壳六个声位为实体凸台，尚未形成贯穿通道。须先验证避让、卡合及声路。

**Prerequisite**　Sign off H0–H2. The original blocks at radius 16.85 intrude into the Ø34 board edge. The six acoustic markers are solid bosses without through vents. Verify clearance, engagement and an open sound path first.

1. 将修订合格的组件平放到底壳，核对定位销、挂耳方向与 BZ1 声路。对准上下止口，沿轴下合。只按边缘。参照图 03 上壳内视图，依次轻压左上、右下、右上、左下。此为建议试装顺序。遇阻、异响或回弹即停止，取出电池后检查。
2. **无螺钉，扭矩不适用。** 不使用电批，不补胶强合，不削薄电池。挂耳独立孔名义 Ø4.80，桥体局部占孔。测通孔净空后将 Ø22 开口环从开口处旋入，或用合格转接环、软绳穿孔回套。避开锐边，轻拉后再检查环口、耳根和壳缝。

1. Seat the validated revised assembly. Check pins, eye orientation and the BZ1 sound path. Align the lips and close axially. Press only at the rim. With the inside lid view on plate 03 as reference, try upper left, lower right, upper right, then lower left. This sequence is proposed for trials. Stop on resistance, unusual sound or spring-back. Remove the cell before inspection.
2. **No screws. Torque is not applicable.** Do not use a power driver, glue the case shut or modify a cell. The isolated eyelet bore is nominally Ø4.80 and partly occupied by the bridge. Gauge free clearance before winding in the Ø22 ring or threading a qualified adapter or soft loop. Avoid sharp edges. Tug gently and recheck the ring, eye root and seam.

**H3**　合缝均匀，四点保持，挂耳无白化，电池无受压和松动。任一不合格即隔离。 / Require an even seam, retention at all four points, no eyelet whitening and no cell compression or rattle. Quarantine any failure.

## 04　出厂检查 / Final checks

| 检查项 Check | 方法与判据 Method and criterion |
|---|---|
| 外观与合缝 / Visual | 测本体 Ø38.60、含耳长 45.50、壳厚 7.60、含帽总厚 8.16。记录实值，按批准公差判定。 / Record actual dimensions against approved tolerances. No cracks, open seams or steps. |
| 按键 / Button | 按下和释放，核对单次事件与回弹。 / Verify a single event and positive return per press. |
| BLE 广播与配对 / BLE | 用真机扫描 0xFD7A，按固件支持的流程绑定或授权连接，读回状态，断开重连。 / Scan for 0xFD7A on real hardware, use the supported pairing or authorization flow, read status and reconnect. Log pairing separately from connection. |
| 响度 / Sound | 经校准声级计距声口 10 cm，4 kHz，目标 ≥85 dB。记录背景、计权、方向和电压。 / At 10 cm on axis with a calibrated meter, log background, weighting, orientation and voltage. The ≥85 dB figure is a target. |
| 待机 / Standby | 3.0 V、正常 2000 ms 广播，断开探针和连接，关闭灯与蜂鸣器。跨多个周期积分，记录平均值和峰值。 / Integrate over multiple advertising cycles at 3.0 V with debugger, link, LED and buzzer off. Record mean and peak. Use a signed current budget. |

**H4**　未给公差、计权或平均待机电流限值时，先取得工程签核再判定。模拟雷达、理论寿命或休眠单点电流不能代替产测。仅用于本人合法物品。

**H4**　Obtain approved tolerances, sound weighting and average standby limits before deciding acceptance. A simulated screen, estimated life or sleep-only current cannot replace production tests. Use only on your own lawful possessions.
