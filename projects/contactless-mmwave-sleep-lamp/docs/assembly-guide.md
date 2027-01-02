# SleepHalo · 毫米波无接触助眠呼吸台灯

**Contactless mmWave Sleep & Circadian Bedside Lamp**  
Creative Guild · Batch 2 · #58 · `contactless-mmwave-sleep-lamp` · `hybrid` · Phase 1 · Rev A · MIT

![晚安光效果图 / Amber dusk](images/thumb.jpg)

[清晨效果 / First light](renders/sunrise.png) · [内部装配 / Assembly](renders/assembly.png) · [六视图 / Six views](renders/qa_sheet.png) · [机械接口 / Interfaces](MECHANICAL_INTERFACE.json) · [物料 / BOM](BOM.csv) · [自检 / QA](REPORT.md)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/assembly.png" alt="装配指引图（Assembly）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly）</sub> | <img src="images/qa_sheet.png" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 02</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

SleepHalo 从床边的两个动作出发。睡前伸手摸到圆润的顶盖，醒来时看到光线顺着 40 条螺旋棱缓缓展开。灯罩在腰部最宽，向上收进触摸盖，向下落在窄肩环上。月牙指向床面，供电线从背后引出。灵感来自无接触感应与昼夜照明这一产品方向，曲面、纹样、分件和建模代码均为独立设计。

**本版提供可打印外壳与装配基准。** 两种光效是静态设计预览。主控板、雷达、灯板和接口为机械占位，电路、固件、自动调光及呼吸算法留待电气阶段开发。请勿将样机用于医疗监测。

### 先选文件

- 改外形或光效可打开 [scene.blend](scene.blend)，切换 `Amber dusk` 和 `First light` 场景后按 F12。展开 `01` 看打印件，`02` 看硬件，`03` 看表面图案，`04` 看布光。仅需在线预览时用 [model.glb](model.glb)。
- 使用 256 × 256 mm 平台时，按材料选择 [A 壳体](plates_256/A_body_PETG.3mf)、[B 承灯环](plates_256/B_carrier_heat_PETG.3mf)、[C 乳白灯罩](plates_256/C_diffuser_PLA.3mf)。[总排版](model.3mf) 按 320 × 320 mm 范围布置，包含六件。小平台可从 [stl](stl/) 逐个导入，选择毫米、100% 尺寸。3MF 只含几何和摆放位置，需自行选择机型、耗材和切片参数。
- [接口文件](MECHANICAL_INTERFACE.json) 以脚垫接触面中心为原点，Z 向上，−Y 朝床。装配最大直径 148 mm，总高 162 mm，包含 1 mm 脚垫。STL 已各自落地，不能直接按原点重叠还原装配。

### 打印与组装

1. 用 0.4 mm 喷嘴先试印配合环和透光小片。P05 用乳白无填充 PLA，层高建议 0.12–0.16 mm，按 3 道约 0.40 mm 线宽起试，开启可变线宽并关闭花瓶模式。它自带双面闭合壁。逐层查看肩部悬垂、接缝和缺线。P03 内悬台按需加支撑，P06 已翻面。P02 前方用均实的纯塑料，禁用金属粉、碳纤、导电涂层和贴箔。
2. P01 底贴防滑圈，将 Ø82 × 4 mm 钢片固定在 Ø82.8 mm 槽，覆绝缘片。在 Z9 肩台放 Ø115 × 1.6 mm PCB，底面保持平整。先干装，边缘点涂电子级中性硅胶，保留返修空间。
3. P04 放在主板前侧的无器件区。雷达面朝 −Y，仰角 15°。24 GHz HLK-LD2410B 用于存在感应。若评估呼吸，可换用 60 GHz MR60BHA1 的预留方案，背面中心沿支架向下移 2.3 mm，另核对板型、背面器件、接口、供电及协议。两种方案互斥。先套 P02，再由内向后装带线 USB-C 母座，对准 13 × 7 mm 开孔，检查插头护套和拉力保护。
4. P03 上贴铝散热环及灯板，24 颗 5050 RGBWW 沿 Ø84 mm 节圆排布，暖白用独立通道，琥珀色用混光。电源线穿中心孔。P06 内贴外径 46、内径 34 mm 的触摸电极，引线顺背面下行。保持雷达前方净空。分别试合 P05 上下止口，确认后少量透明硅胶收口。
5. 电气设计完成后，先限流台架验证供电、温升、触摸和雷达，再合盖复测。比较裸模块与装壳后的响应，检查 LED 开关干扰。月牙仅作渲染朝向提示，射频测试时保留裸塑料。热验证通过前避免整夜通电或无人看管。

### 预算与开放许可

基准 BOM 约 **¥197.24**，含外置电源。60 GHz 备选替换基准模块后约 **¥308.24**。按国内小批采购与用量分摊估算，未做实时询价，未计运费、人工、设计或返工。未提供可投板的电路文件。项目原创文件采用 [MIT](LICENSE) 许可，复用和分发时保留版权及许可文本。采购件型号仅用于兼容性说明。

## English

