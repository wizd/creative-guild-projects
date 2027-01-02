# BrewFlow · 联网手冲咖啡流速称与云端风味日志

**Connected Pour-Over Coffee Flow Scale & Brew Journal**  
Creative Guild · Batch 2 / #63 · `smart-coffee-roast-brew-scale` · `online-service` · Phase 1 · MIT

![BrewFlow on a coffee counter](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/mould.png" alt="零件排布与下料工艺图（Mould）" width="420" /><br/><code>Step 01</code> <sub>零件排布与下料工艺图（Mould）</sub> | <img src="images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 02</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

这是 BrewFlow 的第一阶段机械开源包。设计从手冲时同时观察重量、计时和注水流速的需求出发，把器具放在深色波纹面上，把读数与按键移到独立的斜面。封面屏显为示意。电子器件以装配包络表达，电路、固件、联网和风味日志应用留给后续阶段。

|接口|设计值|
|---|---|
|整机|132 × 132 × 21 mm，Z 向上，−Y 朝使用者|
|活动盘|132 × 108 mm 硅胶套盘，19 道 0.5 mm 高波纹，连续围唇与下垂滴水裙，内置 128 × 104 mm 刚性承载盘|
|传感器|1 kg 平行梁，80 × 12.7 × 12.7 mm，左下固定、右上受力。每端两个 M4，距端 5 和 15 mm|
|操作面|25°，110 × 22 × 1.2 mm 烟色 PC，中央 0.96 英寸裸屏，左计时、右去皮|
|电子仓|70 × 45 mm PCB，1000 mAh 保护型软包预留 48 × 30 × 6 mm，右侧 USB-C 与软塞|

**打印前先核对** [机械契约](MECHANICAL_INTERFACE.json) 和 [自检报告](REPORT.md)。同一量程的梁可能采用不同牙型，裸屏的排线方向及电池保护板也会改变外廓。参考 [开盖图](renders/interior.png) 和 [物料清单](BOM.csv)。

1. A1 使用 `plates/` 里的分盘，`parts.3mf` 为 300 mm 级混合材料总览。先冷态试配。热水样机建议选择耐热底壳、铝合金承载盘、浇注硅胶套盘与烟色 PC 窗片。`tooling/` 提供两片模具。
2. 先装屏幕、电极、插座和主板，再固定带保护电池。线束沿左端绕过梁，固定在静止侧。底部两颗 M4 固定梁左端，顶部两颗 M4 将承载盘锁到右端，最后套入软盘。只清洗取下的软盘，擦干再套回。
3. 在水平硬台面检查四周悬空和回零。日后接入称重电路后，用已知砝码标定，再放壶去皮并计时。1 kg 包括活动盘、紧固件、壶、水和其他载荷。去皮不会提高机械承载上限。未做实体防泼溅测试，禁止浸泡机身或湿手插拔充电线。

## English

BrewFlow is an original mechanical design inspired by the workflow of connected coffee scales. A shallow silicone wave pattern supports the brewer while a separate inclined fascia keeps the timer and tare controls within reach. The skirt sheds drips outside a raised wall. The silicone tray lifts off for cleaning. This release contains the enclosure and integration geometry. Screen values are illustrative. The electronics, firmware, connectivity and journal application are future work.

|Interface|Nominal specification|
|---|---|
|Overall|132 × 132 × 21 mm, Z up, front facing −Y|
|Platform|132 × 108 mm silicone cover over a 128 × 104 mm carrier. Nineteen 0.5 mm ribs, perimeter lip and drip skirt|
|Load cell|1 kg gross, 80 × 12.7 × 12.7 mm. Two tapped M4 holes per end, 5 and 15 mm from each end|
|Fascia|25° above horizontal, 110 × 22 × 1.2 mm smoked PC, 0.96-inch bare OLED, TIMER at left and TARE at right|
|Electronics|70 × 45 mm PCB, protected 1000 mAh pouch within 48 × 30 × 6 mm, right-hand USB-C with plug recess|

### Build and use

1. Check the supplier drawings against [MECHANICAL_INTERFACE.json](MECHANICAL_INTERFACE.json). Confirm both tapped ends, display tail, protected cell dimensions and the 5.95 mm USB receptacle overhang. `assembly.step` includes seven parts prefixed `REF_` for envelope checks. `assembly.glb` uses metres and Y up. Each manufactured part has an assembled STEP and a print-oriented STL in `parts/`.
2. Use `plates/` for a 256 mm A1 bed. The combined `parts.3mf` is a 300 mm mixed-material layout. For hot use, start with a heat-resistant housing, machined aluminium carrier, cast silicone cover and optical PC lens. Print the optional `tooling/` pair separately. Coat the cavity, test silicone compatibility, fill the grooves, lower the core and vent excess through the six holes. Allow full cure before peeling and trimming.
3. Bond the display and touch electrodes to the lens. Route the flex and wires, seal the perimeter, retain the socket independently, attach the board with four M2 × 5 screws and secure the protected cell. Route wiring around the fixed end. Fasten the left end from below, then the carrier to the right end from above using four M4 × 10 countersunk screws in total. Fit the silicone cover without bridging the moving gap.
4. Check the free gap at all four edges and verify return to zero. With suitable electronics installed, calibrate on a level counter with known masses before taring a vessel. Moving hardware, vessel and liquid all count against the 1 kg gross rating. Remove the silicone cover for washing and dry before refitting. Keep the charging port dry. Splash resistance, accuracy and thermal performance require physical tests.

## 复现 / Rebuild

使用 Python 3.11 和 [已验证的依赖版本](src/requirements.txt)。在已配置的环境中从本目录执行。目标目录应尚不存在。独立构建会输出 CAD、机械接口、复核结果和分盘，`--images` 依赖本机 DejaVu Sans 字体。`cad run` 生成的检查拼图与诊断另附。  
Use a prepared Python 3.11 environment with [the tested versions](src/requirements.txt). Run from this directory with a new destination. The standalone build writes CAD, interface data, checks and plates. Optional CPU renders use the DejaVu Sans font path in `studio.py`. The supplied diagnostic sheets come from `cad run`.

```sh
python -I src/rebuild.py rebuilt --images
```

尺寸入口在 `src/model.py` 的 `PARAMS`。`src/params.json` 是交付版本快照。修改孔距、板位或高度后，应同步核对 `verify.py` 采用的外购件假设与 `interface.py` 的装配说明。  
Edit `PARAMS` in `src/model.py`. `src/params.json` is the released snapshot. Review component assumptions in `verify.py` and the hardware notes in `interface.py` after interface changes. In the CAD runner environment, these commands generate the engineering sheets.

```sh
cad run src/model.py --bed a1 --out build
cad run src/tooling.py --bed a1 --out mould
```

## 开源声明 / License

本阶段几何、造型、源码及文档为独立原创，仅借鉴海外众筹同类器具的应用场景与交互理念。没有使用第三方标识或专有设计。采用 [MIT 许可](LICENSE)，再分发请保留版权和许可声明。

The project geometry, styling, source and documentation were independently authored for Creative Guild. Inspiration was limited to the product category and brewing workflow. No third-party branding or proprietary geometry is included. Distributed under the [MIT License](LICENSE). Retain the copyright and permission notice when redistributing.

Copyright 2026 Creative Guild Contributors