# Rebuilding PillowTab 110 / 复现说明

Run from a fresh copy of the project root containing `source/` and `patterns/`. Generators overwrite the matching outputs. All 2D coordinates are millimetres. `PILLOW_WORK` defaults to `../work` relative to that root. Set it to a fresh location to avoid stale inputs. No network, private assets or keys are needed.

请在项目副本根目录执行，保留发布版。以下命令使用 Bash 和独立的临时目录。重建纸格不需要专用命令行工具。验证环境为 Python 3.11、NumPy 2.4.6、Shapely 2.2.0、ezdxf 1.4.5、Matplotlib 3.11.2、Pillow 13.0.0、trimesh 5.2.5 和 SciPy 1.17.1。Blender 使用 5.3.0。`plushpython` 可代替下文的 `python3`。

## Portable CAD / 独立生成

```bash
export PILLOW_WORK="$PWD/build"
mkdir -p "$PILLOW_WORK" patterns renders qa
python3 -I source/draft.py --standalone
python3 -I source/cad.py
python3 -I source/verify.py
```

`geometry.py` 求解角度，`draft.py` 用保留的 `abf.json` 复核六片主壳面积与周长并重建定向净线。`cad.py` 导出所有加工格式。`verify.py` 从落盘文件回读。单独重建时已验证 SVG 和 PLT 与发布版逐字节一致。DXF、PDF 等容器可能含时间或不同文件标识，按几何校验。`sheets.py` 生成中文图示，需要 `renders/stand.png` 与 Noto Sans CJK 常规、粗体 TTC 字库，默认 Linux 路径，可通过 `PT_FONT` 和 `PT_FONT_B` 指定同类 TTC。

## Blender / 静态模型与摄影棚

```bash
python3 -I source/art.py
blender -b -t 6 --python-exit-code 1 -P source/studio.py
python3 -I source/verify.py
python3 -I source/sheets.py
```

`source/02_abf.blend` 保存了毫米数值的原始缝边网格及 UV。`source/pressure_mm.glb` 是用于还原顶点位置的内部缓存，数值单位为 mm，勿作为展示文件。`studio.py` 将压力结果匹配回四边网格，增加表面平滑、口袋、提带、笔环、拉链和挡槽，按米输出 `model.glb`。`scene.blend` 内含示意设备和已打包的原创屏幕插画。`model_inflated.glb` 是修正为米的裸壳模拟，未加附件。Blender 预览可在脚本命令末尾加 `-- --quick`，会重写 `model.glb` 并在工作目录生成试图。

## Full production pipeline / 可选全链复算

以下从零建壳的流程需要另备支持 `remesh`、`unwrap`、`sim`、`pattern`、`check`、`render` 的 Opus Plush 命令行环境。工具本身未随 MIT 项目再分发。在项目根使用默认 `PILLOW_WORK=../work`，或使用下方显式目录。`--skip-remesh` 保留已程序化构建的 936 个四边面及缝边。若需重现算法对比，在 ABF++ 前再以 `MINIMUM_STRETCH` 展开并另存为 `slim.json`。

```bash
export PILLOW_WORK="$PWD/build-full"
mkdir -p "$PILLOW_WORK/sim" patterns renders qa
blender -b --python-exit-code 1 -P source/geometry.py
plush remesh "$PILLOW_WORK/00_quad.blend" --out "$PILLOW_WORK/01_remesh.blend" --height 151.8595861 --skip-remesh
plush unwrap "$PILLOW_WORK/01_remesh.blend" --method ANGLE_BASED --out "$PILLOW_WORK/abf.json" --save-blend "$PILLOW_WORK/02_abf.blend"
plush sim "$PILLOW_WORK/02_abf.blend" --out-dir "$PILLOW_WORK/sim" --pressure 0.06 --frames 24
plushpython -I source/draft.py
plushpython -I source/cad.py
plushpython -I source/art.py
blender -b -t 6 --python-exit-code 1 -P source/studio.py
plushpython -I source/verify.py
plush check patterns/pattern_manifest.json --sim qa/sim_report.json --out qa/check_report.json
plush render patterns/pattern_manifest.json --out-qa "$PILLOW_WORK/engine_qa.png" --out-guide "$PILLOW_WORK/engine_guide.png"
plushpython -I source/sheets.py
```

The initial pressure run used the same geometric cage with SLIM UVs. The production seam measurements use the ABF++ pass. UVs do not provide stiffness or pressure calibration. The packaged pressure cache preserves the frame used for the cover. The full workflow uses `plush pattern` as an intermediate, then applies the accessory placements, continuous seam IDs, separate material markers, tiled templates and polyline annotations. Only the final `patterns/` files are release artifacts.

## Revision / 首样返修

在副本中将 `source/revise.example.json` 复制为 `$PILLOW_WORK/revise.json`。仅支持 `span_factor`，按目标轴宽 ÷ 首样轴宽设置，建议首轮只调 1%–2%。不要给不相配的两端单独放码。适用于做新纸格，修改后重估拉链和芯长，图文和 3D 展示保持 R1 名义尺寸。

```bash
cp source/revise.example.json "$PILLOW_WORK/revise.json"
python3 -I source/draft.py --standalone --revise "$PILLOW_WORK/revise.json"
python3 -I source/cad.py
python3 -I source/verify.py
```

在 Opus Plush 环境去掉 `--standalone` 即会同时调用 `plush pattern --revise`。项目脚本先把统一宽度修正作用于共边，再生成裁切路径。直接只跑底层 `plush pattern` 不会理解 `span_factor` 或保留专用标记。保持总幅宽，确认无碰片后再运行 `plush check`、`plush render` 并人工核图。若要修正倾角，先测实物受压直径并试换不同粗细的圆条。修改 `r`、`inset` 或 `angles` 会影响全部截面，此时须重算建模、归一高度、展开、纸格、排料及定位图，不能复用旧缓存。
