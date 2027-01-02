# AirProbe · 无线调试器与浏览器逻辑分析仪外壳

**AirProbe · Wireless WiFi JTAG/SWD Debugger & Browser Logic Analyzer**  
Creative Guild · Batch 2 · #62 · `pocket-wifi-jtag-logic-analyzer` · `online-service` · Phase 1 · MIT

![AirProbe 机身 / Enclosure](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

![多视角与结构工程表（Sheet）](images/sheet.png)

*多视角与结构工程表（Sheet）*
<!-- ASSEMBLY_VISUALS_END -->

## 中文

AirProbe 把实验台上最常查的两项信息放在同一面。左下角是朝向操作者的十针图，右侧是触发与配网按帽，上方三枚导光柱显示电源、无线和触发状态。设计灵感来自 Crowd Supply 的 ESP32JTAG 无线调试器和 Openterface Mini-KVM 所代表的浏览器工作台品类。外壳、波形符号、标识排版、项目代码和文档均为独立原创，未复用第三方产品模型或标志。

本阶段提供可复建的机械样件。板卡、接头和灯光用于说明安装关系。功能电路、固件、无线连接及网页采集软件留待后续阶段开发。未进行实物试装或电气验证。

| 机械接口 | 公称规格，单位 mm |
|---|---|
| 裸机 | 76 × 42 × 17，外角 R5，双侧卡扣，底面两颗 M2.5 × 12 沉头塑料用螺钉 |
| 主板 | 68 × 35 × 1.6，安装孔距 60 × 27，四孔 Ø3，板底 Z4.35 |
| 前端 | 2 × 5，间距 2.54，键槽朝上，独立护罩配弯针。接入参考插头和线夹后深 54.95 |
| 操作与磁吸 | 右侧 USB-C 窗 12.4 × 5.8，顶部三孔 Ø3.6、按键孔 Ø10.1，两片 Ø10 × 2 磁铁内置 |

### 从打印到装配

1. 常规 0.4 mm 喷嘴优先用 [光面整盘](alternative/parts_plain.3mf)，配 [彩色转印稿](artwork/panel_color.svg) 或 [单色标刻稿](artwork/laser.svg)。两稿均为 76 × 42 mm 画布，按 100% 输出，以整机中心对位。细工艺可选 [实体凹字整盘](parts.3mf)，字深 0.16 mm。只需选一种盖板。按材料拆盘，透明件单独加工。
2. 试装护罩和弯针，确认插接方向。粘好两颗磁铁，固化后从上方放入板卡，前孔套定位销，后孔对准沉头通孔。将光柱由盖内插入，在肩边少量点胶，把按帽放入孔中并保持活动。
3. 垂直扣盖，确认按帽回弹、插头可插到底，再交替手紧两颗螺钉。将十芯排线压接后折回母头背面，线夹两钩扣住母头双肩，红边对准 1 脚。初次吸附在低处钢面验证抗滑能力。
4. 正看前口、键槽向上，上排从左至右为 CH0、CH2、CH4、CH6、GND，下排为 CH1、CH3、CH5、CH7、GND。小字为建议的复用功能。接目标板前须另核信号电压、方向和针序。最后一列上下两针均为地线，接口无供电或 Vref 引脚。

完整尺寸、选型限制及检查数据见 [接口契约](MECHANICAL_INTERFACE.json)、[工程报告](REPORT.md) 和 [物料清单](BOM.csv)。[总装 STEP](assembly.step) 内的 `REF_` 对象仅供核对。可在 [三维预览](assembly.glb) 查看带插头的装配。

## English

AirProbe is a pocket enclosure for a proposed wireless JTAG/SWD instrument and eight-channel browser logic analyzer. It takes category inspiration from ESP32JTAG on Crowd Supply and the browser-based bench workflow of Openterface Mini-KVM. The enclosure geometry, waveform symbol, panel layout, project scripts and documentation were independently created for this release. No third-party product models or logos are included.

Phase 1 covers mechanical design. The board, plugs, fasteners and illuminated indicators in the preview are fit references. Electronics, firmware and browser software are outside this release. There has been no physical fit test or electrical qualification.

| Interface | Nominal dimensions in mm |
|---|---|
| Body | 76 × 42 × 17, R5 corners, two side catches and two M2.5 × 12 countersunk screws for plastic |
| PCB | 68 × 35 × 1.6, four Ø3 holes on 60 × 27 centres, underside at Z4.35 |
| Front | Keyed 2 × 5 header on 2.54 pitch, separate hood and plug-mounted relief clip. Depth with reference plug and clip is 54.95 |
| Controls | Right USB-C aperture 12.4 × 5.8, three Ø3.6 optical ports, Ø10.1 button bore, two internal Ø10 × 2 magnets |

### Print, assemble and use

1. For a 0.4 mm nozzle, use `alternative/parts_plain.3mf` and apply the colour transfer or monochrome marking artwork at 100% on a 76 × 42 mm canvas. The fine-detail version in `parts.3mf` has a 0.16 mm recessed legend. Choose one lid. Split by material and manufacture the clear guides separately.
2. Dry-fit the angled header, keyed hood and mating plug. Bond the magnets into the tray and let the adhesive cure. Lower the board over the front pins. Register the rear holes to the screw axes. Fit the light pipes from inside, bonding only their shoulders. Leave the captive button free to move.
3. Snap the cover down vertically. Verify button return and connector access before tightening the screws by hand. Fold the crimped ribbon over the IDC plug and engage both clip hooks. Align the red edge with pin 1. Test magnetic retention low over a safe surface before mounting on steel.
4. With the key up, look straight into the socket. The upper row reads CH0, CH2, CH4, CH6, GND. The lower row reads CH1, CH3, CH5, CH7, GND. Smaller captions are proposed alternate functions. Check target pinout, levels and direction before connection. No target power or Vref is provided. See the [machine-readable interface](MECHANICAL_INTERFACE.json) for XYZ coordinates and the proposed mode map.

![IDC strain relief / 排线夹](images/plug.png)

## 重建 / Rebuild

测试环境为 Python 3.11.2、CadQuery 2.8.0、trimesh 5.2.0、manifold3d 3.5.4、NumPy 2.4.6、SciPy 1.17.1、Pillow 13.0.0、Numba 0.68.1，字形使用系统 DejaVu Sans Bold。依赖和字体由运行环境提供，各自许可保留。  
Use the versions above and install DejaVu Sans Bold as a system font. Dependencies and fonts retain their own licences. From the project root, choose a fresh output directory. `cadpython` can be replaced with a Python interpreter containing these packages.

```bash
cadpython src/rebuild.py rebuilt src/params.json
cadpython src/board_datum.py rebuilt
cadpython src/studio.py rebuilt/assembly.glb rebuilt/thumbnail.png hero 1920
cadpython src/studio.py rebuilt/assembly.glb rebuilt/renders/plug.png plug 1280
```

`src/model.py` 的 `PARAMS` 是模型默认值。可复制 `src/params.json` 改值后传入重建脚本。外购件假设集中在 `src/package_air.py`。更改接口时同步更新契约与标识。独立版会生成零件、总装、排盘、矢量图和基础检查。使用带 `cad` 工具的环境可另生成截面拼图、壁厚及悬垂报告。

`PARAMS` in `src/model.py` defines the defaults. Pass an edited copy of `src/params.json` to override them. Component gauges live in `src/package_air.py`. Update the interface specification and legends when changing the design. The standalone script generates geometry, packed plates, artwork and basic checks. The optional CAD runner produces the section sheet and sampled wall and overhang checks.

```bash
cad run src/model.py --bed a1 --out marked
cad run src/model.py --bed a1 --set mark=0 --out plain
cadpython src/package_air.py marked plain packaged
```

## 开源许可 / Licence

Copyright (c) 2026 Creative Guild Contributors. 本项目原创成果依 [MIT](LICENSE) 发布，复制或分发时请保留许可与版权声明。The original project files are released under the [MIT License](LICENSE). Retain its copyright and permission notice when redistributing. Product names identify design inspiration only and imply no endorsement.