# SmartPlug Meter · 04

**自托管多路 DC/USB-PD 电量计量智能排插 · 结构设计 桌面外壳**  
**Self-Hosted Multi-Channel USB-PD/DC Energy Monitoring Smart Strip · 结构设计 enclosure**

Creative Guild · Batch 3 · #89 · `matter-wifi-energy-monitoring-plug` · `online-service` · [MIT](LICENSE)

![SmartPlug Meter 的装机效果示意 / Illustrative populated enclosure](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

![多视角与结构工程表（Sheet）](images/sheet.png)

*多视角与结构工程表（Sheet）*
<!-- ASSEMBLY_VISUALS_END -->

## 中文

常见能耗插座能告诉用户某个插座用了多少电。桌上同时放着路由器、开发板和显示设备时，更有用的是能直接看出哪一路在供电，按键和插线也能一一对应。这个开源样例借鉴 Amazon / Walmart 热销计量插座的使用场景，将四个键与正面的四个输出同轴排列，左边单独留出总功耗窗。

**本阶段交付机械结构。** 封面模拟了装入母座、双色灯、屏幕和刻字填色的效果，38.6 W 是示例。电子板、固件、计量校准、网络服务及协议认证均在本阶段范围之外。GLB 和 STEP 展示实际设计的 11 个机械件。

|接口|尺寸与布置，单位 mm|
|---|---|
|外形|裸机 156 × 58 × 32，倾角 4°，后高前低，四角 R7|
|控制|4 个独立浮动键，半透导光圈，中心距 27，左侧 0.96 英寸 OLED 窗|
|正面|PD 01、02 为 USB-C，DC 03、04 为 5.5 × 2.1 同轴口|
|右侧|主输入拟用 5.5 × 2.5 中心正，设计目标上限 24 V / 5 A。另有 USB-C PD 受电开口，两者择一|
|板框|144 × 46 × 1.6，4 个 M3 共用紧固点，孔距 136 × 38，板底 Z=9|
|安放|四个 Ø10.4 胶垫窝、86 孔距双锁孔，左侧与后部共 24 道折线百叶|

**从打样到装配**

1. 先看 [接口定义](MECHANICAL_INTERFACE.json) 和 [检查报告](REPORT.md)。选用元件后先比对安装高度、板边伸出量、插头包胶和 OLED 有效区。`reference/` 有空板检具、板框及透明窗轮廓。
2. 将 [parts.3mf](parts.3mf) 按毫米导入切片器，保留每件的打印方向。建议 0.4 喷嘴、0.20 层高、至少 3 圈外壁。上盖斜面朝床，底壳正放。检查接口上沿、镜片台阶和锁孔内罩跨桥。透明窗推荐按 DXF 用 1.5 厚透明 PC 加工。
3. 在上盖四柱安装 M3 热熔螺母。外侧粘透明窗，内侧用绝缘胶框固定屏。四个键芯从内侧穿出，分别居中粘上键面，避开导向孔。放入试装板，扣合并从底部交叉拧紧四颗 M3×14。断电测试回弹与插拔后贴脚垫。
4. 桌面使用时保持百叶畅通。壁挂时将机身后缘朝上，两个大孔套入螺钉，向下滑 9 mm 就位。先做防脱与线缆拉力试验。BOM 的 M 项为冷态样件，W 为可选壁挂件，F 为配合验证件。

**用电边界** 只预留外置隔离 5–24 V DC 或合规协商的 PD 供电。严禁接入市电。不得简单并联两输入。后续需输入熔断/限流、反接和反灌保护、输入互锁、分路过流与过温关断。核对负载电压、极性和线材额定值。24 V / 5 A 是接口目标，未经实测不得据此承诺持续功率。普通 PLA 用于断电试装，使用前需验证阻燃、温升与绝缘。

## English

Energy-monitoring plugs sold through Amazon and Walmart inspired the use case. This original design brings four low-voltage channels together on a desk. Each illuminated button lines up with its cable, leaving a dedicated window for total power at the left.

**结构设计 covers the mechanical prototype.** The cover illustrates optional paint fill, populated sockets, light rings and a simulated 38.6 W display. The released assembly contains the eleven enclosure parts. Electronics, firmware, calibration, hosting and protocol certification are outside this phase.

|Feature|Specification in millimetres|
|---|---|
|Body|156 × 58 × 32 without feet, R7 corners, top rises 4° toward the rear|
|Controls|Four moving buttons on 27 pitch, diffusing rings and a 0.96-inch OLED window|
|Front|Two USB-C PD openings and two 5.5 × 2.1 barrel outlets|
|Right|5.5 × 2.5 centre-positive DC input targeting up to 24 V / 5 A, alternative USB-C PD sink opening|
|PCB|144 × 46 × 1.6 with four shared M3 fasteners on a 136 × 38 pattern, underside at Z=9|
|Mounting|Four Ø10.4 foot pockets, two shielded keyholes 86 apart, 24 louvres at left and rear|

**Build and use**

1. Check [the mechanical contract](MECHANICAL_INTERFACE.json) against the actual component drawings. Verify overhang, plug boots, switch height and display offset. The `reference/` folder includes an unpopulated board gauge and two DXF profiles.
2. Open `parts.3mf` in millimetres. Keep print orientations, with the deck face down and tray upright. Start with a 0.4 nozzle, 0.20 layers and three perimeters. Inspect bridges at the ports, lens ledge and keyhole hoods. Prefer a machined 1.5 clear polycarbonate window to a printed lens.
3. Install the four M3 inserts flush in the lid. Bond the window from the outside and secure the display inside with an insulating tape frame. Insert the diffusers from underneath and centre the caps without gluing the moving edges. Fit the board, close the housing and tighten the four M3×14 screws diagonally from below. Check travel and plug insertion with power disconnected. Add the feet.
4. Keep air slots clear. For wall mounting, point the rear edge up, fit both screw heads into the entry holes and slide down 9. Verify pull-out resistance before connecting cables. BOM group M covers the cold prototype, W adds wall hardware and F covers optional fitting samples. Prices are estimates in CNY.

**Electrical safety** Use an external isolated SELV supply only, within 5–24 V DC, or a compliant negotiated PD source. Never connect mains. Use one input at a time. Require hardware interlocking, reverse-current and polarity protection, input fusing, individual current limits and thermal shutdown. Confirm voltage, polarity and cable ratings. The input target gives no continuous output rating. PLA is for unpowered fit checks. Qualify temperature rise, flame resistance and insulation before use.

## 复现 / Reproduce

使用 Python 3.11、`src/requirements.txt` 列出的依赖及系统 DejaVu Sans Bold。下列命令从项目根目录运行，示例重建到新目录。  
Use Python 3.11 with the versions listed in `src/requirements.txt` and the system font DejaVu Sans Bold. From the project root, build into a fresh directory.

```sh
python src/release.py rebuild --params src/params.json
python src/studio.py rebuild rebuild/thumbnail.png --width 2400 --samples 12
python src/studio.py rebuild rebuild/inside.png --view inside --width 1600 --samples 8
```

`release.py` 生成 STL、STEP、3MF、GLB、机械接口、参考轮廓和配合核验。`studio.py` 另支持 `--view base` 与 `--view back`。主机 `cad` 工具另生成剖视总图和壁厚抽样，详见 [REPORT.md](REPORT.md)。修改 JSON 后应重做实体与器件校核。  
`release.py` generates manufacturing files, assembly previews, interface data, reference profiles and fit checks. `studio.py` also supports `--view base` and `--view back`. The host CAD tool generated the additional section sheet and sampled wall analysis. Repeat the mechanical tests after changing parameters.

## 原创与许可 / Origin and license

本项目的几何、外观、源代码和文档均由项目独立设计，以 [MIT](LICENSE) 发布。类别灵感不代表第三方背书，未使用第三方产品模型或商标图形。依赖及系统字体各自遵循原许可。  
The enclosure, appearance, project source and documentation are original work released under [MIT](LICENSE). No vendor models or logos are included. No endorsement is implied. External dependencies and fonts retain their own licenses.

Copyright (c) 2026 Creative Guild Contributors
