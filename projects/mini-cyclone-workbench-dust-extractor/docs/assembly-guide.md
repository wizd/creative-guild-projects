# CycloneBench · 桌面迷你旋风吸尘与焊烟净化器

**Desktop Mini Cyclone Dust & Solder Fume Extractor**  
Creative Guild · Batch 2 · #35 · `mini-cyclone-workbench-dust-extractor` · `3d-print` · MIT

![CycloneBench assembled](images/thumb.jpg)

[中文工程报告](REPORT.md) · [BOM](BOM.csv) · [STEP](assembly.step) · [GLB](assembly.glb) · [A1 打印分盘 / Print beds](plates/) · [License](LICENSE)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/section.jpg" alt="内部机构与装配配合图（Section）" width="420" /><br/><code>Step 01</code> <sub>内部机构与装配配合图（Section）</sub> | <img src="images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 02</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

这是一套供创客复现和测量的桌面集尘原型。灵感来自海外众筹中的紧凑工作台除尘器和便携焊烟罩。把吸口移到工件旁边，风机和滤盒留在上方，清空杯子时不用拆滤芯。设计独立完成，无第三方商品模型、标志或专有图纸。

**安全与成熟度**　已验证数字装配和网格。尚未打印、通电或测量静压、捕获率及过滤效率。没有经过现场验证前，请继续使用合规的局部排风及个人防护。勿用于火星、热焊锡、金属粉、可燃或有毒粉尘、溶剂蒸气。炭棉会饱和，HEPA 只针对颗粒物。禁止据此认定回风可安全吸入。

| 部位 | 默认设计 |
|---|---|
| 机架 | 底座 164 × 164 mm，当前姿态约 164 × 406 × 348 mm，吸嘴离台面 37 mm |
| 捕集臂 | 六个相同的 41 mm 节距球节和一个带球头的喇叭嘴，通孔 Ø28，嘴口净宽高 75.2 × 27.2 mm |
| 分离与集尘 | 切向进气，Ø104 直桶，72 mm 收缩锥，Ø36 涡流管。配套透明 PETG 杯，专用右旋粗牙，直筒容积约 211 mL |
| 过滤 | 前抽双层托盘，下方 120 × 120 × 15 mm 带框 HEPA，上方 120 × 120 × 10 mm 炭棉 |
| 驱动 | 上排风，120 × 120 × 25 mm 四线 PWM 风机，105 mm 方孔距，外置隔离 12 V 电源 |

### 打印、装配和使用

1. 下载 `plates/A1_01.3mf` 至 `A1_10.3mf` 逐盘切片。`parts.3mf` 是所有盘的平铺总览。`parts/` 有逐件 STL 与 STEP。建议先从中打印 `cup`、`collar`、`inlet` 和一个 `link_1` 试配。默认 PETG、0.4 mm 喷嘴、0.2 mm 层高、四道壁。支撑和胶合细节见 [REPORT.md](REPORT.md)。
2. 试旋杯口。把螺环胶接到锥底，涡流管胶入均压盘并与盘内底面齐平，桶口居中密封。将底板、两侧板和均压盘用螺钉连接，封住螺孔，再粘抽屉仓和风扇法兰。安装前先热熔嵌件。
3. 托盘前端粘面板和拉手，按剖面裁装密封条。滤芯层叠后装入并锁两侧手拧螺钉。风扇朝上排气，加护栅。控制盒内只接低压电，按模块说明接保险、电源、风扇和 PWM，穿线固定后封盒。
4. 先在台面上压装各球节，末端接喇叭嘴，七个球窝各用一条收紧带调节阻尼。把根部插管胶合到切向口。装杯、确认无松件，先用冷态气流测试。只有验证风量、源头捕集和出口安全后才能判断适用工况。断电待叶轮停稳再取杯、换滤或拆护栅。

![双层滤盒和风机维护 / Filter and fan service](images/service.jpg)

## English

CycloneBench is an original open hardware prototype inspired by the compact bench extractors and portable soldering hoods seen in crowdfunding. The arm positions the inlet near a workpiece. The cup unscrews below the separator while both filter layers slide out from the front. All supplied geometry, source code and illustrations were created independently for this project.

