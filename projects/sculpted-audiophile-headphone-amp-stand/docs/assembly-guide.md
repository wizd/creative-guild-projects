# Headphone Arch · 宽弧护头梁耳机与耳放收纳支架

**Creative Guild · Batch 3 · #102**  
`sculpted-audiophile-headphone-amp-stand` · `3d-print` · MIT

![暖木与石墨黑支架](images/thumb.jpg)

[装配分解图](renders/assembly.png) · [背面绕线](renders/winding.png) · [A4 试放与裁切纸样](print/Fit_A4.pdf) · [物料](BOM.csv) · [自检报告](REPORT.md) · [English](#english)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/assembly.jpg" alt="装配指引图（Assembly）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly）</sub> | <img src="images/qa_sheet.png" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 02</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 设计与适配

从桌面耳机架常见的头梁局部受压、耳机线拖桌和小型解码器无处收纳三个问题出发，支架将承托面做成横向鼓起、前后微凹的鞍面。黑色双肋在中段扭转，左肋背面收进两只滑钩。底座前部用植绒片隔开设备和打印层纹，下面藏有可开启的配重仓。

| 部位 | 设计尺寸与用途 |
|---|---|
| 装配外形 | 收起宽 138 × 深 118 × 高 248 mm。两钩拉出后总深 130.25 mm，不含线材。|
| C01 / C02 | 硬托 128 × 48 mm，柔性贴垫 123 × 46 mm，中心竖向厚 2.24 mm。中线前后两缘比中央高 2 mm。|
| A02 / F01 | 槽底 120 × 70 mm、R11，深 10 mm。贴 1 mm 绒片后有效深度 9 mm。建议直角机身底面不超过 110 × 60 mm。|
| A01 | 114 × 65 × 9.2 mm、R10，理论空腔 67.38 mL。建议使用装有约 180–200 g 无铅钢珠的密封扁袋，以能平合为准。|
| D01 / D02 | 钩中心距 102 mm，建议同步拉出 18 mm。演示使用外径 2.1 mm 的 2 m 软线，绕 7 圈。|

**先试尺寸。** 未随任务提供 #71 HiFiDesk DAC 的机身或接口图。按 100% 实际尺寸打印 [A4 纸样](print/Fit_A4.pdf)，先量底部 100 mm 标尺，再放设备核对圆角、脚垫、旋钮及插头。靠后部分上方有弯曲立柱，高设备应另核对立体净空。低于 9 mm 侧壁的接口可能无法接线。槽位也可收纳小尾巴、耳塞盒。此架为无源收纳件。

## 打印

在 `print/` 按盘选择 `.3mf` 或同名 `.stl`，每盘打印一次。单件补印用同名文件夹。两套格式是同一几何，均按 mm、100% 导入。通用 3MF 含摆位与独立对象，需自行选择打印机、耗材及温度。装配 GLB 中有五金与绒片，请勿整件切片。

| 盘 | 内容 | 方向和建议 |
|---|---|---|
| 01 Hull and hooks | A01、D01、D02 | 黑 PETG。配重开口朝上，钩盖外侧着床，滑杆竖起。|
| 02 Walnut | A02、C01 | 胡桃木色 PETG。托盘朝上，头梁托前缘着床，卡槽在打印的后段。|
| 03 Ribs | B01、B02 | 韧性 PETG。底脚着床，卡爪朝上，高 209 mm，建议 8 mm 外沿及低加速度。|
| 04 TPU | C02 | 90A–95A TPU，前缘着床，6–8 mm 外沿，慢速，遵循耗材厂商的脱模建议。|

建议 220 × 220 mm 热床，Z 行程至少 210 mm。用 0.4 mm 喷嘴、0.2 mm 层高、4 道壁和 5 层顶底，填充 20–30%。卡爪、柱底螺孔和滑钩局部加密，薄弹片尽量实心。先校准首层、孔径和桥接。按免支撑方向排盘，在切片预览中确认 C01 卡槽沿短边桥接（最大约 14.4 mm）、B01 通道顶面横跨 8 mm，检查底部沉孔台阶。首打可局部截取卡爪和对应插槽试配。尚未实机切片或打印。

## 装配和使用

以托盘朝自己为正面。[分解图](renders/assembly.png) 的字母与文件名一致。备好小号螺丝刀、手用丝锥、限深器、细锉、软胶和护目镜。先清除首层外扩与毛刺，确认滑槽内没有桥接垂丝。

1. **先攻丝。** B01、B02 底部各两个 Ø3.4 mm 孔用 M4 × 0.7 底锥，孔深 14 mm，目标有效牙深约 12 mm。A02 下侧前排两个 Ø2.08 mm 孔用 M2.5 × 0.45 底锥，孔深 9 mm，目标约 7 mm。B01 外侧两孔 Ø2.5 mm 用 M3 × 0.5，攻穿单侧壁后清屑。用手慢转，避免钻穿盲孔。
2. **装伸缩钩。** 从 B01 背后插 D01（下，长唇向下）与 D02（上，长唇向上）。将槽对准侧孔，装 H07、H08 两枚 M3 × 10，钝端进入滑杆长孔。确认两个钩都可拉出约 18 mm 且不能直接拔脱。卡滞先退螺钉检查，不能强拉。
3. **封仓。** 将密封配重袋平铺在 A01，避开孔位和接合边。试合 A02，确认无鼓包，再从底面前两孔装 H05、H06 两枚 M2.5 × 16。螺钉头不得凸出底面。
4. **锁柱。** 左 B01 右 B02，钩朝后，柱脚与后排孔对齐。从下往上穿 H01–H04 四枚 M4 × 35，先全部带入，再交替手紧。不要用冲击起子。检查底座无摇晃。
5. **扣顶。** C01 槽靠近后缘，较宽悬伸面向前。两边同时对准，托住柱肩，垂直均匀压下至肩面贴合。不要敲击、靠顶托提起整架或反复掰动卡爪。若装不进，先查桥接下垂与爪距。
6. **贴软层。** C02 居中，用约 0.16 mm 的柔性转移胶贴合，固化后检查无尖边。按纸样裁 F01 并贴入托盘。渲染图中的木纹和金线为饰面示意，可用木色材料配合仿木纹涂饰、金色漆笔，避开滑动面与耳机接触面。
7. **试用。** 稳固平桌上先用替代物逐步试载，检查卡扣、倾斜和回弹，再居中挂耳机。两钩等量拉出后断线松绕，取线后再收回。演示回转半径 11.6 mm，只用于允许该弯曲半径的柔软线。较硬、较粗或光纤线请按其规定弯曲半径存放。

宽弧与柔性垫可降低局部压痕风险。不同泡棉、皮面和悬浮带的长期表现待实测。定期检查接触处、松动、白化、开裂与倾覆风险，出现异常请卸载。密封小颗粒，远离儿童、宠物和热源。不要挡住耳放散热口，不要把通电设备包进仓内。产品不含电路、充电器或电源，外接设备使用符合规格的绝缘、限流电源。

## English

**Headphone Arch — Contoured Headband-Saving Over-Ear Headphone & DAC Stand**

A narrow peg can concentrate pressure on a padded headband. This open design uses a transverse crown with a shallow front-to-back hollow and a compliant skin. A pair of twisting ribs conceals two sliding cable returns on the left. A felt-lined recess sits above a removable ballast compartment. The inspiration is the desktop audio accessory category and its everyday usability issues.

**Fit.** The closed stand measures 138 W × 118 D × 248 H mm. Depth reaches 130.25 mm with both returns out. The rigid saddle spans 128 × 48 mm and carries a 123 × 46 mm TPU pad. The tray floor is 120 × 70 mm with R11 corners and 9 mm usable depth above felt. Use 110 × 60 mm as a conservative rectangular footprint. No dimensioned #71 HiFiDesk DAC reference was supplied. Check [the full-size pattern](print/Fit_A4.pdf) at actual size with the 100 mm scale. Check plugs, controls, rear overhead clearance and cooling separately. Low side ports may be obstructed.

**Print.** Choose one 3MF or matching STL per plate at 100% in millimetres. The subfolders hold replacements. The generic 3MF files contain geometry and placement only. Use a 220 × 220 mm bed with at least 210 mm usable Z. Start with a 0.4 mm nozzle, 0.2 mm layers, four walls, five top and bottom layers and 20–30% infill. Reinforce the latch roots and screw bosses. Use the supplied support-free orientations. Verify bridges over the saddle pockets (up to 14.4 mm across) and the slide channels (8 mm across the flat). These settings await printer trials.

- **01** uses black PETG for the hull facing up and hooks standing on their flanges.
- **02** uses walnut-coloured PETG for the upright tray and the saddle on its front edge.
- **03** uses tough PETG for upright 209 mm ribs. Use an 8 mm brim and moderate acceleration.
- **04** uses 90A–95A TPU for the skin on its front edge. Print slowly with a 6–8 mm brim.

**Build.** Face the tray toward you. See the [exploded key](renders/assembly.png) and [BOM](BOM.csv). Remove burrs, check the slides and test the fit of a printed latch section first.

1. Hand tap the rib feet M4 × 0.7 to about 12 mm usable thread in 14 mm blind holes. Tap the two front holes under A02 M2.5 × 0.45 to about 7 mm in 9 mm holes. Use bottoming taps and a depth stop. Tap both side holes on B01 M3 × 0.5 through the near wall only.
2. Insert D01 lip down and D02 lip up from the rear. Seat H07 and H08, two blunt M3 × 10 screws, through the outer wall into the long slots. Check retention and 18 mm travel.
3. Lay a sealed, flat pouch of approximately 180–200 g lead-free steel shot in A01. The theoretical cavity is 67.38 mL. Reduce the fill until A02 closes flat. Secure the front with two M2.5 × 16 screws from below.
4. Fit B01 on the left, slots facing back, and B02 on the right. Start all four M4 × 35 screws from below and tighten alternately by hand. Check for rocking and protruding heads.
5. Face the saddle pockets toward the rear. Support both ribs and press C01 evenly onto both pairs of catches until flush. Avoid hammering, repeated flexing or lifting the assembly by its saddle.
6. Centre C02 with flexible transfer adhesive about 0.16 mm thick. Cut the 1 mm adhesive felt using the pattern and apply it inside the tray. Wood figure and gold lines illustrate optional hand finishing. Keep coatings away from sliding and contact surfaces.
7. Test progressively with a substitute load on a level surface. Centre the headband. Extend both returns equally and wind a disconnected lead loosely. The [demonstration](renders/winding.png) routes 2 m of 2.1 mm flexible cord in seven turns at an 11.6 mm turn radius. Respect the cable manufacturer's minimum bend radius. Unwind before retracting.

**Safety.** No physical load rating, long-term indentation guarantee or verified device fit is claimed. Inspect the padding, latches, screws and balance regularly. Unload if cracking, whitening or excessive flex appears. Keep shot and hardware sealed away from children and pets. Avoid heat. Maintain ventilation. The stand is passive with no electrical circuit. Use approved insulated, current-limited supplies for separate equipment.

## 复现 / Rebuild

在交付根目录中用 Blender 5.3 在新目录重建。脚本用于全新后台进程，会清空该进程的当前场景。几何、配色和板位分别在 `arch.py`、`studio.py` 和 `plates.py` 中。Blender 自带 Python 与 NumPy 即可完成主体重建。`pages.py` 为可选排版工具，使用 Pillow 和本地 Noto Sans CJK 字体。  
Run from this folder in fresh Blender processes. The generator clears its process scene. Use a new destination. The geometry does not depend on any private asset or optional studio helper. The page layout utility uses Pillow and local Noto Sans CJK fonts.

```sh
blender -b --factory-startup --python-exit-code 1 -P source/arch.py -- rebuild
blender -b rebuild/01_parts.blend --python-exit-code 1 -P source/inspect_parts.py -- rebuild/fit.json
blender -b rebuild/01_parts.blend --python-exit-code 1 -P source/plates.py -- rebuild/print
blender -b rebuild/01_parts.blend --python-exit-code 1 -P source/studio.py -- rebuild
blender -b rebuild/scene.blend --python-exit-code 1 -P source/detail.py -- rebuild
blender -b rebuild/scene.blend --python-exit-code 1 -P source/explode.py -- rebuild/exploded.png
```

打开 `scene.blend` 或 `winding.blend`，按 F12 重新渲染。滑钩沿全局 Y 轴移动 0–18 mm。演示线是独立静态网格，收钩前请隐藏演示集合。  
Open `scene.blend` or `winding.blend` and press F12. Both returns are constrained to 0–18 mm along global Y. The example cable is static. Hide the demo collection before retracting the hooks.

## 开源 / License

Copyright © 2026 Creative Guild Contributors. [MIT License](LICENSE). 本项目的几何、木纹、外观、代码和文档均独立原创，仅借鉴零售音频配件品类与使用痛点。未使用第三方品牌标识、专有产品模型或品牌外形。再分发时请保留版权及许可文本。  
The geometry, wood texture, industrial design, code and documentation are original. No third-party branding, product meshes or proprietary shapes are included. Retain the copyright and permission notice when redistributing.
