# DeskHub Tower · 立式双槽笔记本与 USB-C 扩展坞集成塔

**Weighted Vertical Dual-Laptop & USB-C Hub Integration Dock**  
Creative Guild · Batch 3 · #103 · `3d-print` · `vertical-laptop-usbc-hub-dock-tower` · MIT

![DeskHub Tower](images/thumb.jpg)

[双机使用 / Loaded](renders/in_use.png) · [装配分解 / Exploded](renders/assembly.png) · [后出线 / Rear](renders/saddle.png) · [六视图 / Review](renders/qa_sheet.png) · [物料 / BOM](BOM.csv) · [工程报告 / Report](REPORT.md)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/assembly.jpg" alt="装配指引图（Assembly）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly）</sub> | <img src="images/qa_sheet.jpg" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 02</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

本项目从沃尔玛和亚马逊常见的合盖支架、条形扩展坞两类产品出发，解决合盖设备占桌、插卡要摸到背面、桌上散线三个问题。中央立板固定，两块外板各用一对燕尾脚和两颗旋钮独立调节。双钢块置于底层两侧，线缆从中间通过。三块阶梯立板各有 15 道斜向贯穿通风槽。

**先量设备再打印。** 这是可复现的无源机械原型。工程中的扩展坞、两台合盖电脑、触控笔与线缆用于展示适配关系。需自备成品电子设备。打印文件不含电路、采购件及表面印字。

| 项目 | 设计值与选型条件 |
|---|---|
| 外廓 | 186 × 118 × 88 mm，含 2 mm 脚垫，不含插入设备及线缆。正面为 −Y |
| 两槽 | 衬条间净宽各 10–26 mm。示例前 17 / 后 21 mm。两侧各有 1.4 mm TPU，底垫厚 2.4 mm |
| 扩展坞 | 样机沿机身三轴 130 × 28 × 15 mm，接口法线高于水平 20°。两端各留至少 2.3 mm 无接口区，前面可插盘与读卡 |
| 出线 | 后出口名义 68 × 16 mm，中段入口避让宽 66 mm、净高 20 mm。选后接口集中在中间的短头线材 |
| 配重 | 两块 70 × 32 × 12 mm 钢条，按密度 7.85 g/cm³ 估算合计约 422 g |
| 笔槽 | 右侧直立，槽半径 4.8 mm，两个 Ø6 × 2 mm 磁铁。示例笔径 8.64 mm，钝端向下 |

7-in-1、10-in-1 只说明功能数量。请检查截面、圆角、端部留白、尾线方向与插头长度。侧出固定线、突出式端口或宽扁机型需要改托架。示例后插头从机背伸出 16 mm，最大高度 11.8 mm，柔线按 32 mm 首弯半径建模。粗直头或硬护套先做干装。磁吸还取决于笔内磁材位置与极性，不保证所有 Apple Pencil 或第三方触控笔适配，不提供充电。

### 打印与装配

在 [plates](plates/) 中每盘任选一种格式。3MF 按对象命名，STL 包含同盘所有独立壳。按毫米、100% 导入，勿将两种格式叠放。预排 220 × 220 mm，设备有禁打区或需宽裙边时重新排版。3MF 不含机型配置和 G-code。

| 盘 | 数量 | 打印要点 |
|---|---:|---|
| [01 Base](plates/01_Base.3mf) | 2 | A1 底壳与 A2 轨道板开口向上。单色机可分开打。检查 A2 底部出线避空的桥接，必要时只在该处加可拆支撑 |
| [02 Details](plates/02_Details.3mf) | 2 | B1 斜托与 B2 笔座。笔座直立，检查磁孔顶部桥接 |
| [03 Blades](plates/03_Blades.3mf) | 3 | C1 前、C2 中、C3 后，平放。检查耳部底面和横向嵌件孔，清理毛刺与支撑 |
| [04 Elastomer](plates/04_Elastomer.3mf) | 14 | T1 左右扩展坞夹 2 件，T2 底垫 4 件，T3 侧衬 8 件，按高度配对 |

建议从 0.4 mm 喷嘴、0.20 mm 层高、PETG 4 圈外壁、5 层顶底、30% 填充开始，耳部和燕尾脚局部加密。TPU 95A 烘干后低速、实心打印。不建议在滑道和磁孔留永久支撑。先用切片器截取一小段轨道与脚试配，修正首层外扩，再打整套。无实物试打记录。

