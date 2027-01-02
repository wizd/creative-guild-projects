# MeshDeck · MD55-A

**离网 LoRa 口袋加密对讲机 / Off-Grid LoRa Mesh Pocket Communicator**  
Creative Guild · Batch 2 · #55 · `hybrid` · `lora-meshtastic-pocket-communicator` · MIT

![MeshDeck 机械设计效果图 / Mechanical concept render](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

![多视角与结构工程表（Sheet）](images/sheet.png)

*多视角与结构工程表（Sheet）*
<!-- ASSEMBLY_VISUALS_END -->

## 中文 · 第一阶段机械设计

灵感来自户外自制通信终端的拇指输入、低功耗阅读和现场换电需求。海松蓝面板上，数字副标与功能键用琥珀色，右侧用橙红色标识 SOS。握持侧交叉滚花内凹，天线座周围保留防撞护缘。快拆后盖同时作为开放式单节电池座的下托，给薄主板留出空间。

本版交付可复建的外壳及板框接口。封面包含螺钉、拨杆、天线接头示意和模拟屏显。无线通信、加密、语音、定位、紧急呼救、电池保护与防水等级均未实现或验证。开源样机请先做无电试装。

### 给 KiCad 设计者

所有尺寸为 mm。屏幕朝上，原点在壳体背面中心，+X 向右、+Y 向天线、+Z 向键帽。下表按长 Y × 宽 X × 厚 Z 书写，屏窗按 X × Y 书写。

| 项目 / Item | MD55-A |
|---|---|
| 机壳 / Enclosure | **118 × 68 × 23**，含键垫，外接 SMA 五金与天线除外 |
| PCB 净腔 / PCB cavity | **104 × 58**，R2，X ±29，Y ±52 |
| 建议板框 / Recommended PCB | **103.4 × 57.4 × 0.8**，R2，每边 0.30，Z 19.90–20.70 |
| 固定 / Mounts | **四角 M2.5 铜嵌件，孔距 96 × 50**，X ±25，Y ±48，板孔 Ø2.90 NPTH |
| 裸屏 / Bare E-Ink | 2.13″，窗 **58 × 29** R2，中心 (0,26)，盖片 60.4 × 31.4 × 0.5 |
| 键盘 / Keypad | **35** 键，10 + 9 + 9 + 7，键窗单边 0.25，行距 11.25，锅仔片和定位膜合计 ≤0.30 |
| 侧端口 / Side controls | 右侧 +X，Z 11.5，USB-C / 电源 / SOS 分别位于 Y −18 / 13 / 32 |
| 顶端 / North end | +Y，SMA Ø6.5，中心 (X,Z) = (−13,11)，GPS 净窗 16 × 13，中心 (10,11.5) |
| 电池 / Cell | 平头 18650，含套膜最大 Ø18.2 × 65.2，中心 (−6,0,10.6)，正极朝 +Y |

KiCad 元件面坐标按板左上虚拟角计算，**u = x + 28.7，v = 51.7 − y**。四孔依次是 **(3.7,3.7)、(53.7,3.7)、(3.7,99.7)、(53.7,99.7)**。按 1:1 导入 [Edge_Cuts.dxf](reference/Edge_Cuts.dxf) 至 Edge.Cuts，文件仅含外轮廓。再按 [中心表](reference/centres.csv) 放 4 个 NPTH 和 35 个开关。反贴 LED 光孔与屏排线槽见 [机械接口](MECHANICAL_INTERFACE.json) 的 `pcb` 字段，按选件确认后补入。参考板及器件包络可在 [含占位装配](reference/with_keepouts.step) 中检查。

**层叠限制**　板底 X −20 至 8、Y −46 至 46 先整块禁布，禁止露出焊脚与测试针。电芯与板底理论仅余 0.20，电芯与后盖余 0.25。裸屏参考包络 59.2 × 29.2 × 1.0，出线在下沿偏右。采购时核对玻璃、排线出口及弯曲半径，避免套用带驱动板的成品屏。侧口配独立小板或面板件，固定和走线待器件定型。

### 试装与使用

1. 先试打柱孔、止口和弹钩。清理支撑，装四枚 M2.5 × 5 铜嵌件，使端面与柱顶齐平。推荐 PA12 弹盖、PETG 壳体、软硅胶或 TPU 键垫和胶塞、裁切 PC 盖片。分材质切片。
2. 无电状态下装电池簧片、绝缘层、SMA 座和侧控样件。装透波盖和 SOS 键，确认内侧防脱边展开。固定小板后再入主板。电池上方保持光滑绝缘。
3. 用空板试合四柱。试放裸屏，将排线穿槽转至背面。贴低矮锅仔片，光导和键垫从面板内侧装入。用四颗 M2.5 × 6 超薄头螺钉对角轻锁。检查全部按键和屏幕无受压，再贴透明盖片。
4. 用绝缘量棒检查电池座。后盖两舌先向天线端斜推入，约 8.6°，再压下负极端。拆卸时用塑料拨片经负极端缺口向 +Y 推钩并抬盖。电源断开再换电。完成保护、电气及热测试前不要接入真电芯。

## Englishmechanical release

MeshDeck combines thumb typing, a readable low-power display and a field-accessible cell bay. The design takes its category cues from outdoor DIY communicators. Recessed crosshatching, a protected coax socket, a contrasting SOS button and a shared PCB/faceplate fastener pattern keep the assembly compact. The render shows illustrative hardware and a fictional screen. This phase supplies enclosure geometry and the PCB interface. Radio, encryption, voice, navigation, emergency messaging, power protection and ingress performance are outside the validated scope.

**Mechanical contract.** Dimensions are in mm. With the keys facing up, the origin is the centre of the rear plane. +X points right, +Y towards the antenna and +Z towards the keys. The shell measures **118 × 68 × 23**, excluding external antenna hardware. The **104 × 58 PCB cavity** accepts a recommended **103.4 × 57.4 × 0.8** blank with R2 corners. Four **M2.5 brass insert bosses on a 96 × 50 pitch** share fasteners with the faceplate. Their centres are (±25, ±48). Use Ø2.90 NPTHs. The face has a **58 × 29** aperture, 35 independent key openings and a status light pipe.

Import `reference/Edge_Cuts.dxf` as a 1:1 outline only. From the virtual top-left of the blank on the component side, use **u = x + 28.7, v = 51.7 − y**. Place the holes and switch footprints from `reference/centres.csv`. Check the provisional LED hole, flex slot and all side openings in `MECHANICAL_INTERFACE.json`. Review `reference/PCB_blank.step` and `reference/with_keepouts.step` before ordering. Reserve the underside rectangle X −20 to 8, Y −46 to 46 for the cell and its supports. Nominal clearance above the largest cell is only 0.20. Confirm actual display outline, flex exit and bend radius, switch travel and panel-mount carriers first.

**Dry assembly.** Print by material. Fit four flush M2.5 OD3.8 × 5 inserts. Install insulated leaf contacts, panel hardware, side controls and the non-metallic GPS cover before the board. Dry-fit the PCB, route the thin display tail through its slot, align the dome sheet, light pipe and flexible keypad, then tighten the four low-head M2.5 × 6 screws evenly. Fit the clear lens. Check the rear bay with an inert Ø18.2 × 65.2 gauge. Engage both tongues towards +Y at about 8.6° and press down the latch end. Use a plastic pick to push the latch towards +Y through the release notch. Disconnect power before opening. Use a single flat-top cell only after appropriate electrical, protection and thermal validation. No IP rating is claimed.

## 复建 / Rebuild

Python 3.11，测试版本见 `src/requirements.txt`。在具备这些库的环境中，从交付根目录运行。输出请使用两个独立的新目录。 / Use an environment with the listed packages. Run at the release root with two fresh, separate destinations.

```sh
python src/portable.py build release --params src/params.json
python src/studio.py release
```

第一行重建 STL、STEP、3MF、GLB、板框、机械 JSON 并做装配复核。第二行可选，生成官网渲染和丝印预览，默认使用 Linux 的 DejaVu 字体目录，可修改 `fontroot`。更改 `src/model.py` 的 `PARAMS` 后省略 `--params`，或编辑一份 JSON 覆盖默认值。部分参考件及丝印按 MD55-A 布置，改外形或器件后要同步调整 `release.py`、`studio.py` 并重验。自带 `cad` 的环境还可运行下列命令生成多视图与壁厚报告。

The first command regenerates the manufacturing geometry, board outline, interface data and interference checks. The optional second command renders the artwork using DejaVu fonts. Edit `fontroot` for other systems. Omit `--params` to use the defaults in `model.py`. Component dummies and artwork target revision A. Review their positions after dimensional changes. The optional CAD host commands below also provide the inspection sheet and sampled wall checks.

```sh
cad run src/model.py --out checked --bed a1
cadpython src/release.py checked reviewed
cadpython src/studio.py reviewed
```

## 文件与授权 / Files and licence

- `parts/` · 9 STL（打印姿态 / print orientation）+ 9 STEP（装配坐标 / assembly coordinates）
- `parts.3mf` · A1 单盘排版 / one A1 layout, separate by material before slicing
- `assembly.step` · `assembly.glb` · 九件本体 / nine-part shell
- `renders/marked.glb` · `thumbnail.png` · `renders/` · 带标识预览及检查图 / appearance and inspection views
- `BOM.csv` · `REPORT.md` · `verification/` · 估价与工程复核 / budget and evidence

© 2026 Creative Guild Contributors. 本项目仅借鉴众筹品类方向与交互思路。所交付的几何、外观、源代码、示意界面与文档均为独立原创，按 [MIT License](LICENSE) 开源。未引入第三方商标图形、专有外形或电路文件。 / All delivered geometry, appearance, artwork, source and documentation are independently authored and released under the MIT License. No third-party product artwork or proprietary geometry was used. Preserve the copyright and licence notice when redistributing.