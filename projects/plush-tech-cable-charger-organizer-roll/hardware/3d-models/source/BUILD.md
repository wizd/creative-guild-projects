# Rebuild CB112 / A · 复现说明

在发布包副本的根目录运行。使用经过审核的本地工具，脚本不联网。`plushpython` 可由配好下述依赖的 Python 3.11 替代。打板与双态建模可以单独运行，无需专用 `plush` 命令。目标为等尺寸几何复现，PDF 时间戳、DXF 句柄和渲染采样可能变化。

Run these commands at the package root in a working copy. Use Python 3.11 with the supplied dependency versions and Blender 5.3. The scripts read only local inputs and overwrite the corresponding generated files. Geometry is reproducible. File timestamps, handles and render noise can differ.

```sh
python3 -I source/pattern.py --revise source/revise.json
python3 -I source/guide.py
blender -b -t 6 --python-exit-code 1 -P source/studio.py
python3 -I source/verify.py
```

- `draft.py` contains conditioned blank sizes, U radii, compartment positions, elastic spans, quilting and the cloud. `pattern.py` consumes those dimensions and the included SLIM island metrics, validates the blank areas, applies specific allowances and emits the interchange set. All pieces are independent flat panels. The virtual layout uses millimeters. `source/patterns_raw.json` is Blender's island data before contour trimming. Its automatic anatomical names carry no product meaning.
- `guide.py` requires Noto Sans CJK Regular and Bold TTC files under `/usr/share/fonts/opentype/noto`, or point `CB_FONTS` at their directory. The compact guide generated alongside the full guide is optional. The CAD plots contain no fonts. Small panel labels on the masters are vector outlines. Font software is not redistributed.
- `studio.py` creates the two display groups in meters and renders the cover on CPU. Append `-- preview` for a quick half-size proof only. `scene.blend` is editable. `blocks_uv.blend` retains the engineering grids in millimeter-number coordinates. `coupon.blend` is the separate closed 6 mm test panel in meters. `verify.py` reads the actual DXF / HPGL / SVG / PDF / GLB files and records `qa/inspection.json`. The coupon is not a production template.
- `source/revise.json` is neutral by default. Only enlarge P01 and P03 together for quilting loss. Example for a 318 mm result at 320 mm target, `{"pieces":{"P01":{"scale_x":1.006289},"P03":{"scale_x":1.006289}}}`. Save as `sample.json` and run `python3 -I source/pattern.py --revise sample.json --out trial`. Check sheet clearances and trim back to the original after quilting. For changes to nominal sizes, edit the source dimensions, seams, placement and sheet layout together, then rebuild the SLIM data. Trial dimensions beyond available clearance intentionally stop generation.

## Optional factory audit / 原工程复核

仅重做上游展平和专用门禁时需要 Opus Plush CLI。以下在发布包副本根目录执行。`.blend` 毛坯保留手工四边面。改变坯样尺寸后，须按新最大高度更新 `--height`，并将 `audit/patterns_raw.json` 核对后更新至 `source/` 再按上方命令重制。`audit/baseline` 是通用等缝份比对稿，不能送裁。`plush render` 原图用于检查，成品中文图由 `guide.py` 单独生成。

```sh
mkdir -p audit
(cd audit && blender -b --python-exit-code 1 -P ../source/blocks.py)
plush remesh "$PWD/audit/blocks.blend" --out audit/01_remesh.blend --height 210 --skip-remesh
plush unwrap audit/01_remesh.blend --method MINIMUM_STRETCH --out audit/patterns_raw.json --save-blend audit/02_seams.blend
plush pattern audit/patterns_raw.json --fabric cotton_canvas_280g --seam-allowance 6 --revise source/revise.json --out audit/baseline
plush sim audit/coupon.blend --pressure 0.15 --frames 16 --out-dir audit/sim_si
plush check patterns/pattern_manifest.json --out qa/check.json
plush render patterns/pattern_manifest.json --out-qa renders/qa_sheet.png --out-guide audit/auto_guide.png
```

For a repeated pressure run, use `audit/sim_si/model_inflated.glb` in place of `qa/coupon.glb` in a copy of the project. The simulation script labels raw Blender units as mm even for this SI coupon. The independent check multiplies the glTF meter coordinates by 1000 and remaps axes. Review thickness in `qa/inspection.json` before using any simulation result. This check has no bearing on safe compression of a battery.
