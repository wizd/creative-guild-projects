# Clockwork Owl · 几何机械发条猫头鹰立体纸模

Creative Guild · Batch 2 · #46 · `papercraft` · `mechanical-owl-automaton-papercraft` · MIT

![Clockwork Owl on its paper perch](thumbnail.png)

[彩色版 / Colour](papercraft_a4_color.pdf) · [涂色版 / Colouring](papercraft_a4_coloring.pdf) · [拼装图 / Assembly](assembly_guide.png) · [多视图 / Views](preview_sheet.png) · [3D / GLB](model.glb) · [物料 / BOM](BOM.csv) · [工程报告 / Report](REPORT.md)

## 中文

这只小猫头鹰把几何动物纸雕和可动纸艺结合起来。十二棱护目镜围着刻度虹膜，胸口和肩部印有黄铜齿轮。长羽向后折，短羽向前叠，在深海蓝翼尖间留出层次。树枝下的双孔钥匙是装饰件。用手轻转头壳，头底的纸轴会在两片纸环内转动。

**规格**　展开姿态约宽 199.3 × 深 94 × 高 220 mm。选一版印 7 张 A4，300 DPI，24 个裁片，141 个制作面，163 组数字接缝。精细级，建议 12 岁以上与成人合作，约 4.5 小时，晾胶与涂色另计。材料估算 10.90 元，工具自备。

1. 用 160–200 g/m² 卡纸单面按 100% 打印。先量 50 mm 校准尺。线稿先涂色，剪前在背面抄下裁片号与边号。请成人处理刀具和小孔。
2. 粗实线剪开，短虚线山折，点划线谷折，× 挖空。同号舌片贴到接收边背面。先拼 P1–P4 底座、木段和钥匙，再封 P5–P8 躯干。
3. P9 两环和 P8 同心粘合。P10 折成十六棱轴，试插后取出，只把内折 S 舌粘在 P18 的定位圆内。P18 留完整。P11、P13 长羽贴胸，P12、P14 短羽叠于根部。
4. 组 P15–P19 头壳，P20、P21 做镜眼，P22 用 B 舌贴在两眼之间，P23、P24 贴镜框上缘。晾干后放入纸轴，手动左右各转 90°。轴身和孔壁保持干燥，拿取时托住底座。详见 [逐步说明](REPORT.md)。

数字检查已通过。未经实物打样，转角来自几何设计，纸厚与胶量会影响实际转动。模型的 `Turn head` 父节点可在 3D 编辑器内绕竖轴旋转。没有电机、弹簧或自动上弦机构。

## English

**Clockwork Owl — Low-Poly Geometric Articulated Owl 3D Papercraft**

The design draws on faceted wildlife sculpture and kinetic paper kits. Brass gear motifs, a pair of twelve-sided goggle housings and overlapping deep-blue feathers frame a hand-turnable head. The owl sits on an octagonal branch above a decorative winding key. The key and gears are ornamental. The wings hold a folded pose.

The assembled design measures **199.3 W × 94 D × 220 H mm**. Each 300 DPI edition has seven A4 pages, 24 cut pieces, 141 paper panels and 163 numbered seams. Allow about 4½ hours plus drying and colouring time. This detailed project suits ages 12+ with adult help. Estimated consumables for one colour build cost CNY 10.90, excluding tools and shipping.

1. Choose either PDF. Print one-sided at actual size on 160–200 gsm card. Check the 50 mm bar before printing the rest. Colour first. Copy part IDs and outside seam numbers to the reverse in pencil before cutting. An adult should handle blades and small openings.
2. Score folds before cutting. Solid outer line means cut, dashed means mountain, dash-dot means valley. Remove the five areas marked ×. Keep the S circle intact. Glue each numbered tab behind its matching edge. Left and right refer to the front view.
3. Close P1–P2 with the patterned deck on top. Wrap the branch P3, claws forward, and mount it centrally. Fix the lower key stem P4 to the front right of the plinth. Join breast P5 and mantle P6, close with P7 below and P8 above. Centre the body on the branch.
4. Fold P9 into a shallow bearing. Align its two holes with P8 and glue around the outer rim. Close the spindle P10 at seam 89, dry-fit and remove it. Turn its S tabs inward and attach them to the printed underside of P18. Keep the spindle and bores free of glue.
5. Mount long wings P11 and P13 on the chest pads, angled back about 14°. Layer P12 and P14 over their roots, angled forward about 10°. Glue only the roots. Join P15–P17, fit P18 underneath and leave P19 open until the face is attached.
6. Form P20 and P21 with the highlights at upper left. Centre each on its marked circle. Close the bill P22 at seam 163 and secure the B tabs to the diamond. Attach P23 and P24 along the upper goggle rims, tips pointing out. Close the crown. Once fully dry, lower the head onto the bearing. Turn gently up to 90° each way. Carry by the base because the head lifts off.

The 22.5 mm spindle runs in two nominal 24 mm holes. Digital checks cover panel overlap, scale, file integrity and geometric clearance. A physical prototype has yet to be built. Paper thickness, cutting accuracy and glue affect the fit. The embedded GLB head assembly can be rotated about the vertical axis in a 3D editor.

## 从源码构建 / Rebuild from source

在独立空目录运行下列命令。已验证环境为 Linux、Blender 5.3.0、Python 3.11、`src/requirements.txt` 所列库及 Debian 字体 `fonts-liberation`、`fonts-noto-cjk`。将 `KIT` 换成解压后含 README 的绝对路径，`PYTHON` 指向已装依赖的解释器。脚本不联网。构建结果写入当前目录下的 `work/` 和 `output/`。

Run from a new empty directory with `blender` on PATH. Set `KIT` to the extracted project directory containing this file. Use a Python 3.11 environment with the versions in `src/requirements.txt` and the Debian fonts above. The script runs offline and writes local `work/` and `output/` directories.

```sh
KIT=/absolute/path/to/mechanical-owl-automaton-papercraft
PYTHON=/absolute/path/to/venv/bin/python sh "$KIT/src/build.sh"
```

`owl.py` defines the paper surfaces, tabs and join graph. `layout.py` unfolds and nests them in millimetres. `printkit.py` draws the plates. `studio.py` builds the raw and textured meshes and renders the views. `sheets.py` writes both PDFs. `gallery.py` composes the guide and cover. `verify.py` checks the resulting files. If the host `papercraft` command is installed, the script also runs its prep, reference unfold and final manifest check. The 36-page reference triangulation stays in `work/reference/`. The public seven-page templates use the original panel boundaries. The project builds without that host command. Render pixels may vary across Blender builds.

## 授权 / Licence

Copyright © 2026 Creative Guild Contributors. [MIT License](LICENSE).

本项目仅借鉴海外众筹纸艺的品类与交互思路。几何结构、纹饰、制图代码与文档均独立原创。修改、再发行和商用时保留版权与许可文本。外部软件及系统字体各自遵循原许可。

The geometry, illustrations, generation code and documentation were independently designed for this project. The MIT licence permits reuse, modification, distribution and commercial use with the copyright and licence notice retained. External tools and system fonts retain their respective licences.