**Safety and test status**  Digital fit and mesh checks are complete. No physical capture, airflow, particle removal, noise or electrical tests have been performed. A quiet axial fan may stall against the combined pressure drop. Keep proven local exhaust ventilation and suitable PPE in place. Do not collect sparks, hot solder, metal dust, combustible or toxic powders, or solvent vapours. Carbon foam saturates and a particulate filter does not remove gases. Do not assume that exhaust is safe to recirculate.

| Subsystem | Nominal dimensions in mm |
|---|---|
| Frame | 164 × 164 base, 164 × 406 × 348 overall in the illustrated pose, 37 tip clearance |
| Arm | Six identical 41-pitch links, Ø43 balls, Ø28 bore, 75.2 × 27.2 clear rounded mouth. Keep each bend within 15° |
| Separator | Ø104 chamber, 53 straight section, 72 taper, Ø30 drop, Ø36 finder. Translucent printed cup with custom 6-pitch right-hand thread. Lower cylinder holds about 211 mL |
| Drawer | 120 × 120 × 15 framed HEPA below 120 × 120 × 10 activated carbon foam |
| Fan | Upward 120 × 120 × 25 four-wire PWM, 105 square mounting pitch, external isolated 12 V DC supply |

### Build and service

1. Slice the ten independent beds in `plates/` on a 256 mm printer. `parts.3mf` is a multi-bed overview. Each STL is bed aligned. Each STEP retains assembly coordinates. Use PETG, a 0.4 mm nozzle, 0.2 mm layers and four perimeters. Test a cup and collar, then the inlet and a single link. Check support under the tangential boss, side panels and threads. Keep supports off the bearing surfaces.
2. Bond and seal the collar to the cone, then the finder flush with the inside floor of the plenum. Centre and bond the barrel rim under the plenum. Screw the uprights to the base and plenum, seal the screw heads, fit threaded inserts and bond the sleeve and flange. Use the STEP assembly as a positioning jig reference.
3. Bond the fascia to the drawer bridge and the pull to the fascia. Fit a low-friction tray seal, a perimeter gasket below the HEPA frame, a front door seal and a cup seal. Load HEPA first, then carbon. Seat the drawer with both thumbscrews. Fit the exhaust fan and guard with four M4 × 35 screws. Connect the fused DC input and compatible four-wire controller using the actual manufacturers’ pinouts. Keep mains voltage outside the product.
4. Support the sockets while snapping the arm together on the bench. Adjust one band around each of seven sockets, fit the bell, then bond the inlet spigot into the barrel. Fit the cup. Check tip drift, stability, inlet flow and leaks with clean air before any application. Isolate power and wait for the rotor to stop before cleaning or replacing either filter. Allow 160 mm in front to remove the tray. The custom cup thread is not a standard jar finish.

![Stepped section through arm and separator](images/section.jpg)

## 参数化复现 / Rebuild from source

Python 3.11.2 was used. See `src/requirements.txt` for tested versions. Run from this directory in an environment with these packages. The first command creates a fresh build with the purchased envelopes, the second checks it. Optional rendering uses the CPU.

```sh
python src/release.py rebuild src/params.json
python src/verify.py rebuild
python src/studio.py rebuild hero 3840 16
python src/studio.py rebuild section 3200 10
python src/studio.py rebuild service 3200 12
```

修改 `src/params.json` 的副本再传给首条命令。`src/model.py` 中的 `PARAMS` 是默认值，JSON 覆盖同名项。外购件示意与分盘位置在 `src/release.py`。尺寸变化后复核干涉、插入路径、密封压缩量及 `BEDS`。`verify.py` 的行程和验收阈值针对本版，改动配合需同步更新。

Pass a modified JSON file as the last argument to `release.py`. Its values override `PARAMS` in `src/model.py`. Review the plate coordinates and purchased envelopes in `release.py` after changing dimensions. The verification travel and acceptance limits target the supplied revision. All `REF_` entries are simplified bought-in or consumable references excluded from print jobs. The optional host command `cad run src/model.py --out printcheck --bed a1` regenerates the printed-only contact sheet and checks.

## 开源 / License

Copyright 2026 Creative Guild Contributors. 本项目以 [MIT License](LICENSE) 发布，允许修改、分发和商用，保留许可及版权声明。The project is released under the MIT License. Include the copyright and permission notice when redistributing it. No warranty or safety certification is provided.