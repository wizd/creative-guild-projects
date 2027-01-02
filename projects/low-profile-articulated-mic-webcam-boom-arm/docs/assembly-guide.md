# BoomArm Studio · 低矮隐藏走线麦克风与摄像头悬臂架

**Creative Guild · Batch 3 · #105**　`mechanical`　`low-profile-articulated-mic-webcam-boom-arm`

![双段低矮悬臂与桌夹](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/exploded.jpg" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 中文指南

直播时，显示器下方的空间往往空着，麦克风线却横在键盘上。这个设计把两段臂放在不同高度，让它们可以上下叠合。打开浅色顶盖就能直接放入线身，大插头留在外面。灵感来自沃尔玛及亚马逊上的低位直播支架品类。结构、外观、代码、图片与文档均为独立原创。项目依 MIT 许可发布。

**先量净空。** A 臂及基座轴帽最高约 64 mm，B 臂及肘部轴帽最高约 111 mm。建议只有臂身经过屏幕下方，预留至少 120 mm，再按线缆弯曲弧和安装误差增加。直立球台顶端达 190.5 mm，应从屏幕侧面或前方绕出。随附麦克风为情景示意。

|设计项|规格|
|---|---|
|水平伸展|两段各 270 mm，基轴至俯仰轴 540 mm|
|安装|15–55 mm 实心桌边，M12 丝杆，双面软垫|
|回转|两轴各两只 608-2RS，M8 轴与可调摩擦片，无线状态可整圈回转|
|承力|每臂两条 6061-T6 铝排贯通三件打印件，M6 双栓接头|
|走线|20 × 12.5 mm 开口槽，每臂 178 mm 盖板，先按单条外径 ≤ 8 mm 试装|
|末端|18 齿、20° 分度，另配可锁球台。1/4″-20 公头直装或选配 3/8″-16、5/8″-27 转换头|
|制造|13 个打印件，220 × 220 mm 四盘，0.4 mm 喷嘴。另需五金与钻孔铝条|
|载荷|1.2 kg 为静载设计目标，尚无实物额定值。请先用配重试验|

### 制造与装配

1. 打开 [工程报告](REPORT.md) 和 [物料表](BOM.csv)。用 [装配 STEP](assembly.step) 查看零件，用 [GLB](assembly.glb) 预览。按 [DXF](reference/rail_1to1.dxf) 制作四条 218 × 20 × 5 mm 铝排，标记下边，孔轴离下边 9 mm，去毛刺。
2. 导入 [四盘 3MF](parts.3mf)。若切片器仅显示一个大场景，请逐盘导入 [01](plates/01.3mf)、[02](plates/02.3mf)、[03](plates/03.3mf)、[04](plates/04.3mf)。先校准轴承孔、横栓孔、卡扣与铝排插槽。按报告设置支撑和材料。
3. 每段依次穿入双铝排、桁架和两端座，穿入四枚 M6 横栓。用 18 mm 隔管隔开两只轴承，装好摩擦环、端垫、M8 轴及防松件，先装上臂，再装下臂与桌夹。安装 M12 丝杆、压杯及双螺母手轮。
4. 用 M6 贯栓、大旋钮和垫片合拢两片端齿。用 1/4″-20 螺钉从托架下方固定球台。按设备实际牙型选择转换头。#87 QuadMic USB 和 #83 TrackCam AI 的螺纹、孔深与外廓仍需实物复核。
5. 扶住设备并卸力，再松开旋钮，使齿面完全分离后调角。重新啮合并锁紧。上方铺线，肘部向外留松弯，最后扣盖。收拢前先看线缆能否自由移动，带线时不要连续绕圈。

**安全。** 先接独立防坠绳，避开人员、显示器与易碎物。禁夹玻璃、蜂窝板、松动桌边。未做蠕变、疲劳或冲击验证。用配重逐级试载并检查夹具滑移、裂纹和齿盘跳齿。该项目是无源机械件，无供电或电路。仅通过完好绝缘的低压音频或 USB 线，使用设备规定的隔离、限流电源。

<!-- removed broken legacy image ref: renders/working.png -->

## English · Low-Profile Articulated Mic & Webcam Desk Boom Arm

This original mechanical design responds to two common streaming-desk problems seen in the Walmart and Amazon product category. A tall arm can obscure the screen, and a loose audio lead catches on the keyboard. Two links fold above one another. Removable lids let you lay the cable into the channel without pushing an XLR plug through a narrow hole.

**Check the space under the display.** The lower and upper links, including pivot heads, rise to about 64 and 111 mm above the desk. Start with 120 mm of clearance for the links and allow extra space for the cable loops. Keep the upright head and device outside the display footprint. The bare vertical stud reaches 190.5 mm.

- The base and elbow each use two 608 bearings, a friction ring and an M8 axle. Uncabled rotation is mechanically unrestricted. Two 270 mm links provide 540 mm from the base axis to the pitch axis.
- The clamp takes solid 15–55 mm desktops. Two continuous aluminum spars per link bridge the printed joints. The 20 × 12.5 mm channels are sized for one flexible cable up to 8 mm OD for initial testing.
- An 18-tooth face coupling indexes pitch in 20° steps. A purchased locking ball head handles fine adjustment. Use the 1/4″-20 stud directly or select a 3/8″-16 or 5/8″-27 male adapter. Confirm thread form, depth, device envelope and mass for #87 QuadMic USB and #83 TrackCam AI before mounting.

### Build and operate

1. Review the [BOM](BOM.csv), [exploded view](renders/exploded.png) and [assembly STEP](assembly.step). Drill four 218 × 20 × 5 mm 6061-T6 bars to the [full-scale DXF](reference/rail_1to1.dxf). The 6.3 mm through-holes are 9 mm above the lower edge, at 10, 30, 188 and 208 mm along each bar.
2. Print the 13 components on the four 220 mm plates in `plates/` or use `parts.3mf`. Use dry, tough engineering filament for load-bearing parts and unfilled PETG for the snap lids. Start with a 0.4 mm nozzle, 0.2 mm layers and six walls. Support the head bracket and exposed overhangs locally. Keep the rail slots clear.
3. Slide both spars through each truss and into the end blocks. Fit four M6 cross bolts per arm. Place an 18 mm sleeve between each pair of bearing inner races, fit shims and friction rings, then install the elbow and base axles. Add the M12 clamp screw, foot, pads and locked handwheel.
4. Assemble the toothed joint with its M6 bolt and handwheel. Fasten the ball head from below with a 1/4″-20 screw. Support the device and disengage the teeth fully before changing pitch. Re-engage the teeth, lock the knob and check the ball lock. Lay the cable in from above, retain a generous loop outside each moving pivot and snap on the covers. Avoid cable wind-up.
5. **The 1.2 kg static payload is a design target.** Test with dummy weights and an independent safety tether before mounting equipment. Keep people and displays clear. Avoid glass, hollow or damaged desktops. Inspect for creep, slip, tooth wear and cracks. No physical endurance test or rated payload is claimed. This passive assembly contains no electronics. Route only intact, insulated low-voltage leads and use appropriately isolated, current-limited equipment supplies.

## 从源码重建 / Rebuild from source

Tested with Python 3.11 and the packages in [requirements.txt](src/requirements.txt). Run from the project root in a provisioned environment. Use `cadpython` in the CAD sandbox. The destination should be new or empty.

```bash
python src/rebuild.py regenerated src/params.json --render
```

`src/model.py` defines the printed solids. `src/studio.py` supplies the purchased-part envelopes and checks eight poses. `src/validate.py` reopens the files and sweeps the elbow in 5° steps. `src/plates.py` contains the fixed plate coordinates. Edit `src/params.json` for this command, then adjust the plate positions and matching hardware if dimensions change. Omit `--render` for geometry and checks only. The optional CAD environment adds the wall-ray check and section sheet with `cad run src/model.py --bed 220x220x220 --out build`. That command reads `PARAMS` in the Python file and accepts `--set` overrides.

![Exploded view](images/exploded.jpg)

## 许可 / License

Copyright © 2026 Creative Guild Contributors. [MIT](LICENSE) covers this project's original source, CAD geometry, illustrations and documentation. Retain the notice when redistributing. Product names describe compatibility or category inspiration only. No third-party product geometry, trademarks or logos are included as design elements. External packages retain their own licenses.
