# #60 桌面迷你双轴磁力沙画禅意茶几（ZenSand Mini） / ZenSand Mini: Desktop 2-Axis Polar Kinetic Sand Art Table

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![ZenSand Mini: Desktop 2-Axis Polar Kinetic Sand Art Table](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/hero.jpg" alt="整机外观主视觉渲染" width="420" /><br/><code>主视图</code> <sub>整机外观主视觉渲染</sub> | <img src="docs/images/macro.jpg" alt="局部细节与结构特写（Macro）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Macro）</sub> |


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/zensand_mini__3d_top.png" alt="PCB 3D PCBA 正面渲染（85×55mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（85×55mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/zensand_mini__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（85×55mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（85×55mm · 2层）</sub> |
| <img src="hardware/pcb/fab/pcb_preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Preview）</sub> |   |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/contact.jpg" alt="工程质检与多视图总览（Contact）" width="420" /><br/><code>Step 01</code> <sub>工程质检与多视图总览（Contact）</sub> | <img src="docs/images/mechanism.jpg" alt="内部机构与装配配合图（Mechanism）" width="420" /><br/><code>Step 02</code> <sub>内部机构与装配配合图（Mechanism）</sub> |
| <img src="docs/images/qa_sheet.png" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 03</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |   |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="docs/images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：ZenSand Mini 桌面迷你双轴极坐标磁力沙画禅意茶几：17 件可 3D 打印水密壳体与齿轮导轨，配 85 × 55 mm ESP32 + 静音步进驱动 KiCad 主板、极坐标运动学固件、12 款数学图案库及浏览器 `.thr` 轨迹预览与播放控制台。
- **English**：ZenSand Mini desktop 2-axis polar kinetic sand art table uniting 17 watertight 3D-printed mechanical parts, an 85 × 55 mm ESP32 + quiet stepper driver KiCad PCB, polar motion firmware, 12 mathematical `.thr` patterns, and a live web trajectory controller.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★★★ (5/5) |
| 估算成本 / Est. Cost | ¥293 |
| 当前状态 / Status | 完整交付 (Blender 17件极坐标沙画机构 + ESP32/TMC2209 KiCad 双层控制板 + 运动控制固件 + 12款图案生成器与 Web 控制台) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 哑白外壳材料 | P02/P04/P05/P06/P17 PETG 象牙白 (Phase 1 打印件) | 0.55 | kg | 62.00 | 34.10 | 淘宝 1kg 装按用量分摊(含试片) |
| 竹纹桶身材料 | P03 暖棕 PETG 竹纹饰面基材 (Phase 1 打印件) | 0.18 | kg | 65.00 | 11.70 | 淘宝 耗材分摊 |
| 运动件与支座材料 | P07-P16 PETG 深青与橙色 高填充齿轮与导轨 | 0.23 | kg | 65.00 | 14.95 | 淘宝 耗材分摊 |
| 防滑底环 | P01 TPU 95A 黑色隔振环 | 0.02 | kg | 98.00 | 1.96 | 淘宝 散装耗材分摊 |
| 表面装饰套材 | 竹纹转印膜 800×45mm + 香槟金细线贴 + 字标膜(可选) | 1 | 套 | 9.50 | 9.50 | 淘宝 模型装饰耗材 |
| 步进电机 | 28BYJ-48 5V 五线 35mm 安装孔距 双扁轴 | 2 | 台 | 6.50 | 13.00 | 淘宝 采购前核对偏心轴与耳片尺寸 |
| 中心轴承 | 608ZZ 8×22×7mm 深沟球轴承 | 1 | 个 | 3.50 | 3.50 | 淘宝 普通级 |
| 空心轴 | 外径8 内径5 长14mm 精密黄铜管(端面去毛刺) | 1 | 段 | 5.00 | 5.00 | 淘宝 短切件 |
| 内圈隔套 | 内径8.2 外径12.1 厚1mm 非磁垫片 | 1 | 个 | 1.50 | 1.50 | 淘宝 五金垫片 |
| 微型导电滑环 | 8路短体 外径≤12.5mm 本体长≤14mm 每路≥0.5A | 1 | 个 | 68.00 | 68.00 | 国内滑环厂短体定制预算 采购前核对尺寸图 |
| 驱动磁铁 | N52 镀镍圆片 Ø12×5mm 轴向充磁 | 1 | 枚 | 3.20 | 3.20 | 淘宝 钕铁硼强磁 |
| 钢球 | GCr15 抛光轴承钢球 Ø10mm | 1 | 颗 | 1.00 | 1.00 | 淘宝 轴承钢球 |
| θ 归零磁铁 | Ø4×2mm 轴向充磁钕铁硼 | 1 | 枚 | 0.50 | 0.50 | 淘宝 θ 零位标记 |
| ρ 归零磁铁 | Ø2.5×1.5mm 轴向充磁钕铁硼 | 1 | 枚 | 0.60 | 0.60 | 淘宝 ρ 零位标记 |
| 单极霍尔传感器 | SS49E/A3144/OH49E 或 SOT-23 单极开关霍尔(含细引线) | 2 | 套 | 1.80 | 3.60 | 嘉立创商城/淘宝 3.3V 低电平有效 |
| 定制控制 PCB | ZenSand Mini Rev 1.0 85×55×1.6mm 双层 FR4 沉金/喷锡 | 1 | 块 | 5.00 | 5.00 | 嘉立创 5片起打(20元/5片 折合单片5元含均摊) |
| 主控模组 | ESP32-C3-MINI-1-N4 4MB Flash (Wi-Fi/BLE/USB-JTAG) | 1 | 片 | 11.50 | 11.50 | 嘉立创商城 C2838502 |
| 双路步进驱动 IC | ULN2003A SOIC-16 达林顿阵列 (U3/U4) | 2 | 片 | 0.90 | 1.80 | 嘉立创商城 C136267 |
| 稳压与电源保护 | AMS1117-3.3 + 2.5A 1206 PTC + SMBJ5.0A TVS + USBLC6-2SC6 | 1 | 套 | 3.60 | 3.60 | 嘉立创商城 C6186/C369159/C88246/C7519 |
| 暖白调光功率管 | AO3400A SOT-23 N-MOSFET + SS34 续流肖特基 | 1 | 套 | 0.85 | 0.85 | 嘉立创商城 C20917/C8678 |
| 板载接口与按键 | 16P USB-C 母座 + 卧式 JST-PH 2P/3P/4P/5P + 轻触开关×2 | 1 | 套 | 4.80 | 4.80 | 嘉立创商城 高度全部≤4.5mm满足Z≤19mm限高 |
| 贴片阻容与指示灯 | 0603/0805 电阻电容包(含双5.1k CC下拉) + 100uF 钽电容 + LED×2 | 1 | 套 | 3.20 | 3.20 | 嘉立创商城 基础库散买估算 |
| 静音升级预留件(可选) | TMC2209-LA QFN-28 ×2 + 0.11Ω 1206采样电阻×4(默认DNP) | 0 | 套 | 28.00 | 0.00 | 嘉立创商城 C5160319/C25151 选配升级不计入标准总价 |
| 后置 USB-C 延长座 | 5V 面板母座带4芯线 壳体≤10.6×17.8×4.3mm(装于P07) | 1 | 件 | 4.50 | 4.50 | 淘宝 对接板载 J2 卧式接口 |
| 电源适配器与线缆 | 合规 5V 3A USB-C 电源适配器 + 编织供电线 | 1 | 套 | 24.00 | 24.00 | 淘宝 须核对 5V/2A 以上稳定输出 |
| 暖白 COB 灯带 | 5V 2700-3000K 窄版 COB 宽≤6mm 厚≤1.5mm ≤6W/m | 0.67 | m | 22.00 | 14.74 | 淘宝 实测裁切约 670mm |
| 硅胶柔光条 | 乳白硅胶薄条 6×1.3mm | 0.67 | m | 5.00 | 3.35 | 淘宝 嵌入式灯槽柔光 |
| 防尘透明盖 | 浇铸透明亚克力 PMMA Ø218×3mm 抛光边 | 1 | 片 | 22.00 | 22.00 | 淘宝 来图激光切割散件 |
| 石英细沙 | 清洗干燥低尘圆粒石英沙 0.15-0.30mm (约100g) | 1 | 袋 | 5.50 | 5.50 | 淘宝 首次铺沙 40-55g |
| 紧固件套装 | M2.5×6 盘头×4 + M3×10 低头×2 + M3×8 薄头配薄螺母×2 | 1 | 套 | 2.20 | 2.20 | 淘宝 控制板与双电机固定 |
| 线束与装配辅材 | JST-PH 硅胶线束 + 热缩管 + 环氧胶 + 可移胶点 + 干膜润滑 | 1 | 套 | 14.00 | 14.00 | 淘宝/嘉立创商城 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 65 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 26 个嵌入式固件源码与测试文件
- `software/` — 27 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 5 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/model.glb`](hardware/3d-models/model.glb)
- [`hardware/3d-models/model.3mf`](hardware/3d-models/model.3mf)
- [`hardware/3d-models/templates/base.pdf`](hardware/3d-models/templates/base.pdf)
- [`hardware/3d-models/templates/rotor.pdf`](hardware/3d-models/templates/rotor.pdf)
- [`hardware/3d-models/stl/P01_Isolation_shoe.stl`](hardware/3d-models/stl/P01_Isolation_shoe.stl)
- [`hardware/3d-models/stl/P02_Saucer.stl`](hardware/3d-models/stl/P02_Saucer.stl)
- [`hardware/3d-models/stl/P03_Bamboo_barrel.stl`](hardware/3d-models/stl/P03_Bamboo_barrel.stl)
- [`hardware/3d-models/stl/P04_Light_well.stl`](hardware/3d-models/stl/P04_Light_well.stl)
- [`hardware/3d-models/stl/P05_Sand_pan_205.stl`](hardware/3d-models/stl/P05_Sand_pan_205.stl)
- [`hardware/3d-models/stl/P06_Lift_bezel.stl`](hardware/3d-models/stl/P06_Lift_bezel.stl)
- [`hardware/3d-models/stl/P07_IO_block.stl`](hardware/3d-models/stl/P07_IO_block.stl)
- [`hardware/3d-models/stl/P08_Bearing_tower.stl`](hardware/3d-models/stl/P08_Bearing_tower.stl)
- [`hardware/3d-models/stl/P09_Theta_sensor_mount.stl`](hardware/3d-models/stl/P09_Theta_sensor_mount.stl)
- [`hardware/3d-models/stl/P10_Theta_bridge.stl`](hardware/3d-models/stl/P10_Theta_bridge.stl)
- [`hardware/3d-models/stl/P11_Theta_pinion_20.stl`](hardware/3d-models/stl/P11_Theta_pinion_20.stl)
- [`hardware/3d-models/stl/P12_Theta_wheel_172.stl`](hardware/3d-models/stl/P12_Theta_wheel_172.stl)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![contact.jpg](docs/images/contact.jpg)
![hero.jpg](docs/images/hero.jpg)
![macro.jpg](docs/images/macro.jpg)
![mechanism.jpg](docs/images/mechanism.jpg)
![qa_sheet.png](docs/images/qa_sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
