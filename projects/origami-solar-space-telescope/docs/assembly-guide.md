# OrigamiScope · 折纸展开式深空望远镜纸模

**Creative Guild · Batch 2 · #44**  
`origami-solar-space-telescope` · `papercraft` · MIT

![OrigamiScope 纸模展开状态 / Deployed paper telescope](thumbnail.png)

## 中文

把 18 片镜子分到两扇活动翼和一块固定镜架上，试试只用两条折线能让几片镜子一起转动。这个亲子 STEM 项目借鉴分段式空间望远镜和折纸太阳能翼的展开理念，采用原创纸结构、镀金效果印纹、银紫渐变和星空底座。纸镜用于演示结构，不能成像或观测太阳。

### 从这里开始

- 选 [彩色直打版](papercraft_a4_color.pdf) 或 [黑白涂色版](papercraft_a4_coloring.pdf)，每版 8 张单面 A4。用 160–200 g/m² 哑光白卡，按实际大小 100% 打印。先量第一页 50 mm 标尺，关闭适合页面及无边距放大。
- 打开 [分色装配图](assembly_guide.png) 和 [图文操作说明与自检](REPORT.md)。[四视图](preview_sheet.png) 展示正面、斜视、高角度和背撑。用支持 glTF 动画的查看器播放 [model.glb](model.glb) 中的 6 秒双翼演示。
- 展开尺寸约 **209.6 × 144.8 × 135 mm**，顺序为长、宽、高。每版含 39 个裁片、35 对胶舌和 18 片可选独立镜片。难度较高，建议青少年或有成人协助的亲子家庭，预留约 3 小时，另计涂色和干燥。
- 材料见 [BOM.csv](BOM.csv)。按国内散买预算估算，单套彩色纸张、耗墨和一瓶白胶约 ¥10.10，含三种可复用工具约 ¥19.90。价格未实时询价。

### 五步组装

1. 按深色最外实线剪，虚线山折，点划线谷折。内侧细纹留作装饰。把 P1、P2 分别折成盒，将 P2 居中贴在 P1 上。
2. 大罩在下，长尖朝向底座铭牌。按 **P3 → S3 → P4 → S4 → P5 → S5 → P6 → S6 → P7** 叠装。每个 S 条折成 4 mm 高的扁管。四角轻折，四周留空。
3. 先将 P8 平放，装背板 P8B、P9 镜片和 P10 中心塔。P9 按列从上往下贴，避免遮住两侧翼轴。入门时可直接使用 P8 上印好的阵列。
4. P14 与 P14B 白背相贴，28 在上。将 P11、P12、P13 折成槽形梁，主镜端依次对 27、29、31，副镜端对 28、30、32。把 P8L、P8R 接在背板两侧。
5. 让主镜面朝长尖，脚 19、21、23 对准 P7。待胶干后捏住固定镜架，轻推左翼向后、右翼向前，再缓慢展平。请成人负责精细剪裁和压痕，小件远离幼儿。

**观察题**　哪 6 片镜子会动？将一条边角料折成 U 槽，与平纸条比较，哪一条更能抗弯？真实遮阳罩通过隔开多层薄膜减少热传递，纸层只能展示这种布局。

## English

### OrigamiScope: Deployable Hex-Mirror Space Telescope 3D Papercraft

A family engineering build inspired by segmented space telescopes and folding solar wings. An original paper mechanism carries three gold-effect hexagons on each wing and twelve on a fixed frame. Three U-channel struts hold a secondary mirror in front of a central instrument tower. Five silver-violet kites float above the spacecraft bus and star-field stand. The paper optics are decorative. Never use the model to look at the Sun.

**Print one edition** · [Full color](papercraft_a4_color.pdf) or [coloring sheets](papercraft_a4_coloring.pdf). Each has eight single-sided A4 pages at 300 dpi. Choose 160–200 gsm matte cardstock, actual size, 100% scale. Disable fit-to-page and borderless enlargement. Measure the first 50 mm bar before continuing. Color before cutting. Use the [exploded guide](assembly_guide.png), [four views](preview_sheet.png) and [animated GLB](model.glb) alongside the sheets. Select the six-second clip in a glTF animation viewer.

