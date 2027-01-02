# AcoustiTilt Pair · 15° 声学避震桌面监听音箱支架对

**15-Degree Acoustic Isolation Desktop Studio Monitor Speaker Stands**  
Creative Guild · Batch 3 · #101 · `desktop-studio-monitor-speaker-stands` · `3d-print` · MIT

![AcoustiTilt Pair](images/thumb.jpg)

[打印前试配 / A4 fit check](fit-A4.pdf) · [打印文件 / Plates](print/) · [装配预览 / GLB](model.glb) · [桌面示例 / In use](renders/listening.png) · [后部细节 / Detail](renders/return.png) · [物料 / BOM](BOM.csv) · [工程验证 / Verification](REPORT.md)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

![工程质检与多视图总览（Qa Sheet）](images/qa_sheet.jpg)

*工程质检与多视图总览（Qa Sheet）*
<!-- ASSEMBLY_VISUALS_END -->

## 中文

桌面近场监听常遇到三个问题：高音单元偏低、箱体振动传入桌板、声卡占去摆位空间。AcoustiTilt 用一条连续 C 形截面把音箱前侧抬起，让下方仍能收纳设备。两道橙色蜂窝把接触区放在左右两侧，中间七道通孔借用了声波轮廓。前缘挡唇限定位置，靠背止挡承接向后滑动的箱体，后弯内留两道理线槽。上下使用同一种垫片，坏一片只补打一片。

**先量箱底。** 3″–5″ 是目标单元口径。建议从宽 100–115 mm、深 100–118 mm 的平底紧凑箱体开始。许多 5″ 监听箱底深会超过两挡间距。把 [A4 纸样](fit-A4.pdf) 按 100% 实际大小打印，校准 100 mm 标尺后，描出箱底与原装脚垫。确保两排蜂窝同时受力，前后不骑挡唇，重心投影在支承范围内且留有余量。上架图示例箱体主体宽 112、深 116 mm，附加面板与单元向前伸出。尺寸或重心不合适时请另选支架。

| 项目 | 单只参数，mm |
|---|---|
| 外廓 | 115 宽 × 155 深 × 82 高，包含未受压的垫片 |
| 倾角与高度 | 向听者仰起 15°。后侧接触面基准离桌 45，沿垫向前 114 处约 74.51 |
| 支承 | 前后挡内侧相距 121.7，沿斜面测量。左右垫中心距 72 |
| 隔振件 | 上二下二，26 × 114 × 4.6，43 个蜂窝盲孔，底膜 0.8，外露 2.8 |
| 嵌槽 | 26.5 × 114.5 × 1.8，单边间隙 0.25，圆角 R8.25 |
| 收纳 | 近前缘建议 100 × 90 × 25，向后净高递减。另留接头、散热空间 |
| 理线 | 2 个后开口，喉宽 5，内腔直径 6.9，中心距 24 |

### 分盘打印与组装

1. **选择一套文件。** 每盘选 3MF 或同名 STL。`01_PETG_2x` 是两只相同的框架，`02_TPU_8x` 是八片共用垫片。均为毫米。3MF 含分立物体，使用通用 Core 格式，不带机型配置或 G-code。整盘按 250 × 250 mm 布置。小平台可分别复制 `Frame_single.stl` 两次和 `Shoe_single.stl` 八次，保持比例并按需分批。
2. **先打单件试配。** 0.4 mm 喷嘴、0.20 mm 层高为起点。PETG 保持 C 形侧面贴床，5 道外壁，顶底各 6 层，45% 螺旋体填充，建议 5 mm 裙边防翘。预览七个通孔和双线槽的桥接，必要时在局部加可移除支撑，保持嵌槽平整。TPU 95A 平背朝下、蜂窝朝上，3 道壁、100% 填充、20–30 mm/s、无支撑，先干燥。温度和回抽按线材与机器校准。切片时确认 0.8 mm 底膜连续。
3. **装垫。** 清除毛刺和拉丝，干装检查四处槽底。平背入槽，蜂窝朝外。薄型转移胶膜先在边料试粘，按平背裁切，擦净、晾干后均匀压实，按胶厂说明静置。不要把胶灌入孔内。胶层厚度未计入标称尺寸，两侧保持等厚。底垫应平稳接触桌面。
4. **试载后使用。** C 口朝向听者，线槽朝后。先在低处用等底面积的无价值配重，从轻到重分级试载，检查滑移、倾覆、永久挠曲、层裂和垫片脱粘，持续观察蠕变。然后居中放置音箱，留出线材松弛量。线材在断电状态下从后方侧向入槽，仅整理适配的软护套音频或安全特低电压线。勿强塞粗线、夹压市电线或让卡槽受拉。不要堵住散热口。

设计目标是减少硬接触传振并改善近场指向。实际隔振、反射、频响、长期承重与防倾覆能力尚未经实物验证，没有额定载荷。避开高温、日晒、振动桌面和桌边，出现松动或变形立即停用。项目是被动机械件，无电路、供电或带电连接。图中的音箱、键盘、线材和声卡仅作尺寸与环境示意。

## English

Low tweeters, vibration through a desk and limited space for an audio interface inspired this pair. One continuous C-shaped return supports the tilted deck. Twin replaceable TPU pads separate the cabinet from the frame, with another pair under the base. Seven slots trace a waveform between the upper pads. A raised front lip locates the cabinet, a downhill rear stop limits backward slip, and two rear keyways guide cables.

