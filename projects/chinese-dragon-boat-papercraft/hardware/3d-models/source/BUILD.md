# 锦鳞龙舟 · 工程复现

从解压后的工程根目录运行。已有的 `work/01_raw.glb` 及 `work/02_lowpoly.glb` 采用展开工具的 Z 高度坐标。成品 `dragon_boat.glb` 采用标准 glTF Y 向上，长度单位为米。每个面片均有部件名和纸样 UV。

## 环境

本次使用 Python 3.11、Pillow 13.0.0、NumPy 2.4.6、Shapely 2.2.0、trimesh 5.2.6、Blender 5.3.0 以及现场的 papercraft CLI。使用 Noto Sans CJK Regular / Bold 和 Noto Serif CJK Bold 的简体中文字体，默认目录为 `/usr/share/fonts/opentype/noto/`。其他系统请调整 `work/pattern.py` 的 `font()`。外部工具、库和字体未随包分发。

## 再生纸样和指南

请在一份可改写的工程副本里操作。以下命令假定 `python3` 所在的环境已包含上述库。纸样阶段仅使用 Pillow、NumPy、Shapely 和字体。所有计算以毫米为单位。`work/pattern.py` 的 `Part.face` 同时接受平面轮廓与三维映射。`Art` 绘制印花，`Part.tab` 负责舌片，`Part.finish` 处理轮廓和折线。修改外形时请同步调整对应插接、步骤、检查参数和引线位置。

```sh
python3 -I work/pattern.py
blender -b --factory-startup --python-exit-code 1 -P work/model.py -- build render hero extra
python3 -I work/book.py
```

建模脚本从相同的纸样面片生成三维几何与印花贴图。若只需要查看模型，可将第二条命令末尾改成 `-- build`，跳过渲染。第三条命令需要完整的渲染结果。

## 复核基线与成品

原工作区先让 CLI 展开至 `output/`，保存其结果到 `work/auto/` 后，换入手工设计的功能纸样和配套图。复现时可直接把 CLI 基线写到 `work/auto/`，避免覆盖成品。自动拼网不保留开合和插拔关系。自定义展开与装配模型共享段长和折角，校验入口保留在 `work/verify.py`。随包附原基线清单，缺少 CLI 时也可用原模型及原清单核验本版数据。修改过模型则必须重新生成基线再核验。

```sh
papercraft prep --in work/01_raw.glb --out work/02_lowpoly.glb --target-faces 320
papercraft unfold work/02_lowpoly.glb --out work/auto --title '锦鳞龙舟 | Dragon Boat' --height-mm 102 --difficulty hard --paper A4
python3 -I work/verify.py
papercraft check output/papercraft_manifest.json
```

`verify.py` 只处理本项目生成的单图无损 PDF，核对全部页面、刻线间距和纸幅，并检查模型装配边界。`work/metrics.json` 内的 `face_count` 按裁片的纸面区段统计，GLB 全局按三角面统计。验证脚本不模拟纸张弹性、胶水强度及使用寿命。建议改版后先用普通纸试合再印卡纸。
