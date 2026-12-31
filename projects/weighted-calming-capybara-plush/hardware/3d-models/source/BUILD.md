# Rebuild CC40 · 复现记录

Use a fresh working directory. `KIT` below refers to the unpacked folder containing `README.md`. Python 3.11 was used with NumPy 2.4.6, SciPy 1.17.1, Shapely 2.2.0, ezdxf 1.4.5, trimesh 5.2.5 and Pillow 13.0.0. The supplied images used Noto Sans CJK SC installed in Linux. No network, keys or external assets are needed. Blender 5.3 and the host's `plush` CLI are external tools. The pattern-only build works without them.

## Independent pattern build · 独立重出纸格

Run from the kit root in an environment with the Python packages above. Use `plushpython` in place of `python3` on the drafting host. The destination must be new.

```sh
KIT="$PWD"
python3 -I source/rebuild.py ../cc40-copy --revise source/revise.json
```

The replay uses vertex IDs, face UVs and sewing stations in `source/base`. The solver walks each physical edge once, applies the longitudinal/transverse compensation, and constrains the incident patterns to that common length. It then stabilizes the zipper line. `draft.py` adds the auxiliary pieces. `finish.py` and `plot.py` rebuild the 7 mm offsets, markers, registrations, DXF, PLT, SVG, JSON and PDF. The standard neutral JSON was replayed in a fresh directory. All non-DXF pattern files matched byte for byte. DXF coordinates and layers matched exactly, with new creation and modification times.

For a revised pattern, edit a copy of `revise.json`. `global.warp_scale` multiplies the longitudinal edges and `global.weft_scale` multiplies the end circumferences. These are relative factors on the shell only. The zipper stays at 200 mm. For eye-only changes adjust the two mirrored anchors in `draft.py`. Check print clearances and seam lengths again after changes. The assembly renders and simulation describe the original revision.

## Full host workflow · 原始建模、求解和出图

Set `KIT` first, then work outside it. All output paths below are relative to the new project directory. The host CLI and Blender must be on PATH. To rerender without the host CLI, copy `engineering/shell_uv.blend` to `work/02_seams.blend` and `source/base/{grid,pressure}.json` to `work/`, create `output/renders` and `output/engineering`, and run the three studio/insert commands. `shell.py` alone recreates the seamed, unwrapped-ready quad loft from dimensions.

```sh
KIT="$PWD"
mkdir ../cc40-full && cd ../cc40-full
mkdir -p work output/engineering output/renders
S="$KIT/source"
blender -b --python-exit-code 1 -P "$S/shell.py"
plush remesh work/loft.blend --out work/01_remesh.blend --height 166 --skip-remesh
plush unwrap work/01_remesh.blend --out work/patterns_raw.json --method MINIMUM_STRETCH --save-blend work/02_seams.blend
blender -b work/02_seams.blend --python-exit-code 1 -P "$S/extract.py"
blender -b work/02_seams.blend --python-expr 'import bpy,mathutils,os;m=bpy.data.objects["PlushBody"].data;m.transform(mathutils.Matrix.Scale(.01,4));bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("work/solver.blend"))'
blender -b work/solver.blend --python-expr 'import bpy,os;bpy.ops.export_scene.gltf(filepath=os.path.abspath("work/before.glb"),export_format="GLB")'
plush sim work/solver.blend --out-dir work/dm085 --pressure 0.85 --frames 24
plushpython -I "$S/pressure.py"
blender -b work/02_seams.blend -t 6 --python-exit-code 1 -P "$S/studio.py" -- full
blender -b -t 6 --python-exit-code 1 -P "$S/insert.py"
plushpython -I "$S/insert_card.py"
OPENBLAS_NUM_THREADS=1 plushpython -I "$S/balance.py" "$S/revise.json"
plushpython -I "$S/draft.py"
plush pattern work/ready.json --out work/native --fabric cotton_canvas_280g --seam-allowance 7 --revise "$S/revise.json"
plushpython -I "$S/finish.py"
(cd output && plush check patterns/pattern_manifest.json --sim engineering/sim_report.json --out check_report.json)
plush render output/patterns/pattern_manifest.json --out-qa work/qa_sheet.png --out-guide work/assembly_guide.png --views output/thumbnail.png output/renders/side.png output/renders/bottom.png
plushpython -I "$S/guide.py"
plushpython -I "$S/verify.py"
```

The neutral canvas preset is used only for its 1.00 × 1.00 factors in the intermediate CLI run. Do not apply a non-neutral adjustment a second time to `work/ready.json`. The last exporter restores the constrained curves instead of the generic corner smoothing, reads the intermediate IDs, allowances and quantities when present, then produces the mixed-fabric files. Only `output/patterns` is for cutting. `guide.py` retains engine images in `work/engine_*` and lays out readable Chinese sheets. The final JPEG-free GLBs use metres. The UV construction file uses numeric mm and the intermediate solver uses decimetres. The `*_mm` keys in `solver_dm_raw.json` contain solver units as emitted by the CLI. Use `sim_report.json` for dimensions derived directly from exported vertices. Blender may produce minor numerical or rendering differences across CPU builds.

To recheck the delivered files without generating anything, use `plush check patterns/pattern_manifest.json --sim engineering/sim_report.json` from the kit root. To run the independent reader, make a scratch directory containing `work/` and a full copy of the kit named `output/`, then run `python3 -I output/source/verify.py`. This also writes the PDF vector inspection previews under `work/` and replaces the scratch copy of `engineering/readback.json`.