**Measure the footprint first.** The 3–5 inch range describes the intended driver class. Start with a compact flat base 100–115 mm wide and 100–118 mm deep. Many 5-inch cabinets are too deep. Print [the template](fit-A4.pdf) on A4 at actual size, verify its 100 mm scale, then trace the base and the factory feet. Both pads must carry load without the cabinet riding on a lip. Keep the projected center of gravity safely inside the support area. Choose a different stand if the footprint or balance fails this check.

| Feature | Per stand, in mm unless noted |
|---|---|
| Overall | 115 W × 155 D × 82 H including unloaded pads |
| Elevation | 15° upward toward the listener. Rear support datum 45 above desk, approximately 74.51 at the front end of the 114-long pad |
| Limits | 121.7 between stops along the slope, pad centers 72 apart |
| Inserts | Four identical 26 × 114 × 4.6 pads. Each has 43 open cells on a 0.8 backing. Exposed height 2.8 |
| Seats | 26.5 × 114.5 × 1.8, R8.25, clearance 0.25 per side |
| Storage | Allow 100 W × 90 D × 25 H near the front. Clearance decreases toward the rear. Reserve extra space for plugs and ventilation |
| Cable guides | Two 5-wide openings into 6.9 diameter channels on 24 centers |

### Print, assemble and use

1. Pick either STL or 3MF for each plate. `01_PETG_2x` contains both frames and `02_TPU_8x` contains all eight inserts. Units are millimeters. These are 250 × 250 mm layouts. Core 3MF stores individual objects without printer settings or G-code. On smaller beds, print two `Frame_single.stl` and eight `Shoe_single.stl` at 100% in separate runs as needed.
2. Check one frame and one pad first. Start with a 0.4 mm nozzle and 0.20 mm layers. Keep the C profile on its side. Try five perimeters, six top and bottom layers, 45% gyroid infill and a 5 mm brim for PETG. Preview bridging over openings and cable channels. Use local removable supports where required. Dry the 95A TPU, print flat back down, cells up, three perimeters, solid infill, 20–30 mm/s, no supports. Check that the 0.8 mm web prints continuously. Calibrate temperatures and retraction for the filament.
3. Deburr and dry-fit. Seat each flat back in its recess, cells facing out. Test thin transfer adhesive on scrap first. Clean and dry both surfaces, cut film to match the backing and apply even pressure. Follow the adhesive manufacturer's dwell time. Keep the cells clear and film thickness equal. Nominal geometry excludes adhesive. Check that both feet sit flat.
4. Point the opening toward the listener. Start with a light dummy load matching the cabinet footprint on a low surface. Increase gradually and watch for slip, tip, permanent deflection, creep, layer separation and failed adhesion. Center the speaker only after a satisfactory trial. With equipment unplugged, route compatible flexible audio or safety extra-low-voltage leads sideways into the rear slots. Leave slack. Never force a cable, clamp mains wiring or use the slots as strain relief. Keep vents clear.

Isolation, reflection changes, frequency response, stability and sustained loading remain untested on hardware. There is no load rating. Keep away from heat, direct sun, unstable surfaces and desk edges. Stop using at the first sign of damage. This is a passive mechanical design with no electrical circuit. All studio props are illustrative.

## 从源码重建 / Rebuild

从解压目录执行。使用 Blender 5.3 内置 Python 和 NumPy。分盘脚本需系统 Python 3 与 NumPy。纸样脚本另需 Pillow 和 Noto Sans CJK 字体文件，第三个参数可指定字体路径。选择新的构建目录以免覆盖原件。

Run from the extracted project root with a fresh build directory. Blender 5.3 includes the modules required for modeling. Plate generation uses Python 3 with NumPy. The optional template uses Pillow and a Noto Sans CJK TTC file, whose path can be supplied as the third argument. No studio helper module is needed outside the original studio environment.

```sh
blender -b --factory-startup --python-exit-code 1 -P source/build.py -- build
python3 -I source/plates.py build build
blender -b build/01_product.blend --python-exit-code 1 -P source/measure.py -- build/qa/fit.json
blender -b build/01_product.blend --python-exit-code 1 --python-expr "import bpy,os; bpy.ops.export_scene.gltf(filepath=os.path.abspath('build/model.glb'),export_format='GLB',export_animations=False,export_apply=True)"
blender -b build/01_product.blend --python-exit-code 1 -P source/studio.py -- build/scene.blend
blender -b build/scene.blend --python-exit-code 1 -P source/photo.py -- build/renders 100 Cover Listening Return
python3 -I source/fit.py build build/fit-A4.pdf
```

`source/product.blend` 为无配景双架。`scene.blend` 默认使用 Cover。改为 Listening 时在大纲中同时打开集合 `06   /   Monitor + DAC` 的视口和渲染开关，改为 1920 × 1440。Return 使用 1800 × 1350 并关闭该集合。`photo.py` 会自动切换渲染可见性、尺寸及采样。

`source/product.blend` contains only the pair. `scene.blend` opens on Cover. For Listening, enable viewport and render visibility of collection `06   /   Monitor + DAC` and set 1920 × 1440. For Return, disable it and use 1800 × 1350. The photo script handles camera selection, render visibility, resolution and sampling.

## 原创与许可 / Origin and license

仅借鉴沃尔玛、亚马逊音频配件的品类与用户需求。支架结构、外观、配景、脚本和文档均为独立原创，无第三方品牌标识、外部模型或外部贴图。依据 [MIT License](LICENSE) 许可，复制或分发时保留版权及许可声明。

The category and user needs of desktop audio accessories sold at Walmart and Amazon were the only references. Geometry, appearance, set dressing, scripts and documentation are original. No branded assets, external models or image textures are included. The project is available under the [MIT License](LICENSE). Retain the copyright and license notice when redistributing.

Copyright © 2026 Creative Guild Contributors
