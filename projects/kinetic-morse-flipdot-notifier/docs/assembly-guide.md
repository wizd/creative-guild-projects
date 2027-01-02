# MorseDot · 翻片莫尔斯电码桌面提示器

**Creative Guild · Batch 2 · #57 · hybrid · P1-A**  
`kinetic-morse-flipdot-notifier` · [MIT](LICENSE)

![MorseDot 正面 / front view](images/thumb.jpg)

[五秒演示 / Film](final.mp4) · [动画模型 / Animated GLB](model.glb) · [分解图 / Exploded view](renders/exploded.png) · [物料 / BOM](BOM.csv) · [PCB 接口 / Mechanical interface](MECHANICAL_INTERFACE.json) · [检验报告 / QA](REPORT.md)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/exploded.jpg" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="images/contact.jpg" alt="工程质检与多视图总览（Contact）" width="420" /><br/><code>Step 01</code> <sub>工程质检与多视图总览（Contact）</sub> |
| <img src="images/qa_sheet.png" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 02</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |   |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

七枚圆片从左到右依次翻亮，留下一个简短的消息 **UP**。明黄为点，橙色为划，黑面为待机。前三片组成 U `..-`，后四片组成 P `.--.`。点长 5 帧，划长 15 帧，码元间隔 5 帧，字母间隔 15 帧。每次翻转耗时 5 帧，亮面随后保持。前面板下方的点划是这组示例的固定印记，切换消息可省略这些印记。每片仅有一种亮色和一个黑面，任意文本可用时间长短编码，不能把同一枚圆片在黄、橙、黑三色间切换。

本设计从机械翻片时钟和摩尔斯提示器这一品类获得灵感。采用圆角炭黑套筒、内收的七孔面板、单轴短舵盘和可卸后盖。设计、装配、动画与文档由本项目独立制作，与同名众筹项目无隶属关系。第一阶段提供可编辑机械样机、接口约束和演示动画。板卡、开关和舵机为配合包络，电路、固件及实物测试留在下一阶段。

|项目|设计值|
|---|---|
|整机|宽 196 × 高 56 × 深 48 mm，含 1.6 mm 脚垫，忽略油墨厚度|
|显示|7 × Ø18 mm，厚 2 mm，轴距 25 mm，净孔 Ø22.6 mm|
|驱动|每片一只 GH-S37D 量级 180° 定位舵机，原舵盘修圆后同轴连接|
|机内|后置 175 × 36 × 1.6 mm PCB，4 × M2.5，孔距 166 × 28 mm|
|接口|后置 USB-C、MUTE、TEST，前面板 66 个 Ø1.06 mm 通孔|

### 先试一片，再装七片

1. 对照 [BOM](BOM.csv) 买 **一只** 可到 180° 的定位舵机。实量壳体、轴偏置、安装耳、出线和舵盘面高。目标是 20 × 8.5 mm 底面、输出轴离左缘 4.5 mm、前缘 4.25 mm，底至修整后舵盘面 22 mm。型号相同也可能行程不同。若实测不合，先改 `source/build.py` 的舵机包络、定位梳和垫片。SG90 尺寸更大，不可直接换装。
2. 先试打 B01 和定位梳对应段。打开 [3MF](model.3mf) 时保留 12 个独立对象，已按 256 mm 方形热床放置。小平台可分开导入 [STL](stl/) 并选毫米。建议哑黑 PETG、0.4 mm 喷嘴、0.16 mm 层高、3 圈壁。翻片建议 0.12 mm 层高，底脚朝下，增加裙边附着和局部支撑，精细件也可树脂打印。清孔、去毛刺并检查胶合面。正面薄涂白底和色漆，背面及底脚留黑。丝印源为 [前](ink_front.svg) / [后](ink_rear.svg) 两张透明矢量稿，以 196 × 54.4 mm 原尺寸从外侧贴合。
3. 使用限流稳压电源及舵机测试器，在额定电压下从中位逐步校准，轴不受力时找安全两端，禁止撞限位。将原配舵盘修至约 Ø6 mm，保留花键与紧固螺钉，先锁螺钉，再把 Ø5.6 mm 底脚同轴粘到平整舵盘面。先验证胶与舵盘塑料相容，避免渗入轴承。按黑面朝前设为待机。
4. 套筒 A01 内底 Z=4。定位梳 A05 开口朝前，前沿比套筒前端后退 0.3 mm，左边距中心 81.5 mm。放入七个组件，输出轴朝上偏左，0.5 mm 胶垫作名义起点。使舵盘接触面 Z=26.5、轴 Y=−16.9、盘心 Z=36.5。调整垫片时用 `垫片厚 = 22.5 − 实测舵机底至舵盘面高度`，结果为负就改结构。引线向后，避开转动区。逐个试转，临时贴合 A02 检查孔缘，前方至少留 4 mm。
5. 将遮光板 A04 顶边粘在内顶，面向翻片的一面 Y=−5，底边 Z=24。确认通孔畅通后薄胶固定前面板。先用纸样或验证板对位后盖 A03，再用 M2.5×6 从机内侧固定 PCB。按 [后视接口](PCB_reference_mm.dxf) 校验插头和按钮。盖好后盖，四角锁 M2×8 低头螺钉，底部粘脚垫。螺柱底孔要先在试件上验证，树脂件尤须防开裂。
6. Phase 1 可用舵机测试器逐路验证翻动。成机交互建议 TEST 顺序播放 UP，MUTE 暂停机械动作和提示音。完成电流预算、USB-C 取电和控制板设计前，请勿将七只舵机直接并接电脑端口。片中有合成机械声与电报码，实物的咔哒声、响度和寿命尚待打样。

