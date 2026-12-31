# SproutPal · Build from source / 复现与改版

在空目录下放置完整交付包，目录名用 `output`，从其父目录运行命令。保留原版，另复制一份用于改版。脚本会重写副本中的同名输出。`work/` 是本地中间目录。无网络、无密钥、无第三方素材下载。

Use a fresh working directory with the entire distribution under `output/`. Run all commands from its parent. Keep a separate original copy. All units for drafting are mm. The product scene converts mm to metres. The marked engineering mesh uses Blender units of 1 mm.

## 1 · Portable pattern build / 独立重建纸格

Python 3.11.2 with NumPy 2.4.6, Shapely 2.2.0, ezdxf 1.4.5, Matplotlib 3.11.2, trimesh 5.2.5 and Pillow 13.0.0 were used. The optional Chinese sheets use NotoSansCJK-Regular.ttc and NotoSansCJK-Bold.ttc, SC index 2. Set `NOTO_CJK` to the font directory if needed. Matplotlib supplies the Latin typeface. 预装环境可将 `python3` 换为 `plushpython`。

```sh
mkdir -p work
python3 -I output/source/draft.py
python3 -I output/source/export.py
python3 -I output/source/sheets.py
python3 -I output/source/verify.py
```

`body.json` holds the four compensated 1:1 seam outlines from the original engine run. This path builds all 22 pieces directly from that editable data and the analytical constructions in `draft.py`. It uses the included `renders/lift.png` in step 9 and the supplied scene and simulation files in verification. It does not require the `plush` executable. The verification script reads the supplied factory check, independently remeasures the exported curves and updates `independent_readback`. Run section 3 for a fresh factory check after edits. The supplied case has 22 panels, 19 length comparisons and 12 pages. Update case-specific assertions and page layouts if the design changes substantially. PDF metadata timestamps and internal file identifiers can change between builds.

## 2 · Blender product scene / 完整产品渲染

```sh
mkdir -p work output/renders
blender -b -t 6 --python-exit-code 1 -P output/source/studio.py -- proof
blender -b -t 6 --python-exit-code 1 -P output/source/studio.py -- final
```

Blender 5.3 CPU Cycles. `proof` saves two low-resolution checks in `work/`. `final` builds the two parent objects, a shape key for the opening, a light rig and a camera. It exports the selected product meshes in GLB and saves the full fibre scene and both PNGs. Run section 1 to update the illustrated sheet after changes. For the main camera, open `scene.blend`, choose the active camera and render. For the lifted view, follow the final transform lines in `studio.py`.

## 3 · Rebuild the SLIM master and pressure preview / 重算工程母版

以下阶段需要另行提供的 Opus Plush CLI 和 Blender 5.3。未将工具本身纳入 MIT 包。独立路径使用随附的补偿净线，省去该依赖。`slim.json` 与 `bulb_seams.blend` 保留首版展开和标缝，可直接复查。`--skip-remesh` 在标准化时保留脚本已构建的干净全四边面和四条经线。换用不保留缝标的重拓扑会改变裁片数。

```sh
mkdir -p work
blender -b --python-exit-code 1 -P output/source/bulb.py
plush remesh work/00.blend --out work/01_remesh.blend --height 102 --skip-remesh
plush unwrap work/01_remesh.blend --method MINIMUM_STRETCH --out work/patterns_raw.json --save-blend work/02_seams.blend
plush sim work/02_seams.blend --out-dir work/sim --pressure 0.04 --frames 24
cp output/source/revise.json work/revise.json
plushpython -I output/source/draft.py seed
plush pattern work/aligned.json --out work/core --fabric crystal_velvet_1_5mm --revise work/revise.json
plush check work/core/pattern_manifest.json --sim work/sim/sim_report.json --out work/core-check.json
plush render work/core/pattern_manifest.json --out-qa work/core_qa.png --out-guide work/core_guide.png
plushpython -I output/source/draft.py build
plushpython -I output/source/export.py
(cd output && plush check patterns/pattern_manifest.json --sim ../work/sim/sim_report.json --out check_report.json && plush render patterns/pattern_manifest.json --out-qa ../work/engine_qa.png --out-guide ../work/engine_guide.png)
plushpython -I output/source/sheets.py
plushpython -I output/source/verify.py
```

`seed` aligns the SLIM islands to the pole axis and averages all four outlines. `build` reads the compensated outlines, then reconstructs the stitch pairs, notches, openings, drawings and mixed-material layout. `verify.py` attaches the conversion factor 0.001 to the simulation node only, leaving the raw mesh buffers intact. The final Chinese sheets use the same coordinates as `plush render` and reflow the small labels. Inspect `work/qa_sheet.png`, `work/assembly_guide.png` and `work/page*.png` before release.

## 4 · Physical adjustment / 实样返修

For a first repeat with the supplied SLIM data, copy `output/source/slim.json` to `work/patterns_raw.json`, copy `output/source/revise.json` to `work/revise.json`, edit the latter and resume at `draft.py seed`. To widen all bulb pieces by 2%, use the following as an example only.

```json
{"global":{"weft_scale":1.02,"warp_scale":1.0},"pieces":{}}
```

原始经纬系数 0.96、1.03 由 CLI 面料库施加。上面的增量只作用于球茎。不要再次缩放成品 DXF 或改变固定缝份。`draft.py` 中 `pair` 在缝差超 0.5 mm 时拒绝继续。结构件在 `draft.py` 内同步改上下半径、斜长、底圆及口围，另检查 `export.py` 页面是否容纳新版尺寸。若改变目标造型，同步修改 `studio.py`、`bulb.py` 的尺寸和自检目标，重新跑模拟、出图和实缝。只改脸部绣位可直接调整 `draft.py` 的 A1 局部坐标。重做检查后同步工程报告、BOM 和缩略图。
