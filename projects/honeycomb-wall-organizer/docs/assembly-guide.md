# 组装与制造指南 / Assembly & Manufacturing Guide — Hive 60 蜂巢储物墙挂

> **Project**: Hive 60 Modular Honeycomb Wall Organizer (`honeycomb-wall-organizer`)  
> **Category**: 3D 打印 / 3D Print · **Difficulty**: ★☆☆☆☆ (1/5) · **Est. Cost**: ¥2.5 / 格 (三联 ~¥7.2)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

![多视角与结构工程表（Sheet）](images/sheet.png)

*多视角与结构工程表（Sheet）*
<!-- ASSEMBLY_VISUALS_END -->

## 项目操作说明 / Build & Print Instructions

# Hive 60 · 创客公会蜂巢储物墙挂

六个侧面都能接入同一规格的模块。沿墙面法向滑入燕尾，背板齐平后逐件锁上螺钉。样例包含一格、两格、三格各一件。隔板与壳体一次打印成形，前缘留弧形取物口。

![三联装配效果图，左上一格、左下两格、右侧三格](images/hive60.png)

## 先打印哪一个

| 用途 | 文件 | 用法 |
|---|---|---|
| 试配 | [fit/test.3mf](fit/test.3mf) | 两件共约 2 g。保持原方向打印，冷却后相向对准，一件沿层叠方向滑入另一件 |
| 单模块 | [single/cell_1.3mf](single/cell_1.3mf) · [STL](single/cell_1.stl) · [STEP](single/cell_1.step) | 无隔板，可重复打印 |
| 有隔板单件 | [两格 STL](parts/cell_2.stl) · [三格 STL](parts/cell_3.stl) | 直接选相应单体，STEP 同名 |
| 三件同盘 | [parts.3mf](parts.3mf) | 已留 10 mm 件间距，整排居中后占 240.25 × 69.80 mm，适合 256 mm 方形热床 |
| 三联装配参考 | [STEP](trio/assembly.step) · [STL](trio/assembly.stl) · [3MF](trio/assembly.3mf) · [GLB](assembly.glb) | 原位显示三件配合。接缝很小，请用上行分件盘打印，避免粘连 |
| 定位与检查 | [A4 孔位纸样](mounting_A4.pdf) · [剖视图](images/sheet.png) · [试片截面](images/fit.png) · [报告](REPORT.md) | 按实际大小输出纸样，核对 100 mm 标尺 |

## 打印和安装

1. 用 PLA、0.4 mm 喷嘴、0.20 mm 层高，建议 4 道墙、顶底各 5 层、15% 填充、关闭支撑。背板朝下，开口朝上。3MF 只含几何，导入后选择本机配置并整盘居中。颜色仅为区分模块，单色即可。尽量将接缝放在平壁，避开燕尾斜面。
2. 先试滑两片。清理毛刺和首层外扩。若仍卡紧，将 `snap_clearance` 从 0.25 改为 0.30 再试。若松旷，试 0.20。每次改 0.05 mm。两侧用同一参数重建。试片长 9 mm，成品导轨长 21 mm，完整行程仍要实物复核。
3. 将一格件背板朝下放在桌上，孔位朝图中上方。两格件放在它下方并抬高至少 21 mm，对准共边的一榫一槽，垂直桌面下滑至背板齐平。再将三格件放在右侧，同时对准两条斜边，保持平行下滑。避免横向硬压。燕尾仅限制侧向分离，拿起时托住三件背板。通用爆炸图仅表示零件位置。
4. 纸样印字朝外，先拿实物对孔并找平。每件两个孔，中心距 24 mm，中心高出模块中心 20.4 mm。装单件可任选纸样上一对孔。确认墙内管线位置，按墙体和锚固件规格钻孔。孔距较近，请核实锚固件的最小间距，必要时使用适宜的木质安装底板。
5. 用公称直径 4 mm、90° 沉头、头径约 8 mm 的螺钉，每件两枚。直杆从开口伸入，全部预紧后逐件手动拧紧，避免压裂。螺钉长度按墙体、锚固深度和孔座厚度选。每件均须独立固定。仅用于轻小物件，未做长期承载测试。

