# #83 AI 人脸追踪双轴桌面云台摄像头座（TrackCam AI） / TrackCam AI: 2-Axis Pan-Tilt AI Auto-Tracking Desk Webcam Gimbal

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![TrackCam AI: 2-Axis Pan-Tilt AI Auto-Tracking Desk Webcam Gimbal](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/trackcam_ai__3d_top.png" alt="PCB 3D PCBA 正面渲染（54×54mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（54×54mm · 4层）</sub> | <img src="hardware/pcb/renders_3d/trackcam_ai__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（54×54mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（54×54mm · 4层）</sub> |
| <img src="docs/images/pcb_bottom.png" alt="PCB 2D 背面图（Pcb Bottom）" width="420" /><br/><code>2D 背面</code> <sub>PCB 2D 背面图（Pcb Bottom）</sub> | <img src="docs/images/pcb_top.png" alt="PCB 2D 正面 / 布局图（Pcb Top）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Top）</sub> |
| <img src="hardware/pcb/kicad/fab/pcb_bottom.svg" alt="PCB 2D 背面图（Pcb Bottom）" width="420" /><br/><code>2D 背面</code> <sub>PCB 2D 背面图（Pcb Bottom）</sub> | <img src="hardware/pcb/kicad/fab/pcb_top.svg" alt="PCB 2D 正面 / 布局图（Pcb Top）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Top）</sub> |


### 组装与结构图解

![多视角与结构工程表（Sheet）](docs/images/sheet.png)

*多视角与结构工程表（Sheet）*


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="docs/images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：在视频会议、在线授课与硬件直播中，讲解者需要在正脸、白板和桌面俯拍之间流畅切换，并在离席时获得肉眼可见的物理隐私保护。本项目借鉴 Amazon 热销 AI 追踪摄像头（OBSBOT Tiny 2 / Insta360 Link 2 等）的品类使用场景与痛点，100% 独立原创 MIT 开源，完整交付 机械结构 + 电子硬件 / 嵌入式固件 / 浏览器 AI 追踪控制台 全栈工程包，整机散买物料预算仅 ¥262.00： 精确对齐 机械结构 的 Ø54 mm 4 层沉金圆板（KiCad 8/9）：严格匹配 MECHANICAL_INTERFACE.json（3×M2.5 @ Ø45 mm PCD、后置 USB-C 外伸 4.0 mm、20.5×20.5 mm 电机下方净空 ≤2.4 mm）。
- **English**：Hz Cinema S-Curve Firmware (firmware/): Portable C++17 trackcam_core library delivering 200 Hz continuous-deadzone PID + zero-acceleration lookahead S-curve motion planning (sub-0.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★★★ (5/5) |
| 估算成本 / Est. Cost | ¥262 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 打印耗材 | PLA 或 PETG 含支撑预留 200 g | 0.2 | kg | 65.00 | 13.00 | 国内常规盘料按消耗估算（结构设计 结构件） |
| 水平步进电机 | 20 方短身 20 长 4 轴伸 14 凸台 15×1.6 (NEMA 8 级) | 1 | 只 | 48.00 | 48.00 | 淘宝微步进散件预算 采购前核轴长与凸台 |
| 俯仰步进减速机 | 同轴双极 Ø12×16 输出 Ø3×6 | 1 | 只 | 42.00 | 42.00 | 1688 微型行星减速步进询样预算 需核尺寸和保持力矩 |
| 轴承 | 608 ZZ 8×22×7 | 1 | 只 | 4.50 | 4.50 | 五金散装 |
| 金属连接套 | 内4 外8 长11.5 轴承位精配 | 1 | 只 | 15.00 | 15.00 | 黄铜或钢套车削单件估算 |
| Pan 挡销 | Ø4×6 磨光圆柱销 | 1 | 支 | 0.50 | 0.50 | 标准件散买 |
| 左侧支点 | Ø3×12 磨光销 | 1 | 支 | 0.60 | 0.60 | 标准件散买 |
| Tilt 挡销和驻停销 | Ø2×12 圆柱销 驻停用带拉柄款 | 2 | 支 | 1.00 | 2.00 | 拉柄在叉臂外部 隐私位机械锁用 |
| 快装磁铁 | N42 镀镍 Ø6×2 | 6 | 片 | 0.65 | 3.90 | 托架两片 两个快装头各两片 |
| 夹脚配重 | 钢棒 Ø4×20 | 2 | 根 | 0.90 | 1.80 | 光轴截料 |
| 相机配重 | 低碳钢 22×3×6 约3.09g | 1 | 块 | 2.00 | 2.00 | 可按镜头实际重量修磨 |
| 三脚架螺母 | 1/4-20 UNC 法兰内牙套 Ø9.5×8 帽Ø14×1.5 | 1 | 只 | 8.00 | 8.00 | 摄影五金尺寸选配或车削 |
| 夹脚铰轴 | M3×50 半牙螺钉配薄锁母 | 1 | 套 | 1.80 | 1.80 | 实装保证锁紧牙长 |
| 摩擦垫 | 内3.2 外7.1 厚0.5 纤维垫 | 2 | 片 | 0.40 | 0.80 | 五金散件 |
| 折叠锁钉 | M2×10 低头自攻 头高不超1.7 | 2 | 只 | 0.25 | 0.50 | 五金散件 |
| 板固定螺钉 | M2.5×4 塑料用成形螺钉 | 3 | 只 | 0.30 | 0.90 | 固定 Ø54 圆板于 3 处 Ø45 PCD 柱 |
| 外置相机绑带 | 10×120 厚度不超1.2 薄粘扣带 | 1 | 条 | 1.50 | 1.50 | 可裁剪 不含用户自有 USB 相机 |
| 绝缘和防滑 | 硅胶防滑片 绝缘膜及安全绳 | 1 | 套 | 5.00 | 5.00 | 贴屏框和绝缘防坠 |
| 粘接耗材 | 塑料金属兼容双组分胶及可移除胶带 | 1 | 份 | 6.00 | 6.00 | 按单台分摊 避免胶液进入轴承 |
| 摄像头模组 | OV2640 带镜头 按24×20参考板包络适配 | 1 | 套 | 28.00 | 28.00 | 淘宝常见模块预算 OV5640 可替代需另核光路 |
| 柔性引线 | 超软四芯线与摄像头软排线及护套 | 1 | 套 | 8.00 | 8.00 | 预留双轴松弛环 经后部线窗引出 |
| 主控圆板 PCB | Ø54×1.6 mm 4层 FR4 哑黑沉金 (含过孔盖油) | 1 | 片 | 10.00 | 10.00 | 嘉立创 4 层样板 5 片起打按单片分摊 详见 hardware/kicad/fab |
| 主控模组 U1 | ESP32-S3-MINI-1-N8 (8MB Flash 原生 USB-CDC) | 1 | 颗 | 14.50 | 14.50 | 立创商城 C2913206 贴于底面 B.Cu 避让水平电机 |
| 静音步进驱动 U2/U3 | TMC2209-LA QFN-28 StealthChop2 双路 | 2 | 颗 | 7.50 | 15.00 | 立创商城 C496574 单线 UART 控流 0.9mm 高度满足电机下净空 |
| USB-C 母座 J1 | 16Pin 贴片外伸 4mm 口宽9.2 高3.4 | 1 | 只 | 2.50 | 2.50 | 立创商城 C165948 对齐后壳 Y=31.0 窗口 |
| 电源管理与电平转换 | SY8089AAAC 3.3V降压 + SY6280AAC 5V 3A限流 + USBLC6 ESD + SN74LVC1T45 | 1 | 套 | 6.80 | 6.80 | 立创商城 C78989/C78992/C7519/C7843 隔离逻辑电源防电机复位 |
| 过流浪涌保护件 | 3A 1206 PTC 自恢复保险丝 + SMBJ5.0A TVS + 2.2uH 3A 电感 | 1 | 套 | 2.40 | 2.40 | 立创商城 C70072/C113367/C167220 符合 5V SELV 输入保护 |
| 前置状态 RGB 环灯 D1-D6 | WS2812B-2020 超薄可寻址灯珠 | 6 | 颗 | 0.35 | 2.10 | 立创商城 C2976072 沿前沿 -Y 弧排布 高度 0.9mm |
| 霍尔归零限位传感器 | A3144/SS41F 开关霍尔元件含触发磁片与 3P 线束 | 2 | 套 | 2.20 | 4.40 | 淘宝散件 接主板 J4/J5 硬件 RC 防抖接口 |
| 板载接插件与按键 | JST-GH 4P×4 + 3P×2 座 + 轻触按键×3 (SW1-SW3) | 1 | 套 | 4.50 | 4.50 | 立创商城 C160390/C160389/C318884 含辅助 5V 舵机口 J6 |
| 阻容与防复位大电容包 | 220uF×2 + 100uF 聚合物电容 + 0.11Ω 0805 采样×4 + 0603 阻容 | 1 | 套 | 6.00 | 6.00 | 立创商城 C16133/C17408 等 详见 jlc_bom.csv |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 71 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 20 个嵌入式固件源码与测试文件
- `software/` — 18 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/assembly.glb`](hardware/3d-models/assembly.glb)
- [`hardware/3d-models/variants/monitor.glb`](hardware/3d-models/variants/monitor.glb)
- [`hardware/3d-models/variants/privacy.glb`](hardware/3d-models/variants/privacy.glb)
- [`hardware/3d-models/parts.3mf`](hardware/3d-models/parts.3mf)
- [`hardware/3d-models/assembly.step`](hardware/3d-models/assembly.step)
- [`hardware/3d-models/parts/01_plinth.step`](hardware/3d-models/parts/01_plinth.step)
- [`hardware/3d-models/parts/02_balance.step`](hardware/3d-models/parts/02_balance.step)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![pcb_bottom.png](docs/images/pcb_bottom.png)
![pcb_bottom.png](docs/images/pcb_bottom.png)
![pcb_top.png](docs/images/pcb_top.png)
![pcb_top.png](docs/images/pcb_top.png)
![sheet.png](docs/images/sheet.png)
![sheet.png](docs/images/sheet.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
