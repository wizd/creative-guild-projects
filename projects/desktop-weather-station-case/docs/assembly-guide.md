# 组装与制造指南 / Assembly & Manufacturing Guide — Atmos 参数化桌面气象站外壳

> **Project**: Atmos Parametric Desktop Weather Station Case (`desktop-weather-station-case`)  
> **Category**: 3D 打印 / 3D Print · **Difficulty**: ★★☆☆☆ (2/5) · **Est. Cost**: ¥45 (整机参考) / ~¥5 (耗材)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

![多视角与结构工程表（Sheet）](images/sheet.png)

*多视角与结构工程表（Sheet）*
<!-- ASSEMBLY_VISUALS_END -->

## 项目操作说明 / Build & Print Instructions

# 创客公会 01 / 32 · Atmos 桌面气象站外壳

Creative Guild · MIT · CadQuery 2.8 · 单位 mm

![象牙白前壳与深青后壳，显示窗、顶部格栅和右侧接口](images/exterior.png)

外壳竖放，宽 120、高 80、深 45。正面下方进风，顶部左侧格栅对着 BME280，右侧圆孔给 BH1750 采光。前后壳靠上部两枚侧扣和下部两颗背穿螺钉连接。螺钉、脚垫及电子件均为外购件。图片展示空壳。

## 打印前先比对实物

把 [FIT-A4.pdf](FIT-A4.pdf) 按 A4 纵向、实际大小 100% 打印。用直尺量右上角标线，确认为 50 mm 后再放上板子。纸样对应默认模型。最先核对以下三项。

1. **屏幕**。35 × 18 是窗口喉口，圆角 R1.8。假定载板 45 × 29、孔距 40 × 24，板面距前内壁 4。裸模块缺安装孔或孔距不符时，按实物改柱位或另配载板。不要在未知走线的 PCB 上钻孔。
2. **主板和 USB-C**。默认给 55 × 28、厚 1.6、孔距 48 × 21 的载板留位。USB-C 位于载板右短边中心，朝外，长边竖直。开发板的 USB 座数量、板长和引脚位置随版本变化。无孔板可固定在绝缘转接板上，先确认接头、焊脚和天线空间。
3. **电池盒**。装一只带引线的绝缘单节 18650 盒，建议外廓不超过 77.5 × 20.6 × 20.6，仓内净空 78.4 × 21.5 × 21.5。用带保护电芯时请连同触点、保护板和线材一起实测。电池仓随前后壳打开，没有独立底盖。

## 文件怎么选

|用途|文件|
|---|---|
|双件同盘切片|[parts.3mf](parts.3mf)，两件间隔 10，整盘 250 × 80，导入后居中|
|前罩，含窗、风口、托轨、弹舌、止挡|[STL](parts/weather_station_case_top.stl) · [STEP](parts/weather_station_case_top.step) · [3MF](parts/weather_station_case_top.3mf)|
|后座，含主板柱、USB-C 孔、电池仓、扣窗及沉孔|[STL](parts/weather_station_case_bottom.stl) · [STEP](parts/weather_station_case_bottom.step) · [3MF](parts/weather_station_case_bottom.3mf)|
|看装配或改实体|[带色 STEP](assembly.step) · [GLB](assembly.glb) · [视图与剖面](images/sheet.png)|
|改尺寸|[cad_source.py](cad_source.py) 与 [src/model.py](src/model.py) 内容相同，选一份维护。[默认参数快照](src/params.json) 供查阅|
|检查|[报告](REPORT.md) · [几何包络](checks/fit.json) · [默认检查](checks/default.json) · [变参检查](checks/variant.json)|

STEP 使用装配坐标，X 向右、Y 向后、Z 向上。原点位于底面中心，正脸在 Y = −22.5，背面在 Y = +22.5，接缝在 Y = −1.5。STL 和 3MF 已旋转贴床。3MF 含几何和布局，打印材料、设备与工艺在切片器中选择。

## 改参数和重新导出

