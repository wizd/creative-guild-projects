# PocketBrew · 便携折叠手冲咖啡滤杯支架

**Collapsible Travel Pour-Over Coffee Stand**  
Creative Guild · Batch 2 · #34 · `3d-print` · `foldable-pour-over-coffee-dripper` · MIT

![PocketBrew 展开与折叠状态并陈，附滤纸盒及量勺夹 / Two poses of the same stand with paper case and scoop](images/thumb.jpg)

[工程报告](REPORT.md) · [物料清单](BOM.csv) · [展开全套](assembly.glb) · [主机](stand.glb) · [收纳](folded.glb) · [装配分解](renders/joint.png) · [MIT](LICENSE)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

![多视角与结构工程表（Sheet）](images/sheet.png)

*多视角与结构工程表（Sheet）*
<!-- ASSEMBLY_VISUALS_END -->

## 中文

PocketBrew 借鉴了海外众筹露营咖啡器具节省行囊空间的思路。三条腿从上下环座旋出后，各自折成两层。把它们排进倒置的滤杯环，再用接盘盖合，手冲架就变成一个厚 20 mm 的圆盘。扇形纸盒单放，滤纸可以保留出厂折线。

|项目|设计值与适用条件|
|---|---|
|展开 / 收纳|Ø118 × 128 mm / Ø110 × 20 mm。直径取绕中心轴的最小包络，收纳尺寸仅含主机八个打印件。|
|滤杯环|16 道弧形贯通肋，60° 锥座，下口 Ø60，上口 Ø70.62 mm。01 / 02 纸需配相应规格的自承式锥杯或食品接触用 304 锥网。|
|接盘|内径 90 mm，盘底至环下缘净高 117 mm。已校验杯身 Ø82、内径 74、高 95 mm 的直筒量规。壶嘴、把手、外翻口另核。|
|滤纸盒|210.33 × 154 × 19.8 mm，11 道通气槽，三对磁铁。以 90°、母线 130 mm、叠厚 12.75 mm 的 15 张纸规校验。|
|豆勺夹|约 15.00 mL 平勺，袋夹喉隙 0.48 mm。用秤标定每种豆的克重。|

![两种姿态 / Both configurations](images/poses.jpg)

### 从打印到收纳

1. **打印**　依次导入 [主机](plates/01_stand.3mf)、[盒底](plates/02_folio.3mf)、[盒盖和勺夹](plates/03_lid_and_clip.3mf)。三张均按 256 mm 方床排好。`parts.3mf` 为横向并列的总览。0.4 mm 喷嘴、0.20 mm 层高，先试配一对腿。清理 T 槽和沉头孔。
2. **装铰链**　橙色下腿的两个 Ø2.5 孔攻 M3×0.5。上腿三孔的中孔为轴，穿入 M3×8 沉头螺钉，片间加 0.4 mm 垫片。下腿拉直后第二颗螺钉带垫片穿靠圆端的孔。收折时改穿靠长窗的孔。锁紧前确认头尾齐平。
3. **装磁铁**　在环和盘、盒盖和盒底的 12 个盲孔中逐对试极性，适用的胶封平固化。小磁铁有误吞危险，避免儿童接触。封装破损立即停用。
4. **展开**　从上看，三只下端 T 头分别垂直入槽，绕盘中心逆时针转 16° 到止端。杯身较宽时先从上方放杯，把手穿过两腿之间。滤杯环宽口朝上，对准三只上端 T 头，落下后逆时针转 16°。确认六处肩面贴实，再试放空滤杯。移走锥杯后再取杯，必要时反转拆环。
5. **收纳**　冷却、拆净、晾干。取出各腿锁钉并保管垫片，绕轴转 180° 后换孔固定。按[开盖图](renders/inside.png)把三组腿同向排好，盖合接盘，在两面跨绕束带。盒内滤纸尖端离几何顶点向弧边移约 5 mm，避开磁座。勺柄叉口夹折叠袋边，不作气密封口。

**安全与验证边界**　这是经过数字装配检查的原型。尚无实物热载、寿命、食品接触或密封认证。普通 PETG 打样件只用于冷态装配。热冲需独立食品接触用耐热内胆，所有承力件也须先通过目标温度下的载荷和旋扣抗松验证。勿用裸纸单独承重，勿饮用盘内滴液。详见 [工程报告](REPORT.md)。

## English

