# BiasSync TV · 屏幕色彩同步 RGBIC 氛围背光套件

**Screen-Synced RGBIC Monitor & TV Ambient Backlight Kit**  
Creative Guild · Batch 3 · #82 · `ambient-rgbic-tv-monitor-backlight` · `hybrid` · MIT · v1.0.0

![BiasSync TV 产品效果图 / Product visualization](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/exploded.jpg" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

### 用一块背板，把控制盒留在伸手可及的位置

这套结构从电视背光安装的三个常见问题出发。换线时很难够到屏幕后面，灯带在直角处容易折坏，正对墙面的灯珠又容易留下亮斑。BiasSync TV 让主盒沿两条燕尾轨滑出，转角用免焊软线连接两段灯带，斜槽把光投向屏幕外缘和墙面。两只底座也能把灯光移到桌面。

**本次发布为第一阶段机械样机。** 可下载并打印 20 件，已做数字装配和格式回读。另附空板尺寸模板，供后续电路设计。需自行配备主控板、同步软件、灯带、接插件、灯柱和电源。封面中灯柱、灯珠、端子和螺钉为场景示意，光效为软件渲染。尚无实物试装、通电或屏幕同步测试。

| 模块 | 规格，单位 mm |
|---|---|
| 主控盒 | 84 × 54 × 24，含齐平线夹和光窗。含背板为 116 × 63 × 30.65 |
| PCB | 74 × 44 × 1.6，四孔 Ø3，孔距 66 × 36，M2.5 共用合盖螺柱 |
| 输入输出 | 前壁 USB-C 及 5 V / 4 A DC 开窗，右侧两条外置锁扣 JST-SM 三芯尾线，盖上红外和环境光共用窗 |
| 背板 | 横向空闲 M4 孔一对，孔距 75 或 100，或可移除胶条。上方预留至少 45 滑出空间 |
| 屏背灯带 | 8 个 60 长的 45° 支架，净宽 12.6。适配实宽 12 的裸板背胶 SK6812 或 WS2812B。4 个 43 × 43 的 L 形转角 |
| 可选桌面形态 | 2 只 58 × 47 × 26 底座。每只装一支 20 × 10 的双面发光管，插深 20 |

### 从打印到试装

1. 在切片器中打开 [parts.3mf](parts.3mf)，作为独立对象导入。A1 256 mm 方床，建议 PETG、0.4 mm 喷嘴、0.2 mm 层高、4 道壁、20–30% 填充。先单打下壳、背板、一枚线夹和一个转角。下壳的轨槽顶面与两个前口先试桥接，必要时加局部可拆支撑并清净槽内。透明窗单独换料，转角建议透白。3MF 仅含几何与排位，切片时设置材料、支撑及安全边界。
2. 用 [PCB 样板](reference/pcb_gauge.step) 或同尺寸空板试装。对照 [接口契约](MECHANICAL_INTERFACE.json) 检查 USB-C 包胶、DC 插入深度、出线厚度和顶部元件限高。先将光窗从盖内装入，沿边缘点粘中性透明硅胶，固化后测透光。
3. 断电放板。两束绝缘线在右侧开槽并排平放，内侧另做防拉固定，线夹从上方落入。锁扣位于盒外。用四颗 M2.5 × 20 沉头塑料用螺钉交叉轻锁，盖柱压在 PCB 禁布区。不要在缺板时把螺柱强压到底。
4. 在屏幕后固定背板，止退耳朝上。只使用整机厂家允许的空闲孔和螺钉旋入深度。另一种装法是在平坦、洁净且不发热的背面使用经验证的可移除胶条。主盒从上向下滑到底，装 M3 × 4 止退钉。检修时断电拔线、卸止退钉、向上滑出。
5. 每边两支斜槽，低边朝屏幕外缘。长跨距需加印支架或连续背衬。按灯带切割点分段，用与焊盘匹配的三芯免焊跳线连接，把扣好的夹头从 L 件两个自由端沿槽推入。转角前留足过渡长度，避免扭折灯珠和焊点。用两路分别驱动半圈，按 DIN 箭头核线。
6. 桌面模式可替换屏背两路。先从底座后口穿线，在绝缘芯条的两面贴短灯带，装入乳白管。插到底后轻锁侧面尼龙螺钉，加防滑垫，确认拉线不倾倒。完整试装顺序见 [工程报告](REPORT.md)。

### 供电与安全

只用合规隔离稳压的 5 V 安全特低电压电源，整机输入上限 4 A / 20 W。控制板需有输入保护、各路硬件限流及 USB 防回灌。按电源、端子、导线、铜箔中的最低额定值设计，逐线核对极性。建议初始电流预算为每路 1.35 A、控制板 0.5 A，共 3.2 A。若灯带满白超过预算，先降亮度和像素数，再用限流台架核对压降、温升及故障保护。禁止在盒内接市电、热插拔灯带或从显示器 USB 取灯带电流。遮挡散热口、松动、异常发热均须停用。

### 下载与复现

[装配预览](assembly.glb) · [整套 STEP](assembly.step) · [单件 STL 与 STEP](parts/) · [物料估算](BOM.csv) · [爆炸图](renders/exploded.png) · [检查原始数据](verification/)

以下命令在下载包根目录执行，使用已具备 [所列版本](src/requirements.txt) 的 Python 3.11 环境。`export.py` 要求新的输出目录。`verify_pack.py` 对照本版固定量规生成整套 STEP 和单盘 3MF。更改接口时请同步调整量规、排盘和契约。可给导出命令追加 `edge_gap=0.4` 等覆盖项。渲染需要 VTK 离屏环境和 DejaVu Sans 字体。

```sh
python -I src/export.py build
python -I src/verify_pack.py build
python -I src/studio.py build 2048
python -I src/studio.py build 1600 --exploded
```

本项目借鉴 Amazon 与 Walmart 热销屏幕背光品类的需求，几何、外观、代码、渲染和文档由 Creative Guild 独立设计，按 [MIT](LICENSE) 发布。型号仅用于辨识接口和兼容性。第三方产品、商标和工具各有其权利归属。

---

## English

### Design intent

Screen backlights can be awkward to service. Tight bends damage flexible circuits, and direct illumination can create hot spots. BiasSync TV uses a removable twin-dovetail carrier, flexible solderless corner jumpers and inclined rails that aim light toward the wall and beyond the display edges. Two optional sockets support a pair of freestanding, double-sided light bars.

**结构设计 covers the mechanical prototype.** The release includes 20 printable components, digital fit checks and an unpopulated board template. The PCB design, firmware, screen capture software and purchased electrical parts are outside this release. The cover shows simulated light and illustrative accessories. Physical fit, electrical behavior and synchronization remain untested.

| Module | Dimensions and interfaces in mm |
|---|---|
| Enclosure | 84 × 54 × 24 with flush keys and window, 116 × 63 × 30.65 with carrier |
| PCB | 74 × 44 × 1.6, four Ø3 holes on 66 × 36 centers, shared M2.5 clamp posts |
| Connections | Front USB-C data and 5 V / 4 A barrel openings, two external locking JST-SM 3-pin tails, top IR and ambient-light window |
| Mount | One unused horizontal M4 pair at 75 or 100 spacing, or removable adhesive. Allow 45 above for removal |
| Perimeter | Eight 60 long, 45° rails with 12.6 clear width for 12 wide bare adhesive SK6812 or WS2812B strips. Four 43 × 43 corner clips |
| Desk option | Two 58 × 47 × 26 feet, each accepting a 20 × 10 double-sided tube to a depth of 20 |

### Assembly and use

1. Import `parts.3mf` as independent objects. This geometry-only plate fits a 256 mm square bed. Start with PETG, a 0.4 mm nozzle, 0.2 mm layers, four walls and 20–30% infill. Test the tray, carrier, one key and one corner first. Check bridging over the dovetail recesses and front openings. Use removable local support if needed. Print the window in clear material and the corner clips in translucent white.
2. Compare actual components with `MECHANICAL_INTERFACE.json` and `reference/pcb_gauge.step`. Check plug shoulders, insertion depth and sensor height. Fit the window from inside and secure only its flange with neutral-cure transparent silicone. Check transmission after curing.
3. With power disconnected, seat the board. Lay insulated conductors flat in each side slot, add separate strain relief and lower the keys over them. Keep the mating latches outside. Tighten four M2.5 × 20 countersunk plastic screws gently in a cross pattern. The cover posts land on component-free board areas.
4. Position the carrier with the locking tab up. Use permitted unused display holes with manufacturer-approved screw engagement, or suitable removable tape on a cool, clean flat surface. Slide the controller down and fit the M3 × 4 stop screw. Disconnect, remove the stop and lift to service.
5. Place two rails per side with the low edge outward. Support long spans with extra rails or a continuous backing. Cut only at marked pads. Close the matching three-pin jumper clips, then slide them in from the open ends of each L. Allow a gentle transition to the inclined rails. Follow DIN arrows and assign one half of the perimeter to each output.
6. For desk use, route wires through the back of each foot, place short LED strips on opposite faces of an insulated core and slip it inside an opal tube. Seat each tube, lightly secure it with a nylon screw and check stability with anti-slip pads. Use the outputs in place of the perimeter lights.

### Safety and reproduction

Use a certified isolated 5 V SELV adapter. Limit total input to 4 A / 20 W. Provide input protection, independent hardware current limits and USB backfeed protection. Verify polarity and respect the lowest rating in each circuit. Start with a budget of 1.35 A per output and 0.5 A for control electronics. Reduce brightness or pixel count to stay within budget. Bench-test voltage drop, temperature rise and protection before mounting. Keep mains outside the housing. Never power the strips from a monitor USB port or connect them live. Keep vents clear. Stop if parts work loose or overheat.

Run the four commands above from the package root in a Python 3.11 environment with `src/requirements.txt`. Choose a fresh directory. `src/model.py` contains the parameters. `src/verify_pack.py` checks the released dimensions and prepares a single plate. Update its gauges, layout and interface contract when changing dimensions. Rendering uses offscreen VTK and DejaVu Sans. STEP retains assembly coordinates. STL uses print coordinates. The Y-up GLB preview uses numeric millimeters, so apply 0.001 scale in meter-based scenes.

The Amazon and Walmart backlighting category inspired the use case. The released geometry, appearance, source, renders and documentation were independently created for Creative Guild and are available under the [MIT License](LICENSE). Component names identify compatibility only. Third-party marks, products and tools remain with their respective owners.
