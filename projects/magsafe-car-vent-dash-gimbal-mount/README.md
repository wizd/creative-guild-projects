# #96 锁扣式 MagSafe 车载出风口与中控磁吸支架（MagVent Pro） / MagVent Pro: Locking-Hook MagSafe Car Vent & Dashboard Ball-Joint Phone Mount

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![MagVent Pro: Locking-Hook MagSafe Car Vent & Dashboard Ball-Joint Phone Mount](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/dash.jpg" alt="3D 模型与成品视图（Dash）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Dash）</sub> | <img src="docs/images/detail.jpg" alt="局部细节与结构特写（Detail）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Detail）</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/exploded.jpg" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：针对出风口夹易滑、手机下垂和换车不便三个问题，MagVent Pro 把手机端和车端分开。一个通风磁吸头可以在出风口夹和弧面胶粘座之间更换。灵感来自 Amazon 和 Walmart 的车载配件品类。几何、外观、代码及文档均为独立原创，未使用第三方产品模型、标志或专有造型。 这是供打样的被动磁吸支架。 采用 Ø56 mm 磁环方案，无线充电盘、电源和电路均不在设计中。侧夹可收纳外接线。八件均已通过数字几何校核，尚无实物承载、热浸或道路测试。
- **English**：A single ventilated head transfers between a screw-driven vent clamp and an adhesive dashboard pedestal. The design addresses slipping clips, phone sag and the need to switch between cars. The inspiration came from the Amazon and Walmart car-accessory category. The geometry, styling, code and documentation were created independently, with no third-party product meshes or logos.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 3D 打印 / 3D Print (`3d-print`) |
| 难度 / Difficulty | ★★☆☆☆ (2/5) |
| 估算成本 / Est. Cost | ¥48 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| ASA 耗材 | 1.75 mm 耐候级含支撑及调机余量 | 150 | g | 0.12 | 18.00 | 国内散买估算按 120 元每千克折算；可统一颜色；银色效果仅供参考 |
| 磁吸环组件 | 外径56 内径46 含背胶厚2.20 mm 耐温多极磁环带保护面 | 1 | 套 | 19.80 | 19.80 | 淘宝或1688汽配磁环小批量参考；核对磁极方向与工作温度；勿用无磁引磁片替代 |
| 硅胶阻尼圈 | VMQ 内径14.5 线径3.5 mm 约60 Shore A | 1 | 只 | 1.80 | 1.80 | 密封件店散买估算；按内径和线径复核；非常备尺寸需询价 |
| 托靴螺钉 | 塑料用粗牙自攻 ST3×10 mm 盘头 | 2 | 枚 | 0.25 | 0.50 | 国内紧固件店零散估算；长度按头下计 |
| 后盖螺钉 | 塑料用粗牙自攻 ST3×14 mm 低盘头 头径≤6 头高≤2 mm | 2 | 枚 | 0.35 | 0.70 | 国内紧固件店零散估算；以实测头径及头高为准 |
| 支脚及止挡软垫 | 耐温带胶硅胶片总厚1.5 mm 取约50×30 mm | 1 | 片 | 2.50 | 2.50 | 淘宝硅胶片裁切估算；裁10×10两片及14×4一片 |
| 仪表台胶片 | 车内饰用耐热丙烯酸泡棉双面胶 60×60×1.4 mm | 1 | 片 | 4.50 | 4.50 | 国内汽车胶带店散片估算；按底面裁形；按仪表台材质选胶 |
| 清洁用品 | 与内饰及塑料相容的清洁片 | 2 | 片 | 0.30 | 0.60 | 五金辅料店估算；按胶材厂商工艺使用 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 29 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/parts/01_rotor.step`](hardware/3d-models/parts/01_rotor.step)
- [`hardware/3d-models/parts/02_saddle.step`](hardware/3d-models/parts/02_saddle.step)

## 预览图集 / Gallery

![exploded.jpg](docs/images/exploded.jpg)
![exploded.jpg](docs/images/exploded.jpg)
![sheet.png](docs/images/sheet.png)
![sheet.png](docs/images/sheet.png)
![dash.jpg](docs/images/dash.jpg)
![detail.jpg](docs/images/detail.jpg)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
