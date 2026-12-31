# MachiyaGlow · 京都町家灯笼茶屋

**Kyoto Lantern Tea House Illuminated 3D Papercraft**  
Creative Guild · Batch 2 · #45 · `papercraft` · `kyoto-lantern-tea-house-papercraft`

![蓝染暖帘与红灯笼下的町家茶屋。Rendered view of the tea house](thumbnail.png)

## 从一盏灯开始

把小夜灯藏进町家的底盖，灯光从两扇障子窗里透出来。屋脊和雕花檐板各自折贴，蓝染门帘分三幅，左边挂六角红灯，右边是两片交插成形的枫树。海外建筑纸灯与微缩街景启发了这个题材，结构、剪裁版型、图案、建模脚本与说明均为本项目原创。

| 参数 | 数值 |
|---|---|
| 成品宽 × 深 × 高 | 约 155 × 130 × 165 mm |
| 打印 | A4 单面，每版 6 页，300 dpi，建议 180 g/m² 白卡 |
| 零件 | 21 个主体裁片、3 条可选撑脚、56 对舌片、4 对平贴标记 |
| 适合 | 进阶亲子手作，预计 3–4 小时，另留干燥时间 |
| 灯具 | 一只 Ø38 mm、含灯头总高不超过 30 mm 的低温电池 LED 茶蜡 |
| 材料预算 | 约 ¥13.35，按 [BOM](BOM.csv) 估算，未含打印、工具及运费 |

### 打印与组装

1. 从[彩色直打版](papercraft_a4_color.pdf)和[黑白涂色版](papercraft_a4_coloring.pdf)中选一份。用 A4 原大 100% 打印第 1 页，量准 50 mm 校准尺后再打剩余页。先上色，保留编号，先压线再剪。
2. 查看[分色装配图](assembly_guide.png)。粗黑外轮廓和指定开缝剪开，短虚线山折，点划线谷折。P 号是零件，圈内数字是配对位置。需要背贴时，先把号码转抄到背面。
3. 把 P1 的方盖剪开三边，后侧留作铰链。把 P2 围成八角灯圈贴在盖上，P3、P4 叠成台阶。建议用 P22–24 加固台底。
4. 在 P5 两侧各挖 16 个带 × 的小格，窗背各贴一张 38 × 42 mm 硫酸纸。把 P5–8 围成墙体，装上 P9–11 雨棚、暖帘和吊灯，最后盖 P12–15。左侧立 P17 → P16 → P18 → P19，右侧交插 P20 和 P21。
5. 胶干后托稳底座，向下打开盖板，用可移胶点固定茶蜡，再用纸胶带封底。每次换灯都检查铰链与封口。详见[逐件说明与自检](REPORT.md)、[多视图](preview_sheet.png)和 [GLB 模型](model.glb)。

**只用低温电池 LED，严禁明火。** 刀具、打孔、灯具和电池均由成人操作。选带螺丝锁紧电池盖的成品灯，防止儿童接触纽扣电池。不让灯在无人看管时工作。红灯笼与石灯为装饰件。预览以发光材质模拟夜景，实际透光来自镂空衬纸窗。尚未实体试装。

## Build a small evening street scene

A single battery light sits on a hinged floor panel below two shoji windows. The tiled gable roof has a separate folded ridge and cut fascia. A three-panel indigo noren, a red hexagonal pendant, stone steps, a garden lantern and a cross-slotted maple frame the entrance. Architectural paper lights and miniature streets inspired the theme. The artwork, nets, geometry and build code were designed for this project.

The model measures approximately **155 × 130 × 165 mm** in width, depth and height. Allow **3–4 hours plus drying time**. This advanced family build includes 21 main pieces, three optional supports, 56 glue tabs with matching targets and four flat joins. The estimated materials budget is CNY 13.35 before printing, tools and shipping.

1. Print either the [colour edition](papercraft_a4_color.pdf) or the [colouring edition](papercraft_a4_coloring.pdf) on six single-sided A4 sheets of 160–200 gsm card at actual size. Measure the 50 mm rule on sheet 1. Colour and score before cutting. Use the [assembly diagram](assembly_guide.png) to match P numbers to parts. Pair circled numbers, copying targets to the back when necessary. Cut the outer contours and marked slits. Dashes indicate mountains and dash-dot lines indicate valleys, viewed from the printed side.
2. Cut three sides of the P1 hatch, keeping the rear hinge. Close P2 and glue its four feet outside the octagon. Stack P3 and P4 against the entrance. Fold P22–24 into inverted channels. Glue the long ones under the deck beside the hatch and the short one to the moving panel only.
3. Adults cut the 32 panes marked × in P5. Back each bank with 38 × 42 mm vellum. Close P5–8 with seams 14–17, then mount feet 10–13. Fit P10 and P11 under P9 before fixing 20 to the wall. Centre P12 across the gables. Glue the outer wings of P13 and add P14–15 to the eaves.
4. Assemble the left garden lantern from the bottom up in the order P17, P16, P18, P19. Fold and laminate each maple blank, widen the slots to the doubled card thickness when dry, interlock P20 and P21 and attach the feet on the right.
5. Support the hatch and open it downwards. Fit one **Ø38 mm cool battery LED tea light with a maximum overall height of 30 mm**. Secure the light with removable dots clear of the switch and tape the hatch closed from below. Remove the light before transport. **Never use a flame.** Adults handle blades, lights, batteries and small parts. Use a screw-secured battery compartment and keep coin cells away from children. Switch off when unattended.

The [renders](preview_sheet.png) and [GLB](model.glb) simulate glowing windows. The pendant and stone lantern are decorative. Only the cut and backed panes transmit the intended light. Digital checks passed. No physical build, load or brightness test has been performed.

## 复建 / Rebuild

在空的项目目录内保留 `output/src/` 这一层级。安装 Blender 5.3、Python 3.11、`src/requirements.txt` 列出的包及系统 Noto CJK 字体。使用独立目录复建，以免覆盖现有输出。字体路径见 `pattern.py` 和 `finish.py`。脚本无需联网、账号或密钥。

Keep the distributed `output/src/` layout in a fresh directory. Use Blender 5.3 on PATH, Python 3.11 with the versions in `src/requirements.txt` and system Noto Sans CJK Regular and Noto Serif CJK Bold TTC files under `/usr/share/fonts/opentype/noto/`. Run from the parent of `output`. Set `PYTHON` to your prepared interpreter if needed.

```sh
sh output/src/rebuild.sh
```

`make.py` uses `pattern.py` and `details.py` for the original rigid panel layouts, artwork, seam checks and UV map. `studio.py` creates the Blender model, GLB and Cycles renders. `finish.py` assembles the guides, verifies the actual PDF images and writes the manifest. If installed, the separate `papercraft` CLI also runs a 160-triangle reference unfold under `work/auto/` and checks the final manifest. The precision edition is generated from the source panels to preserve the hinge, tabs and printable artwork. Documentation, licence and BOM are maintained as text files. Render pixels can vary by platform.

## 开源 / Licence

Copyright © 2026 Creative Guild Contributors. 本项目的原创纸样、图案、模型、代码和说明以 [MIT](LICENSE) 许可发布。可修改、分发与商用，请保留许可及版权声明。未附第三方产品设计、品牌标识、字体文件或商用灯具电路。

The original nets, art, model, code and documentation are released under the [MIT License](LICENSE). Retain the copyright and permission notice in copies and substantial portions. External software and fonts retain their own licences. The kit uses a purchased LED light and requires no custom electronics.