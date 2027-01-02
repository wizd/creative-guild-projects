# PocketBit Retro · 复古竖版开源掌上游戏机

**Creative Guild · Batch 3 · #84 · hybrid · 结构设计 · MIT**  
`open-esp32-retro-handheld-console`  
PocketBit Retro: Open-Source Vertical Pocket Retro Handheld Console (ESP32-S3)

<!-- removed broken legacy image ref: renders/pair.png -->

[机械契约 / Mechanical interface](MECHANICAL_INTERFACE.json) · [板框 / Board DXF](PCB_66x98.dxf) · [打印件 / Parts](print/) · [物料 / BOM](BOM.csv) · [验收 / Verification](REPORT.md) · [MIT](LICENSE)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="assembly/assembly_00_exploded_master.png" alt="00 总装爆炸图与 01–12 部件索引（HOLD 设计评审）" width="420" /><br/><code>爆炸图</code> <sub>00 总装爆炸图与 01–12 部件索引（HOLD 设计评审）</sub> | <img src="assembly/assembly_step_01_front_screen_keys.png" alt="01 前壳清洁、2.8&quot; IPS 试放与全套按键定位" width="420" /><br/><code>Step 01</code> <sub>01 前壳清洁、2.8&quot; IPS 试放与全套按键定位</sub> |
| <img src="assembly/assembly_step_02_pcb_fpc_speaker.png" alt="02 主板六孔预对位、18P ZIF 锁扣与声腔净空（HOLD）" width="420" /><br/><code>Step 02</code> <sub>02 主板六孔预对位、18P ZIF 锁扣与声腔净空（HOLD）</sub> | <img src="assembly/assembly_step_03_battery_harness.png" alt="03 绝缘假芯试装、J_BAT 极性核对与仓口走线（HOLD）" width="420" /><br/><code>Step 03</code> <sub>03 绝缘假芯试装、J_BAT 极性核对与仓口走线（HOLD）</sub> |
| <img src="assembly/assembly_step_04_rear_shell_shoulders.png" alt="04 肩键背视次序、顶边操作件与六点交叉紧固" width="420" /><br/><code>Step 04</code> <sub>04 肩键背视次序、顶边操作件与六点交叉紧固</sub> | <img src="assembly/assembly_step_05_qc_sheet.png" alt="05 成品三视图（74×108×20 R8）与 H0–H6 产测门禁" width="420" /><br/><code>Step 05</code> <sub>05 成品三视图（74×108×20 R8）与 H0–H6 产测门禁</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

### 设计与范围

从主流竖版掌机的单手携带、误触肩键和维修需求出发，PocketBit 用 R8 圆角包住暖灰前壳，透明靛蓝后壳内收四枚防滑肩键。橙色区分确认键和菜单键，横向扫过屏幕下方就能摸到内凹十字键及倾斜 12° 的动作键组。屏框可单独换色，背壳拆下后可以直接接近电池。屏幕展示为本项目绘制的 320 × 240 像素画《Last Light》。

本阶段交付机械设计与可复现模型。`scene.blend` 的 01、02 集合是打印件，03 是装配参照，04 为移印图文，05 为摄影棚。电子件只表达包络与装配方向。项目不含布线、固件或游戏。目标屏、电芯和连接器尚未锁定具体料号。

| 规格 | 设计值 |
|---|---|
| 含键帽的外形 | 高 108 × 宽 74 × 厚 20 mm，XY 四角 R8，侧壁 2 mm |
| 屏幕 | 2.8 英寸 IPS，320 × 240。独立屏框净窗 58 × 44，前壳让位 60 × 46 mm |
| 主板 | ESP32-S3 目标板 98 × 66 × 1.2 mm，角 R3，六处 M2 夹持 |
| 电池 | 1S 保护软包 2000 mAh 目标，舱内 53 × 37 mm，整包上限 51.8 × 35.8 × 6 mm |
| 操作 | D-Pad、A/B/X/Y、Select/Menu/Start、L1/L2/R1/R2、36 齿音量轮、电源键 |
| 端部 | 顶部音量与电源，底部从正面看由左至右为 3.5 mm、USB-C 充电和刷机预留、microSD |

