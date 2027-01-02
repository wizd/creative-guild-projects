# DualCharge Rig · 双手柄与头戴耳机充电展示座

**Creative Guild · Batch 3 · #97**　`dual-game-controller-headset-dock`　`3d-print`　[MIT](LICENSE)

![双层手柄与耳机的摆放示意 · Example setup](images/thumb.jpg)

[中文工程报告](REPORT.md) · [物料 / BOM](BOM.csv) · [空架 / Stand only](renders/hero.png) · [分仓 / Inside](renders/tray.png) · [桌搭 / Desk](renders/desk.png) · [装配 / Assembly](assembly.glb)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/sheet_4.png" alt="多视角与结构工程表（Sheet 4）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet 4）</sub> | <img src="images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 02</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

手柄充电座和耳机架经常占用两块桌面，接收器又容易混进线堆。这个项目从 Walmart 与 Amazon 游戏配件品类获得灵感，把两副弧叉、一处宽头梁托、四格抽屉和三路走线集中在一个可拆底座上。橙色导座可以单换，换手柄或充电线时可单独重打。图片中的手柄、耳机、卡带、配重和供电器都是原创摆放示意，打印内容以 [空架图](renders/hero.png) 为准。

**版本边界**　已做数字装配、实体相交、网格和静态重心检查。尚未进行实物试印、真机插接或通电测试。DualSense、Xbox Series 和 Switch Pro 是适配目标，需核对裸机握把、背键、保护壳和充电端位置。Xbox 手柄的普通 AA 电池不能通过 USB-C 充电，须使用设备明确支持的可充电电池包。耳机使用第三路短线手接。

| 设计项 | 默认规格，单位 mm |
|---|---|
| 底座与整机 | 184 × 202 × 35 底座，闭合整机 184 × 228 × 329，抽屉朝前 |
| 托臂 | 中心距 98，单臂宽 24，层基准高 98 / 209，层距 111 |
| 耳机挂架 | 外圆弧 R45，弦宽 80，前后 54，截面厚 10，圆头收边 |
| 收纳 | 单格约 28.5 × 46.2 × 24.2，四角 R3。每个配重包建议 ≤56 × 34 × 21 |
| 充电线 | 磁吸头体 Ø10，前颈 Ø7.4，倾角 24°，两层独立可调。前窗 19 × 24 |
| 电源舱 | 封装三路分配器本体按 80 × 26 × 17 校核，两个 14 × 13 后部线口 |

### 第一次制作

1. 先打 [fit-test/fit.3mf](fit-test/fit.3mf)。将长销推入双耳，导座从矩形孔上方压入，确认倒钩回弹、可拆，断电试装弯头。若需硬压或出现白痕，停下调参数。
2. 打开 [parts.3mf](parts.3mf) 或依次导入 [plates/](plates/) 的五个独立文件。按毫米、100% 比例、220 × 220 热床打印。部分软件会把合盘解释成一张超大床，遇此情况请用单盘。0.4 喷嘴、0.20 层高、4 圈壁、5 层顶底、约 25% 填充起步。建议 PETG 打弹扣盖和橙色零件，立柱及支承用 PLA。支撑位置见报告。文件未含机器指令。
3. 断电装配。两包配重左右均分，封袋放入中仓。分配器放后仓，输入和耳机线各经一处后槽。两条手柄线经柱脚后开口引入，留牵引线。下柱凸缘落在座圈上，套上盖并压合四扣。
4. 从上方套下托架，穿入长销。将上层线穿上柱，插入上柱，用唯一短销锁住接头。套上托架、耳机挂架，各用长销。线束要留在销孔前方。分别从前窗引出弯头，先定位、后扎带固定线尾，再将导座卡入横梁。推入抽屉。拆卸时断电并托住部件，压下倒钩逆序退出。
5. 让两握把承重，手柄向后轻靠，观察磁吸面是否自然对准。默认磁吸端面中心约在 Y = −18.22、Z = 119.34 / 230.34。用 `head_z`、`head_shift`、`head_angle` 校准，下层调好后用 `upper_dz`、`upper_dy`、`upper_da` 修正上层。磁吸不能补偿明显偏心，插口不应承力。若设备不允许磁吸转接，拆导座并用原装线手接。

### 安全和许可

电源适配器放在座外。仅用合规隔离 5 V 安全特低电压电源和带独立过流保护的封装分配器。建议总限流 3 A，三路同时使用须逐一核对峰值和总和，超限时分批充。禁用裸板、被动并联分线、升压快充和未保护的带电磁吸触点。断电清除金属屑，配重密封，留出线弯半径，出现温升异常、接触闪断或塑料开裂立即停用。不要拉线取手柄。小磁件和配重须远离儿童。

