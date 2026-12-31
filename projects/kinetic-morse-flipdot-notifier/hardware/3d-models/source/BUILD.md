# Rebuild · 重建 P1-A

Use an empty working directory. Copy this `source` folder into it. Tools are Blender 5.3 with the bundled glTF exporter, Python 3 with NumPy and Pillow, and FFmpeg with libx264 and AAC. The scripts use paths relative to the working directory. They write to `work/` and `output/` and may overwrite earlier outputs. The original renders used the Liberation Sans and Mono system fonts in `/usr/share/fonts/truetype/liberation/`. Change that path in `build.py` on another OS. A missing typeface falls back to Blender's built-in face. Lettering in the supplied `.blend` is already geometry.

请在空目录操作，仅复制本 `source` 文件夹。需要 Blender 5.3、自带 glTF 导出器、装有 NumPy 和 Pillow 的 Python 3 及 FFmpeg。没有工作室辅助库时，建模脚本使用内置几何函数。可选环境变量 `OVM_BLENDER` 仅供已审计的工作室辅助库使用，独立运行可不设置。更换字体会影响字面宽度。外壳、翻片位置和舵机包络见 `build.py`。改机械参数后要同步修改 `interface.py` 的接口数值与 `sweep.py` 的间隙基准。`verify.py` 同时对 P1-A 的标称时间、轴位和零件数作断言。

```sh
mkdir -p work output/source
cp source/clicks.wav work/clicks.wav
cp source/clicks.wav output/source/clicks.wav
blender -b --factory-startup --python-exit-code 1 -P source/build.py
blender -b work/02_studio.blend --python-exit-code 1 -P source/studio.py
blender -b work/03_final.blend --python-exit-code 1 -P source/export.py
python3 -I source/verify.py
python3 -I source/interface.py
blender -b output/scene.blend --python-exit-code 1 -P source/sweep.py
```

`verify.py` shifts Blender's first GLB key to t=0, names the animation, reopens the mesh files and checks all rotation samples. Running it is part of export. `work/verified.json` contains the results. `interface.py` writes the JSON contract and DXF. `sweep.py` tests rotor triangles against the stationary assembly. The supplied studio QA records in `qa/` use the studio's separate checkers. They are not dependencies of this build.

`verify.py` 是正式导出的最后一步，会将 GLB 首帧时间校正为 0 并校验序列化网格。`work/verified.json` 为回读结果。重建不依赖原工作室的质检工具。渲染与成片可继续执行下列命令。

```sh
blender -b work/03_final.blend --python-exit-code 1 -P source/film.py -- stills Hero Service
cp output/renders/hero.png output/thumbnail.png
blender -b work/03_final.blend --python-exit-code 1 -P source/explode.py
blender -b work/03_final.blend --python-exit-code 1 -P source/film.py -- master
python3 -I source/sequence.py master
ffmpeg -v error -framerate 24 -i work/frames/frame_%04d.png -i work/clicks.wav -vf 'scale=out_color_matrix=bt709,format=yuv420p' -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:v libx264 -preset slow -crf 15 -c:a aac -b:a 192k -movflags +faststart output/final.mp4
ffmpeg -v error -xerror -i output/final.mp4 -f null -
```

For fixed camera shots `film.py` renders complete base frames and true 3D motion regions. `sequence.py` keeps the rest of each shot static, writes all 120 frames and synthesizes the synchronized WAV. For moving cameras render all frames directly from `scene.blend`. The stills and the video use different sampling budgets. When changing timing, keep `build.py`, `film.py`, `verify.py`, `interface.py` and `sequence.py` synchronized.
