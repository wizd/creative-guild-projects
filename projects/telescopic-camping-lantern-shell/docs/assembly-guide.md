# CampMast · 伸缩折叠露营灯与三脚架外壳套件

**CampMast · Telescopic Outdoor Camping Lantern & Tripod Kit**  
Creative Guild · Batch 2 · #37 · `telescopic-camping-lantern-shell` · `3d-print` · MIT

![CampMast in travel, raised and ambient poses](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/exploded.png" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

CampMast 把三条支腿收进手柄的弧面槽。翻出支腿、插上定位销、拉高三节灯杆，手中的应急灯就能给露营桌照明。设计从海外众筹伸缩露营灯这一品类获得灵感。独立设计的扁长开槽支腿、交错的三枚旋锁和三瓣灯头，共用一个 Ø62 mm 收纳轮廓。

| 使用状态 | 操作与规格 |
|---|---|
| 收纳或手电 | 支腿上折，三管推到底，灯瓣朝下 0°。外壳 Ø62 × 210 mm。手电使用独立的轴向聚光模组。 |
| 营地灯 | 支腿转至 143° 并插销，三节依次伸出 42、58、74 mm，灯瓣置 90° 下照。高 478.7 mm，脚心间约 181 mm。 |
| 环境灯 | 三瓣翻至 180°，每隔 120° 向外出光。杆脚全收高 246 mm，杆脚全开高 514.7 mm。实际配光取决于光源。 |
| 适配件 | 三片 Ø20 mm 低功率 5 V COB，中央 Ø16 × 8 mm 聚光组件，1S2P 电池盒 ≤39 × 20 × 76 mm，Type-C 板 ≤24 × 16 × 6 mm。 |

封面从左到右展示收纳、斜照和环照示意，使用不同显示比例。详见 [工程报告](REPORT.md)、[采购清单](BOM.csv) 和 [灯头特写](renders/head.png)。这是经过数字几何验证的外壳设计，需自行选配电子件和紧固件。首版尚未实物试装或测试照度、温升、吸力、防水和负载。

### 打印、装配和使用

1. 下载 [单盘 3MF](parts.3mf) 或 `parts/` 下的 20 个 STL，每个文件打印一次。默认 0.4 mm 喷嘴、0.20 mm 层高、4 道外墙。结构件优先 PETG，三片 `lens` 单独用乳白透光料。根据报告给悬垂加支撑，先试印一套铰链和杆锁。
2. 先装底部 1/4-20 螺母与三枚 Ø10 × 3 mm 磁铁。用 M3 螺钉和摩擦片把三脚接到底盘。固定导座与两级管口各装一枚 M4 短嵌件，将三管从大到小插入，槽对准相应的旋锁螺钉。确认螺钉不伸穿槽底。
3. 断电穿线。将柔性卷线穿过中空杆，分别接轴向聚光灯和三片带限流的圆板。每片留弯线余量，试转 180° 后再装柔光片和顶压圈。先试插 Type-C 线，再固定接口框、开关与电源板。由合格人员装入受保护的 1S2P 电池组件并锁底。
4. 展开时先扶住机身，三腿到止挡后插好三根 Ø2 mm 定位销，依次松开、拉长、适度旋紧每节。收纳先断电、回缩杆、合灯瓣，再托住灯身拔销收腿。不要在灯瓣合起时点亮侧灯。仅限干燥处原型试用，磁铁只辅助静态定位，禁止车辆行驶中、头顶或无防坠条件下使用。

![三组打印件拆解图 / Exploded parts](images/exploded.png)

## English

CampMast is an independently designed enclosure for campsite and emergency lighting. The broad idea comes from telescopic camping lights seen in crowdfunding. Three curved slotted legs nest in the grip. Three keyed tubes slide inside a fixed guide, with a separate radial screw dial at each stage. The three pivoting panels share a central hub with a dedicated spot optic and a hanging eye.

| Configuration | Nominal dimensions and use |
|---|---|
| Travel / flashlight | Ø62 × 210 mm printed envelope. Fold the panels down to 0°. Use only the axial spot module. |
| Overhead | Open the legs to 143°, fit all three locking pins and extend the tubes by 42 / 58 / 74 mm. At 90° the panels face down. Height 478.7 mm, foot spacing about 181 mm. |
| Ambient | At 180° the outward panels are 120° apart. Height 246 mm with legs and tubes stowed, 514.7 mm with both extended. Angular coverage depends on the optics. |
| Parts to source | Three Ø20 mm current-limited 5 V COB boards, one Ø16 × 8 mm axial light, a protected 1S2P dual-cell pack within 39 × 20 × 76 mm and a USB-C power board within 24 × 16 × 6 mm. |

The cover shows three poses at different scales. The visual hardware is illustrative. This prototype has undergone digital geometry checks. Fit, brightness, temperatures, magnetic retention, weather resistance and load capacity still need physical tests.

### Print and assemble

1. Print each numbered file once. The [3MF](parts.3mf) holds all 20 parts on a 256 mm bed. Start with PETG, a 0.4 mm nozzle, 0.20 mm layers and four perimeters. Use translucent white for the diffusers. Support the bridge over the battery bay, the hinge ears and the panel recesses as needed. Test one hinge and one sliding fit first.
2. Trap a 1/4-20 UNC nut under the battery bay. Bond three Ø10 × 3 mm magnets into the bottom. Attach the legs with M3 pivots and friction washers. Seat three short M4 inserts in the collars. Insert the largest tube first. Align the three closed grooves with the radial screws at 60°, 180° and 300°. Loosen just enough to slide while keeping the tips in the grooves.
3. With power disconnected, route a flexible coiled lead up the bore. Connect the spot and the three current-limited panels as separate branches. Leave a service loop at every pivot and check the entire arc before bonding covers. Test USB plug reach before securing the fascia. Have a qualified builder install a protected, matched 1S2P assembly and the appropriate charging and boost module.
4. Hold the body, swing the legs to their stops and fit all three retaining pins before releasing it. Extend and tighten one stage at a time. To pack, switch off, retract the stages, close the panels, support the body and remove the pins. Keep side emitters off when folded. Use in dry conditions only. Treat magnets as stationary positioning aids. Keep away from moving vehicles and overhead loads.

## 复现 / Rebuild

Python 3.11 · CadQuery 2.8 · 依赖版本见 `requirements.txt`。在项目根目录、已装依赖的环境中运行。`rebuild` 应为尚不存在的目录。  
Run from the project root with the packages in `requirements.txt` available. Choose a new destination directory.

```sh
python src/rebuild.py rebuild
python src/angles.py rebuild
python src/studio.py rebuild
```

前两条命令导出并校验几何。第三条可选，使用 VTK 离屏渲染及 Linux DejaVu 字体。编辑 `src/model.py` 的 `PARAMS` 或向 `rebuild.py` 传入 `--params my-changes.json`。3MF 排位按默认尺寸指定，放大后要重新核对 `src/package.py`。  
The first two commands rebuild and check the geometry. The optional third command requires offscreen VTK and Linux DejaVu fonts. Edit `PARAMS` in `src/model.py` or pass `--params my-changes.json`. The default plate layout in `src/package.py` may need adjustment after resizing. `src/params.json` records the released defaults. The bundled diagnostic sheets and wall samples came from the additional `cad run` workflow documented in the report.

[Expanded GLB](assembly.glb) · [Travel GLB](folded.glb) · [STEP assembly](assembly.step) · [Checks](checks/verification.json) · [MIT License](LICENSE)

## 开源声明 / License

Copyright © 2026 Creative Guild Contributors. 本项目发布的几何、结构、外观、接线方案、源码、渲染和文档均独立原创，按 MIT 许可开放。未使用第三方商标、标志、商品模型或专有图纸。外购模块和工具归各自权利人所有。再分发时请保留版权及许可文本。

The original geometry, mechanics, styling, wiring concept, code, renders and documentation are released under MIT. No third-party product geometry, branding or proprietary drawings are included. Purchased modules and external tools remain subject to their own rights. Retain the copyright and license notice when redistributing.