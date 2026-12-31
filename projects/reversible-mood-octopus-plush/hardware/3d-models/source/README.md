# 重建和小改版

本目录与上一级 `patterns/` 保持相对位置。所有脚本均以启动目录为基准。在空目录执行，保留原版。坐标为 mm，二维 y 向上，三维 Z 向上、正面朝 −Y。Python 依赖为 NumPy、SciPy、Shapely 2、Matplotlib、ezdxf、Pillow、trimesh。脚本引用 Linux Noto Sans CJK 字体，其他系统可调整字体路径。`plushpython` 可换为已具备这些包的 Python。`plush` 与 Blender 属外部工具，未打包。

## 用随包几何重导

将 `SRC` 设为本目录绝对路径。第一条命令按现有 `pattern_manifest.json` 中的净缝及裁线重新排版，不需要专用 CLI。第二条追加绣稿和成本表。

```bash
python3 "$SRC/build.py"
python3 "$SRC/extras.py"
```

## 从补偿前母版改尺寸

另开空目录，需有 `plush` 和上列 Python 环境。原版以 `revise.json` 为参数。`height_example.json` 仅用于演示八片头壳纵向同时加 2%。

```bash
plushpython "$SRC/build.py" --plush --revise "$SRC/height_example.json"
plushpython "$SRC/extras.py"
```

`build.py` 调用 `plush pattern`、`finish.py`、`plush check` 和 `plush render`。正式数字交付读取 `output/patterns/`，`work/base/` 仅为中间计算。配缝误差超过 0.5 mm、页幅装不下或周长覆盖不完整时，断言会中止。保留断言，避免使用 Python 的 `-O`。纵向改版后净缝和外轮廓随之变化，五官以局部坐标定点，复看眼距、相对高度和打样标注。大改时重算 `prepare.py` 内根部净长与导出标注，并同步更新中文图、模拟和 BOM。`sheets.py` 和 `extras.py` 带首版文字参数，不会自动推算材料单价或目标物理尺寸。

## 从三维模型追溯

在另一个空目录创建 `work`、`output/patterns`、`output/renders`。`shell.py` 建双头展开壳，`studio.py` 建套叠示意。以下记录 5.3 工具链的操作顺序。`slim.json` 和 `abf.json` 是两种展开快照，`prepare.py` 按本版岛及顶点次序取对称母片。重展平后若顶点起点、旋向或岛序有变，先重新核图再改索引。需要稳定重建时直接使用随包的 `patterns_raw.json`。

```bash
blender -b -P "$SRC/shell.py"
plush remesh work/00.blend --height 300 --skip-remesh --out work/01_remesh.blend
plush unwrap work/01_remesh.blend --method MINIMUM_STRETCH --out work/slim.json --save-blend work/02_seams.blend
plush unwrap work/01_remesh.blend --method ANGLE_BASED --out work/abf.json --save-blend work/abf.blend
plushpython "$SRC/prepare.py"
plush pattern work/patterns_raw.json --out work/base --fabric crystal_velvet_1_5mm --seam-allowance 7 --revise work/revise.json
plushpython "$SRC/finish.py"
plushpython "$SRC/extras.py"
plush sim work/02_seams.blend --out-dir work/sim --pressure 0.22 --frames 20
plush sim work/02_seams.blend --out-dir work/sim_firm --pressure 0.45 --frames 20
(cd output/patterns && plush check pattern_manifest.json --sim ../../work/sim/sim_report.json --out ../../work/check_report.json && plush render pattern_manifest.json --out-qa ../../work/qa_sheet.png --out-guide ../../work/assembly_guide.png)
blender -b -P "$SRC/studio.py"
plushpython "$SRC/review.py"
plushpython "$SRC/sheets.py"
```

`review.py` 针对首版的原始模拟 GLB 将节点单位从毫米换算为米，检查 PDF、DXF 和 PLT。`sheets.py` 依照最终 JSON 重新排制中文工艺图。若更换模型尺度或模拟工具，先确认单位，避免重复换算。仅重导纸格时不用运行这两项。项目自己的脚本、纸样、模型和文档按上一级 MIT 许可提供。外部软件、字体及依赖保留各自许可。
