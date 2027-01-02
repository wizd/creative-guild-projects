# DockPower 140

桌面 4 口智能 USB-C PD 功率分配与监控充电站外壳  
Smart 4-Port Desktop USB-C PD Charging Station & Telemetry Hub · 结构设计 enclosure

Creative Guild · Batch 3 · #94 · `smart-desktop-gan-charging-hub-monitor` · `online-service` · MIT

![DockPower 140 产品设计渲染，屏幕为模拟读数 / Product render with illustrative telemetry](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

![多视角与结构工程表（Sheet）](images/sheet.png)

*多视角与结构工程表（Sheet）*
<!-- ASSEMBLY_VISUALS_END -->

## 中文

桌面上同时给笔记本、手机和小设备充电时，人坐在屏幕上方，容易看不清端口和读数。这个设计把显示窗和四个插口放在同一块后仰 15° 的面板上，端口与指示灯逐行对齐。右手可转动嵌入式滚花拨轮，风扇从背面排气。设计只借鉴热销桌面充电器的使用场景，几何、外观、示例界面、代码和文档均独立原创。

**当前交付为无电机械样机工程。** 140 W 是未来多口合计目标。封面 65、27、12、4 W 合计 108 W，仅作界面示例。电子元件按名义外形建模。电源转换、PD 协议、温控和遥测电路及固件待开发。

| 接口 | 名义规格，单位 mm |
|---|---|
| 机身 | 124 × 82 × 44，包含内嵌轮，另加脚垫、外接线和紧固件凸出量 |
| 左屏与右口 | 2.0 英寸 4:3 IPS，窗 41.6 × 31.2，四口单列，斜面节距 9，独立光导孔 Ø2.6 |
| 主板与子板 | 110 × 68 × 1.6，4 × M3，中心距 102 × 60。接口板 33.6 × 31.6 × 1.0 |
| 热管理 | 两侧与顶部进风，背面 4010 风扇，底窗 82 × 48，阶梯铝板 88 × 54 |
| 输入 | 外置成品隔离 24–28 V DC，XT60 和 DC5525 二选一 |

### 制作与使用

1. 先打开 [装配模型](assembly.glb) 看外形，在 [总装 STEP](reference_fit.step) 中替换实际零件，按 [机械接口](MECHANICAL_INTERFACE.json) 复核屏、插口、风扇和编码器。配件预算见 [BOM](BOM.csv)。
2. 将 `parts.3mf` 以毫米导入切片器，或分开打印 `parts/*.stl`。按 0.4 mm 喷嘴、0.16–0.20 mm 层高试印。顶面朝下的上罩需在前窗、拨轮杯和悬臂柱处添加局部支撑。3MF 为排版模型，需自行选择工艺配置。
3. 底盘装铜嵌件、铝板、绝缘导热垫及空板。上罩内装屏、光导、接口板、风扇和编码器，只装一个输入座并封住备用口。粘好嵌板，检查四条细头线并插、旋钮转动和风扇间隙，再由底部锁盖。详见 [工程报告](REPORT.md)。
4. PLA 只用于冷态尺寸验证。禁止市电入壳或双路并联输入。带电版需评估耐热阻燃材料、绝缘、熔断、过流、过温、风扇停转和每口 PD 协商。仅降压架构要为稳压留余量，24–28 V 输入不能保证输出 28 V EPR。DC5525 必须按插座、插头、线束和实测温升降额。完成专业电气和热验证之前勿带载使用。

## English

DockPower 140 addresses a common desk problem. A seated user needs to read the display and identify each charging cable from above. The face leans back 15° and pairs each horizontal receptacle with its own light pipe. A recessed knurled wheel stays inside the body width. The mechanical design, graphics, source and documentation were created independently from the product category and use case.

**结构设计 covers mechanical fit only.** The 140 W figure is a future combined output target. The cover shows an illustrative 108 W total from four example loads of 65, 27, 12 and 4 W. Reference solids define nominal envelopes. Power electronics, PD negotiation, telemetry and fan-control firmware remain to be developed.

| Interface | Nominal specification in mm |
|---|---|
| Body | 124 × 82 × 44 including dial, excluding feet, cables and protruding hardware |
| Front | 2.0-inch landscape IPS, 41.6 × 31.2 opening, one column of four ports on 9 pitch along the face, four Ø2.6 light-pipe holes |
| Boards | 110 × 68 × 1.6 main board, four M3 points on 102 × 60 centers, 33.6 × 31.6 × 1.0 I/O board |
| Cooling | Side and roof intake, rear 40 × 40 × 10 exhaust, 82 × 48 bottom opening with 88 × 54 stepped aluminum spreader |
| Input | One external isolated 24–28 V DC source through either XT60 or DC5525 |

### Build and fit

1. Inspect `reference_fit.step` and the coordinate frames in `MECHANICAL_INTERFACE.json`. Substitute supplier drawings for the simplified envelopes. Check the panel, actual plug overmolds, display flex, fasteners, encoder shaft and fan depth before fabrication.
2. Slice `parts.3mf` in mm or print the oriented STLs individually. Start with a 0.4 mm nozzle and 0.16–0.20 mm layers. Add local supports under the hood openings, encoder cup and I/O bosses. Select your material and process in the slicer. Machine the spreader and optical parts from `hardware/` in assembly coordinates.
3. Fit the four inserts, spreader, insulating thermal pads and unpowered board to the tray. Mount the display, four light pipes, port board, encoder, exhaust fan and one inlet in the hood. Blank the unused inlet. Bond the fascia, check simultaneous plug access and dial travel, and close from below.
4. Use PLA only for cold fit checks. Keep mains outside. Never connect two supplies. A powered revision requires rated insulation, flame and temperature resistance, fusing, current limits, thermal shutdown, fan failure protection and verified PD negotiation per port. Allow buck conversion headroom. A 24–28 V input cannot guarantee 28 V EPR output. Derate the barrel inlet to the verified ratings of the entire connection. Keep the prototype unpowered until electrical and thermal validation is complete.

## 复建 / Reproduce

在项目根目录使用 Python 3.11 和 `requirements.txt` 中列出的库。输出目录应为新目录。可选的 JSON 覆盖文件只需包含需要改的参数。  
Run from the project root with Python 3.11 and the dependencies in `requirements.txt`. Choose a new destination. An optional override file may contain a subset of `src/params.json`.

```sh
python src/rebuild.py rebuilt
python src/studio.py rebuilt rebuilt/thumbnail.png 2560 2
python src/studio.py rebuilt rebuilt/inside.png 1920 2 inside
```

`src/rebuild.py` 生成实体、打印文件、接口与几何检查。`src/studio.py` 使用 DejaVu Sans 字体及 CPU 软渲染，图文按本版面板布局绘制。更改布局时应同步调整图文。  
The portable script builds geometry, meshes, interface data and fit checks. The optional CPU studio renderer uses DejaVu Sans and graphics tailored to this revision. Update the artwork after moving controls. The supplied section sheet and sampled printability checks use the additional Opus CAD tools below.

```sh
cad run src/model.py --bed a1 --out build
cadpython src/package.py build release
```

## 开源许可 / License

Copyright © 2026 Creative Guild Contributors. [MIT License](LICENSE). 允许修改、制作、商用及再发布，请保留许可和版权声明。第三方元件、工具及字体遵循各自许可。无第三方品牌背书。  
The original design files, code and documentation may be modified, made, sold and redistributed with the MIT notice retained. Third-party tools, fonts and purchased components retain their own terms. No affiliation or endorsement is implied.
