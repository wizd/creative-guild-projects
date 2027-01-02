# AquaGuard Hub

**自托管厨卫漏水与低温防冻传感告警系统 · 第一阶段机械套件**  
**Self-Hosted Wi-Fi Water Leak & Pipe Freeze Detector System · 结构设计 enclosures**

Creative Guild · Batch 3 · #90 · `wifi-water-leak-freeze-detector-hub` · `online-service` · MIT · Rev A

![AquaGuard Hub 圆饼与网关 / Puck and gateway](images/thumb.jpg)

## 中文

漏水常常首先出现在看不见的地方。把圆饼推到家电旁的低矮缝隙，底面三枚不锈钢触点面向地板，上面的浅斗承接软管接头滴水。声光网关单独放在干燥、看得见的位置。水滴形触控标识与网关发光窗彼此呼应，前罩的波形开槽兼作出声口。项目从大众家庭安防品类中提炼使用场景，外观、几何、源码和文档独立设计，没有引入品牌标识或商品模型。

本次提供可打印的壳体、外购件参考实体和下一阶段的机械接口。温度感测、无线通信、告警、自托管服务、电源和电池寿命均需后续电子与软件开发。没有随附可制板线路、固件、服务器或认证测试结果。**请勿把样壳当作在役报警器。**

### 规格与文件

| 项目 | Rev A 设计值 |
|---|---|
| 圆饼 | Ø68 × 21 mm，含受载脚垫。3 枚 M3 底探针离地 0.30 mm，顶部双针中心距 6.4 mm |
| 节点板 | Ø56 × 1.0 mm，3 个 M2.5 共享锁柱。背装 Ø12 × 7.5 mm 蜂鸣器经板孔出声 |
| 电源包络 | 2×AAA 串联，每节最大 Ø10.5 × 45.5 mm，或单节带保护方案的 14500 最大 Ø14.5 × 52.5 mm。二选一 |
| 密封与按键 | 60 × 1.5 mm 硅胶圈、贴合式疏水声膜、全封闭电容测试／静音区。无机械行程 |
| 网关 | 宽 78 × 深 34 × 高 86 mm。62 × 68 × 1.6 mm 板，右侧 5 V USB-C，环形透光窗、13 道声槽 |
| 待验证目标 | 100 dB、待机一年以上、薄水膜报警、低温预警。未标注 IP 等级 |

- [工程报告](REPORT.md)含分件表、局部支撑、装配次序、测量记录与限制。[接口 JSON](MECHANICAL_INTERFACE.json)给出孔位与坐标系，[BOM](BOM.csv)按 M 机械、E 电子预算、A 或 B 电池区分。
- [整盘 3MF](parts.3mf)仅含 7 个打印件。`parts/` 内 STL 使用各自打印方向，STEP 使用装配位置。打印单件时只导入对应 STL。勿将多个独立 STL 当作同坐标总装。
- [网页总装](assembly.glb)与[总装 STEP](reference/assembly.step)含双 AAA 和外购件示意。`reference/` 中 DXF 为毫米制 1:1 板框孔位或膜片外轮廓。防尘网下沿的两处缺口要保留。
- [底部探针](renders/base.png) · [开盖电池舱](renders/inside.png) · [分层装配](renders/layers.png) · [多视图](renders/sheet.png)

### 试制与安全

1. 在 256 mm 级热床上按 100% 尺寸切片。先用 PLA 试形，湿区样件优先用 PETG，0.4 mm 喷嘴，0.16 mm 层高，4 道外墙。圆饼盖聚水斗、按键凹座、网关外圆角与 USB-C 顶边重点检查支撑。透光窗单独选半透明料。
2. 先在无电空壳上装探针、密封件和声膜。装好胶脚后，用平板和塞尺检查三个离地间隙。密封胶完全固化后做无电淋滴检查。不得堵住声膜中央。
3. 用实际电池包和空白板复核净空。装板前将引线移出电池投影，检查极性、绝缘、限流和过放保护。按报告交替锁紧，均匀压圈。网关粘好灯窗与防尘网，从背部锁合。仅在电子系统另行验证后开展湿桥、误触、温度、离线与声压测试。
4. 圆饼只用一种预接线电池包，不在壳内充电，不焊接裸电芯。网关只接认证隔离 5 V 安全特低电压电源并留在干区。禁止引入市电、浸泡或在耳边测试。低温读数受壳体和摆放影响，不能直接代表管内水温。保留独立的漏水保护和防冻措施。

### 复现

使用下方命令从本目录生成新目录 `rebuilt/`。调整 `src/params.json` 副本或 `src/model.py` 的 `PARAMS` 后重建。传入参数文件时同名值会覆盖源码默认值。`verify.py` 针对 Rev A 的固定尺寸验收，改规格时同步修改验收基准。CadQuery 与其依赖按各自许可证分发。

