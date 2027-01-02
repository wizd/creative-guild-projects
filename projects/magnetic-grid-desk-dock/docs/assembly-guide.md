# GridDock · 磁吸模块化桌面坞站系统

**Magnetic Modular Desk Rail & Accessory Dock**  
Creative Guild · Batch 2 · #33 · `magnetic-grid-desk-dock` · `3d-print` · [MIT](LICENSE)

![GridDock assembled · 五工位装配图](images/thumb.jpg)

[中文工程报告](REPORT.md) · [English guide](#english-guide) · [3D preview](assembly.glb) · [Four plates](parts.3mf) · [Fit test](test/test.3mf) · [Bill of materials](BOM.csv)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/exploded.png" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 从短轨开始

GridDock 借鉴众筹桌面生态中随手换件的交互理念。五个橙色滑座分别从正面插入同一块底座。常用物可以向前拉近 15 mm，换模块时直接捏住模块底部向上提，滑座留在轨内。五条轨道沿前后方向运动，横向调整顺序靠换位，宽件需给相邻工位留空间。

**先打印 [19 mm 短轨试件](test/test.3mf)**。在 100% 比例下，试件应能从开口端平推入槽，倒扣时燕尾不能直接向上脱出。用两颗磁铁干试，确认不刮擦，再开整盘。试件和[手表增高环](watch/J_riser.3mf)均单独提供。

| 功能 | 默认规格，单位 mm | 按实物调整 |
|---|---|---|
| 主轨与滑座 | 240 × 95 × 22，节距 48，斜面法向与直边各留 0.25 | `rail_length`、`clearance`、`travel` |
| 60° 手机托 | Ø56 盘，孔 Ø56.5 深 4.4，15 × 22 后穿线口 | `angle`、`puck_d`、`puck_depth` |
| 扩展坞 | 槽宽 18，两侧各 6 道通风开口 | `hub_gap` 取实测机身厚度加 0.5 |
| 收纳塔 | 4 SD、6 TF、2 个窄身 USB-A 盘，Ø8 轴，Ø8.5 孔 | `sd_w`、`tf_w`、`usb_w`、`spindle_d` |
| 充电托盘 | 内腔 35.5 × 61.5，Ø28.5 盘座，后开槽宽 6 | `watch_d`、`watch_depth`、`cord_w` |
| 文具 | 38 方形便签，两个 Ø14 笔孔 | `note_size`、`pen_d` |

### 打印和组装

1. 用 256 × 256 mm 热床，0.4 mm 喷嘴、PLA、0.20 mm 层高、4 道墙、5 层顶底、15% 填充、桥接冷却，关支撑。打开 [四盘项目](parts.3mf) 后应看到 1 / 6 / 3 / 3 件。如果软件将所有物体显示在一个大平面上，逐盘载入 [plates/](plates/) 的独立文件。逐件 STL 已按打印姿态放平。勿直接打印整装 STL。
2. 备齐 70 颗 Ø6 × 2 轴向磁铁。选同一磁极做记号，所有磁铁在装配坐标中都让记号朝天。向上开的孔露记号，向下开的孔让记号朝孔底。每条轨道 4 颗，每只滑座下 2 上 4，每个功能模块底面 4。薄涂环氧胶固定，磁面勿高于塑料，固化后再组装。
3. 贴好四个 Ø8 × 2 硅胶脚，线从底面直接按入槽，预留滑动余量。将滑座宽边朝下，从前缘沿槽推入。手机、扩展坞、转塔、充电盘、文具从左至右放在两道挡边之间。见[分解图](renders/exploded.png)和[前移示例](renders/travel.png)。
4. 手机板沿 60° 插到底。先穿线，再用耐热可移胶固定有磁吸保持力的成品充电盘。手机取下时按住底座，先从侧面揭开。转塔直接套在轴上，不粘轴。耳机模式保持托盘空置。手表模式把 J 环缺口朝后放入盘槽，固定 Ø28 × 5 充电盘，充电面约高于边沿 2 mm。
5. 检查磁铁牢固、线缆不受挤压、手机不倾倒，再通电做短时温升测试。小磁铁有吞咽危险，远离儿童、宠物及对磁场敏感的医疗设备。使用合规成品供电件。未进行实物试印、负载或电气认证。

## English guide

GridDock takes its inspiration from the way modular desktop systems let people change tools without clearing the desk. Five independent front-loading dovetails carry identical magnetic sliders. Pull a slider forward by 15 mm to reach the second detent. Lift the accessory off its slider to exchange stations. Leave room for the overhanging phone panel on the left and the pen tray on the right.

**Build a test pair first.** Print [the 19 mm coupon](test/test.3mf) at full scale. Check that the key slides in from the end, stays captive vertically and clears two dry-fitted magnets. Each running face has 0.25 mm nominal clearance. The base is 240 × 95 × 22 mm. The parked assembly measures approximately 264.5 × 95 × 160.2 mm. Dimensions exclude feet, chargers and personal items.

1. Use a 256 mm square bed, PLA, a 0.4 mm nozzle, 0.20 mm layers, four walls, five top and bottom layers and 15% infill. Enable bridge cooling and disable generated supports. Small blind pockets require bridges up to 8.5 mm. The four plates contain 1, 6, 3 and 3 parts respectively. Use the individual [plate files](plates/) if the slicer ignores plate metadata. Keep the phone panel flat with the recess up. The complete STL is for reference only.
2. Mark one pole on each of the 70 axially magnetized Ø6 × 2 mm discs. Keep the marked pole pointing upward in the assembled product, including discs installed from underneath. Bond 20 in the rail, 30 in the sliders and 20 under the five modules. Keep the faces slightly recessed. Let the adhesive cure before bringing parts together.
3. Fit four Ø8 × 2 mm adhesive feet. Lay the cables into the underside channels, leaving slack for travel. Slide each wide foot into the front of its lane. Seat each module between the end fences. [Exploded view](renders/exploded.png) · [Rail](renders/rail.png) · [Underside](renders/underside.png)
4. Insert the 60° panel, pass its cable through the rear port and secure a magnetic Ø56 mm puck in the Ø56.5 × 4.4 mm recess. The puck must hold the phone. The vented hub cradle has an 18 mm gap for a body up to about 17.5 mm thick. Drop the rotor onto its post without glue. It holds four SD cards, six microSD cards and two slim USB-A drives. Check drive bodies for clearance.
5. Use the 35.5 × 61.5 mm tray for a small earbud case. For a watch, fit the [optional spacer](watch/J_riser.3mf) with its slot facing back and attach a Ø28 × 5 mm puck. The charging face stands about 2 mm above the rim. The last station fits a 38 mm square pad and two pens in Ø14 mm bores.

**Safety and scope.** The files describe passive mechanical parts. Supply your own certified chargers, cables and power source. Check magnetic retention, phone stability, cable bends and temperature under supervision before regular use. Keep small magnets away from children, pets and magnet-sensitive medical devices. CAD and mesh checks passed. Physical print, slicing in a particular desktop app, load and thermal performance remain unverified.

## 复现与修改 · Rebuild and customize

Python 3.11 · [Dependencies](src/requirements.txt) · [Parametric model](src/griddock.py). Run at the project root in a clean Python environment. The stock verification script uses the default gauges and dimensions.

```sh
python -m pip install -r src/requirements.txt
python src/export.py --out build
python src/verify.py build
python src/studio.py build hero travel exploded rail underside detail
python src/coupon.py --out build/test
python src/riser.py --out build/watch
python src/export.py --out custom --set hub_gap=20 --set clearance=0.30
```

修改 `src/griddock.py` 顶部 `PARAMS` 后重建。`src/params.json` 保存发布时的参数快照。`export.py` 的 `BEDS` 是五工位排盘表，大幅改尺寸后需要重新安排。默认规格的数值校验见 [checks/](checks/)。

Edit `PARAMS` in `src/griddock.py` and rebuild. `src/params.json` records the release values. Update `BEDS` in `export.py` for large footprint changes. Recheck all fits if you resize parts. The GLB uses metres and Y-up. CAD and printing files use millimetres and Z-up.

## 开源与来源 · License and origin

Copyright © 2026 Creative Guild Contributors. 本项目的几何、结构、代码、产品外观、渲染及文档独立原创，按 [MIT](LICENSE) 发布。仅借鉴品类方向和交互理念，无第三方模型、Logo 或内置充电电路。MagSafe 等名称仅用于说明配件适配目标，未获品牌认证或背书。

The original geometry, mechanisms, code, appearance, renders and documentation are released under the [MIT License](LICENSE). The design draws on general product-category ideas. No third-party shapes, logos or charging electronics are included. Product names identify intended compatibility only. No certification or endorsement is implied.