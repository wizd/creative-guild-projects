# RoastProbe BLE · 无线双探针智能烤肉烹饪温度计底座

**Wireless Dual-Probe Smart Meat & BBQ Thermometer Hub**  
Creative Guild · Batch 3 · #85 · `hybrid` · `wireless-smart-meat-bbq-thermometer` · MIT

![RoastProbe BLE 台面效果图 / counter concept](images/thumb.jpg)

## 中文

这套 结构设计 开源机械样机解决三个厨房问题。烤炉旁台面有限，两个通道容易混淆，冷却后的探针和长线也不便收好。底座采用可收平支架与四个磁铁位，橙色 A、薄荷绿 B 的顶盖与屏显对应。机侧有连续绕线腰槽，背层有两条可贯通清洁的针道。灵感来自无线烤肉温度计品类，外观、结构、脚本与图文均为独立原创。

这里的无线指规划中的主机 BLE 链路。两支探针用线插入主机。此版交付外壳、机构、接口、软胶试制模具及校核文件。显示数字为静态示例。主板、电路、固件、测温与无线功能尚待开发。

|接口|设计值，mm|
|---|---|
|收起外廓|118 × 64 × 26，R11，45° 斜边|
|支架与磁吸|短端按压翘起，展开相对背板 45°，面板与台面约 57.9°。4 × Φ10 × 3 钕磁铁|
|PCB|腔 104 × 52，建议板 103.4 × 51.4 × 1.6，四角 R4，4 × M2.5，孔距 96 × 44|
|窗与按键|2.13 英寸 LCD/OLED 目标，净窗 51 × 26。温度减、加和肉类预设为一体三键硅胶膜|
|接口与收纳|顶部双 2.5 mm，右侧 USB-C，双 Φ3.5 收纳孔，配冷却后的 Φ3 × 100 探针|

### 装配与使用

1. 用 [总装 STEP](assembly.step) 和 [占位件](checks/reference_only.step) 核实采购件。按 [接口文件](MECHANICAL_INTERFACE.json) 检查插头肩部、线缆弯曲半径、屏幕排线及按钮高度。先干装，最后封胶。
2. 打开 `parts.3mf`，PETG 打印 `tray`、`fascia`、`rocker` 和两只 `bearing`。仅试装时可用 PLA。窗片按 `glass.step` 加工透明 PC。按 `keymat.step` 翻制耐油硅胶膜。主盘 `cap_*` 为硬质试配件。软塞使用 `seals/parts/soft_*` 或 `seals/mold.3mf` 双片试模。
3. 在背托植入四颗铜螺母。穿入 Φ2 × 42 轴、两端摩擦垫与轴座，试转后固定轴端和轴座，转臂保持自由。胶封四枚磁铁并与背面齐平。先在有软垫的低处试挂。
4. 固定插座、低压板与显示件，验证通道和按键后，粘窗片及键膜外缘。绕壳缝与接口本体连续密封，避免胶液进入插孔。按材料说明完全固化。详见 [自检和装配报告](REPORT.md)。
5. 按背部短端使长脚弹起，手动展开到止挡。收起后才可吸附。针具冷却、清洁和干燥后再收纳，柄部留在外面并用束带固定。使用前按探针厂商规定再次清洁消毒。

**安全**　仅用隔离、限流的 5 V 安全特低电压，样机限流 0.5 A，开盖或受潮立即断电。只允许合格食品接触级探针接触食物。机壳、胶件和线缆接头远离火、蒸汽及热烤箱。只吸附于常温可吸磁表面。磁铁必须封固，远离儿童及植入式医疗设备。无防水等级、测温精度或食品安全认证。勿浸泡，勿依据封面示例读数判断食物是否安全。

## English

RoastProbe BLE is a 结构设计 mechanical prototype for kitchens where counter space is limited and two wired probes are easy to mix up. The rear stand folds flush for magnetic mounting. Orange A and mint B match the two temperature fields. A perimeter groove takes the leads and two open-ended tunnels protect the cooled tips. The wireless link is planned between the hub and a BLE client. The display is an illustration. Electronics, firmware, temperature measurement and BLE operation are outside this release.

