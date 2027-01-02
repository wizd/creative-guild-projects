# #101 15° 声学避震桌面监听音箱支架对（AcoustiTilt Pair） / AcoustiTilt Pair: 15-Degree Acoustic Isolation Desktop Studio Monitor Speaker Stands

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![AcoustiTilt Pair: 15-Degree Acoustic Isolation Desktop Studio Monitor Speaker Stands](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/hero.jpg" alt="整机外观主视觉渲染" width="420" /><br/><code>主视图</code> <sub>整机外观主视觉渲染</sub> | <img src="docs/images/listening.jpg" alt="展开与使用形态（Listening）" width="420" /><br/><code>使用态</code> <sub>展开与使用形态（Listening）</sub> |
| <img src="docs/images/return.jpg" alt="3D 模型与成品视图（Return）" width="420" /><br/><code>3D 渲染</code> <sub>3D 模型与成品视图（Return）</sub> |   |


### 组装与结构图解

![工程质检与多视图总览（Qa Sheet）](docs/images/qa_sheet.jpg)

*工程质检与多视图总览（Qa Sheet）*
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：桌面近场监听常遇到三个问题：高音单元偏低、箱体振动传入桌板、声卡占去摆位空间。AcoustiTilt 用一条连续 C 形截面把音箱前侧抬起，让下方仍能收纳设备。两道橙色蜂窝把接触区放在左右两侧，中间七道通孔借用了声波轮廓。前缘挡唇限定位置，靠背止挡承接向后滑动的箱体，后弯内留两道理线槽。上下使用同一种垫片，坏一片只补打一片。 先量箱底。 3″–5″ 是目标单元口径。建议从宽 100–115 mm、深 100–118 mm 的平底紧凑箱体开始。许多 5″ 监听箱底深会超过两挡间距。把 A4 纸样 按 100% 实际大小打印，校准 100 mm 标尺后，描出箱底与原装脚垫。确保两排蜂窝同时受力，前后不骑挡唇，重心投影在支承范围内且留有余量。
- **English**：Low tweeters, vibration through a desk and limited space for an audio interface inspired this pair. One continuous C-shaped return supports the tilted deck. Twin replaceable TPU pads separate the cabinet from the frame, with another pair under the base. Seven slots trace a waveform between the upper pads.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 3D 打印 / 3D Print (`3d-print`) |
| 难度 / Difficulty | ★★☆☆☆ (2/5) |
| 估算成本 / Est. Cost | ¥57 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 框架耗材 PETG | 1.75 mm 暖白哑光 两只框架 5壁 45%填充估用量 | 0.680 | kg | 58.00 | 39.44 | 国内零售按1 kg卷58元估算 含约6%余量 以实际切片为准 |
| 垫片耗材 TPU | 1.75 mm 95A 橙色 八片实体壁蜂窝 | 0.090 | kg | 118.00 | 10.62 | 国内零售按500 g卷59元折算 含约15%余量 |
| 薄型转移胶膜 | 约0.10 mm A4单张 适配PETG与TPU 先试粘 | 1 | sheet | 6.90 | 6.90 | 国内散买估价 用于八个嵌槽 防止垫片脱落 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 22 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/model.glb`](hardware/3d-models/model.glb)
- [`hardware/3d-models/print/01_PETG_2x.3mf`](hardware/3d-models/print/01_PETG_2x.3mf)
- [`hardware/3d-models/print/02_TPU_8x.3mf`](hardware/3d-models/print/02_TPU_8x.3mf)

## 预览图集 / Gallery

![hero.jpg](docs/images/hero.jpg)
![hero.jpg](docs/images/hero.jpg)
![qa_sheet.jpg](docs/images/qa_sheet.jpg)
![qa_sheet.jpg](docs/images/qa_sheet.jpg)
![listening.jpg](docs/images/listening.jpg)
![return.jpg](docs/images/return.jpg)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
