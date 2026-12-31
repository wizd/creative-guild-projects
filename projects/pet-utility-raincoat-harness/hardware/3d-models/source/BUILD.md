# RainPaws 42 · 重建 / Rebuild

使用发行包根目录为当前目录。生成工作与只读文件分开。下列命令只写入新目录。无需浏览器、凭据、网络、付费网格服务或第三方模型。

## 纸格 / Flat patterns

本次使用 Python 3.11.2、NumPy 2.4.6、Shapely 2.2.0、ezdxf 1.4.5、Matplotlib 3.11.2、Pillow 12.2.0。工程用这些已安装依赖。`plushpython` 为本次环境的 Python 命令，外部用具有相同依赖的 `python3`。中文定位图默认使用系统 Noto Sans CJK，可通过 `RAINPAWS_FONT`、`RAINPAWS_BOLD` 指定已授权的普通和粗体中文字体文件。

```sh
python3 -I source/draft.py --out build/patterns
python3 -I source/sheets.py build build/work
python3 -I source/verify.py build --patterns-only
```

`draft.py` 从 `sizes.json` 构造真实轮廓，按材料重复件数，写出合版、单码、分料切层和 A4。`verify.py` 回读 PDF 标尺、DXF、PLT、SVG 与已存在的 GLB。`sheets.py` 会读取两个分码清单。若有原生 QA 图，同时将默认卷宽标题改成母版图注。独立回读结果写入 `build/validation/roundtrip.json`。

## 全部几何与渲染 / Geometry and rendering

Blender 5.3.0，CPU Cycles。用新的目标路径运行。脚本不下载任何依赖。原生 `plush` 可选，在该工具存在时还会建立其专用 QA 报告与联系表。没有它仍可生成纸格、工艺图、三维文件、两张渲染和独立回读检查。发行包中的 `check_report.json` 保留本次 `plush check` 原始结果。

```sh
bash source/rebuild.sh /tmp/rainpaws-rebuild
```

`studio.py prep` 按 A 净轮廓取宽度，建立沿背长的 47 行、每行 41 点试衣网格与封闭躯干，毫米转换为米。`solve.py` 执行 Blender 布料与碰撞。`studio.py finish` 从 GLB 的 UV 索引取回末帧顶点，补齐帽、胸腹、反光、五金及犬体造型，保存可编辑场景并渲染。镜头、材质和灯光在代码中。`preview` 可代替 `finish` 作低分辨率预览。要复用本次求解而免重算，可将 `validation/` 作为工作目录副本。

```sh
mkdir -p replay/renders
cp -R validation replay/work
cp -R patterns replay/patterns
blender -b --factory-startup --python-exit-code 1 -P source/studio.py -- preview M replay/work replay 960
```

## 原生工具链复核 / Optional Opus workflow

```sh
mkdir -p trial/S trial/M
for s in S M; do
  plush garment mannequin --preset "$s" --mannequins-file source/sizes.json --ease 5 --out "trial/$s/base.blend"
  plush garment pattern --preset "$s" --mannequins-file source/sizes.json --style vest --fabric pu_ripstop_120g --out "trial/$s/base"
  blender -b --factory-startup --python-exit-code 1 -P source/studio.py -- prep "$s" trial .
  plush garment drape "trial/$s/fit.blend" --frames 10 --out-dir "trial/$s/drape"
done
bash source/check.sh build trial
python3 -I source/sheets.py build trial
```

基型命令用于核对初始尺寸与雨衣布参数。内置矩形背心和圆柱体不含定制细节，最终版用独立几何重建。以上 `build` 指已运行 `draft.py` 的新目录。`plush check` 从清单所在目录运行，文件路径相对该目录。合版按两件衣服设置 36 片提醒线，单码保留每件 18 片。原生垂坠 CLI 把 Blender 单位直接按一位小数写进名为 mm 的字段，本工程以米求解，测量改从实际顶点换算，见 `validation/S/fit.json`、`validation/M/fit.json`。

## 实样返修 / Revision

```sh
python3 -I source/draft.py --out trial_v2/patterns --revise source/revise.example.json
```

示例只演示 S 环口中心向尾移 6 mm。JSON 使用尺码下的**绝对新值**。`port` 为背领至环口，`belt` 为腰翼中心，`back_flat`、`bib_flat` 为该处成品展开宽，`keep` 是单侧毛面长度，`armhole_depth_mm` 控制腋凹位置。量完首件分别改码，不整体放大。腰围超出接触范围时脚本会停止，需调整毛面长度或重定围度。更新后重新检查全部转折、成对缝线、里布与槽口位置。较大体型变化需重新拟合犬模、帽子和配件。插图中的说明尺寸按当前发行版设计，改版时也要更新说明、BOM 和实测值。

## English quick start

Use the package root as your working directory. With the Python dependencies listed above and Blender 5.3 on PATH, run `bash source/rebuild.sh /tmp/rainpaws-rebuild` with a fresh target. Set `PYTHON` if the interpreter has a different name. Set `RAINPAWS_FONT` and `RAINPAWS_BOLD` to local CJK fonts for the diagrams. The optional Opus CLI provides its native QA contact sheet and report. The portable solver and CAD checks run independently. For a pattern-only revision pass `--revise source/revise.example.json` to `draft.py`. Values are absolute millimetres. Refit and recheck after edits.