## 用 CadQuery 改尺寸

[源码](cad_source.py) 可独立运行。验证环境为 Python 3.11、CadQuery 2.8.0、trimesh 5.2.0，3MF 导出使用 lxml。OCP 随 CadQuery 提供。已配置环境时，在本目录执行以下命令，每次选一个新输出目录。

```bash
python cad_source.py --out build/trio
python cad_source.py --set layout=single --set divider_count=1 --out build/two
python cad_source.py --set layout=coupon --set snap_clearance=0.30 --out build/test030
python cad_source.py --set layout=single --set divider_count=2 --set hex_inner_radius=32 --set depth=55 --set wall_thickness=2.4 --set snap_clearance=0.30 --out build/custom
```

安装有 `cad` 工具时也可运行 `cad run src/model.py --out build/check --set layout=single --set divider_count=2 --bed a1`，生成网格检查和多视图。`src/model.py` 与 `cad_source.py` 内容相同，选一份维护即可。`src/params.json` 是交付参数快照。脚本从 `PARAMS` 和命令行参数读取数值。

| 参数 | 默认 | 意义与联动，单位 mm |
|---|---:|---|
| `layout` | `trio` | `single` 选单件，`trio` 固定展示三种分格，`coupon` 生成双试片 |
| `hex_inner_radius` | 30 | 内切圆半径，对边净距为其两倍。减小半径时要留出导轨及孔座空间 |
| `depth` | 50 | 背板内面到开口的净深，另加 `back` 2。局部孔座突出 2.6 |
| `wall_thickness` | 2 | 六面主壁厚，沿面法线计算。隔板与背板厚度分别由 `shelf_thickness`、`back` 决定 |
| `snap_clearance` | 0.25 | 单边法向滑动间隙。同时影响槽宽和节距，配套件要一起更新 |
| `divider_count` | 0 | 单件内横隔板数量，取 0、1、2，分别得到 1、2、3 格 |

同规格模块的中心节距 `P = 2 × (hex_inner_radius + wall_thickness) + rail_height + snap_clearance`。默认 `P = 67.15`。正面看，六个近邻相对坐标为 `(0, ±P)` 和 `(±√3·P/2, ±P/2)`，后者两组符号可独立取值。隔板数量可混用。改动节距、孔位或布局后按新模型定位，原纸样只适用于默认尺寸。扩大模块后请重新检查热床范围。

## 授权

本项目原创源码、模型、纸样及文档均按 [MIT License](LICENSE) 发布，允许修改、再发布和商用，分发时保留许可与版权声明。第三方工具沿用各自许可。


---

## 工程验证报告 / Engineering & Verification Report

# Hive 60 · 蜂巢储物墙挂交付报告

## 结果

已完成六面可拼接的 CadQuery 模块、三种一体分格和三联装配样例，附 [MIT 授权](LICENSE)、[README](README.md)、[参数化源码](cad_source.py) 和 [A4 开孔定位纸样](mounting_A4.pdf)。按六边形对边净距 **60 mm**、净深 **50 mm**、主壁 **2 mm** 设计，总深 **52 mm**。三条接缝各有两组互锁燕尾，单边最小间隙 **0.25 mm**。成品与试片的几何检查均为 **0 错误、0 警告**。尚未实物试打或测试承载。

先用 [试片 3MF](fit/test.3mf) 验证松紧。只打一件可用 [单格 3MF](single/cell_1.3mf)。三件同盘请用 [分件打印 3MF](parts.3mf)。三联装配尺寸约为 **131.57 宽 × 136.95 高 × 52 深 mm**。下图为数字渲染，颜色用于区分版本。

![Hive 60 三联](images/hive60.png)

![三联正背视图、侧视图、装配与剖面](images/sheet.png)