已测试 Python 环境中的 CadQuery 2.8.0、trimesh 5.2.0。可直接修改 `cad_source.py` 开头的 `PARAMS`，或在带有这两个库的环境中运行下列命令。数量用整数，其他值用毫米。命令行参数只影响本次导出。

```bash
python cad_source.py --out build
python cad_source.py --out wide --set pcb_width=62 --set pcb_height=29 --set wall_thickness=2.4
```

独立脚本输出单件 STEP、STL、3MF，合版 `parts.3mf` 和本次 `params.json`。重新改尺寸后请检查合版总宽。用配套 `cad` 工具可另外生成检查报告、GLB 和视图。

```bash
cad run src/model.py --bed a1 --out review --set wall_thickness=2.4 --set pcb_width=62
```

|参数|默认|调整依据|
|---|---|---|
|`width`, `height`, `depth`, `front_depth`|120, 80, 45, 21|宽、高、总深、前罩到接缝的深度。弹舌另伸出 6.8|
|`wall_thickness`, `corner_radius`|2, 10|主壁厚和正面四角半径。保留 0.6 深刻线和脚窝时壁厚至少 1.8|
|`oled_width`, `oled_height`, `oled_z`|35, 18, 42|净开窗宽、高、中心高度。外口另有 0.7 倒角|
|`oled_pitch_x`, `oled_pitch_z`, `oled_standoff`|40, 24, 4|屏板横、竖孔距与柱高。大幅改窗同步调 `bezel_width`, `bezel_height` 和 `mark_z`|
|`pcb_width`, `pcb_height`, `pcb_inset`|55, 28, 3.5|主控载板沿 X、Z 外形，四角孔心距各边的距离。孔距为对应外形减两倍内缩|
|`pcb_standoff`, `pcb_thickness`, `pcb_edge_gap`, `pcb_z`|4, 1.6, 0.6, 42|背壳内壁至板底、板厚、板右边至侧内壁、板中心高。改板长时右端保持定位|
|`usb_width`, `usb_height`, `usb_radius`|13, 7.2, 2.4|分别沿机身 Z、Y 和角半径。插头包胶也要量|
|`usb_offset`, `usb_z_shift`|1.7, 0|板元件面到座中心、座中心较板中心上移量。座中心距背面为壁厚＋柱高＋板厚＋`usb_offset`|
|`battery_diameter`, `battery_length`|18.6, 65.5|电芯参考外径、长度。以实际盒尺寸修正下面的增量|
|`holder_extra_dia`, `holder_extra_length`, `holder_clearance`|2, 12, 0.45|盒体相对电芯的横向和纵向增量、单边余隙。净长 = 电芯长＋纵向增量＋两侧余隙，净高和深度同理由外径算|
|`vent_slot_width`, `vent_slot_count`, `vent_pitch`, `vent_length`|2.6, 15, 4.4, 13|顶槽宽、数量、中心距、总长，建议槽间筋至少 1.2。前面另有 `intake_count` 条进风槽|
|`bme_width`, `bme_length`, `bh_width`, `bh_length`|16, 13, 20, 15|传感器小板沿 X、Y 的外形。`rail_gap` 单边 0.35，托面距顶内壁 `sensor_drop` 为 6|
|`bme_x`, `bh_x`, `vent_depth`, `light_d`|−28.2, 31, 11, 8|两传感器的中心 X，距前脸的深度和采光孔直径。移动光敏板时检查 `guide_x`|
|`clip_bite`, `clip_slot_gap`, `guide_gap`, `joint_gap`|0.65, 0.35, 0.30, 0.25|扣钩咬入量、扣窗边隙、定位舌间隙及螺柱端隙。偏紧先清毛刺再小幅降低咬入量|
|`screw_pilot`, `screw_clear`, `board_pilot`|2.4, 3.5, 1.6|外壳自攻底孔、背穿孔、板柱自攻底孔。按螺钉牙型试配|
|`foot_x`, `foot_d`, `foot_recess`|43, 9.6, 0.6|脚窝中心相对中线的距离、直径与深度|

