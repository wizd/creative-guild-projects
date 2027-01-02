# StreamKey LCD · 六键彩屏直播控台

**Creative Guild · Batch 3 · #81**　`open-lcd-key-stream-deck`　`hybrid`　[MIT](LICENSE)

![StreamKey LCD 暖白机身、深色面框和橙色翻页键](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="assembly/assembly_00_exploded_master.png" alt="00 总装爆炸图与 12 组光学/机身索引（方案 A 整屏电容）" width="420" /><br/><code>爆炸图</code> <sub>00 总装爆炸图与 12 组光学/机身索引（方案 A 整屏电容）</sub> | <img src="assembly/assembly_step_01_inserts_frame.png" alt="01 空壳清理与 8 枚 M2.5×3 铜嵌件热熔（严禁代换 M3）" width="420" /><br/><code>Step 01</code> <sub>01 空壳清理与 8 枚 M2.5×3 铜嵌件热熔（严禁代换 M3）</sub> |
| <img src="assembly/assembly_step_02_keys_lcd.png" alt="02 3.5&quot; 整屏 IPS、0.30 OCA 贴合与 K1–K6 固定 PMMA 盖" width="420" /><br/><code>Step 02</code> <sub>02 3.5&quot; 整屏 IPS、0.30 OCA 贴合与 K1–K6 固定 PMMA 盖</sub> | <img src="assembly/assembly_step_03_pcb_fpc.png" alt="03 钢配重绝缘、主板锁附与 J1–J7 排线插接" width="420" /><br/><code>Step 03</code> <sub>03 钢配重绝缘、主板锁附与 J1–J7 排线插接</sub> |
| <img src="assembly/assembly_step_04_rear_stand.png" alt="04 竖直合壳、底钉对角锁紧与 Ø12 硅胶脚垫" width="420" /><br/><code>Step 04</code> <sub>04 竖直合壳、底钉对角锁紧与 Ø12 硅胶脚垫</sub> | <img src="assembly/assembly_step_05_qc_sheet.png" alt="05 三向正交尺寸（132×92×48 mm · 40°）与 H0–H6 产测门禁" width="420" /><br/><code>Step 05</code> <sub>05 三向正交尺寸（132×92×48 mm · 40°）与 H0–H6 产测门禁</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

直播时需要一眼辨认当前场景，也需要在看着画面时摸到翻页键。StreamKey LCD 把六个彩色图标集中到一块倾斜面板上，将两枚带凹箭头的翻页盖移到水平前沿。底托内的钢片降低重心，四枚硅胶脚帮助防滑。设计仅从创作者快捷控台这一产品类别获取灵感，几何、图标、代码和文档独立创作。

**结构设计 交付机械设计。** 屏幕画面是原创渲染示意。主板、触控读出、屏幕驱动和固件需要后续开发。尚无实物打印、通电或触控测试。

| 接口 | 默认设计，单位 mm |
|---|---|
| 桌面包络 | 132 × 92 × 48，含脚垫，按键面相对桌面 40° |
| 视窗 | 2 行 × 3 列，22 × 22，R3.5；列距 25，沿斜面行距 24.8 |
| 键盖 | 21.5 × 21.5 × 4.95，透明 PMMA 或硅胶，固定贴合、无按压行程 |
| 显示二选一 | 3.5 英寸 480 × 320 IPS，最大 86 × 55 × 3.2；或 6 块 0.85 英寸 GC9107，每块最大 22 × 23 × 3.2 |
| 主板 | 水平 114 × 74 × 1.2，孔距 106 × 66，4 个 M2.5 热熔柱，板顶 Z=8 |
| 翻页与接口 | 两枚 24 × 9 电容触摸盖，后置 USB-C 凹口，开孔 16.4 × 7 |
| 拆装 | 四颗独立底螺钉，80 × 38 × 2 配重片，4 枚 Ø12 × 1.6 脚垫 |

### 从哪里开始

- 网页预览用 [assembly.glb](assembly.glb)，CAD 对接用 [assembly.step](assembly.step) 和 [机械接口](MECHANICAL_INTERFACE.json)。[分解图](renders/exploded.png) 中的深灰斜片、绿色板和银灰片分别表示整屏、主板、配重的安装包络。
- 打样先读 [工程报告](REPORT.md)。`parts/` 为逐件 STL 与 STEP。`parts.3mf` 含五盘位置和分盘元数据。若切片器只导入几何、显示床外零件，直接逐个打开 `plates/01` 至 `05` 开头的独立文件。`plates/all_one_bed.3mf` 供单材料全套试形。无预切 G-code。
- `reference/` 提供整屏和六屏的互斥包络、USB 插头、主板和配重 STEP。三个 DXF 均为毫米 1:1 局部中心原点的加工轮廓，`pcb.dxf` 只含板边和四孔。`lens.dxf` 是单片轮廓，倒角、抛光另按 STEP 加工。
- 物料见 [BOM.csv](BOM.csv)。M 行为机械件，E 行为后续接口预算，A、B 只选一组。报价为国内零散购入估算，未核验现货，也未计完整电子系统。

### 打印、装配和使用

1. 0.4 mm 喷嘴、0.2 mm 层高、4 道外壁。上壳以后壁着床，对前檐内面、窗口上缘和柱端局部加支撑。底盘检查脚垫窝桥接。FDM 透明试件仅供试形，成品建议抛光 PMMA 或光学硅胶。
2. 断电，试装热熔件，分别在底托和壳体中齐平嵌入四枚 M2.5。钢配重去毛刺、贴牢并覆绝缘膜。固定主板，先用插头试通后口。
3. 从壳内贴屏，从外侧贴遮光框与透明盖，按中心坐标校准。整屏有效区至少 72 × 46.8。小屏按有效区补遮光，核实排线出口。两枚翻页电极贴在前沿内面。触控灵敏度需在完整盖板堆叠下验证。
4. 连接排线并避开柱位，底托从下方合入，交叉拧紧四颗 M2.5×6，贴脚垫。底托带动主板一起取出，维修时先断电再解开排线。平放后检查四脚接触，后续接入控制器再映射六个动作和翻页。

**用电与加工安全**　仅规划隔离、限流的 5 V USB SELV 电源。按端口允许电流设计保护和负载，保持钢片绝缘，禁止将市电引入机内。热熔时做好防烫和通风，贴合时避免压迫 LCD、遮挡通风孔或让胶进入插座。电子设计完成前不要带电试装。

## English · StreamKey LCD: 6-Key Color IPS Icon Macro Stream Deck

A creator needs to recognize a scene at a glance and find the page controls by feel. Six fixed optical covers sit on the inclined face. Two recessed chevrons mark the page controls on the lower ledge. A removable steel-weighted tray and four silicone pads stabilize the unit. The project draws on the creator-controller category. All released geometry, artwork, scripts and documentation were developed independently.

**结构设计 covers the mechanical enclosure.** The icons illustrate a possible display state. Board layout, sensing electronics, firmware and drivers remain future work. No physical print, optical, electrical or touch test has been performed.

| Interface | Design dimensions in mm |
|---|---|
| Envelope | 132 × 92 × 48 including feet, key plane 40° to the desk |
| Grid | 2 rows × 3 columns, 22 × 22 R3.5 openings, 25 horizontal and 24.8 inclined pitch |
| Covers | 21.5 × 21.5 × 4.95, clear PMMA or silicone, bonded capacitive targets with no travel |
| Display options | One 3.5-inch 480 × 320 IPS up to 86 × 55 × 3.2, or six 0.85-inch GC9107 modules up to 22 × 23 × 3.2 each |
| PCB | Horizontal 114 × 74 × 1.2, four M2.5 inserts on a 106 × 66 pattern, board top at Z=8 |
| Controls and base | Two 24 × 9 page pads, 16.4 × 7 recessed USB-C opening, 80 × 38 × 2 steel insert and four Ø12 × 1.6 feet |

### Build and use

1. Review [the interface contract](MECHANICAL_INTERFACE.json), [the exploded view](renders/exploded.png) and `reference/` gauges against the selected parts. All DXF outlines are 1:1 in mm with local centres. The green board, grey plate and sloped dark panel in the exploded view are clearance models. Keep the front PCB strip clear. Check flex exits and the active display area before purchase.
2. Open the five separate `plates/0*.3mf` files if your slicer ignores the plate assignments in `parts.3mf`. For a single-material fit check use `plates/all_one_bed.3mf`. Use a 0.4 mm nozzle, 0.2 mm layers and four perimeters. Support the front overhang, window edges and boss ends with the rear wall on the bed. Check bridges in the tray. Use polished PMMA or optical silicone for working lenses.
3. Fit eight M2.5 brass inserts flush, four per shell half. Deburr, bond and insulate the weight. Mount the PCB with four M2.5×4 screws. Dry-fit the rear plug. Bond one display option inside, align the bezel and covers outside, then fit the page electrodes beneath the ledge. Check a minimum 72 × 46.8 active area for a continuous display. Mask unused edges around smaller displays. Verify sensing through the full stack.
4. Route the flex clear of the posts. Offer the tray straight up, tighten four M2.5×6 screws diagonally and fit the feet. Disconnect power before service. The PCB stays with the tray. Release the flex before separating the halves. Map the six actions and page controls after integrating the electronics.

Use an isolated, current-limited **5 V USB SELV** supply only. Respect the source current limit, protect the input and insulate exposed metal. Keep mains voltage outside the enclosure. Work with ventilation and heat protection. Avoid force on LCD glass. The [BOM](BOM.csv) gives indicative small-lot costs in CNY. M covers the mechanics, E covers a few future interface items, and A and B are alternatives.

## 复建 / Rebuild

Python 3.11，依赖版本见 `src/requirements.txt`。在已配置的环境中从项目根运行，目标目录需为新目录。Run from the release root in a provisioned Python 3.11 environment. Use a fresh destination.

```bash
python src/rebuild.py rebuilt src/params.json
```

脚本生成制造几何、配合检查、DXF、分盘、GLB 与产品图。省略第二个参数则使用 `src/model.py` 的 `PARAMS`。在带 `cad` 工具的环境中，可额外运行以下命令生成网格体检和剖视拼图。The standalone script builds manufacturing geometry, fit checks, DXF outlines, plate layouts, GLB and studio renders. Omit the JSON argument to use `PARAMS`. The optional CAD host command adds its mesh diagnostics and section sheet.

```bash
cad run src/model.py --out cad_build --bed a1
```

发布采用 [MIT License](LICENSE)。保留版权与许可声明即可使用、修改、分发或商用本原创设计。第三方元件、商标和外部软件受各自权利条款约束，无品牌授权或背书。Released under MIT. Retain the copyright and permission notice. Third-party components, marks and software remain subject to their own terms. No affiliation or endorsement is implied.