### 打印与装配

1. 按毫米、100% 比例导入 [前壳](print/P1_Front.3mf)、[后壳](print/P2_Back.3mf)、[屏框](print/P3_Bezel.3mf)、[按键](print/P4_Controls.3mf)。每盘只需选 STL 或 3MF 一种。按键分色或补打用 `print/single/`。先打按键和局部配合样，滑动单边间隙为 0.30 mm。首层象脚、支撑疤和涂料都可能吃掉间隙。
2. 前壳外面朝下，后壳内腔朝上。FDM 建议 0.4 mm 喷嘴、0.16 mm 层、4 道墙起试。肩键凹槽、端口顶、十字键和肩键的底部悬边需在切片器查看并局部支撑。小键建议 0.2 mm 喷嘴或韧性树脂。3MF 未绑定机器、材料或支撑。树脂件另行倾斜排版、清洗和完全固化，选适合皮肤接触的成品材料。透明效果还需染色、打磨与抛光。
3. 空壳清毛刺，以假板核孔，分别试装顶端推键、拨轮和底部接口。底部突出壳壁内缘的插座优先采用分离安装的小板或软排线，先从内插入，再装主板。若采用一体板须验证插入路径。拨轮从内部装在匹配的 D 轴上，核对转动和轴向保持。
4. 前壳面朝下，由内放入三枚胶囊键、ABXY 与十字键，使止退边贴内面。十字键中心要有支点。装喇叭和泡棉、屏组件、弹性垫与主板。检查屏幕排线走向、键程和屏框覆盖，再以 0.12 mm 背胶固定屏框，避开可视区。字母是表面图文，需另做水贴或移印。
5. 从后壳内侧放入肩键，凸柱朝板。先以绝缘假电芯试装，出线走舱上缘缺口，电芯上方禁布焊脚。核实电池包尺寸、极性及膨胀余量后才可安装受保护电池。对齐六柱，背面交替拧入 M2 × 12 塑料成形螺钉。先试同材底孔，不可强拧或用螺钉把错位外壳拉紧。
6. 断电逐个检查回弹、拨轮、插头包胶和卡片弹出。只有在电气设计通过独立审核后才用限流电源进行首次上电。电源键逻辑、菜单及 USB 刷机行为取决于后续固件。

### 安全与开源

仅按隔离安全特低电压设计，外部使用合规 5 V USB 电源。必须配置电池保护、适配电芯的恒流恒压充电、电源路径、限流、过温及短路保护。保护板不能替代充电器。不要直接用 USB 给电芯供电，不挤压、刺穿、加热软包。出现鼓包、异常发热或异味立即停止使用。机壳有通孔，不防水。几何检查不能代替试印、温升、跌落与电气安全测试。

品类灵感仅用于定义需求。本项目机械结构、视觉设计、屏显插画、生成代码和文档独立创作，按 MIT 许可使用和修改，分发时保留许可与版权声明。未附第三方游戏、ROM、品牌标志、模型或字体文件。外购元件和工具按各自许可或规格使用。

## English

### Design and scope

PocketBit addresses portability, accidental shoulder presses and access for repairs. The warm grey face, translucent indigo back, recessed ribbed shoulder caps and angled button cluster share one compact envelope. A separate bezel frames **Last Light**, an original 320 × 240 pixel landscape. The only inspiration drawn from retail handhelds is the product category and its usability constraints.

结构设计 covers mechanical design. Collections 01 and 02 in `scene.blend` hold printable solids. Collection 03 contains fit references, 04 contains surface artwork and 05 contains the studio. The board, switches, battery and connectors are envelopes for coordination. Board routing, firmware and games are outside this release. Specific component fit still requires physical samples.