The folded envelope is **118 × 64 × 26 mm**. The stand opens 45° from the back, placing the face about 57.9° above a level table. Four 10 × 3 mm magnets fit the back. The 104 × 52 mm bay takes a nominal 103.4 × 51.4 × 1.6 mm board with R4 corners and four M2.5 mounts on a 96 × 44 mm pattern. The 51 × 26 mm aperture targets a 2.13-inch LCD or OLED. A silicone membrane carries minus, plus and preset. Two 2.5 mm top sockets and one right-hand USB-C port have separate covers.

### Assembly and use

1. Match the actual components to [the interface](MECHANICAL_INTERFACE.json). Overlay `checks/reference_only.step` on `assembly.step`. Check plug reach, cable bends, display flex routing and key travel before bonding.
2. Print the tray, fascia, rocker and two bearings in PETG. Use PLA for fit checks. Cut the clear PC lens to the glass drawing and mold an oil-resistant silicone keypad. `cap_*` are clearance gauges. Cast the compliant plugs from `seals/parts/soft_*` or use the two halves in `seals/mold.3mf`.
3. Heat-set the four inserts. Thread the 2 × 42 mm axle through the bearings, friction shims and rocker. Test travel, bond the bearings and axle ends, and keep adhesive off the moving surfaces. Bond and encapsulate the four magnets flush. Test on a cool steel surface over padding.
4. Fit the sockets, board and display. Test both channels and all switches before sealing. Bond the lens and the outer membrane rim, then seal the perimeter and socket bodies. Keep the contacts clean. Allow full cure.
5. Press the short end of the stand to lift the foot, then swing it to the stop. Fold before mounting. Clean, cool and dry both 3 × 100 mm probes before stowing. Secure handles with ties. Clean probes again before food contact.

**Safety**　Use an isolated 5 V SELV supply limited to 0.5 A for prototypes. Disconnect before opening or if wet. Only rated food-contact probes may touch food. Keep the enclosure away from heat, hot oven walls, steam and flame. Encapsulate magnets and keep them away from children and medical implants. There is no IP rating, cooking accuracy claim or food safety certification. Do not immerse or rely on the example numbers for cooking.

## 复现 / Rebuild

在根目录使用 Python 3.11 和 `src/requirements.txt` 记录的依赖。命令要求目标目录尚不存在。The following command builds the models, checks the default configuration, and exports the plate, STEP and GLB files into a new directory. Use the optional second command in a separate directory for the textured GLB and studio images. Rendering uses the system DejaVu Sans regular and bold fonts under `/usr/share/fonts/truetype/dejavu/`.

```sh
python src/rebuild.py run01
python src/rebuild.py run02 --images
```

修改 `src/model.py` 的 `PARAMS`。`src/params.json` 是发布快照。改动外廓、接口或位置后，需同步修改 `src/verify.py` 的基准占位和排版、`src/studio.py` 的镜片贴图位置及接口 JSON。自带 `cad` 工具时可另外生成检查拼图。

Edit `PARAMS` in `src/model.py`. The JSON file is a snapshot. Update the reference gauges, plate layout, artwork and mechanical contract when changing the interface. The optional host CLI produces the inspection sheets.

```sh
cad run src/model.py --out raw --bed a1
cad run src/seals.py --out soft --bed a1
python src/verify.py raw raw
```

`parts/*.stl` 在打印坐标，STEP 在装配坐标。GLB 沿用毫米数值，Y 向上，按米导入时缩放 0.001。STLs sit on the bed. STEP uses assembly coordinates. The GLB is Y-up with numeric millimetres. Scale by 0.001 in a metre-based importer.

## 开源声明 / License

Copyright © 2026 Creative Guild Contributors. [MIT](LICENSE). 本项目只借鉴产品品类与一般使用痛点，未使用第三方商标、标志、专有外观或模型。保留许可与版权声明即可使用、修改及分发。This original design draws on general kitchen needs. It includes no third-party branding or proprietary models. Retain the copyright and license when redistributing. Purchased components and external software retain their own terms.