项目几何、代码、外观、示意和文档独立创作。采用成品低压模块，无自制市电电路和第三方品牌图形。遵守 [MIT 许可](LICENSE) 即可复制、修改和分发本项目，保留版权及许可文本。设备名称只用于说明适配目标，外购件与第三方商标权归各自权利人。

## English · Dual Gamepad & Gaming Headset Desktop Charging Tower

This independent design takes inspiration from gaming accessory categories at Walmart and Amazon. It frees desk space by placing two controller cradles in front of a wide headphone saddle. A split hollow spine conceals the leads. A four-bin drawer keeps receivers and game cards apart from two ballast pockets and a rear power bay. Replaceable orange guides let each level use a different connector position.

**Validation status**　All 14 parts passed digital solid and mesh checks. No hardware, fatigue, printing or electrical tests have been performed. DualSense, Xbox Series and Switch Pro are fit targets. Measure the grips, rear buttons, case and port before printing. Ordinary Xbox AA cells cannot be charged through the controller. Use an explicitly supported rechargeable pack. Connect the headset by hand. The accessories in the images are original visual proxies and are excluded from the printable assembly.

| Feature | Nominal dimensions in mm |
|---|---|
| Base / assembled envelope | 184 × 202 × 35 / 184 × 228 × 329 with drawer closed |
| Controller cradles | 24 wide arms on 98 centres, 111 pitch, datums at 98 and 209 |
| Headband saddle | R45 outer surface, 80 chord, 54 deep, 10 shell thickness |
| Drawer and ballast | Four 28.5 × 46.2 × 24.2 bins with R3 corners, two 56 × 34 × 21 ballast envelopes |
| Connector | Ø10 barrel, Ø7.4 neck, 24° rise, 19 × 24 front windows |
| Power bay | Enclosed 80 × 26 × 17 three-output unit with flexible leads, two 14 × 13 rear exits |

### Build and use

1. Start with [fit.3mf](fit-test/fit.3mf). Check the long key in the paired ears, snap the holder into the slot and test your unplugged cable. If the clips whiten, adjust the clearance before printing the full set.
2. Use the five-plate [3MF](parts.3mf) or the individual [plate files](plates/) if plate metadata is ignored. Print at 100% in millimetres on a 220 mm square bed. Start with a 0.4 mm nozzle, 0.20 mm layers, four perimeters, five top and bottom layers and 25% infill. Use PETG for the deck, keys, guides and drawer. PLA works for the remaining parts. Support the lower column flange, cradles, arch collar, holder overhangs and drawer pull as needed. Preview bridges before slicing.
3. Disconnect power. Seal the ballast in two equal bags. Set the splitter at the rear. Route the input and headset cable through separate rear slots. Thread both controller leads through the lower mast's rear gate. Seat the flange and lower the lid over the mast to engage all four clips.
4. Slide on the lower cradle and insert a long key. Feed the upper lead, insert the upper mast, then install the short joint key. Fit the upper cradle and saddle with the two remaining long keys. Keep wires forward of the keys. Pull the cable heads through the windows, secure the strain reliefs with small ties, snap the holders into the beams and insert the drawer. To disassemble, unplug, support each part and compress the barbs in reverse order.
5. Rest both grips on the arms and ease the controller back. Check that the faces meet without loading the port. Adjust `head_z`, `head_shift` and `head_angle`, then use `upper_dz`, `upper_dy` and `upper_da` for level B. Reprint only the guides if the sockets are unchanged. If the device maker does not support magnetic adapters, remove the guides and use the original cable manually.

**Safety**　Keep the mains adapter outside. Use isolated, regulated 5 V SELV power, an enclosed distributor with individual overcurrent protection and protected connectors. Respect every branch rating and the combined 3 A supply limit. Charge in batches if needed. Avoid passive Y splitters, exposed live contacts and higher-voltage modes. Keep metallic debris away from magnets, protect cable edges and stop immediately if heat, intermittent contact or cracks develop. Keep small parts away from children.

**License**　Original geometry, software, styling, render props and documentation are released under [MIT](LICENSE). Retain the notice when distributing. Power modules are off-the-shelf items. No proprietary artwork, logos or mains circuitry are included. Product names describe intended fit only.

## Rebuild · 本地复现

Python 3.11 environment with the versions in `src/requirements.txt`. Run from the project root. Edit a copy of `src/params.json` for variations. `export.py` checks bed margins and stops if a change requires new plate positions. Adjust `LAYOUT` for larger variants. The optional studio views use nominal-size props.

```sh
python src/export.py build src/params.json
python src/verify.py build
python src/coupon.py build/fit-test src/params.json
python src/studio.py build 1920 loaded hero tray desk
```

装有 `cad` 工具时也可单独生成检查图。下例只把上层导座调高 1 mm。 / Optional CAD runner example for a 1 mm rise on the upper guide.

```sh
cad run src/model.py --bed 220x220x220 --set upper_dz=1 --out variant
```
