# #105 低矮隐藏走线广播麦克风与摄像头悬臂架（BoomArm Studio） / BoomArm Studio: Low-Profile Articulated Mic & Webcam Desk Boom Arm

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![BoomArm Studio: Low-Profile Articulated Mic & Webcam Desk Boom Arm](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

| | |
|:---:|:---:|
| <img src="docs/images/detail.jpg" alt="局部细节与结构特写（Detail）" width="420" /><br/><code>细节特写</code> <sub>局部细节与结构特写（Detail）</sub> | <img src="docs/images/extended.png" alt="展开与使用形态（Extended）" width="420" /><br/><code>使用态</code> <sub>展开与使用形态（Extended）</sub> |


### 组装与结构图解

| | |
|:---:|:---:|
| <img src="docs/images/exploded.jpg" alt="总装爆炸结构图" width="420" /><br/><code>爆炸图</code> <sub>总装爆炸结构图</sub> | <img src="docs/images/sheet.png" alt="多视角与结构工程表（Sheet）" width="420" /><br/><code>Step 01</code> <sub>多视角与结构工程表（Sheet）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：直播时，显示器下方的空间往往空着，麦克风线却横在键盘上。这个设计把两段臂放在不同高度，让它们可以上下叠合。打开浅色顶盖就能直接放入线身，大插头留在外面。灵感来自沃尔玛及亚马逊上的低位直播支架品类。结构、外观、代码、图片与文档均为独立原创。项目依 MIT 许可发布。 打开 工程报告 和 物料表。用 装配 STEP 查看零件，用 GLB 预览。按 DXF 制作四条 218 × 20 × 5 mm 铝排，标记下边，孔轴离下边 9 mm，去毛刺。
- **English**：This original mechanical design responds to two common streaming-desk problems seen in the Walmart and Amazon product category. A tall arm can obscure the screen, and a loose audio lead catches on the keyboard. Two links fold above one another. Removable lids let you lay the cable into the channel without pushing an XLR plug through a narrow hole. Check the space under the display.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 机械结构 / Mechanical (`mechanical`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥415 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 结构料 | 韧性PA12-CF或同级耐蠕变工程丝材 | 1.1 | kg | 175.00 | 192.50 | 按国内散料折算含余量 受力件需干燥及试片 |
| 卡盖料 | 未填充PETG 浅灰 | 0.06 | kg | 58.00 | 3.48 | 两片加试打 可用余料 |
| 手轮料 | 橙色韧性PETG | 0.09 | kg | 58.00 | 5.22 | 两手轮含余量 |
| 纵向铝条 | 6061-T6 5×20×218 mm 四孔Ø6.3 | 4 | 件 | 10.00 | 40.00 | 铝排店切断简钻估价 见reference/rail_1to1.dxf |
| 深沟球轴承 | 608-2RS 8×22×7 mm | 4 | 只 | 5.00 | 20.00 | 国产标准件 两只每轴 核查静载 |
| 基座轴栓 | 10.9级 M8×1.25 低头内六角 头下57 mm 光杆配8孔 | 1 | 件 | 12.00 | 12.00 | 60改短或车制 头径14高不超过4.4 光杆跨两内圈 |
| 肘部轴栓 | 10.9级 M8×1.25 低头内六角 头下80 mm 光杆配8孔 | 1 | 件 | 9.00 | 9.00 | 标准件筛选或改制 螺纹不得进入轴承 |
| 轴端固定 | M8对边13高6.5螺母加Ø18厚1.5垫片 | 2 | 套 | 1.20 | 2.40 | 配金属螺纹锁固剂 |
| 内圈隔管 | 钢管Ø12 内8.2 长18 mm 端面平行 | 2 | 件 | 4.50 | 9.00 | 按实际轴承和打印件选配 |
| 内圈端垫 | Ø12 内8.2 上1.5下2 mm 各一 | 2 | 组 | 2.00 | 4.00 | 小外径精密调隙垫 |
| 阻尼环 | 纤维摩擦片外40内25厚2 mm | 2 | 片 | 3.00 | 6.00 | 量取压缩后厚度 配内圈下垫 |
| 臂横栓 | M6×55 圆头内六角8.8级 | 8 | 支 | 0.85 | 6.80 | 每端两支 |
| 横栓防松螺母 | M6对边10 高6 mm | 8 | 颗 | 0.35 | 2.80 | 全金属或尼龙锁紧 |
| 横栓平垫 | Ø12 内6.4 厚1.5 mm | 16 | 片 | 0.15 | 2.40 | 每栓两片 |
| 俯仰轴 | M6×60 六角头8.8级加M6普通螺母对边10高5 | 1 | 套 | 1.60 | 1.60 | 头部需可用10 mm扳手止转 |
| 齿盘平垫 | 后Ø14厚1.5及前Ø16厚2 内6.4 | 1 | 组 | 0.80 | 0.80 | 前垫与大旋钮配合 |
| 夹紧丝杆 | M12×1.75 全牙130 mm 端面磨平 | 1 | 支 | 4.50 | 4.50 | 牙条截取 倒棱 |
| 丝杆螺母 | M12对边19厚10 | 3 | 颗 | 0.65 | 1.95 | 下颚嵌入一颗 手轮双螺母锁紧 |
| 承压片 | 钢圆片Ø18厚3 | 1 | 片 | 1.20 | 1.20 | 压杯盲孔底部 |
| 防滑垫 | 2 mm自粘橡胶 上63×60开Ø22.4 下Ø42 | 1 | 组 | 4.00 | 4.00 | 自行裁切 防桌面压痕 |
| 球台固定螺钉 | 1/4-20 UNC×1/2英寸 六角薄头对边11.1 | 1 | 支 | 2.50 | 2.50 | 露出约4.7 mm 以球台孔深为准 |
| 微型球台 | 带侧锁金属球台 1/4-20母转公 底径30高45平台32 | 1 | 个 | 52.00 | 52.00 | 摄影器材散买 核对偏心锁紧力矩及至少2 kg标称负载 |
| 麦架变径头一 | 1/4-20内转3/8-16外 金属 | 1 | 个 | 5.00 | 5.00 | 查设备牙型及孔深 |
| 麦架变径头二 | 1/4-20内转5/8-27外 金属 | 1 | 个 | 8.00 | 8.00 | 麦克风支架专用 避免误选5/8-11 |
| 装配辅料 | 中强度金属螺纹锁固剂与薄型调整片分摊 | 1 | 组 | 6.00 | 6.00 | 仅用于金属固定连接 避开塑料和转动面 |
| 防坠绳 | 带独立桌体锚点钢索及扣具 按实物选额定载荷 | 1 | 套 | 12.00 | 12.00 | 外置安全件 不计入CAD碰撞 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 52 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/plates/01.3mf`](hardware/3d-models/plates/01.3mf)
- [`hardware/3d-models/plates/02.3mf`](hardware/3d-models/plates/02.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/parts/A_end.step`](hardware/3d-models/parts/A_end.step)
- [`hardware/3d-models/parts/A_lid.step`](hardware/3d-models/parts/A_lid.step)

## 预览图集 / Gallery

![exploded.jpg](docs/images/exploded.jpg)
![exploded.jpg](docs/images/exploded.jpg)
![sheet.png](docs/images/sheet.png)
![sheet.png](docs/images/sheet.png)
![detail.jpg](docs/images/detail.jpg)
![extended.png](docs/images/extended.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