## English

A low gap under a washer and a drip above it need different contact locations. The puck uses three floor-facing stainless contacts and two pins in a shallow top collector. A dry-location gateway carries a ring diffuser and a wave-shaped grille. The matching drop marks identify the touch zone and the light window. This is an independent design inspired by household safety needs. No commercial geometry, branding or assets are included.

**Scope.** This release contains mechanical prototypes and integration envelopes. A future design must supply the sensing PCB, temperature calibration, power management, Wi-Fi link, firmware and self-hosted service. No live alarms, environmental rating, battery life or acoustic performance are claimed.

| Interface | Design value |
|---|---|
| Puck | Ø68 × 21 mm including feet. Three M3 faces 0.30 mm above a flat floor. Two top contacts on 6.4 mm centers |
| Board and sound | Ø56 × 1.0 mm board, three shared M2.5 bosses, Ø12 × 7.5 mm underside piezo with a through-board sound port |
| Supply envelopes | Two alkaline AAA cells in series up to Ø10.5 × 45.5 mm each, or one protected 14500 assembly up to Ø14.5 × 52.5 mm. Finished dimensions include wrap and terminals |
| Splash control | 60 mm ID × 1.5 mm silicone ring, adhesive hydrophobic acoustic membrane, sealed capacitive test/mute area |
| Gateway | 78 W × 34 D × 86 H mm, 62 × 68 × 1.6 mm board, right-side 5 V USB-C, ring diffuser, 13 sound slots |
| Validation goals | 100 dB, over a year on standby, water film detection and cold warning. No IP rating |

**Build and use.** Slice [the plate](parts.3mf) at actual size with a 0.4 mm nozzle, 0.16 mm layers and four perimeters. Use PLA for fit checks and PETG for wet-area prototypes. Support the recessed lid features and inspect the rounded bed edges and USB-C bridge. Install and seal the electrodes, fit the acoustic membrane by its adhesive perimeter and measure all three clearances under load. Test the empty shell with dry indicator paper before adding electronics. Keep the battery projection free of components and wiring. Fit the board and O-ring, then draw down the lid evenly. Bond the light window and notched dust mesh before fastening the gateway from behind. Keep the gateway dry. Verify local and remote alarms independently after electronics development.

**Safety.** Use one insulated, pre-terminated pack with suitable reverse-polarity, current and discharge protection. Never solder to bare cells or charge in the enclosure. Use only a certified isolated 5 V SELV supply at the gateway. No mains wiring, immersion, testing near ears or reliance on the prototype for property protection. Air temperature inside the enclosure is not a calibrated pipe-water temperature.

**Files.** [Mechanical interface](MECHANICAL_INTERFACE.json) defines axes and hole patterns. [BOM](BOM.csv) gives indicative CNY costs. Combine the M and E groups with either A or B. [GLB](assembly.glb) uses meters and Y-up. [STEP](reference/assembly.step) uses millimeters and Z-up. `parts/` contains individual print-oriented STL and assembly-position STEP files. `reference/` includes 1:1 DXF outlines and simplified hardware. [Report](REPORT.md) and `qa/` detail checks. [Exploded view](renders/layers.png) shows the sensor stack.

### Rebuild from the release root / 从交付根目录重建

Tested with Python 3.11.2, CadQuery 2.8.0, trimesh 5.2.0, NumPy 2.4.6 and ezdxf 1.4.5. Rendering also uses Numba 0.68.1, SciPy 1.17.1 and Pillow 13.0.0. `python` below means the interpreter with these packages, called `cadpython` in the CAD environment.

```sh
python src/kit.py rebuilt src/params.json
python src/interface.py rebuilt
python src/verify.py rebuilt
mkdir -p rebuilt/renders
OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=4 python src/studio.py rebuilt 2560 256 hero
OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=4 python src/studio.py rebuilt 1600 128 base inside layers
```

The optional Opus CAD command `cad run src/model.py --bed a1 --out cad-preview` generates the print-only review sheet and geometric warnings. Use `kit.py` for the packed plate and complete assembly. To use source defaults after editing `PARAMS`, omit `src/params.json` from the first command. The verifier checks the fixed Rev A contract. Review it when changing that contract.

## 开源声明 / License

Copyright © 2026 Creative Guild Contributors. 本项目原创几何、脚本、渲染与文档按 [MIT](LICENSE) 开放。Original geometry, scripts, renders and documentation are released under the [MIT License](LICENSE). Retain the notice in copies and substantial portions. No warranty is provided.
