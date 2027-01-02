# VoiceCanvas · 语音生成 6 色水墨艺术画框

**Voice-to-Art 6-Color E-Paper Smart Wall Canvas**  
Creative Guild · Batch 2 · #61 · `ai-voice-canvas-epaper-frame` · `online-service` · Phase 1 · MIT

![画廊效果与原创画面《晚渡》](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

![多视角与结构工程表（Sheet）](images/sheet.png)

*多视角与结构工程表（Sheet）*
<!-- ASSEMBLY_VISUALS_END -->

## 中文

这是一套供 7.3 英寸彩色电子纸使用的可打印外壳。设计从海外语音艺术画框的交互思路出发，把操作件藏在底边。窄框围住独立的暖白卡纸，45° 内斜面在屏幕周围留出一道阴影。后盖可以单独拆卸，磁吸脚收平后可选择横挂或竖挂。

本阶段交付机械设计和原创静态屏测素材。语音识别、生成服务、主板电路、固件和电气测试留待后续阶段。主图用原画模拟显示效果，实屏颜色、对比度与抖动密度需要校准。

| 接口 | 标称尺寸与选件要求 |
|---|---|
| 画框 | 212 × 154 × 18 mm，7 件，3 个 220 mm 打印盘 |
| 屏幕 | 160 × 96 mm 有效区，按居中 170.2 × 111.2 × 2.2 mm 薄屏预留。核对具体 Waveshare 屏号和排线，排针驱动板需另行布置 |
| 主控 | 85 × 60 × 1.6 mm，77 × 52 mm 孔距，4 个 M2.5 柱，前侧元件限高建议 3.3 mm |
| 电源 | 带保护 1S 3000 mAh，成品含封边 ≤52 × 82 × 6 mm，右侧 USB-C |
| 交互与支撑 | 底侧 PTT 键及 5 个 Ø1.6 mm 声孔，横向桌放展开 40°，横竖各一挂槽 |

### 从试配到使用

1. 下载 [核尺寸模板](fit-A4.pdf)，按 A4 横向、100% 原尺寸打印，量准 100 mm 校准线。用第一页核对屏体和有效区，用第二页核对后盖内侧板孔、电池和转轴。精确坐标见 [机械契约](MECHANICAL_INTERFACE.json)。
2. 按 [第一盘](plates/01.3mf)、[第二盘](plates/02.3mf)、[第三盘](plates/03.3mf) 分开切片。建议 0.4 mm 喷嘴、0.2 mm 层高、4 圈壁。合并版 `parts.3mf` 为横排零件集合，需重新排盘。材料及紧固件见 [BOM](BOM.csv)。
3. 从后方粘接卡纸，对准显示区后只粘玻璃非显示边。嵌入键帽，再定位开关座和麦克风。先用无电假件试装，避免排线折死和挤压软包电池。
4. 异极相对粘好两枚 Ø6 × 1 mm 磁铁。将 Ø2 × 26 mm 销穿过折脚，从内侧落入后盖槽，粘上内衬封销。胶固化后检查限位。固定板与电池，检查 USB 插合，最后交叉锁后盖。详细步骤和余量见 [工程报告](REPORT.md)。
5. 展开支脚至止挡横放。挂墙先收脚，按朝向选一个锁孔并下移框体锁定。装好后续电子系统后，底键可用于按住说话。可先用 [六色图片](renders/six-ink.png) 检查驱动的颜色映射。

### 源码和复现

使用 Python 3.11 和 `src/requirements.txt` 所列依赖。在项目根目录执行下列命令，`rebuilt` 应为尚不存在的新目录。第一条会输出 STL、STEP、GLB、3MF 和复验记录，其余两条用于重绘原创素材和产品图。

```sh
python -I src/export.py rebuilt
python -I src/ink.py rebuilt/renders
python -I src/studio.py rebuilt
```

`src/model.py` 的 `PARAMS` 是设计源，`src/params.json` 是定版快照。可用 `python -I src/export.py variant edits.json` 传入改动，例如 `{"aperture_gap": 0.35}`。`src/verify.py` 中的外购件检具、三盘布局和 `src/studio.py` 的画面按本版规格设置，大改尺寸时同步更新。`python -I src/template.py .` 从本版契约生成模板。`cad` 环境还可用 `cad run src/model.py --out build --bed 220x220x250` 生成检查拼图。

## English

VoiceCanvas is a printable enclosure for a 7.3-inch color e-paper panel. The idea comes from voice-controlled art displays. A warm white mat and a 45° bevel frame the artwork. The push-to-talk cap and microphone ports sit under the bottom rail. The magnetic easel folds flush for wall mounting in either orientation.

Phase 1 supplies the enclosure, the mechanical interfaces and original test artwork. Speech processing, art generation, board design, firmware and electrical qualification are outside this release. The hero image shows the original artwork. Actual pigments need calibration on the selected panel.

| Feature | Nominal specification |
|---|---|
| Envelope | 212 × 154 × 18 mm stowed, seven printed parts, three 220 mm beds |
| Panel | 160 × 96 mm active area, centered 170.2 × 111.2 × 2.2 mm thin panel assumed. Check the exact Waveshare revision, flex exit and offsets. No stacked header board |
| Controller | 85 × 60 × 1.6 mm, four M2.5 posts on 77 × 52 mm centers, 3.3 mm suggested front component limit |
| Power | Protected 1S 3000 mAh pack within 52 × 82 × 6 mm including seals, right-hand USB-C opening |
| Interaction | Bottom PTT, five 1.6 mm microphone holes, 40° fold-out landscape stand, two keyhole orientations |

### Build and use

1. Print [fit-A4.pdf](fit-A4.pdf) at actual size in landscape orientation. Verify the 100 mm scale bar, then check the panel outline, display offsets, PCB holes and pouch. Refer to [MECHANICAL_INTERFACE.json](MECHANICAL_INTERFACE.json) for assembly coordinates.
2. Slice the files in `plates/` separately with a 0.4 mm nozzle, 0.2 mm layers and four walls. The combined `parts.3mf` is a linear parts collection and requires rearrangement. Check bridges over the port, screw seats and hinge. Start with unpowered fit gauges.
3. Bond the mat from behind. Attach the panel only around its inactive border. Insert the button from inside, fit the switch saddle and seal the microphone to the grille with an acoustic gasket.
4. Bond the two 6 × 1 mm magnets with opposite poles facing. Slide a 2 × 26 mm pin through the leg, drop the ends into the inner cover grooves and bond the bridge over them. Keep adhesive off the pivot. Check the stop after curing. Mount the board and protected pouch, check plug insertion, route the flex and fasten the cover evenly.
5. Open the stand to its stop for landscape use. Fold it before hanging, select one keyhole and slide the frame down. Use a suitable anchor and test with a dummy load first. The button is reserved for voice capture once compatible electronics are installed.

### Reproduce and inspect

Use Python 3.11 with the versions in `src/requirements.txt`. Run the three commands in the Chinese section from the project root with a fresh output directory. `export.py` calls CadQuery and the included geometry checks. `ink.py` creates both the original landscape and the six-color image. `studio.py` renders the product views. Change `PARAMS` in `src/model.py` or pass a JSON override as the second argument to `export.py`. Update the reference gauges, views, templates and bed layout if the design changes substantially.

[Assembly STEP](assembly.step) retains the assembled coordinates. [Shell GLB](assembly.glb) shows the seven printable parts. [Gallery GLB](gallery.glb) includes a display mockup in metres. See [checks](checks/) for digital results. A printed prototype, acoustic response, anchoring strength and electrical safety have yet to be verified.

## 开源声明 / License

本项目只借鉴海外众筹品类与交互理念。交付的结构、外观、代码、插画及文档均为独立原创，未采用第三方专有设计、商标图形或 Logo。兼容性名称归各自权利人所有。依据 [MIT License](LICENSE) 使用、修改和再分发时请保留版权和许可声明。

The geometry, visual design, code, artwork and documentation were independently created for Creative Guild. Only the product category and interaction concept inspired the project. Third-party names identify compatibility and remain the property of their owners. Distributed under the [MIT License](LICENSE). Retain the copyright and permission notice when redistributing.

Copyright 2026 Creative Guild Contributors