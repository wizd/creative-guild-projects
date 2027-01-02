# ShibaFlip · 柴犬拉链变形旅行护颈枕

Creative Guild · Batch 2 · #41 · `plush` · `convertible-travel-neck-pillow-shiba`

![两种状态并排展示，同一件枕头可翻转使用](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/assembly_guide.png" alt="装配指引图（Assembly Guide）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly Guide）</sub> | <img src="images/qa_sheet.png" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 02</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

旅途中用作 U 形颈枕，收纳时翻成一只蜜糖色柴犬。灵感来自海外众筹中可翻转旅行枕这一品类。两件外皮沿同一条双面双滑头拉链连接，封闭的双层粒子胆始终留在两件外皮之间。正脸一整片，白眉、弯嘴和腮红均用刺绣，耳根和奶油尾尖分别夹入球瓣缝。前带有两档暗扣，挂环可拆。

| 项目 | 首样设计值 |
|---|---|
| U 枕 | 外宽及纵深约 310 mm，内净宽约 120 mm，常规约 97 mm 厚，颊托约 103 mm，后颈最高约 111 mm |
| 柴犬球罩 | 约 232 × 202 × 232 mm，宽 × 深 × 高，不计耳、尾及扣环 |
| 翻口 | 270 mm 有效链长，链带两面各一条 18 mm 盖唇 |
| 样板 | 21 款，实裁 32 片，含 7 mm 缝份，双胆各四片 |
| 填充 | 1–2 mm EPS 微粒，首试约 4.1 L。耳、尾合计约 10 g 7D 棉 |

**第一次制作**请先读[工艺与验收报告](REPORT.md)，打开[车缝地图](renders/assembly_guide.png)和[套色定位稿](patterns/artwork_1to1.svg)。[A4 模板](patterns/patterns_a4_1to1.pdf)按 100% 打印，核尺后对齐十字。每款纸样只印一次，按标记数量复用。CAD 总排料已展开全部数量，切割请选择 `patterns/cut_only` 对应料号。

1. 在平片上完成印花、五官与暗扣。做耳、尾、前带，再把它们夹入标记位置。
2. 分别缝 U 壳、球罩和两层胆袋。两件外皮共用一条拉链。保留 U 壳外侧 XL 缝，试翻空壳后从 XL 装入密封双胆，最后封 XL。
3. 变形时先离颈、松扣并取下金属环，拉开后颈链，翻出球罩，先后送入两臂，避开拉齿后闭合。反向操作恢复颈枕。

这是成人旅行用品首样。没有实物试戴、粒子泄漏或耐久测试记录。禁止给婴幼儿使用，远离火源，布袋破损应立即停用。投产前必须实缝一件。

## English

**ShibaFlip: Convertible Zip-Up Shiba Inu Travel Neck Pillow Plush** is a single travel cushion shown in two states. The category of reversible travel pillows seen in overseas crowdfunding inspired the interaction. A reversible, two-slider zip joins two shells. The sealed double liner stays between their wrong sides during inversion. The face fits on one panel, with stitched rice-shaped brows, blush and a curved smile. A two-position snap tab joins the arm tips. Remove the luggage ring before wearing or flipping.

The U is about 310 × 310 mm with a 120 mm clear neck opening. The body is approximately 97 mm thick, rising to 103 mm at the cheeks and 111 mm at the nape. The rounded cover is about 232 × 202 × 232 mm excluding ears, tail and ring. A 270 mm zipper joins the shells. Start with 4.1 L of 1–2 mm EPS beads in the inner bag and about 10 g of hollow fibre for both ears and the tail.

**Build** · Print the [34-page A4 set](patterns/patterns_a4_1to1.pdf) at actual size. Check the 100 mm ruler. Match crosses with 10 mm overlap. Cut 32 parts from 21 reusable templates, including a 7 mm seam allowance. The CAD layouts already include repeats. Use only the appropriate material file under `patterns/cut_only` for cutting. Transfer notches, print boundaries and embroidery from the annotated master first.

1. Work flat. Print the cream areas, embroider the face, attach the snaps to the facing plies and sew the accessories. Place the ears along G3 and G4, the tail at G5 and the tabs on U3.
2. Sew each shell and both bags separately. Align zipper stops Z1 to Z1 and Z2 to Z2. Baste A3 with B1 on one tape and A4 with B7 on the other. Test inversion before topstitching. Leave XL open, fit the sealed double liner through XL between the shells, then close XL.
3. Take the pillow off, release the snaps, remove the clip and unzip. Pull out the dog shell, feed in one arm at a time, clear the coil and close. Reverse the sequence to unfold. Never open a bead bag to convert.

This is an adult travel accessory prototype. A sewn sample is needed to check fit, inversion, bead containment and durability. Keep away from babies, children and flame. Stop using it if damaged. No physical certification is claimed.

## Files & reuse · 文件与复现

- [3D display](draped.glb) · [Blender scene](scene.blend) · [A](renders/A_travel.png) · [B](renders/B_shiba.png) · [Back](renders/B_reverse.png)
- [DXF](patterns/patterns_aama.dxf) · [HPGL](patterns/patterns.plt) · [SVG](patterns/patterns.svg) · [Seams](patterns/seams.csv) · [BOM](BOM.csv)
- [Checks](check_report.json) · [Independent measurements](engineering/audit.json) · [Rebuild instructions](src/BUILD.md)

本项目的几何、结构、外观、代码和文档均为独立原创。项目不含电路，也未引入第三方角色、品牌标识或专有纸格。原创文件采用 [MIT License](LICENSE)，再分发时保留许可与版权声明。第三方软件与字体按各自许可使用。

All project geometry, construction, artwork, code and documentation were independently created for this sample. No electronics, third-party characters, logos or proprietary patterns are included. Original project files are released under the [MIT License](LICENSE). Retain the copyright and licence notice when redistributing. External tools and fonts retain their own licences.