`validate()` 会拦截若干明显越界组合。更换孔型、改大板宽或移动结构后，仍需检查相邻器件和走线。两份源码及纸样不会相互自动更新。

## BOM 与预算

|参考项目|数量|参考价|
|---|---:|---:|
|ESP32-S3-MINI-1 开发板|1|¥15|
|BME280 温湿度气压模块|1|¥8|
|BH1750 光照模块|1|¥5|
|1.3 寸 SH1106 OLED|1|¥12|
|两件打印耗材|1 套|约 ¥5|
|上述小计||约 ¥45|

以上沿用项目预算。另备 90° 沉头 Ø3 × 30 塑料自攻螺钉 2 颗、Ø2 × 5 盘头塑料自攻螺钉最多 8 颗、Ø9 × 1.5 背胶防滑垫 4 枚、薄绝缘双面胶、线材及按需转接板。电池使用时另备单节 18650、绝缘电池盒和适配电芯及负载的充电、保护与稳压电路。这些项目未计入 ¥45。USB-C 孔仅提供机械通道，请确认所选主板或电源板具备正确的单节锂电充放电功能，勿将 USB 直接接至电芯。

## 打印和装配

![左侧前罩内面，右侧后座内面](images/inside.png)

- A1 或同类 FDM，0.4 喷嘴，0.2 层高，PLA，4 道墙，顶底各 5 层，15%～20% 填充。温度按线材预设。频繁拆装可改用韧性较好的 PETG，重新试扣。
- 两壳外观大面贴干净的平板，内腔向上。先关闭自动支撑，检查桥接预览。扣窗跨度 8.7，USB-C 顶部直段约 8.2。若下垂明显仅在窗口局部加支撑。避免填住弹舌旁 0.9 的窄缝。合版居中后左右各约 3 mm，开裙边或有禁区时改为前后两排或分件打。
- 先断电干装。背壳朝上放平，试放电池盒，线从上沿中央 9 宽缺口引出。可用薄绝缘胶固定并留出拆卸余量。主板右侧接口对准开孔，核对插头能到底后再锁板，必要时先斜插接口端。
- 屏幕朝外锁在前罩四柱上。按 1.6 厚板选 Ø2 × 5 螺钉，约旋入 3.4，盲孔深 4。若板薄，缩短螺钉或加垫圈。将两块传感器芯片朝上放在各自托轨，薄胶只贴板边。朝前罩内面看时，采光孔在左，BME280 格栅在右。勿盖住传感器孔，排线从托轨之间引下。
- 确认导线离开卡扣、螺柱和外圈，沿深度方向平行合拢，顶舌导入、两侧扣入后，从背面交替轻拧两颗 Ø3 × 30 沉头螺钉。贴脚垫。拆机先断电、卸下背面螺钉，从两侧窗口用塑料片向内轻压弹舌，再沿接缝拉开。

通风和采光口敞开，适合室内干燥环境。尚无实机打印、温漂、光照校准或卡扣寿命数据。首次装机请将读数与独立仪表比对，并复核供电温升。

## 许可

采用 [MIT License](LICENSE)。分发源码、修改版或模型副本时保留版权及许可声明。


---

## 工程验证报告 / Engineering & Verification Report

# 创客公会 01 / 32 · Atmos 桌面气象站外壳

## 结果

已完成 **120 宽 × 80 高 × 45 深 mm** 的立式双壳设计，主壁厚 2 mm。默认版和九项变参版的 CAD 检查均为 **0 错误、0 警告，装配干涉 0 mm³**。两壳各有独立 STL、STEP、3MF，附 CadQuery 源码、MIT 许可及 [README](README.md)。可导入切片器试打。尚未做实体打印或装机测试，建议先用 [A4 原尺寸纸样](FIT-A4.pdf) 对照实物板孔、接口和电池盒。

![空壳外观](images/exterior.png)

