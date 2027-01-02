# QuoteClock · 文学名句水墨屏桌面时钟

**Creative Guild · Batch 2 · #56**　`literary-quote-epaper-desk-clock`　`hybrid`　**P1.0 · MIT**

![QuoteClock 胡桃木桌面时钟，屏幕显示正午与《达洛维夫人》引文](images/thumb.jpg)

[打印件](print/) · [装配预览](model.glb) · [机械接口](MECHANICAL_INTERFACE.json) · [板框](PCB_OUTLINE.dxf) · [采购估算](BOM.csv) · [工程报告](REPORT.md) · [English](#english)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

![工程质检与多视图总览（Qa Sheet）](images/qa_sheet.png)

*工程质检与多视图总览（Qa Sheet）*
<!-- ASSEMBLY_VISUALS_END -->

## 一本停在正午的书

从用文学片段报时的想法出发，我们把钟面设计成一页装帧好的书。后倾的深色木框托着暖白斜切内衬，细金线呼应侧面的 56 道直纹旋钮，底边烫印一枚翻开的书。屏幕不发光，依靠环境光阅读。正午示例选自弗吉尼亚·伍尔夫的《达洛维夫人》。

本阶段交付**可打印外壳与电子接口定义**。`scene.blend` 包含书房布景、硬件占位和三台相机。`model.glb` 仅含产品。`preview_400x300.png` 是静态单色显示样张。每分钟更新、转动切换语种、短按后转动调整字号、长按刷新属于下一阶段的固件设计目标。当前没有可供上电的电路或固件。

| 部位 | 公称值，单位 mm |
|---|---|
| 整机 | 宽 132，含 124 宽壳体和右侧 8 外伸量。高 104，底深 56 |
| 正面 | 后倾 12°。4.2 英寸，400 × 300，视窗 84.8 × 63.6 |
| 玻璃假设 | 91 × 77 × 1.3，有效区距左、上边 3.1、3.4。排线向下 |
| 主板 | 腔 110 × 78，建议板 109 × 77 × 1.6。M2.5 四孔，孔距 102 × 70 |
| 旋钮 | 公称 Ø23，Ø6 D 轴，轴套孔 Ø7.4，面板有效厚 2.8 |
| 后盖 | 4 对 Ø5 × 2 磁铁。2000 mAh 带保护电芯槽净空 70 × 44 × 8.5 |
| 充电 | 底面 16 × 9 深 11 插头沉井，11 × 5 通口，独立接线小板 |

### 打印与装配

1. **先核实实物。** 对照接口文件量裸屏偏心、排线弯曲半径、编码器轴长与按压行程、电池含保护板外形和 USB 插头包胶。孔与 D 轴先打小样。建议先做纸板电池假件和 PCB 空板试配。
2. **导入切片器。** `model.3mf` 是适用于 256 × 256 平台的四对象几何拼盘。按不同材料制作时分别导入 `print/` 下的单件 3MF 或毫米制 STL。维持 100% 比例。主体和后盖的背面、前框的平背面、旋钮的轴孔面已朝下。主体使用可拆支撑，检查柱端、沉台、孔口及支撑取出路径。建议 PETG、0.4 喷嘴、0.16 层高、4 道壁、20% 填充。旋钮及金线细节宜用 0.2 喷嘴或光固化，另行校准孔径。
3. **处理外观。** 去毛刺，遮蔽胶合面、轴孔与沉台后再上色。深棕基底擦木纹，哑光暖白内框沿金线位置转印，旋钮喷黄铜漆。下缘书纹可用 `folio_transfer.svg` 制版。网格文件本身不带涂层。螺柱 Ø2.10 导孔深 7，清孔后用 M2.5 底攻限深加工，先在废件试扭矩。
4. **组装前脸。** 用约 0.20 厚窄条胶将裸屏边缘对准前框背面，以有效像素居中。排线从下方槽穿入，前框压在左右及上侧台肩的 0.15 胶层上。只按边框，避免压玻璃或折死排线。
5. **安装控制件。** 从内侧装编码器并从外侧沉孔锁紧。D 轴平面朝上时试装旋钮，轴端目标 X=68.35，留 0.85 外部轴向间隙。必要时用薄型可拆套片消除松旷。自内向下对正 USB-C 小板，先带线试插，固定板边并做应力释放。主板右侧凹口避开编码器，用四颗 M2.5 × 6 固定。板框从正面观察，背面观察时方向相反。
6. **合盖。** 先标出四对磁铁极性，逐对试吸并用环氧胶固定，固化后检查拉脱力。将带保护的单节电池贴在盖内，连线从上方缺口引出并留检修余量。勿夹线、挤压电芯或让螺钉接触软包。开盖时从背面指槽轻撬，再断开电池插头。小磁铁远离儿童。
7. **充电限制。** 平放会挡住底口，插线应将钟体倾起并稳妥支撑。USB-C 转接板只引出电源。使用经验证的单节锂电充电管理、温度保护和正确的 Type-C 受电端配置，严禁将 5 V 直接接到电芯。未完成电路与电池验证前仅做无电试配。

## English

### QuoteClock · Literary Quote E-Paper Desk Clock

The clock borrows the idea of telling time through literature. A walnut-finished wedge holds a warm, plaster-like bevel around a page of non-emissive e-paper. A gilt folio and a 56-flute brass-finished crown echo the details of a bound book. The noon excerpt is from Virginia Woolf’s *Mrs. Dalloway*.

**Phase 1 covers the enclosure and the mechanical contract.** The 400 × 300 display image is a static example. Minute-by-minute quotes, language selection by rotation, press-and-turn type sizing and long-press refresh are firmware intentions. Board routing, charging electronics and firmware remain for Phase 2.

| Feature | Nominal specification in mm |
|---|---|
| Overall | 132 W including the 8 crown overhang × 104 H × 56 base depth |
| E-paper | 12° back tilt, 4.2 in, 84.8 × 63.6 opening. Assumed 91 × 77 × 1.3 glass, active top-left offset 3.1 × 3.4 |
| PCB | Vertical 110 × 78 bay, proposed 109 × 77 × 1.6 board. Four M2.5 posts on a 102 × 70 pattern |
| Controls | Ø6 D shaft, Ø7.4 panel bore, Ø23 nominal crown, recessed USB-C on underside |
| Service | Four pairs of Ø5 × 2 magnets. 70 × 44 × 8.5 tray for a protected 2000 mAh single cell |

### Print, assemble and use

1. Measure the panel, lower flex, encoder reach, battery protection board and cable overmould first. The board DXF is in front view, with positive X toward the crown. Import `OUTLINE` as the perimeter and recreate `NPTH` as four 2.9 mm non-plated mechanical holes. Check the orientation before routing.
2. Use the individual 3MF or STL files in `print/` at 1:1 in millimetres. `model.3mf` lays out all four parts on a 256 mm square bed. It contains geometry only. Start with PETG, four walls, 0.16 mm layers and 20% infill. Support the shell ledges and bosses. Use a fine nozzle or resin for the crown. Test holes and the D fit on coupons. Apply walnut grain, matte ivory and metallic finishes after masking mating surfaces.
3. Tap the 2.1 mm blind pilots to M2.5 without breaking through the 7 mm depth. Bond the glass border to the mat with 0.20 mm tape and align the active pixels. Pass the flex through the bottom opening. Attach the mat on 0.15 mm side and top tape. Avoid pressure on the display.
4. Secure the encoder from inside using the recessed nut. Check the crown for free rotation and press travel. Trial-fit a slim cable before bonding the separate USB-C board to its internal seat. Strain-relieve the wiring. Fit the notched PCB with four M2.5 × 6 screws.
5. Mark magnetic polarity, bond the eight disks and test retention after curing. Keep magnets away from children. Use a protected pack up to 68 × 42 × 7 including the protection circuit. Tape it to the door, route a slack keyed lead through the notch and check for pinching. Release the door gently and unplug the pack before service.
6. Tilt and support the clock for cable access. The USB socket requires a correctly configured sink, a verified single-cell charger and temperature protection. Never connect USB power directly to the cell. Keep first fit checks unpowered.

## 重建工程 / Rebuild

交付的 Blender 文件已内嵌贴图。以下命令适用于全新的空目录，把 `source/` 复制到其中执行。工具为 Blender 5.3、Python 3、NumPy、Pillow 及 Liberation 字体。若系统字体位置不同，请调整 `surfaces.py` 的字体目录。构建脚本可脱离工作室辅助库执行。

The packed `.blend` opens directly. To rebuild the product and renders, copy `source/` to a fresh directory and run the commands below there. Use Blender 5.3, Python 3 with NumPy and Pillow, and Liberation fonts. Adjust the font path in `surfaces.py` on other systems. The studio helper library is optional.

```sh
blender -b --factory-startup --python-exit-code 1 -P source/enclosure.py
python3 -I source/surfaces.py
python3 -I source/interface.py
blender -b work/01_blockout.blend --python-exit-code 1 -P source/study.py
blender -b work/02_study.blend --python-exit-code 1 -P source/export.py
python3 -I source/validate.py
blender -b output/scene.blend --python-exit-code 1 -P source/probe.py
blender -b output/scene.blend --python-exit-code 1 --python-expr "import bpy; bpy.ops.render.render(write_still=True)"
cp output/renders/hero.png output/thumbnail.png
blender -b output/scene.blend --python-exit-code 1 --python-expr "import bpy; s=bpy.context.scene; s.camera=next(o for o in s.objects if o.type=='CAMERA' and o.name.startswith('02')); s.render.resolution_x=1600; s.render.resolution_y=1200; s.cycles.adaptive_threshold=.031; s.render.filepath='//renders/crown.png'; bpy.ops.render.render(write_still=True)"
```

## 原创与许可 / Originality and licensing

本项目只借鉴文学报时这一品类思路。原创几何、结构、外观、建模代码、图纹和文档按 [MIT](LICENSE) 许可发布。未复制第三方产品模型、商标、Logo 或专有外观。引文归原作者，字体沿用自身许可。

Original design, geometry, finishes, scripts and documentation are released under [MIT](LICENSE), © 2026 Creative Guild Contributors. No third-party product models, trademarks or proprietary designs are included. The short literary excerpt is credited to its author. Font files are not redistributed. Verify applicable rights for any text library you add.

引文核对来源 / Text reference — Virginia Woolf, *Mrs. Dalloway* (1925), [Project Gutenberg eBook 71865](https://www.gutenberg.org/ebooks/71865).