PocketBrew takes its cue from lightweight camping brewers. Each hinged leg releases from two twist tracks and folds back on itself. The drip tray becomes the travel cover. The separate fan-shaped case preserves the factory folds in the paper. The cover image shows one stand in two configurations.

|Feature|Nominal dimensions and fit|
|---|---|
|Tripod|Ø118 × 128 mm open, Ø110 × 20 mm packed. The packed envelope covers eight printed stand parts. Carry the case, scoop, insert and strap separately.|
|Filter seat|16 swept ribs and a 60° seat, Ø60 to Ø70.62 mm. Use 01 or 02 conical paper in a matching rigid cone or food-contact 304 stainless insert.|
|Vessel|90 mm tray opening and 117 mm vertical clearance. Checked with an 82 mm OD, 74 mm ID, 95 mm high cylindrical gauge. Check handles, spouts and flared rims individually.|
|Paper case|210.33 × 154 × 19.8 mm, 11 vents, three magnet pairs. A 90° sector with 130 mm slant length and a 12.75 mm stack models 15 folded papers.|
|Scoop|15.00 mL level volume, 0.48 mm clip gap. Weigh a level scoop to calibrate the beans you use.|

### Build, use and pack

1. Load the three files in `plates/` separately for a 256 mm square bed. The combined `parts.3mf` lays all three groups side by side. Start with a 0.4 mm nozzle and 0.20 mm layers. Test one leg first, then clear the tracks and countersinks.
2. Tap both 2.5 mm pilot holes on each orange lower link M3 × 0.5. Fit an M3 × 8 countersunk pivot in the middle hole of the upper link and use a 0.4 mm shim between links. Use a second screw and shim in the hole near the rounded end when straight, or near the long window when folded. Check both ends sit flush.
3. Dry-fit six pairs of 6 × 2 mm magnets. Check polarity in the two sets of mating faces, encapsulate and allow a full cure. Keep small magnets away from children. Discard any assembly with loose magnets.
4. Viewed from above, insert the three lower T-keys and turn each 16° counterclockwise about the tray axis. Lower a wide cup in from above before adding the crown. Align its three entries, lower it wide side up and turn the crown 16° counterclockwise. Check all six shoulders and stops before inserting an empty cone. Remove the cone before lifting the vessel.
5. After cooling and drying, reverse the turns. Remove each lock screw, retain the shim, pivot the leg 180° and reinstall the screw in the alternate hole. [Lay the three pairs parallel](renders/inside.png), close the tray over them and strap across both faces. Offset the paper tips 5 mm toward the curved edge to clear the magnet boss. The scoop clips over a folded bag edge.

**Safety**　Digital prototype only. Hot-load strength, lock retention, fatigue, sealing and food contact remain untested. Use ordinary PETG for cold fit trials only. Use a separate heat-rated food-contact insert, qualify the load-bearing material and validate the joints at operating temperature before hot use. Wet paper alone cannot carry the brew. Never drink tray runoff.

### 复现 / Reproduce

Python 3.11 · CadQuery 2.8.0. `requirements.txt` records the versions used. Run in an isolated environment from the release root. Choose a new, empty destination name that does not yet exist.

```sh
python -m pip install -r requirements.txt
python src/rebuild.py build
python src/rebuild.py wider --set jaw_gap=0.65
python src/rebuild.py studio-build --photos
```

`src/model.py` defines `PARAMS` and `build(p)`. `src/rebuild.py` exports both assemblies and calls `pack.py` and `verify.py`. With `--photos`, `photos.py` and `studio.py` also render the product views. For the reference card, run `python src/pair.py` from the release root using the default dimensions. `checks/verification.json` contains the independent measurements. The extra inspection sheets and checker logs in this release came from `cad run`. See [REPORT.md](REPORT.md) for the exact commands. Geometry uses millimetres, STEP uses Z up, GLB uses Y up and retains numeric millimetres for the project viewer. Scale by 0.001 in a metre-based GLB scene.

### 授权 / License

本项目仅取品类灵感。结构、造型、山水标识、代码和文档均独立原创，以 [MIT](LICENSE) 开源。V60 仅用于描述滤纸规格。  
Original geometry, artwork, code and documentation by Creative Guild Contributors, released under the [MIT License](LICENSE). V60 identifies paper sizing only. No endorsement or affiliation is implied. Retain the copyright and license notice when redistributing.