# DeckCozy · Rebuild / 复现手册

在工程副本的根目录运行。写入同名文件前请先保留原版。脚本不需要网络、令牌或外部模型。`python` 指向含下列包的环境，本次用 `plushpython -I`。`-I` 使用隔离模式。

Run from a copy of the release root. Commands overwrite generated files. No remote assets or credentials are needed. The supplied patterns and models work without Opus Plush.

## 1 · 纸格 / Standalone pattern generation

实跑环境为 Python 3.11.2、NumPy 2.4.6、Shapely 2.2.0、Matplotlib 3.11.2、ezdxf 1.4.5、Pillow 13.0.0、trimesh 5.2.5。详见同目录 `versions.txt`。2D 脚本使用 Python 标准库、NumPy、Shapely、Matplotlib 与 ezdxf。`sizes.json` 每行依次为设备宽、进深、厚度及缝线圆角半径，单位 mm。主版由平面与可展侧壁的解析尺寸直接构造，圆角每象限 32 段。`qa/*/abf.json` 给原版提供独立展平指标。

```sh
python -I src/pattern.py
python -I src/bom.py
python -I src/verify.py
```

`verify.py` uses shipped `qa/` references to compare the stock sizes. With `plush` on PATH it also runs the factory checker and renderer. Without it, the separate DXF, SVG, PDF, HPGL and GLB checks still run. The `work/` folder contains intermediate check images. `src/guide.py` builds the illustrated sheets using the check report and product renders, with Noto Sans CJK at the path set in `font()`.

## 2 · 改版 / Grade a copy

```sh
python -I src/pattern.py --revise src/revise.example.json
python -I src/bom.py
```

示例 `{"M":[0,0,2,0]}` 将 M 净厚加 2 mm。以原版为基准给增量，不能重复累加。修改后以新生成的 `revised_sizes.json` 覆盖**副本**的 `src/sizes.json`，按第 3 节重做展平和模拟，随后重跑第 1、4 节。未更新的 QA、产品图和说明书仍是原版数据。没有 Opus Plush 时可直接输出改版纸格，需独立复核尺寸与重新试缝。此脚本服务于小幅校版，超出版面限制会报错，大改尺寸须重排 A4、检查半径与五金。

The four deltas are width, depth, thickness and corner radius in mm. The example increases M thickness by 2 mm. To refresh all dependent files, replace `src/sizes.json` in the working copy with the resulting `revised_sizes.json`, then run sections 3, 1 and 4. Update static documents separately.

## 3 · 独立校核壳 / Optional verification shell

需要 Blender 5.3 与已安装的 `plush` CLI。`shell.py` 生成标缝四边面。`reference.py` 保留既有拓扑，用 `plush remesh --skip-remesh` 归一化，`plush unwrap --method ANGLE_BASED` 展开，排除五金链区后用 `plush pattern` 检查无弹布基版，再执行 check、render 与 sim。`units.py` 在原始模拟导出上加 0.001 根节点缩放，适配以米为单位的 GLB 阅读器。本次所用 CLI 不作为本项目依赖源码再分发。

```sh
python -I src/reference.py
python -I src/units.py
```

To rebuild only the sewn reference topology with Blender, create `work/S`, `work/M` and `work/L` first, then run `blender -b --python-exit-code 1 -P src/shell.py -- src/sizes.json`. Existing ABF++ results, seamed meshes and pressure previews are distributed under `qa/`.

## 4 · 产品视图 / Studio views

Blender 5.3, Cycles CPU. The artist model reads the size and the simulated height delta. The accent colors, quilting, pocket net, pulls and webbing are procedural geometry. The camera and strap are composed for M. The open view is a separate pose. Use `draft` as an extra argument for preview resolution only.

```sh
mkdir -p renders
blender -b -t 6 --python-exit-code 1 -P src/studio.py -- closed
blender -b -t 6 --python-exit-code 1 -P src/studio.py -- open
cp renders/hero.png thumbnail.png
python -I src/verify.py
python -I src/guide.py
```

数字校验针对几何和尺寸。渲染噪声、PDF 元数据、CAD 句柄及 Blender 存档会随版本变化。复现以形状、单位、配对、数量与检查结果为准。View renders are illustrative. Always sew a full-scale first article before production.