**Specifications** · Deployed length × width × height is approximately 209.6 × 144.8 × 135 mm. The detailed build uses 39 cutouts including 18 optional tile overlays, with 35 numbered tab pairs. Allow about three hours plus coloring and drying. This is an advanced project for teens or children building with an adult. Small parts and precision cuts require adult supervision. [BOM](BOM.csv) lists estimated small-quantity costs in CNY.

1. Cut around each dark outer contour. Dash lines are mountains and dash-dot lines are valleys, viewed from the printed side. Keep the fine panel details intact. Fold the two boxes P1 and P2, then glue the bus to the marked rectangle on the stand.
2. Align the long tips with the nameplate. Work up from the largest shield. Alternate P3 through P7 with sleeves S3 through S6. Each sleeve is 4 mm high. Bend front and rear tips slightly up and side tips down. Leave all outer edges free.
3. Align P8B with the lower edge on the back of P8. Attach P9 overlays from top to bottom in each column, leaving both hinge lines clear. The printed array also works on its own. Fit tower P10 to 25 and 26.
4. Join the plain backs of P14 and P14B with 28 at the top. Fold the struts into channels. P11 connects 27 to 28, P12 connects 29 to 30, and P13 connects 31 to 32. Fit the two triangular rear braces to 20 and 22. Left and right are defined from the gold face.
5. Mount feet 19, 21 and 23 on P7. Let the glue cure. Hold the fixed frame while gently moving the left wing away from you and the right wing toward you. Return both to the plane of the mirror. Digital checks cover geometry and movement. A physical print and fatigue test are still pending.

**Try it** · Count the moving hexagons. Compare a flat scrap strip with a U-folded one of the same length. Which one bends less when supported at one end?

## 源码复现 / Rebuild

在 Linux 下准备 Blender 5.3、Python 3.11、`src/requirements.txt` 中的包和系统字体。以下命令从解压目录运行，目标目录须为新目录。脚本只读取本项目源码并在本地构建，不依赖下载素材或账号。  
Use a Linux environment with Blender 5.3 on `PATH`, a Python 3.11 environment matching [requirements.txt](src/requirements.txt), and the system fonts below. Run the command from the extracted project root with a fresh destination name.

```sh
sh src/build.sh build-44
```

- `PYTHON` and `BLENDER` may point to absolute executable paths. The tested fonts were Liberation Sans Regular/Bold under `/usr/share/fonts/truetype/liberation/` and Noto Sans CJK Regular/Bold TTC under `/usr/share/fonts/opentype/noto/`, SC index 2. On Debian these are supplied by `fonts-liberation` and `fonts-noto-cjk`.
- `build-44/output/` contains the regenerated two PDFs, GLB, three PNGs and manifest. Documentation, license and BOM are maintained as plain project files. `build-44/work/` contains intermediate geometry, texture art, the QA contact sheet and Blender round-trip measurements.
- `BASELINE=1 sh src/build.sh build-with-cli` additionally runs the host `papercraft prep` and `unfold` reference pass when that CLI is installed. The custom cut nets, registration marks and overlap tests are in the published source, so the standard build works without that CLI. `papercraft check` runs automatically when available.
- [design.py](src/design.py) defines shared millimetre geometry, UVs and artwork. [sheets.py](src/sheets.py) packs prescribed nets and writes lossless A4 pages. [scene.py](src/scene.py), [motion.py](src/motion.py) and [plates.py](src/plates.py) produce the model, animation and plates. [verify_motion.py](src/verify_motion.py) and [verify.py](src/verify.py) read back the actual files. See the [manifest](papercraft_manifest.json) for measurements.

## 原创与授权 / License

本项目独立设计几何结构、机构简化、纹样、代码与文档，未使用第三方专有模型、商标图形或标志。无需电路和电池。按 [MIT](LICENSE) 开放复制、修改、再分发及商业使用，保留版权与许可声明。  
Original geometry, paper engineering, graphics, code and documentation. No proprietary models, third-party logos or electronic components are included. Released under the [MIT License](LICENSE), Copyright (c) 2026 Creative Guild Contributors. Retain the copyright and permission notice when redistributing. External build tools, fonts and libraries retain their own licenses.