# CG–11 · 从源文件重建纸模

在解压后的 `source/` 目录运行以下命令。输出写入该目录中新建的 `output/`，原套件文件位于上一级。源文件使用 MIT 许可，见上一级 LICENSE。依赖、字体和 Blender 由各自的授权条款覆盖，未随项目分发。

环境为 Linux、Python 3.11、NumPy 2.4.6、Pillow 13.0.0、Shapely 2.2.0、trimesh 5.2.6、Blender 5.3 及 papercraft CLI。字体使用 Liberation Sans、Liberation Sans Narrow、Liberation Mono 和 Noto Sans CJK SC。非 Debian 系统可改 `work/printkit.py` 中的字体路径。没有 CLI 时可复用附带的两个中间网格重建原尺寸印刷文件及检查记录，改动几何后需要重新生成相匹配的网格。

```sh
mkdir -p output work/cli
python3 work/net.py
blender -b --factory-startup --python-exit-code 1 -P work/model.py -- raw
papercraft prep --in work/01_raw.glb --out work/02_lowpoly.glb --target-faces 380
papercraft unfold work/02_lowpoly.glb --out work/cli --title 'Creative Guild 11 / Rocket Launchpad' --height-mm 286 --difficulty medium --paper A4
python3 work/printkit.py
for mode in glb render key steps
do
  blender -b --factory-startup --python-exit-code 1 -P work/model.py -- "$mode"
done
python3 work/guide.py
python3 work/verify.py
papercraft check output/papercraft_manifest.json
```

- `net.py` 同时定义毫米级平面裁片、三维坐标及折缝。几何以刚性平面建立，面内各对顶点距离在展开前后相同。修改时要同步调整手工指定的裁片位置、图案、镜头及配对标志。
- `model.py` 生成供 CLI 使用的 Z 轴向上中间网格，以及标准 Y 轴向上的带贴图展示模型和 Cycles 插图。`printkit.py` 生成贴图、成套纸样与无损 PDF。仅需重建印刷纸样时可直接执行 `python3 work/printkit.py`。
- `guide.py` 排版步骤图。`verify.py` 依照当前设计的几何、编号和页数进行检查，要求 GLB 保留原始三角形顺序。不同 Blender 版本重新排序时请先核对顶点映射。README、REPORT 与 LICENSE 是独立文档，手动维护。