## 零件与用料

下表尺寸顺序为打印时的 X × Y × Z，包含外侧导轨。三种壳体各一件构成示例。均为 PLA，背板贴床、开口朝上，试片按导轨轴竖直放置，均按免支撑设计。

| 零件与文件 | 数量 | 尺寸 mm | 体积 cm³ / 件 | PLA g / 件 | 材料费 / 件 |
|---|---:|---|---:|---:|---:|
| 左上一格 [STL](parts/cell_1.stl) · [STEP](parts/cell_1.step) | 1 | 73.42 × 69.80 × 52 | 33.026 | 40.95 | ¥2.05 |
| 左下两格 [STL](parts/cell_2.stl) · [STEP](parts/cell_2.step) | 1 | 73.42 × 69.80 × 52 | 39.160 | 48.56 | ¥2.43 |
| 右侧三格 [STL](parts/cell_3.stl) · [STEP](parts/cell_3.step) | 1 | 73.42 × 69.80 × 52 | 43.291 | 53.68 | ¥2.68 |
| [试片 A](fit/fit_a.stl) 和 [试片 B](fit/fit_b.stl)，同目录有 STEP | 各 1，可选 | 28 × 4.90 × 9 | 0.807 | 1.00 | ¥0.05 |

以实体体积 × 1.24 g/cm³、PLA ¥50/kg 估算。三联约 **143.19 g、¥7.16**，不含试片、电费、损耗和五金。基础版接近每件 ¥2 的目标，隔板增加用料。三格版要将材料费控制在 ¥2 内，按同一估算法需料价约 ¥37.25/kg 或更低。实际以切片用量和采购价为准。

- `single/` 内有独立坐标的 [STL](single/cell_1.stl)、[STEP](single/cell_1.step) 和 [3MF](single/cell_1.3mf)。[单件视图](images/single.png) 可查看内腔和背孔。
- `parts/` 中 STL 均已转至打印方向，STEP 保留墙挂装配坐标。`parts.3mf` 三件间相隔 10 mm，排布占地 240.25 × 69.80 mm，导入后在 256 mm 热床上居中。
- `trio/` 内 [STEP](trio/assembly.step) 为三实体墙挂装配，[STL](trio/assembly.stl) 与 [3MF](trio/assembly.3mf) 为背板朝下的三件原位样例。请勿把原位样例当成分件盘切片，细缝可能粘连。[GLB](assembly.glb) 供网页预览。

## 改尺寸

`cad_source.py` 与 `src/model.py` 为同一版代码。改其中一份的 `PARAMS` 或用 `--set` 覆盖。`src/params.json` 记录默认值，完整复建方法见 [README](README.md)。

| 参数 | 默认值 | 含义 |
|---|---:|---|
| `hex_inner_radius` | 30 | 六边形内切圆半径。内对边净距等于两倍半径 |
| `depth` | 50 | 净深。需要总深 50 mm 时，保留背厚 2 并设净深 48 |
| `wall_thickness` | 2 | 主壁法向厚度。背板 `back` 和隔板 `shelf_thickness` 各 2 |
| `snap_clearance` | 0.25 | 斜面法向单边滑配间隙，改变后同步重建所有相邻件 |
| `divider_count` | 0 | `layout=single` 时的隔板数，0 / 1 / 2 对应一 / 二 / 三格。默认 `layout=trio` 固定各展示一种 |

例如，以下两行分别生成两格单件和带检查的默认三联。

```bash
python cad_source.py --set layout=single --set divider_count=1 --out build/two
cad run src/model.py --out build/trio --bed a1
```

隔板与壳体一体成形。两格净高各 29 mm，三格净高各约 18.67 mm。隔板前端退入 3 mm，弧口中央再退 6 mm。背板孔座在上格内局部突出 2.6 mm。主体为圆角平顶六边形，内角半径 3.8 mm，外角 5.8 mm。

## 检查结果

