# Rebuild · 复现与改版

在发行包根目录执行。推荐新建空目录 `rebuild`，保留发行原件。测试环境为 Linux、Python 3.11、`requirements.txt` 所列库和 Blender 5.3.0 CPU。`plushpython` 可替换成已配好这些依赖的 `python3`。图解需系统提供 Noto Sans CJK SC，默认读取 `/usr/share/fonts/opentype/noto/NotoSansCJK-{Regular,Bold}.ttc` 的索引 2，其他系统请改 `guide.py` 的字体路径。轮廓字用 Matplotlib 默认的 DejaVu Sans。工程无联网运行步骤。

### Open build · 公开工具链

```sh
mkdir -p rebuild/work
cd rebuild
python3 -I ../src/pattern.py --revise ../src/revise.json
python3 -I ../src/art.py
python3 -I ../src/guide.py
blender -b -t 6 --factory-startup --python-exit-code 1 -P ../src/blocks.py
blender -b -t 6 --factory-startup --python-exit-code 1 -P ../src/studio.py -- .
python3 -I ../src/verify.py
```

`pattern.py` imports shared geometry from `blocks.py`. `export.py` writes the 1:1 paths. `art.py` extends the colour masks into the seam allowance. `guide.py` draws the operator sheets. `verify.py` reopens the cuts, checks DXF and HPGL geometry against the manifest and tests the A4 page objects and scale. The display model comes from `studio.py`. Run it with `-- . draft` for the small cover only. Metadata, sampling noise and hardware-dependent rounding can vary. All production drawing functions run without the optional `plush` CLI.

`revise.json` 使用小数倍率。`U_scale` 同改 A1–A5 与 L1–L3，允许 0.93 至 1.08 之间，不含端点。`ball_scale` 同改七块球瓣，范围为 0.98 至小于 1.06。眼距 `eye_spacing_mm` 为 62–78 mm。常用示例为 `{"U_scale":1.01,"ball_scale":1.0,"eye_spacing_mm":70}`。先用副本试改，重跑前 3 条 Python 命令和校验，按增量重新核对缝线、缝份、牙口和页数。倍率只更新纸格及其派生图，三维展示与模拟保留首版参数。眼位改变后复查与腮红的间距。大范围改尺需重做几何和五金定位。交付的报告与分料用量针对初版。

### Optional Opus process · 原机补充检查

These extra commands use the installed Opus Plush CLI. The CLI is external and is not redistributed. Run from `rebuild` after generating the net meshes. `--skip-remesh` retains the explicit mesh seam topology. The CLI normalizes the meshes. SLIM is a diagnostic reference. Production edges use the shared true-length construction in `pattern.py`.

```sh
plush remesh work/A_net.blend --height 98 --skip-remesh --out work/A_01.blend
plush remesh work/B_net.blend --height 232 --skip-remesh --out work/B_01.blend
for s in A B; do
  plush unwrap work/${s}_01.blend --method MINIMUM_STRETCH --out work/${s}_raw.json --save-blend work/${s}_02.blend
done
plush sim work/A_02.blend --out-dir work/previewA --pressure 0.005 --frames 32
plush sim work/B_02.blend --out-dir work/previewB --pressure 0.0003 --frames 24
plushpython -I ../src/pattern.py --raw --out work
plush pattern work/true_net.json --out work/base --fabric four_way_spandex_plush --seam-allowance 7
plushpython -I ../src/collect.py work
plush check patterns/pattern_manifest.json --sim engineering/A/sim_report.json --out check_report.json
plush check patterns/pattern_manifest.json --sim engineering/B/sim_report.json --out engineering/B/check_report.json
plush render patterns/pattern_manifest.json --out-qa work/qa_sheet.png --out-guide work/assembly_guide.png
```

`work/base` 是统一面料预缩的对照输出。最终版由公开代码按不同料种单独构造，使用整条共享缝线，禁止对成品再叠加引擎预缩。`collect.py` 将本环境生成的毫米 GLB 转成米并验证包围盒。若引擎升级后已按米导出，先核对原始模型单位再调整脚本。`engineering/A` 与 `engineering/B` 的 SLIM 文件仅供复核原始分片，直接开裁以 `patterns` 为准。每次改版均需核对两张图和 100 mm 校尺。