## English

**MorseDot is a seven-cell desk notifier.** Its matte charcoal sleeve frames physical two-sided discs. Two yellow dots and an orange dash form U. A dot, two dashes and a dot form P. The film uses a five-frame unit at 24 fps, with one unit between marks and three between letters. Each rotor takes five frames to turn and then holds its state. Each cell has one painted colour and a black reverse. The printed key and paint order illustrate UP. For other messages, use timed pulses and omit the fixed key.

The category of kinetic clocks and Morse signalling inspired this independent design. There is no affiliation with the crowdfunding campaign. Phase 1 supplies the mechanical design and an animated fit model. The actuator, PCB and connector bodies are dimensional references. Electronics, firmware and physical qualification remain open.

|Feature|Nominal specification|
|---|---|
|Envelope|196 W × 56 H × 48 D mm with pads, excluding ink|
|Rotors|Seven Ø18 × 2 mm leaves on 25 mm centres, Ø22.6 mm aperture throats|
|Drive|One GH-S37D-class 180° positional micro servo per cell, coaxial trimmed horn|
|Board|175 × 36 × 1.6 mm upright, four M2.5 bosses, 166 × 28 mm hole spacing|
|Controls|Rear USB-C, MUTE and TEST. The front has 66 acoustic holes.|

### Build and operate

1. Qualify a single servo before buying seven. Check actual travel, cable exit and tabs. The target body footprint is 20 × 8.5 mm with the spindle 4.5 mm from the left and 4.25 mm from the front. Target height to the trimmed horn seat is 22 mm. Adjust the comb and shim for the purchased unit. An SG90 needs a different carrier.
2. Print a test rotor and a comb section. The [3MF](model.3mf) is a 12-object layout for a 256 mm square bed. Individual [STLs](stl/) use mm. Start with black PETG, 0.4 mm nozzle, 0.16 mm layers and three perimeters. Use 0.12 mm layers, a brim and local supports for upright rotors. Clear small holes, deburr and paint only the front faces. Print the optional front and rear SVG artwork at 196 × 54.4 mm without scaling.
3. Use a servo tester and current-limited rated supply. Centre the output and approach each endpoint gradually. Keep the original spline and screw, trim the horn to Ø6 mm, secure the screw, then bond the Ø5.6 mm foot concentrically. Test adhesive compatibility first. Keep adhesive out of the bearing. Set black facing forward at rest.
4. Fit the comb to the inner floor with the slots facing forward, left edge X=−81.5 mm and front edge Y=−21.2 mm. Mount each servo spindle up and offset left. Choose shim thickness in mm as 22.5 minus measured servo base-to-horn height. Redesign the seat if negative. Align all shaft centres to Y=−16.9, rotor centres to Z=36.5 and feet to Z=26.5. Route leads rearwards. Dry-fit the fascia, sweep one channel at a time and leave 4 mm clear in front.
5. Bond the baffle to the inner roof with its front at Y=−5 mm and bottom at Z=24 mm. Bond the fascia after checking motion. Verify a dummy board, then fasten the PCB with four M2.5×6 screws from inside. Check plug access and button travel. Close with four M2×8 low-head screws and attach the pads. Test the pilot diameters on scrap first.
6. Bench-test each channel separately. The proposed TEST command plays UP. MUTE should suppress motion and sound. Validate inrush and USB-C current negotiation before powering the array. The movie uses synthesized clicks and a Morse sidetone. Physical sound, speed and endurance remain untested.

### Open and rebuild / 打开与复现

[scene.blend](scene.blend) opens on the hero pose. Rewind to frame 1 to play the two-shot demonstration. The service camera is available separately. [model.glb](model.glb) contains one five-second animation. Use a single playback pass to retain the message. The sound design is in [source/clicks.wav](source/clicks.wav) and packed as a sound data block. For audio playback use the MP4 or align the WAV to frame 1.

Blender 工程默认打开第 119 帧，回到第 1 帧播放。GLB 建议单次播放，循环边界会直接回到全黑。声音已打包为数据块，工程未建立音频剪辑轨。带声观看用 MP4，重新剪辑可将 WAV 从第 1 帧对齐。参见 [重建命令 / Rebuild instructions](source/BUILD.md)。

## License / 开源

Copyright 2026 Creative Guild Contributors. The original geometry, scripts, documentation and media in this release are available under the [MIT License](LICENSE). Retain the notice when redistributing. Component names identify purchasing references only. 本版原创几何、脚本、文档和媒体按 MIT 开放，分发时请保留许可与版权声明。零件型号仅作选型参考。