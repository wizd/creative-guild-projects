# #35 桌面迷你旋风吸尘与焊烟净化器（CycloneBench） / CycloneBench: Desktop Mini Cyclone Dust & Solder Fume Extractor

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![CycloneBench: Desktop Mini Cyclone Dust & Solder Fume Extractor](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/hero.jpg" alt="整机外观主视觉渲染" width="420" /><br/><code>主视图</code> <sub>整机外观主视觉渲染</sub> | <img src="docs/images/service.jpg" alt="局部细节与结构特写（Service）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Service）</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/section.jpg" alt="内部机构与装配配合图（Section）" width="420" /><br/><code>Step 01</code> <sub>内部机构与装配配合图（Section）</sub> | <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 02</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：紧凑型工作台迷你旋风集尘与焊烟净化原型：上置风机与 HEPA/活性炭滤盒，下置旋风集尘杯免拆滤芯即可倾倒碎屑，吸口可延伸至焊接或打磨工位旁，提供完整 24 件水密 STL/STEP 与 A1 分盘 3MF。
- **English**：Compact desktop mini cyclone dust and solder fume extractor prototype separating heavy debris in a quick-empty cyclone cup below a top-mounted blower and HEPA/carbon filter cartridge, delivered with 24 watertight STL/STEP parts and pre-plated 3MF files.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 3D 打印 / 3D Print (`3d-print`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥291 |
| 当前状态 / Status | 完整交付 (CadQuery 桌面迷你旋风除尘与焊烟过滤原型 + 24 件 STL/STEP + 3MF 分盘 + 装配 GLB) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 机架及风道耗材 | 1.75 mm PETG 深色与雾白合计预留量 | 2 | kg | 48.00 | 96.00 | 国内打印耗材零售估算 可统一用一个颜色 |
| 杯体耗材 | 1.75 mm 本色透明 PETG 分装 | 0.1 | kg | 65.00 | 6.50 | 按用量估算 FDM 通常半透明 |
| 操作件耗材 | 1.75 mm 橙色 PETG 分装 | 0.15 | kg | 60.00 | 9.00 | 按用量估算 可改用机架余料 |
| 排风扇 | 120×120×25 mm 12 V 四线 PWM 105孔距 额定≤0.6 A 优先高静压低噪型号 | 1 | 只 | 49.00 | 49.00 | 淘宝散买估算 索取风压曲线及启动电流资料 |
| 小型 HEPA 滤片 | 含框120×120×15 mm 成品 周边有密封平面 | 1 | 片 | 22.00 | 22.00 | 国内净化器耗材店估算 核对压降和检测资料 |
| 活性炭海绵 | 120×120×10 mm 开孔型 | 1 | 片 | 4.50 | 4.50 | 国内焊台耗材店估算 也可从大张裁出 |
| 调速模块 | 12 V 风扇专用四线约25 kHz PWM 开漏输出 旋钮轴套M7 板体不大于28×26×22 mm | 1 | 套 | 16.00 | 16.00 | 淘宝电子模块估算 含轴配套旋钮Ø23及固定螺母 |
| 直流座 | 5.5×2.1 mm 面板式M12 带螺母 额定≥2 A 适配3 mm板 | 1 | 只 | 2.50 | 2.50 | 国内电子元件零售估算 复测实际开孔 |
| 电源 | 合规隔离式12 V 2 A 稳压适配器 5.5×2.1中心正 | 1 | 只 | 26.00 | 26.00 | 国内电源零售估算 不在机内接市电 |
| 线束 | 四针风机延长线约0.5 m及22 AWG低压引线 热缩管 扎线座 Ø8孔护线圈 | 1 | 套 | 9.00 | 9.00 | 国内电子散件估算 穿线后压端子 |
| 保险组件 | 直流串联保险座与1 A慢断保险丝 按实际风机启动电流复核 | 1 | 套 | 3.50 | 3.50 | 国内电子散件估算 |
| 支承自攻螺钉 | ST4×16 塑料用盘头 头径≤8.5 高≤3.6 mm | 10 | 颗 | 0.25 | 2.50 | 五金零售估算 底部6颗和顶部4颗 |
| 风扇固定螺钉 | M4×35 内六角圆柱头 | 4 | 颗 | 0.65 | 2.60 | 五金零售估算 穿过护栅和风扇 |
| 风扇热熔螺母 | M4 外径5.7 长5 mm 对应预孔5.6 mm | 4 | 颗 | 0.55 | 2.20 | 国内铜嵌件估算 按供方底孔要求试压 |
| 抽屉手拧螺钉 | M3×10 头径9.5 mm | 2 | 颗 | 1.60 | 3.20 | 五金零售估算 |
| 抽屉热熔螺母 | M3 外径4.6 长5 mm 对应预孔4.5 mm | 2 | 颗 | 0.40 | 0.80 | 国内铜嵌件估算 |
| 管节收紧带 | 3.6×200 mm 可调尼龙扎带 含备件 | 10 | 根 | 0.20 | 2.00 | 国内五金估算 用7备3 |
| 密封材料 | 低摩擦面闭孔泡棉片 0.8及1.5及2 mm各约150方 另配薄硅胶带 | 1 | 套 | 13.00 | 13.00 | 国内密封耗材估算 自裁四圈及补缝 |
| 结构胶 | PETG适用双组分胶及柔性密封胶 小包装 | 1 | 套 | 19.00 | 19.00 | 国内五金估算 先做粘接试片 |
| 防滑垫 | 自粘硅胶脚 直径12 高2 mm | 4 | 个 | 0.45 | 1.80 | 国内五金估算 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 70 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 4 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/plates/A1_01.3mf`](hardware/3d-models/plates/A1_01.3mf)
- [`hardware/3d-models/plates/A1_02.3mf`](hardware/3d-models/plates/A1_02.3mf)
- [`hardware/3d-models/plates/A1_03.3mf`](hardware/3d-models/plates/A1_03.3mf)
- [`hardware/3d-models/plates/A1_04.3mf`](hardware/3d-models/plates/A1_04.3mf)
- [`hardware/3d-models/plates/A1_05.3mf`](hardware/3d-models/plates/A1_05.3mf)
- [`hardware/3d-models/plates/A1_06.3mf`](hardware/3d-models/plates/A1_06.3mf)
- [`hardware/3d-models/plates/A1_07.3mf`](hardware/3d-models/plates/A1_07.3mf)
- [`hardware/3d-models/plates/A1_08.3mf`](hardware/3d-models/plates/A1_08.3mf)
- [`hardware/3d-models/plates/A1_09.3mf`](hardware/3d-models/plates/A1_09.3mf)
- [`hardware/3d-models/plates/A1_10.3mf`](hardware/3d-models/plates/A1_10.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/parts/bell.step`](hardware/3d-models/parts/bell.step)
- [`hardware/3d-models/parts/cheek_left.step`](hardware/3d-models/parts/cheek_left.step)
- [`hardware/3d-models/parts/cheek_right.step`](hardware/3d-models/parts/cheek_right.step)

## 预览图集 / Gallery

![hero.jpg](docs/images/hero.jpg)
![section.jpg](docs/images/section.jpg)
![service.jpg](docs/images/service.jpg)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