| Feature | Nominal specification |
|---|---|
| Envelope | 108 H × 74 W × 20 D mm including caps, R8 plan corners, 2 mm sidewalls |
| Screen | 2.8-inch IPS, 320 × 240, 58 × 44 mm bezel aperture over a 60 × 46 mm relief |
| Board | ESP32-S3 target, 98 × 66 × 1.2 mm, R3, six M2 fasteners |
| Battery | Protected 1S pouch, 2000 mAh target. Bay 53 × 37 mm, complete pack limit 51.8 × 35.8 × 6 mm |
| Controls | D-pad, ABXY rotated 12°, three auxiliary keys, four rear triggers, volume wheel and power plunger |
| Ports | Power and volume at top. Audio, USB-C charge/data and microSD at bottom |

### Fabrication and use

1. Load each of the four plates once at 100% in millimetres. Choose either STL or 3MF. `print/single/` has one STL per part. Check the nominal 0.30 mm per-side key clearance on a test print first. No slicer or printer profile is embedded.
2. Start with the front face down and back cavity up. For FDM try a 0.4 mm nozzle, 0.16 mm layers and four walls. Inspect bridges and support the shoulder recess, end ports, pivot and plunger overhangs. Use finer tooling for small caps. Reorient resin parts, wash and fully cure them. Select skin-contact suitable finishes. A clear back will require finishing.
3. Deburr and check the six holes against a dummy board. Seat protruding end connectors from inside before installing the board. Use separate wired carriers or verify the insertion path of an integrated PCB. Fit the power plunger and check D-shaft retention and wheel movement.
4. Insert front caps from inside, seating the flanges on the deck. Fit the pivot, switches, speaker gasket, display, lens and board. Check the FPC route and align the bezel with 0.12 mm adhesive. Apply artwork separately.
5. Insert rear shoulder caps with bosses toward the PCB. Test with an inert battery mock-up. Route leads through the bay notch. Confirm clearance for the protection PCB, insulation and swelling before installing the pack. Tighten six M2 × 12 thread-forming screws gradually in a cross pattern. Test pilot size on scrap first.
6. With power disconnected, verify key return, wheel rotation, plug insertion and card ejection. A reviewed electrical design and a current-limited bench supply are required before first power-up. Key mapping and USB flashing depend on future firmware.

### Safety and license

Use isolated extra-low voltage and a compliant 5 V USB supply. Require a protected cell, matched CC/CV charger, power-path management, current limiting, short-circuit and thermal protection. Never wire USB directly to the pouch. Keep solder points away from the cell. Stop use if the pack swells, smells unusual or becomes hot. No water ingress rating. Print trials, thermal, impact and electrical tests remain necessary.

The original mechanical work, illustration, scripts and documentation are available under the MIT License. Retain the copyright and permission notice when redistributing. No third-party games, ROMs, branded assets or font binaries are bundled.

## 复现 / Rebuild

将 `src/` 复制到空工作目录，以下命令从该目录运行。保留随包 PNG 可跳过第一行。建模使用 Blender 5.3，自检脚本 `verify.py` 使用 Blender 内置 Python。`audit.py` 的工位检查需要额外的 Blender Studio 技能路径，基础重建不依赖该环境。  
Copy `src/` to an empty project folder and run there. Keep the supplied PNG to skip Pillow. Use Blender 5.3 and set `PB_FONTS` to a local Liberation Sans directory for matching lettering. Without matching fonts the script falls back to Blender's built-in font. The supplied `.blend` already contains outlines and its packed image.

```sh
python3 -I src/horizon.py
blender -b --factory-startup --python-exit-code 1 -P src/build.py
python3 -I src/outline.py
blender -b output/scene.blend --python-exit-code 1 -P src/export.py
blender -b output/scene.blend --python-exit-code 1 -P src/verify.py
blender -b output/scene.blend --python-exit-code 1 -P src/render.py -- hero
```

将 `hero` 换成 `pair`、`inside` 或 `ports` 可分别渲染其他角度。  
Use `pair`, `inside` or `ports` in place of `hero` for additional views. Each view starts from the saved assembly. See `src/connections.md` for the original connection plan and `MECHANICAL_INTERFACE.json` for released dimensions.