1. **核对钢件与紧固件。** 钢条去毛刺、防锈，放入 A1 两侧的 32.8 × 70.8 mm 槽试配。C1、C3 各有两个 Ø5.6 × 6 mm 嵌件座，下接 Ø4.6 mm 通孔。按嵌件厂商要求试熔后垂直压入。螺钉头下有效长度约 8.5 mm，端部平整。过长须修短，过短无法顶紧。
2. **先试走线。** 放入 B1 和扩展坞样件，试接后线、盖上 A2。确认插头不受压、线材无急弯后取下电子件。将配重用环氧固定在 A1，薄胶粘合 A2 与 A1 的承托面，后边齐平。胶固化前保持隧道、轨道畅通。永久粘合后内部难以拆修。
3. **按序穿入燕尾。** 从后端先推入矮板 C1，锁紧耳朝前。接着装 C2，板中心距后沿 44.7 mm，垂直校正后仅在中板脚及着陆面点胶。再装 C3，锁紧耳朝后。不要粘住外板。四只旋钮装入后先退至不刮轨面。
4. **贴衬与底垫。** T3 中心距横向中心线各 61 mm，下边距轨道板上表面 5.5 mm。31 mm 短条贴 C1 内侧，44 mm 四条贴 C2 两侧，51 mm 两条贴 C3 内侧。T2 中心在 X = ±31、Y = −3.5 / 32.1 mm，长边顺滑动方向。移开活动板分段贴合，确认底垫能通过板脚开口。
5. **装托架与笔座。** B1 居中，前面距底壳前沿 2.5 mm，高边朝前。两枚 T1 夹对称粘到斜面，内侧直壁间距 130 mm，前端离高边 0.45 mm，唇口向内。先用等尺寸硬块试压。笔座开口朝右，底部贴 A2，背面贴 C2 右端。试验笔的吸附方向后用环氧封固磁铁。脚垫中心位于 X = ±81、Y = ±46 mm。
6. **调宽与验收。** 待胶完全固化后断电穿线，沿斜面推入扩展坞。空载松开对应的两颗旋钮，平移外板，按机身最厚处另留约 0.3–0.6 mm 总间隙，左右交替轻拧，避免压迫屏幕。26 mm 是标称净宽上限，临界厚度须现场试配。先用等重替代物检查滑移、向各方向倾覆和插拔稳定性，再逐台放入电脑。

### 安全与许可

只在平整桌面使用，远离桌边。勿用支架提起设备，定期检查热蠕变、胶缝和旋钮。按电脑厂商要求确认合盖工作与进排气路径，出现异常升温立即停用。磁铁须防松脱、防误吞，远离儿童、植入式医疗设备与磁敏感部件。若磁铁触发休眠传感器，停用磁吸功能。仅布置有绝缘、限流及过温保护的合规安全特低电压线缆，电源适配器留在外面。禁止通入市电、拆改扩展坞或夹压线皮。

项目结构、造型、代码与文档均为独立原创，按 [MIT](LICENSE) 开放，允许修改、制造和商业使用，分发时保留许可及版权声明。无第三方商标图形、商品外观复刻或品牌背书。成品电子设备各自的权利归原权利人。

---

## English

DeskHub Tower combines two closed-laptop bays, a front-facing hub cradle and a rear cable path. The idea came from the everyday problems addressed by vertical stands and bar-shaped docks in popular Walmart and Amazon categories. The middle blade is fixed. Each moving blade runs on two dovetail feet and locks with two thumb screws. Three rows of 15 slanted through-vents leave the contact areas clear. Steel bars flank the cable tunnel.

**Measure before printing.** This is a passive mechanical prototype. Supply your own certified hub, cables and devices. The computer, stylus, hub internals, front lettering and purchased hardware are excluded from the print plates. No electronics are fabricated here.

| Feature | Nominal fit |
|---|---|
| Envelope | 186 × 118 × 88 mm including 2 mm feet. Devices and cables excluded. Front faces −Y |
| Bays | Independently adjustable from 10 to 26 mm between pads. Display setting 17 and 21 mm. Side pads 1.4 mm, floor pads 2.4 mm |
| Hub | 130 × 28 × 15 mm in local axes. Front normal tilted 20° above horizontal. Keep at least 2.3 mm clear at both ends |
| Routing | Rear 68 × 16 mm opening, 66 × 20 mm entry relief. Use central rear ports and short plugs |
| Ballast | Two deburred 70 × 32 × 12 mm steel bars, about 422 g total at 7.85 g/cm³ |
| Stylus | Right-side R4.8 mm saddle, two Ø6 × 2 mm magnets. Modelled shaft Ø8.64 mm, blunt end down |

A 7-in-1 or 10-in-1 label does not define the case. Check corner radii, end clearances and outlets. The reference plug bodies extend 16 mm, with 11.8 mm maximum height and a modelled first bend radius of 32 mm. Side pigtails and long boots may require a redesigned cradle. Magnetic retention depends on the stylus and polarity. Confirm compatibility with your own pen. There is no charging function.

### Print, assemble and use