[同盘打印 3MF](parts.3mf) · [装配 STEP](assembly.step) · [网页预览 GLB](assembly.glb) · [独立源码](cad_source.py) · [MIT 许可](LICENSE)

![装配六视图、爆炸示意和剖面](images/sheet.png)

## 零件表

下表为**打印包络**，单位 mm。前罩主体深 21，弹舌跨过接缝伸入后座 6.8，所以两件单独深度不能直接相加。配色为预览建议。

|零件和文件|打印尺寸|材料与数量|朝向与支撑建议|几何体积 / PLA 估重|
|---|---|---|---|---|
|`weather_station_case_top` 前罩 [STL](parts/weather_station_case_top.stl) · [STEP](parts/weather_station_case_top.step) · [3MF](parts/weather_station_case_top.3mf)|120 × 80 × 27.8|象牙白 PLA × 1|正脸贴床，先试免支撑，检查格栅端部和采光孔|35.913 cm³ / 44.53 g|
|`weather_station_case_bottom` 后座 [STL](parts/weather_station_case_bottom.stl) · [STEP](parts/weather_station_case_bottom.step) · [3MF](parts/weather_station_case_bottom.3mf)|120 × 80 × 24|深青 PLA × 1|背面贴床，检查 USB-C 和侧扣窗桥接，按需局部支撑|42.426 cm³ / 52.61 g|

以几何体积乘 1.24 g/cm³ 估算共 **97.14 g**，实际耗材以切片结果为准。A1 256 × 256 热床上，双件同盘为 250 × 80，含 10 间距。导入后居中，若需要宽裙边建议改排两行。建议 0.4 喷嘴、0.2 层高、4 道墙、上下各 5 层、15%～20% 填充。

## 关键参数

`cad_source.py` 可独立运行，`src/model.py` 是同一版本，`src/params.json` 保存默认值。改 `PARAMS` 或使用命令行覆盖。独立导出已用 CadQuery 2.8.0 和 trimesh 5.2.0 测试。完整选项见 [README](README.md)。

|参数|默认值|用途|
|---|---|---|
|`wall_thickness`|2.0|主壁厚，默认刻线和脚窝深 0.6|
|`oled_width`, `oled_height`|35, 18|屏幕净开窗，另设 `oled_pitch_x`, `oled_pitch_z` 控制安装孔距|
|`pcb_width`, `pcb_height`|55, 28|主控载板宽、高。右短边固定，`pcb_inset` 为四孔边距 3.5|
|`battery_diameter`, `battery_length`|18.6, 65.5|电芯包络，按实际带线盒外形校正 `holder_extra_dia`, `holder_extra_length`|
|`vent_slot_width`, `vent_slot_count`|2.6, 15|顶槽宽和条数。长 13，节距 4.4，槽间筋 1.8|
|`usb_offset`, `usb_z_shift`|1.7, 0|接口中心离板元件面的高度和沿机身高度的偏移|

```bash
python cad_source.py --out build --set pcb_width=62 --set pcb_height=29
cad run src/model.py --out review --bed a1 --set wall_thickness=2.4
```

第一条用独立脚本导出制造文件，第二条供有配套 `cad` 工具的环境做渲染与检查。交付的图、装配、纸样及检查记录均对应默认参数，变参记录单独标注。

## 检查结果

![两壳内面。左为前罩、右为后座](images/inside.png)

|项目|前罩|后座|
|---|---|---|
|网格和实体|31,108 三角面，水密，单实体|10,644 三角面，水密，单实体|
|壁厚采样最小值 / 第 5 百分位|1.4 / 2.0 mm|1.4 / 2.0 mm|
|45° 阈值下的悬垂面积|445.5 mm²，含浅凹线、孔端和倒角附近|182.7 mm²，含侧孔、扣窗和倒角附近|
|功能结构|弹舌厚 2，屏板柱外径 5.8，底孔 1.6|电池围挡厚 2，板柱外径 5.8，底孔 1.6|

