# #107 电影镜头 0.8 模数行星齿轮跟焦器（FollowFocus Gear） / FollowFocus Gear: 0.8-Mod Cinema Camera Lens Geared Follow Focus with A/B Hard Stops

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![FollowFocus Gear: 0.8-Mod Cinema Camera Lens Geared Follow Focus with A/B Hard Stops](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![局部细节与结构特写（Controls）](docs/images/controls.jpg)

*局部细节与结构特写（Controls）*


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/exploded.jpg" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="docs/images/assembly.jpg" alt="装配指引图（Assembly）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly）</sub> |
| <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 02</code> <sub>多视角与结构工程表（Sheet）</sub> |   |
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

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/plates/01_body.3mf`](hardware/3d-models/plates/01_body.3mf)
- [`hardware/3d-models/plates/02_grip.3mf`](hardware/3d-models/plates/02_grip.3mf)
- [`hardware/3d-models/machining/input_shaft.step`](hardware/3d-models/machining/input_shaft.step)
- [`hardware/3d-models/parts/arm.step`](hardware/3d-models/parts/arm.step)
- [`hardware/3d-models/parts/bezel.step`](hardware/3d-models/parts/bezel.step)

## 预览图集 / Gallery

![exploded.jpg](docs/images/exploded.jpg)
![exploded.jpg](docs/images/exploded.jpg)
![sheet.png](docs/images/sheet.png)
![sheet.png](docs/images/sheet.png)
![assembly.jpg](docs/images/assembly.jpg)
![controls.jpg](docs/images/controls.jpg)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
