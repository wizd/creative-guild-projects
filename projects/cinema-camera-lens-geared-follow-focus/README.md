# #107 电影镜头 0.8 模数行星齿轮跟焦器（FollowFocus Gear） / FollowFocus Gear: 0.8-Mod Cinema Camera Lens Geared Follow Focus with A/B Hard Stops

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![FollowFocus Gear: 0.8-Mod Cinema Camera Lens Geared Follow Focus with A/B Hard Stops](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/scenes/scene_01_cinema_rig_studio.png" alt="影棚双导轨电影机套件实装场景（Cycles 写实渲染）" width="420" /><br/><code>场景预览</code> <sub>影棚双导轨电影机套件实装场景（Cycles 写实渲染）</sub> | <img src="docs/scenes/scene_02_macro_planetary_gears.png" alt="4:1 四行星齿轮箱与手轮 D 孔微距拆展场景" width="420" /><br/><code>场景预览</code> <sub>4:1 四行星齿轮箱与手轮 D 孔微距拆展场景</sub> |
| <img src="docs/scenes/scene_03_maker_bench_kit.png" alt="创客工作台全套试制套件（含三只镜圈与量具）" width="420" /><br/><code>场景预览</code> <sub>创客工作台全套试制套件（含三只镜圈与量具）</sub> | <img src="docs/images/controls.jpg" alt="局部细节与结构特写（Controls）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Controls）</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/assembly/assembly_00_exploded_master.png" alt="00 轴向爆炸总图与 12 组机构索引（H0–H5 HOLD）" width="420" /><br/><code>爆炸图</code> <sub>00 轴向爆炸总图与 12 组机构索引（H0–H5 HOLD）</sub> | <img src="docs/assembly/assembly_step_01_planetary_gearbox.png" alt="01 四行星 4:1 齿轮箱、双 608 轴承与 100T 输出盘" width="420" /><br/><code>Step 01</code> <sub>01 四行星 4:1 齿轮箱、双 608 轴承与 100T 输出盘</sub> |
| <img src="docs/assembly/assembly_step_02_handwheel_dshaft_stops.png" alt="02 Ø70 波纹手轮、不锈钢 D 轴、薄毡阻尼与 A/B 双限位" width="420" /><br/><code>Step 02</code> <sub>02 Ø70 波纹手轮、不锈钢 D 轴、薄毡阻尼与 A/B 双限位</sub> | <img src="docs/assembly/assembly_step_03_rod_clamp_swing_arm.png" alt="03 单 Ø15 导管开缝管夹、摆臂与微调锁紧机构" width="420" /><br/><code>Step 03</code> <sub>03 单 Ø15 导管开缝管夹、摆臂与微调锁紧机构</sub> |
| <img src="docs/assembly/assembly_step_04_lens_ring_engagement.png" alt="04 模数 0.8 镜圈啮合、三尺寸选型与行程换算" width="420" /><br/><code>Step 04</code> <sub>04 模数 0.8 镜圈啮合、三尺寸选型与行程换算</sub> | <img src="docs/assembly/assembly_step_05_dimensions_qc_sheet.png" alt="05 三视图包络尺寸（160.1×155.9×54.5 mm）与 H0–H5 停检表" width="420" /><br/><code>Step 05</code> <sub>05 三视图包络尺寸（160.1×155.9×54.5 mm）与 H0–H5 停检表</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：这套跟焦器面向需要重复拉焦的单人拍摄。灵感来自零售市场常见的迷你跟焦器和单导管支架。手轮与镜头光轴平行，手轮每转一圈，四行星机构让输出盘转 90°。在默认 Ø72 mm 对焦筒上，镜圈反转约 91.84°。两枚拨块各配一枚手拧螺钉，可在环槽内单独滑动、锁紧，触碰橙色指针即止。 状态 已经完成 CAD 设计、导出和数值验证，尚未打印或上机。建议先在空载夹具和替代筒上试装。测量实际旋转对焦段外径，滤镜螺纹标称值不能代替这项测量。
- **English**：This manual follow focus addresses two common needs on compact camera rigs, fine control and repeatable endpoints. Retail mini follow focuses and single-rod supports inspired the use case. The handwheel axis is parallel to the lens. One turn advances the carrier by 90° and turns the 72 mm lens ring about 91.84° in the opposite direction. Prototype status The exported geometry has passed digital checks.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 机械结构 / Mechanical (`mechanical`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥117 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| PETG | 1.75 mm 灰黑橙青白合计含余量 | 240 | g | 0.08 | 19.20 | 国内零售卷料按用量分摊 01至05盘 |
| TPU | 95A 1.75 mm 三个镜圈含余量 | 30 | g | 0.15 | 4.50 | 国内零售卷料按用量分摊 06盘 |
| 深沟球轴承 | 608-2RS 8×22×7 mm | 2 | 只 | 4.50 | 9.00 | 淘宝轴承店 同批次低游隙 |
| 定制D轴 | 不锈钢 Ø8 h6×37 两端M4深8 同侧铣平长28.4轴心至平面3.30 | 1 | 件 | 45.00 | 45.00 | 国内车铣小单估算 按报告轴向基准询价 |
| 行星销 | 淬硬圆柱销 Ø4 h6×18 | 4 | 根 | 0.90 | 3.60 | 淘宝定位销 全长光杆 |
| 隔套 | 内径8.1 外径11.2 厚2.0 mm | 3 | 只 | 1.50 | 4.50 | 国内精密垫片 可叠配 实测配磨 |
| 轴端压片 | 前Ø11.7×1.0 后Ø11×1.5 内孔4.3 mm | 1 | 组 | 2.50 | 2.50 | 五金垫片 只压轴承内圈或轮毂 |
| 轴端螺钉 | M4×8 内六角圆柱头 | 2 | 颗 | 0.35 | 0.70 | 304紧固件散买 |
| 箱体及挡指螺钉 | M3×12 圆柱头内六角 头径≤5.5 高≤3 | 6 | 颗 | 0.25 | 1.50 | 四颗锁内齿圈 两颗锁挡指 |
| 限位手拧螺钉 | M3×10 螺杆 头径≤9 高约5 | 2 | 颗 | 2.50 | 5.00 | 滚花薄头 露出螺杆按头下量 |
| 管夹快锁 | M4×30 手拧螺杆 头径≤10 配M4六角螺母 | 1 | 套 | 3.80 | 3.80 | 淘宝小头滚花螺丝 禁用大星把 |
| 调节轴螺钉 | M4×25 圆柱头内六角 | 1 | 颗 | 0.45 | 0.45 | 调节轮中轴 选光杆段覆盖齿轮孔的半牙型 |
| 摆臂锁螺钉 | M4×25 外六角对边7 mm | 1 | 颗 | 0.40 | 0.40 | 置于橙色lock旋钮六角窝 |
| 摩擦垫圈 | 尼龙或纤维 内径4.3外径10 厚0.6两片及厚1一片 | 1 | 组 | 1.50 | 1.50 | 调节轮下1上0.6 锁钮下0.6 |
| 摆臂阻尼垫 | POM或纤维 Ø27×20.5×1 mm | 1 | 片 | 2.00 | 2.00 | 冲裁环垫 不跨锁孔 |
| 手轮阻尼毡 | 带背胶毛毡 外径46内径30 总厚约1.1 mm | 1 | 片 | 1.50 | 1.50 | 手裁 压缩后适应1 mm间距 |
| 标记环面材 | 白板干擦膜 Ø36内径14 厚≤0.15 mm 加细头可擦笔 | 1 | 组 | 4.50 | 4.50 | 文具店 膜片及笔摊销 |
| 粘接与填色 | 适用PETG的双组分结构胶和黑色填漆 | 1 | 份 | 4.00 | 4.00 | 小包装按用量分摊 仅固定面点涂 |
| 调隙片 | 0.02至0.10 mm 校轴承同心及轴向间隙 | 1 | 组 | 3.00 | 3.00 | 国内五金薄垫片按实际选配 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 71 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`docs/assembly/Assembly_Plates.pdf`](docs/assembly/Assembly_Plates.pdf) — 6 页 300 ppi 无损分步装配图册（H0–H5 全线维持 HOLD / 待实物试制）
- [`docs/assembly/ASSEMBLY_GUIDE.md`](docs/assembly/ASSEMBLY_GUIDE.md) — 中文试制与分步装配指南
- [`docs/assembly/Overview.jpg`](docs/assembly/Overview.jpg) — 6+3 九图总览（3024×1896）
- [`docs/assembly/BOM_P2.csv`](docs/assembly/BOM_P2.csv) — 19 项复核散买 BOM（估算 ¥116.65，含三只镜圈选项说明）
- [`docs/assembly/QC_RECORD.csv`](docs/assembly/QC_RECORD.csv) — H0–H5 九项停检记录表（全部保留 HOLD，未实物打样/未上镜头实测）
- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/plates/01_body.3mf`](hardware/3d-models/plates/01_body.3mf)
- [`hardware/3d-models/plates/02_grip.3mf`](hardware/3d-models/plates/02_grip.3mf)
- [`hardware/3d-models/machining/input_shaft.step`](hardware/3d-models/machining/input_shaft.step)
- [`hardware/3d-models/parts/arm.step`](hardware/3d-models/parts/arm.step)
- [`hardware/3d-models/parts/bezel.step`](hardware/3d-models/parts/bezel.step)

## 协议与第三方署名 / License & Attribution

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。

- **第三方 3D 配景署名**：`docs/scenes/scene_03_maker_bench_kit.png` 工作台场景中的卡尺模型 `instrument_caliper_a01` 源自 [NVIDIA SimReady Assets](https://huggingface.co/datasets/nvidia/simready-assets)（经 [codepawl/simready-glb](https://huggingface.co/datasets/codepawl/simready-glb) 提供），遵循 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 许可使用并保留署名。
- **字体许可**：工程图册使用的 Liberation Sans Bold 字体许可见 [`docs/assembly/FONT_LICENSE.txt`](docs/assembly/FONT_LICENSE.txt)。
- **诚实停检门禁（H0–H5 HOLD）**：当前全部几何与图册已通过数字校验，但 H0–H5 均处于 HOLD / 待实物台架验证状态（未实物打样、未切片打印、未上镜头实测负载与耐久）。