- 两壳沿 Y 合拢，接缝处接触为预期，静态最小间距为 0。定位舌留 0.30，螺柱端面留 0.25，侧扣窗上下各留 0.35，扣钩咬入 0.65，入扣时需弹性挠曲。预留扣臂与本侧壳壁间隙 0.9。扣窗前缘至接缝约 2.22。
- 屏幕和前进风槽穿过贴床面，免去整窗横跨桥接。侧扣窗上边跨 8.7，USB-C 孔上缘直段约 8.2。打印前检查切片器桥接方向与首层挤出，避免弹舌与侧壁粘连。悬垂面积为软件筛查值，未做实机桥接试验。
- 回读独立 STEP 及装配 STEP，实体有效。STL 与单件 3MF 的体积一致。合版 3MF 包含两个实体，GLB 两件装配包络正确。逐一探测了 15 条顶槽、15 条前进风槽及 Ø8 采光孔，均贯通。
- 用屏板、玻璃、主板、板上元件、USB 座和插头、两块传感器及两颗芯片、电池盒共 11 个简化实体核对净空。与两壳及彼此交叠体积均为零。该测试按下文假设进行，不涵盖焊点偏差、线束转弯、插拔轨迹或卡扣疲劳。
- 九项变参试验同时取壁厚 2.4、屏窗 34 × 17、主板 62 × 29、电芯 Ø19 × 69、顶槽 13 条且宽 2.8。加大电池仓后曾出现侧筋越界，现已限制在后座内。复测与默认版均通过，无遗留告警。

原始数据见 [默认模型](checks/default.json)、[变参模型](checks/variant.json) 和 [实体验证及包络坐标](checks/fit.json)。

## 装配和外购件

1. 比对纸样，确认主板孔距 48 × 21、屏板孔距 40 × 24。两块板各配 4 颗 Ø2 × 5 盘头塑料自攻螺钉，按 1.6 厚板和 4 深盲孔选取。前罩固定屏板，后座试插 USB-C 后固定主板。
2. 把 BME280、BH1750 分别放在顶槽和采光孔下的双托轨上，芯片向上，板边用薄绝缘胶固定。不要遮挡感测区域。后座底部放带引线绝缘单节 18650 盒，上方 9 宽缺口走线，前罩挡块合拢后限制盒体前移。
3. 理好线、对正顶舌、平推扣合。两颗 90° 沉头 Ø3 × 30 塑料自攻螺钉从背面穿入前罩 Ø8.6 柱，底孔 Ø2.4 深 12，名义咬合约 6。四个 Ø9.6 深 0.6 脚窝各贴 Ø9 × 1.5 防滑垫。拆卸时先断电卸螺钉，再从侧窗轻压弹舌。
4. 参考 BOM 的开发板、两传感器、屏和耗材合计约 **¥45**。电芯、绝缘盒、充放电保护及稳压电路、转接板、螺钉、线材与脚垫另计。USB-C 开孔仅用于机械接入，充电功能需硬件提供。

## 假设与待验证事项

没有附概念图、实测孔位或器件模型。尺寸顺序按桌面立式读数器理解，`top` 指前罩，`bottom` 指后座。默认屏板 45 × 29，屏玻璃 35 × 18 × 3.5。主控采用右侧单 USB-C 的假设载板，开孔沿机身高度 13、沿深度 7.2，中心离底 42、离背面 9.3。BME280、BH1750 小板按 16 × 13、20 × 15，板边单侧余隙 0.35。电池盒按 77.5 × 20.6 × 20.6，单侧余隙 0.45。不同版本可能需要改参数或另配载板。

按任务指定的 CAD 沙箱和 A1 打印场景完成建模、渲染与几何复核。当前会话未提供可绑定的 Windows 桌面控制接口，未在用户 PC 切片、实打或验证充电温升、传感器读数和卡扣寿命。沿用用户档案中的工程交付与实物验证要求，将数字校核和待做的打样明确分开。项目按 MIT 许可交付。
