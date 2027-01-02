# ArcanaBox · 七步机关密室解谜魔盒

**Creative Guild · Batch 2 · #48**　 `sequential-escape-puzzle-box`　 `mechanical`　 [MIT](LICENSE)

![ArcanaBox · closed](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/assembly-1.png" alt="装配指引图（Assembly 1）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly 1）</sub> | <img src="images/assembly-2.png" alt="装配指引图（Assembly 2）" width="420" /><br/><code>Step 02</code> <sub>装配指引图（Assembly 2）</sub> |
| <img src="images/section-1.png" alt="内部机构与装配配合图（Section 1）" width="420" /><br/><code>Step 03</code> <sub>内部机构与装配配合图（Section 1）</sub> | <img src="images/section-2.png" alt="内部机构与装配配合图（Section 2）" width="420" /><br/><code>Step 04</code> <sub>内部机构与装配配合图（Section 2）</sub> |
| <img src="images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 05</code> <sub>多视角与结构工程表（Sheet）</sub> |   |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

金色双菱之间有两枚方钮。那颗小星星，是装饰还是线索？ArcanaBox 把七个机械动作藏进 95 mm 立方体。它借鉴 Arcanium 和 C-37 所在的顺序探索解谜盒品类，独立设计了双折线导槽、带径向出口的弧槽凸轮、可取出的机械钥匙和重力主闩。无需磁铁、钢珠、电路或螺钉。

| 项目 | 规格 |
|---|---|
| 外形 / 暗格 | 95 × 95 × 95 mm / 58 × 58 × 48 mm，约 161.5 mL |
| 机构 | 18 件打印件，8 个符号，2 根固定导轨，滑盖行程 73.5 mm |
| 适用工艺 | PLA，0.4 mm 喷嘴，建议 0.16 mm 层高，单边滑配 0.28 mm |
| 状态 | 数字原型，几何、装配和运动采样已检，尚未实物试打 |

**准备打印**　将 [深蓝板](plates/01_midnight.3mf)、[青绿板](plates/02_lagoon.3mf)、[暖金板](plates/03_brass.3mf) 分别导入切片软件，按毫米原尺寸打印。按板换料即可。封面把内部零件区分为更多颜色，任选颜色不影响几何。`parts.3mf` 是三组并排的总包，超出单个 A1 热床。先看 [工程报告](REPORT.md) 的支撑和间隙建议，薄梁与重力件建议实心。所有 STL 已按打印方向放好。耗材见 [BOM](BOM.csv)。

**装配**　按 [下半部图](renders/assembly-1.png) 与 [顶盖图](renders/assembly-2.png) 操作。先装底片和杯体，从框底放叉架，再装封板和主闩。封前罩，放入钥匙。盘轴穿盖后固定下凸轮。盖板从上方落位，最后从两侧套导轨。先夹紧空盒试动，再用同材点焊固定静件。注意夹手、小件误吞及热工具烫伤。

**使用**　有金色双菱的一面朝自己。只用指尖，机关受阻就换方向。戒指、折纸或迷你礼卡可以入盒，标准银行卡尺寸的硬卡不能平放。合盖、回闩、钥匙和星盘归位后，底片一推联动长键复位。完整重置需要手动还钥匙。请勿存放贵重物品。

**需要提示时**　打开 [逐步展开手册](SOLUTION.html) 或 [Markdown 版](SOLUTION.md)。[A4 口袋折页](Pocket-guide.pdf) 横向单面打印，沿中间实线剪成两条，分别沿虚线风琴折。第 1 和第 5 步朝外。[四页图册](Assembly-and-cutaways.pdf) 后两页含完整解法和透明剖视。

## English

**ArcanaBox · 7-Step Sequential Discovery Mechanical Puzzle Box**

Look between the two brass diamonds. Is the little star just decoration? This original tabletop puzzle takes its genre inspiration from mechanical escape boxes such as Arcanium and C-37. A guided bar, a quadrant cam, a removable key, a compliant fork and a gravity latch make up the sequence. All 18 pieces are printable. No magnets, bearings, electronics or screws are required.

The closed box measures **95 × 95 × 95 mm**. Its **58 × 58 × 48 mm** chamber holds a ring, a folded note or a miniature gift card. A full-size rigid bank card will not lie flat. The retained lid slides 73.5 mm. Nominal sliding clearance is 0.28 mm per side. The digital prototype passed sampled movement and assembly checks. Physical fit, friction and spring life remain untested.

1. **Print** the three separate `plates/*.3mf` files at 100% scale in millimetres. Use PLA, a 0.4 mm nozzle, 0.16 mm layers and three perimeters. Use solid infill for the fork and latch. Check local supports on the fork arms, lid tongues, bottom tab and recessed decorations. `parts.3mf` groups the three layouts side by side and exceeds one A1 bed. Separate STLs are in print orientation. STEP parts share assembly coordinates.
2. **Assemble** following [plate A–D](renders/assembly-1.png) and [plate E–H](renders/assembly-2.png). Fit the bottom tab and cup. Insert the fork from below the frame, then add the deck and latch. Fit the front bar, mask, trim and right key. Pass the dial through the lid and join the D-shaft to the cam, grooves down. Lower the lid before fitting the side rails. Dry-clamp and test empty before tack-welding fixed seams with matching filament. Keep sliding surfaces free. Hot tools and small parts require adult supervision.
3. **Play** facing the gold diamonds. Use gentle pressure. Open the [spoiler shutters](SOLUTION.html) one at a time or print the [accordion guide](Pocket-guide.pdf) landscape on A4. Cut across the middle and fold each strip along the dashed lines. The [illustrated guide](Assembly-and-cutaways.pdf) includes spoilers on pages 3–4. To replay, close and relock, return the key and dial, then push the bottom wedge left once to reset the front mechanism.

## 复现 / Rebuild

Python 3.11 · [tested versions](src/requirements.txt). Run in a clean environment with these dependencies available. `rebuilt` must be a new directory. The optional pictures use Noto Sans CJK Regular and Bold TTC files. Set `ARC_FONT_DIR` to their directory when needed.

```sh
python src/rebuild.py rebuilt --params src/params.json
python src/studio.py rebuilt
python src/guide.py rebuilt rebuilt
python src/fold.py rebuilt
```

首行重建零件、装配 STEP、GLB 和打印板，并复核运动与装配。其余三行重绘产品图、图册与口袋折页。可直接编辑参数副本。带 `cad` 工具的环境也可运行以下命令取得六视图和壁厚抽样。

The first command recreates parts, assembly STEP, GLB and print layouts and checks the motion and assembly paths. The other three regenerate illustrations. The optional host tool also creates the multi-view contact sheet and sampled wall report.

```sh
cad run src/model.py --bed a1 --out build --set clearance=0.28
```

[模型源码 / Model](src/model.py) · [装配 STEP / CAD](assembly.step) · [网页装配 / GLB](assembly.glb) · [工程自检 / Engineering report](REPORT.md)

## 授权 / License

项目几何、机械结构、外观、代码及文档均为独立原创，按 MIT 开源。仅借鉴品类与交互思路，未复刻第三方外观、专有结构、商标或标识。第三方工具与字体保留各自授权。

Original geometry, mechanics, styling, code and documentation are released under the [MIT License](LICENSE). Inspiration is limited to the category and interaction idea. No third-party design files or branding are included. Third-party libraries and fonts retain their own licenses.

Copyright (c) 2026 Creative Guild Contributors