SleepHalo pairs a shallow touch crown with forty sweeping flutes. The diffuser opens out at the waist and tapers into a narrow shoulder above the weighted base. A crescent indicates the bed-facing side, leaving the power cable at the rear. Contactless bedside sensing and circadian lighting inspired the concept. The enclosure, graphics and source code were designed independently.

**Phase 1 covers the enclosure and mechanical interfaces.** The two lighting studies illustrate intended modes. Electronics are mechanical proxies. PCB layouts, firmware, breathing detection and automated light control remain future work. This prototype is unsuitable for medical monitoring.

### Files and dimensions

Open `scene.blend` in Blender 5.3, select either scene and press F12. Collections 01–04 contain shells, hardware, graphics and studio elements. `model.glb` is a simplified material preview. Dimensions are Ø148 × 162 mm including the 1 mm foot. The origin is on the support plane, with +Z up and −Y facing the bed. Refer to `MECHANICAL_INTERFACE.json` for coordinates.

For a 256 mm square bed, print the three files under `plates_256/` separately. The six-object `model.3mf` uses a 320 mm square layout. Use individual files in `stl/` for smaller beds. Keep 100% scale and use millimetres. Parts are bed-oriented. Select your own machine and material profiles.

### Build and use

1. Print fit and light-transmission coupons. For P05 try milky PLA, a 0.4 mm nozzle, 0.12–0.16 mm layers and three nominal 0.40 mm paths. Enable variable line width and disable spiral mode. Inspect upper overhangs, gaps and seams. Support P03's inward ledge as necessary. P06 is already inverted. Keep the P02 window solid, plain and free of metal or carbon additives.
2. Apply the rubber foot to P01. Secure and insulate the Ø82 × 4 mm steel disc in the Ø82.8 mm pocket. Seat the Ø115 × 1.6 mm controller at Z9 with a flat underside. Dry-fit first and use small amounts of electronics-safe neutral-cure silicone at the edges.
3. Attach P04 on the clear front land. Aim the antenna 15° above horizontal toward −Y. The 24 GHz HLK-LD2410B is a presence sensor. For breathing research, the alternative 60 GHz MR60BHA1 envelope shifts 2.3 mm down the rails. Check the actual board revision, rear components, power, data and RF spacing before committing. Install one radar only. Fit P02 before inserting the wired USB-C receptacle from inside through the rear 13 × 7 mm opening. Check strain relief and plug clearance.
4. Bond the aluminium spreader and LED board to P03. The 24 RGBWW packages sit on an 84 mm pitch circle. Use the warm-white channel and mix amber with RGB. Route leads through the centre. Fit the Ø46/34 mm capacitive foil under P06. Run its insulated lead along the back. Dry-fit both P05 seats before applying clear silicone.
5. After electrical development, use a current-limited bench supply. Test temperature rise, touch sensing and radar response with and without the enclosure, including LED switching. Leave the window bare for RF trials. Avoid overnight or unattended use until these tests pass.

Budget estimates are CNY 197.24 for the reference configuration or CNY 308.24 with the alternative module. These are allocated small-batch costs, excluding freight, labour, development and rework. Prices have not been quoted live. Original project files are released under the [MIT License](LICENSE). Retain the copyright and permission notice when redistributing. Module names identify third-party components.

## 从源码复现 / Rebuild from source

在空目录中放置 `source/`，从该目录执行下列命令。脚本在当前目录新建 `work/` 与 `output/`，重复运行会覆盖同名生成文件。使用 Blender 5.3 自带的 Python、NumPy 和 glTF 支持。普通安装保持 `OVM_BLENDER` 未设置，使用内置建模路径。只有受信任的工作室环境需要设置该变量。

Copy `source/` into an empty directory and run there. The scripts write `work/` and `output/` under the current directory. Use Blender 5.3 with bundled NumPy and glTF support. Leave `OVM_BLENDER` unset on a standard install. The studio-only assembly checks use that optional helper. Run the verification scripts on the assembly checkpoint before adding studio objects.

```sh
blender -b --factory-startup --python-exit-code 1 -P source/build.py
blender -b work/02_assembly.blend --python-exit-code 1 -P source/export.py
blender -b work/02_assembly.blend --python-exit-code 1 -P source/verify.py
blender -b work/02_assembly.blend --python-exit-code 1 -P source/thickness.py
python3 -I source/plates.py
blender -b work/02_assembly.blend --python-exit-code 1 -P source/studio.py
blender -b output/scene.blend --python-exit-code 1 --python-expr "import bpy; [bpy.ops.render.render(write_still=True,scene=s.name) for s in bpy.data.scenes]"
python3 -I -c "import shutil; shutil.copyfile('output/renders/amber.png','output/thumbnail.png')"
```

可选装配图使用 Pillow 与 Noto Sans CJK，其他系统按本机路径调整 `layout.py` 中的字体。Optional assembly sheet generation requires Pillow and the Noto Sans CJK font at the path specified in `layout.py`.

```sh
blender -b work/02_assembly.blend --python-exit-code 1 -P source/inspection.py
python3 -I source/layout.py
```

`qa_check.json` 和六视图记录本次工作室质检。开源包内的 `verify.py` 与 `thickness.py` 可独立重跑几何核验。The studio QA snapshot and six-view sheet are included. The geometry and thickness verification scripts run independently of the studio tools.