Choose **one** format per plate in [plates](plates/). Import at 100% in millimetres. Each 3MF has named objects, each STL contains the matching disconnected solids. These are geometry files for a 220 × 220 mm bed. Repack for exclusion zones or wide brims. Supply your own slicer and printer profile.

- **01 Base, 2 parts** — print A1 and A2 open side up. Split for different colours. Inspect the underside plug relief for bridging and add local removable support if necessary.
- **02 Details, 2 parts** — B1 wedge and upright B2 saddle. Check horizontal magnet holes.
- **03 Blades, 3 parts** — print C1, C2 and C3 flat as laid out. Clean the wing undersides and insert bores.
- **04 Elastomer, 14 parts** — two T1 grips, four T2 floor pads and eight T3 side pads.

Start with a 0.4 mm nozzle, 0.20 mm layers, four PETG walls, five top/bottom layers and 30% infill. Reinforce ears and feet locally. Dry TPU 95A, print slowly and solid. Slice a short test section of the guide and foot first. Check first-layer expansion and clearance. No physical print or load test has been performed.

1. Deburr and protect the steel, then try it in the two 32.8 × 70.8 mm pockets. Heat-set four matching M4 inserts vertically into the Ø5.6 × 6 mm wing seats above Ø4.6 mm clearance holes. Test the insert supplier's bore recommendation first. Use flat tips about 8.5 mm below the knob head.
2. Dry-fit the hub, wedge and leads with A2 in place. Check the bend and release any pressure on the plugs. Remove the electronics, epoxy the weights and bond A2 to A1 with the rear edges flush. Keep the tunnel and guides clear. The bonded base limits future service access.
3. Slide C1 in from the rear first, ears forward. Position the C2 centre plane 44.7 mm from the rear edge. Square it and bond its feet and lands only. Fit C3 with ears aft. Back out all four knobs before sliding.
4. Bond side liners at X = ±61 mm, lower edge 5.5 mm above the deck. Put 31 mm liners on C1, 44 mm on both sides of C2 and 51 mm on C3. Bond the floor strips lengthwise at X = ±31 mm and Y = −3.5 / 32.1 mm. Check that the blades clear them.
5. Bond the high end of B1 facing forward, centred 2.5 mm behind the base front. Fit the grips 130 mm apart between inner walls, 0.45 mm back along the slope, lips inward. Test with a dummy bar. Bond B2 to the right end of C2 and the deck, opening outward. Check polarity and encapsulate the magnets. Centre the feet at X = ±81, Y = ±46 mm.
6. After full cure, route unpowered cables and slide the hub down the ramp. Adjust unloaded, leaving about 0.3–0.6 mm total play beyond the thickest point. Verify fit near the 26 mm limit. Finger-tighten both knobs evenly. Test sliding, tipping and connector forces with dummy loads before adding one laptop at a time.

Use a level desk away from edges. Never carry loaded devices by the stand. Check adhesive, creep and screws periodically. Follow the laptop manufacturer's closed-lid and ventilation requirements. Stop if overheating occurs. Secure magnets against ingestion and keep them away from children, medical implants and magnetic sensors. Use insulated, current-limited, thermally protected SELV equipment only. Keep adapters and mains outside. Do not modify the hub or pinch cables.

All original project geometry, code and documentation are released under the [MIT License](LICENSE). Retain the copyright and permission notice on redistribution. No third-party logo or proprietary product appearance was copied. References to device types imply no affiliation. Purchased equipment remains subject to its own terms.

## 从源码复现 / Rebuild

使用全新目录，在其中放入整个 `source/` 目录，再运行下列命令。脚本在当前目录创建或覆盖 `work/` 与 `output/` 中的同名生成文件。独立建模只需要带 glTF 导出器的 Blender 5.3。`verify.py` 另用带 NumPy 的 Python。  
Place the complete `source/` directory in a fresh folder and run there. Commands write generated files under `work/` and `output/`. Use Blender 5.3 with the bundled glTF exporter. Standalone plate verification requires Python with NumPy.

```sh
blender -b --factory-startup --python-exit-code 1 -P source/build.py
python3 -I source/verify.py output/plates
blender -b output/scene.blend --python-exit-code 1 -P source/audit.py
blender -b output/scene.blend --python-exit-code 1 -P source/render.py -- hero in_use saddle assembly
```

`GAP_A`、`GAP_B` 为展示槽宽，`LENGTH` 为扩展坞长度。更改后重新检查所有配合。`audit.py` 中基准为 17 / 21 mm。封面为主图原尺寸副本。  
`GAP_A` and `GAP_B` control the displayed gaps. `LENGTH` sets the example hub length. Recheck clearances after editing. Update the 17 / 21 mm reference values in `audit.py` for other settings. The cover is a full-resolution copy of `renders/hero.png`.