| 对象 | 网格及实体 | 厚度抽样最小 / 第 5 百分位 mm | 打印方向超过 45° 的悬垂 | 配合 |
|---|---|---:|---:|---|
| 一格 | 水密，1 实体 | 1.64 / 2.00 | 0 mm² | 与另两件均 0.25 mm |
| 两格 | 水密，1 实体 | 1.62 / 2.00 | 0 mm² | 与另两件均 0.25 mm |
| 三格 | 水密，1 实体 | 1.60 / 2.00 | 0 mm² | 与另两件均 0.25 mm |
| A、B 试片 | 各水密，1 实体 | 1.60 / 2.00 | 0 mm² | 0.25 mm |

- 成品每件贴床面积约 3611.5 mm²。主壁、隔板及背板平面厚 2 mm，边缘和燕尾局部有圆角、导入角和底缘避让。抽样未发现低于 1.2 mm 的点。此结果是几何筛查，不能替代实际切片与试装。
- 交付的 STEP 均已回读验证实体有效性。STL、3MF、GLB 的实体数量与预期一致，同名 STEP 与 STL 的体积差小于 0.01%。默认三联每对干涉体积为 0 mm³。
- 将完整模型沿滑入方向投影到背板平面，检查投影轮廓的最小距离。三对轮廓均相隔约 0.25 mm，沿深度平移时无横向碰撞。单模块六个方向各放一个同规格邻件分别复核，间隙一致。六个孔位均可直通 Ø4 mm 螺杆，孔座前至开口可通过 Ø9 mm 直批杆。
- 在 Python 3.11、CadQuery 2.8.0、trimesh 5.2.0 下验证独立导出。另将五项参数设为 32、55、2.4、0.30、2，生成三格单件，检查 0 错误、0 警告。
- [三联检查](checks/build.json) · [单件检查](checks/single.json) · [试片检查](checks/fit.json) · [回读与滑入检查](checks/verification.json) · [燕尾放大剖面](images/fit.png)。

## 装配与外购件

1. 默认 PLA、Bambu A1、0.4 mm 喷嘴、0.20 mm 层高。先试两片，冷却后沿导轨对滑。卡紧先清毛刺，仍紧可将 `snap_clearance` 调至 0.30，松旷可试 0.20。试片用于判断公差，实际成品需复核 21 mm 长的导轨全程。
2. 各模块朝向相同，螺丝孔在上。平放第一件，第二件沿垂直背板方向滑入，第三件同时对准两条斜边下滑，直到三块背板齐平。图中的分离视图仅示位置。燕尾负责侧向定位，轴向靠墙面与螺钉约束，搬动时同时托住三件。
3. 每件用两枚公称 Ø4 mm、90° 沉头、头径约 8 mm 的螺钉，三联共六枚。背板通孔 Ø4.5 mm，沉口 Ø9.2 mm，座总厚 4.6 mm。孔心相对各自中心为 (±12, +20.4) mm。按墙体和紧固件规格选长度及适配墙塞，确认允许 24 mm 孔距。墙内有管线或锚固间距不足时应改选安装位置或适宜底板。
4. 默认中心节距 67.15 mm。按实际大小打印 A4 纸样，量准 100 mm 标尺，再和拼好的实物逐孔核对、找平。每件独立固定，最后用手动工具轻拧，避免压裂。改尺寸后应按新模型重新定位。

## 假设与限制

本次无参考图。内径按内切圆直径理解，深度按内腔净深理解。选用可拆滑入式燕尾，未加弹性锁舌。隔板为打印前可选的一体结构。颜色、材料单价、螺钉规格及孔位为设计选取。参考用户档案中的 Bambu A1 与 FDM 网格质检偏好。CAD 构建、渲染和验证均在本任务沙箱完成，未调用 Windows 桌面、实体打印机或切片软件。文件不含机型专用 G-code。尚无实测打印公差、墙体锚固强度或长期载荷数据，建议仅用于轻小物品。
