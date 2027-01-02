# TagArmor Pack · 防丢器四合一隐蔽固定装甲套装

**Creative Guild · Batch 3 · #98**  
`rugged-airtag-bike-collar-luggage-mounts` · `3d-print` · MIT

![四套外壳合盖效果 / Four closed mounts](images/thumb.jpg)

[中文](#中文) · [English](#english) · [工程报告](REPORT.md) · [物料清单](BOM.csv) · [许可](LICENSE)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

![多视角与结构工程表（Sheet）](images/sheet.png)

*多视角与结构工程表（Sheet）*
<!-- ASSEMBLY_VISUALS_END -->

## 中文

自行车不想多挂一个盒子，项圈不想多一件会摆动的吊坠，行李牌不想一直露出电话，工具箱则需要一个可取下的背贴。TagArmor 用同一规格的防丢器腔解决这四个问题。四套互相独立，可只打印其中一套，也可在不同场景间移用同一枚设备。

设计只取材于沃尔玛和亚马逊防丢器配件的使用场景。几何、刻纹、源码和文档均为本项目独立原创，未引入第三方商品模型、标志或专有外观。AirTag 仅用于说明目标尺寸，品牌权利属于其所有者。本项目与相关厂商无隶属或背书关系。

### 选一套打印

| 分盘文件 | 合盖尺寸 mm | 接口和用途 |
|---|---|---|
| [A 车架](plates/A_bike.3mf) | 44 × 82 × 13 | 64 mm 孔距，M5 防盗螺栓配两只金属承压套筒，平顶迷宫唇口 |
| [B 项圈](plates/B_collar.3mf) | 66 × 43 × 13 | 27 × 5.4 双穿带孔，适合 20 或 25 mm 软织带，建议厚度 ≤2.5 mm |
| [C 行李](plates/C_luggage.3mf) | 46 × 69 × 15.6 | 17 × 6 双层穿绳孔，独立遮片覆盖信息窗 |
| [D 磁吸](plates/D_magnetic.3mf) | 56 × 56 × 13 | 4 个 Ø10 × 3 磁铁位，内径 36 × 线径 2 硅胶圈 |

- [整盘 3MF](parts.3mf) 和 [整盘 STL](parts.stl) 已按打印方向摆好。3MF 含独立几何对象，不含机器参数、耗材绑定或 G-code。用 256 × 256 mm 热床，关闭自动缩放。单件路径为 `parts/`，各套组合文件在 `sets/`。STEP 保存装配位置。
- [整套 STEP](assembly.step) 用于 CAD，[整套 GLB](assembly.glb) 用于网页。主图的金属件为外购件示意。打印文件仅含 9 件塑料件。
- 默认 Ø32 × 8 mm 圆柱，腔体 Ø32.6 × 8.4 mm。AirTag 和 #65 FindTag BLE 均需按实物最大外形复核，凸起、外贴标签、挂耳也要计入。9 件网格闭合，尚未做实物或 IP 防水测试。
- 建议 PETG、0.4 mm 喷嘴、0.2 mm 层高、4–5 圈外墙、上下各 6 层、35% 填充起试。对孔周、套筒座和系绳区局部加强。A 盖的外表面朝下，其他件平底朝下。检查首层扩边和沉孔。印件避开暴晒高温，尤其车内。

<!-- removed broken legacy image ref: renders/interiors.png -->

### 装配和使用

1. 清毛刺、试装空壳。将防丢器放到底座内。采用 Ø2.5 mm 塑料用 90° 沉头成形螺钉，头径约 5 mm。通常每套四颗 8 mm，C 上排两颗改 10 mm，长度含头。先在余料上试 Ø2.0 底孔，手动对角均匀锁紧，出现白化、翘曲或异常阻力即停。
2. **车架**。环唇朝下进入环槽，合盖后装入两只外径 8、内径 5.5、名义长 13 mm 的金属套筒。用 M5 穿过水壶架和套筒进车架。量好原有效旋入长度及盲孔余深，按车架厂要求紧固。确认壶体、车架和线管均有余量。
3. **项圈**。拆开织带自由端，从外侧穿下一耳，贴底跨过背面，再从另一耳穿出。织带置于壳与颈之间。检查松紧与快脱结构，保留原项圈全部安全功能。不可作为牵引承力点，也不能保证抵抗啃咬。
4. **行李**。先装下排短螺钉。在浅窗内放 31 × 17 mm 圆角信息卡及透明 PET 保护片，盖遮片并锁上排长螺钉。查看时卸一颗上排螺钉，松另一颗再轻抬旋开，也可取下遮片。穿入包胶钢丝环或扎带，确认锁止。只写必要联系信息。
5. **磁吸**。每井点胶，将一颗磁铁压到井底，逐井固定后灌封至略低于口面，完全固化。保持胶远离密封槽，装圈后再放设备并对角封盖。仅用于自有、静止、可检查的铁磁表面，先在安全高度试吸、试滑并备份固定。

**安全**　仅用于自有物品或获明确同意的用途。不得用于跟踪他人。保持纽扣电池、磁铁和螺钉远离儿童与宠物，疑似吞咽立即急诊或就诊兽医。强磁体远离植入式医疗设备、磁卡和敏感传感器。避免行驶车辆外部、底盘、发动机舱及高处。旅行前核对承运人电池及追踪器规定。产品为无源外壳，不改动设备供电、绝缘或限流。封闭和邻近金属可能减弱声音与无线信号。请先用空壳和干纸验证防雨，未验证前保持干燥。

### 修改和复现

Python 3.11，依赖版本见 [src/requirements.txt](src/requirements.txt)。在已备好依赖的环境从工程根运行下方命令。修改 `src/model.py` 顶部 `PARAMS` 后运行第一条，或将 `src/params.json` 复制为 `custom.json`、修改后给第一条追加 `--params custom.json`。`tag_d` 和 `tag_h` 是设备实际最大直径和厚度，`radial_gap` 是单边，`axial_gap` 是总量。调整超出当前范围时须联动校核槽、螺孔和紧固件。`release.py` 会校验 STEP 和网格、配合以及分盘。后两条重建产品图。

```bash
python src/release.py rebuilt
python src/studio.py rebuilt hero 2400 144
python src/studio.py rebuilt open 1920 112
```

提供 `cad` 工具的环境也可按 [报告](REPORT.md) 再生采样检查及多视图。开源范围包括本项目原创 CAD、网格、源码、图像和文档，复用请保留 [MIT](LICENSE) 版权与许可声明。

## English

**TagArmor Pack · 4-in-1 Rugged Tracker Mount Kit (Bike, Pet Collar, Luggage, Magnetic)**

Four independent enclosures share a round tracker cavity. Choose one [print plate](plates/) or move a tracker between mounts. The kit addresses common needs in the Walmart and Amazon tracker accessory category, including a flush cage spacer, a collar without a dangling charm, a private luggage label and a removable steel-surface mount. All project geometry, motifs, scripts and documentation were independently created. No third-party product geometry or logos were used. AirTag is a compatibility reference only. No endorsement or affiliation is implied.

### Fit and printing

- The nominal device is **Ø32 × 8 mm**. The pocket is **Ø32.6 × 8.4 mm**. Measure the complete envelope of your AirTag or #65 FindTag BLE, including any protrusions. Physical fit, pull strength, radio performance and ingress protection remain untested.
- [Full plate](parts.3mf) and [print STL](parts.stl) fit a 256 mm square bed at 100% scale. The 3MF stores geometry only. See `parts/` for individual STL and STEP files, `sets/` for kit files and `plates/` for four separate 3MFs. [Assembly STEP](assembly.step) retains CAD coordinates. [Web GLB](assembly.glb) uses metres and Y up. Hardware in the cover image is illustrative and purchased separately.
- Start with PETG, 0.4 mm nozzle, 0.2 mm layers, 4–5 perimeters, six top and bottom layers and 35% infill. Reinforce loaded regions locally. The bike lid prints outside down. Other parts print flat side down. Inspect the first layer, pilots and countersinks before assembly. Use temperature-qualified materials for warm locations.

### Assembly

Dry fit the empty shells. Check the Ø2 mm pilots in scrap first. Fit your tracker and tighten four 90° countersunk plastic thread-forming screws by hand in a cross pattern. Use 2.5 × 8 mm with 5 mm heads throughout except for the two 2.5 × 10 mm shield screws on C. Lengths include heads. Stop at any whitening, lifting or binding.

| Mount | Closed size in mm | Installation |
|---|---|---|
| A · Bike | 44 × 82 × 13 | Seat the annular lip in the groove. Fit two metal sleeves, OD 8, ID 5.5 and nominal length 13 mm. Pass M5 security bolts through the cage and sleeves at 64 mm pitch. Match original thread engagement without bottoming out. Follow frame torque limits and check bottle clearance. |
| B · Collar | 66 × 43 × 13 | Thread a free end of 20 or 25 mm webbing up to 2.5 mm thick down one 27 × 5.4 slot, across the underside and up the other slot. Keep webbing against the neck. Preserve the breakaway function. Never attach a leash to this case. |
| C · Luggage | 46 × 69 × 15.6 | Install the lower screws. Put a rounded 31 × 17 mm card and clear PET film in the recess. Fasten the opaque shield with the two longer screws. Remove one and loosen the other to lift and swing the shield aside. Secure a coated wire loop or cable tie through the 17 × 6 slot. |
| D · Magnetic | 56 × 56 × 13 | Bond four Ø10 × 3 mm axial magnets at the bottoms of the wells. Pot just below the rim. Cure fully before fitting the silicone O-ring, ID 36 × 2 mm section, and closing the lid. Test pull and sliding on stationary ferromagnetic steel at low height. Use secondary retention. |

**Safety** Use only on property you own or with explicit consent. Never track people without consent. Keep magnets, button cells and screws away from children and animals. Seek emergency medical or veterinary care for suspected ingestion. Inspect for chewing and loose parts. Keep magnets away from implants, magnetic cards and sensitive instruments. Avoid moving vehicle exteriors, underbodies, engine bays, overhead locations and hot cabins. Check airline rules before flying. These passive cases leave the tracker's power, insulation and current protection unchanged. Enclosures and metal can affect sound and radio performance. Test empty cases with dry paper before exposure to rain. No IP rating is claimed.

### Rebuild and license

Use Python 3.11 and [the listed dependencies](src/requirements.txt). Run the three commands above from the project root. Edit `PARAMS` in `src/model.py` or pass a modified JSON file with `--params custom.json` to `release.py`. Set `tag_d`, `tag_h`, single-sided `radial_gap` and total `axial_gap`. Recheck groove lands, pilot locations and screw lengths after edits. The release script checks all 36 part pairs, 50 fit gauges and five plate layouts. The optional `cad` CLI produces the inspection sheets. See [BOM](BOM.csv) for indicative small-quantity costs in CNY. Original designs, code, images and documentation are released under the [MIT License](LICENSE). Preserve the notice when redistributing.
