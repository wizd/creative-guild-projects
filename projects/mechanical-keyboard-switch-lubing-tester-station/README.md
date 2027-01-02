# #106 机械键盘九轴试轴与 24 位润轴精密机械工作台（SwitchLab 9） / SwitchLab 9: Mechanical Keyboard 9-Switch Tester, Dual Opener & 24-Slot Lubing Station

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![SwitchLab 9: Mechanical Keyboard 9-Switch Tester, Dual Opener & 24-Slot Lubing Station](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/dies.jpg" alt="3D 模型与成品视图（Dies）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Dies）</sub> | <img src="docs/images/dock.jpg" alt="3D 模型与成品视图（Dock）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Dock）</sub> |
| <img src="docs/images/empty.jpg" alt="3D 模型与成品视图（Empty）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Empty）</sub> |   |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/sheet_2.png" alt="多视角与结构工程表（Sheet 2）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet 2）</sub> | <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 02</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：把同批轴的底壳按拆解顺序放回原位，润好一组就拿到旁边试手感。这个工作台把这两个动作放在一起，减少轴体、弹簧和上盖混放。灵感来自大众机械键盘和维护套件的使用场景，几何、外观、代码和说明独立设计，无第三方标志或专有外观。封面键帽、示例轴、胶圈、销及填色文字用于展示，空台图 展示未装轴时的状态。 只有机械手感测试，无电路、供电或按键扫描。已完成数字量规和几何检查，未实打。个别轴的外壳宽度、卡窗和压肩高度不同。低矮轴、光轴、磁轴和专用灯罩须单独验证。详见 检查数据。
- **English**：mechanical-keyboard-switch-lubing-tester-station · MIT · CAD prototype The bench keeps lower housings in disassembly order while caps and springs go into separate wells. A detachable pad lets you compare nine finished switches without moving the whole batch. Popular keyboard maintenance kits inspired the workflow. All project geometry, code, styling and documentation are original.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 机械结构 / Mechanical (`mechanical`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥59 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| PLA线材 | 1.75 mm 多色合计含校准片及余量 | 320 | g | 0.06 | 19.20 | 淘宝国产常规 PLA 按60元每千克折算 预算用量 |
| PETG线材 | 1.75 mm 机构件及备损 | 50 | g | 0.08 | 3.80 | 淘宝国产韧性 PETG 按76元每千克折算 预算用量 |
| 钕铁硼圆磁铁 | N35 轴向充磁 Φ6×2 mm 镀镍 | 8 | 枚 | 0.40 | 3.20 | 1688或淘宝磁铁小包装折单价 两模块各两对 |
| 圆柱销 | 304 不锈钢光轴 Φ3×56 mm 两端倒钝 | 1 | 根 | 2.50 | 2.50 | 淘宝模型光轴按长度截取 或购买60 mm自行去余量 |
| 旋钮轴螺钉 | ST4×16 mm 十字盘头塑料自攻 头径≤8 高≤3.5 mm | 1 | 枚 | 0.35 | 0.35 | 淘宝紧固件散包折单价 先在同材试孔 |
| 夹爪弹性圈 | 硅胶 O 形圈 内径6.5 mm 线径1 mm 低硬度 | 1 | 枚 | 0.50 | 0.50 | 淘宝密封圈小包折单价 可按轴心调整预紧 |
| 双组分胶 | 慢固化环氧胶 约10 g套装 塑料及金属适用 | 1 | 套 | 6.50 | 6.50 | 淘宝五金小包装 按整套计 先做粘接试片 |
| 试轴用机械轴 | 常规全高 MX 板装 3脚或5脚 建议混合手感 | 9 | 枚 | 1.50 | 13.50 | 淘宝客制化键盘店散轴 可复用用户存量 |
| 键帽 | 标准1u十字孔 DSA或OEM 底边≤18.5 mm | 9 | 枚 | 1.00 | 9.00 | 淘宝无刻散帽 可复用用户存量 |
| 润轴笔 | 可选 柄径≤6 mm 平头或尖头 | 2 | 支 | 2.50 | 5.00 | 淘宝模型工具或美术用品店 |
| 润滑脂罐 | 可选 键盘轴适用小罐 外径≤30 mm | 1 | 罐 | 9.90 | 9.90 | 淘宝润轴耗材小包装 先量罐底外径 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 53 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/calibration/fit_ladder.3mf`](hardware/3d-models/calibration/fit_ladder.3mf)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/plates/01_deck.3mf`](hardware/3d-models/plates/01_deck.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/calibration/fit_ladder.step`](hardware/3d-models/calibration/fit_ladder.step)
- [`hardware/3d-models/parts/box.step`](hardware/3d-models/parts/box.step)

## 预览图集 / Gallery

![sheet.png](docs/images/sheet.png)
![sheet_2.png](docs/images/sheet_2.png)
![sheet.png](docs/images/sheet.png)
![dies.jpg](docs/images/dies.jpg)
![dock.jpg](docs/images/dock.jpg)
![empty.jpg](docs/images/empty.jpg)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
