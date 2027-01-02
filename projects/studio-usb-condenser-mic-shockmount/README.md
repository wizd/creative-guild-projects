# #87 桌面 USB 广播级电容麦克风与防震架（QuadMic USB） / QuadMic USB: Studio USB-C Condenser Streaming Microphone with Tap-to-Mute & Shockmount

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![QuadMic USB: Studio USB-C Condenser Streaming Microphone with Tap-to-Mute & Shockmount](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![整机外观主视觉渲染](docs/images/hero.jpg)

*整机外观主视觉渲染*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/quadmic-usb__3d_top.png" alt="PCB 3D PCBA 正面渲染（36×100mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（36×100mm · 4层）</sub> | <img src="hardware/pcb/renders_3d/quadmic-usb__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（36×100mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（36×100mm · 4层）</sub> |
| <img src="hardware/pcb/fabrication/pcb_bottom_preview.svg" alt="PCB 2D 背面图（Pcb Bottom Preview）" width="420" /><br/><code>2D 背面</code> <sub>PCB 2D 背面图（Pcb Bottom Preview）</sub> | <img src="hardware/pcb/fabrication/pcb_top_preview.svg" alt="PCB 2D 正面 / 布局图（Pcb Top Preview）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Top Preview）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/mixer_desktop_live.png" alt="软件与控制台界面（Mixer Desktop Live）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Mixer Desktop Live）</sub> | <img src="docs/images/mixer_desktop_muted.png" alt="软件与控制台界面（Mixer Desktop Muted）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Mixer Desktop Muted）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：直播、播客与远程语音开发中最常见的三大痛点是：敲键盘的桌面共振轰鸣、找不到盲操的静音键、以及突然提高音量时的数字爆麦削波。本项目借鉴桌面广播级 USB 电容麦克风的品类方向与用户痛点，以 100% 独立原创 MIT 开源 交付完整机电软闭环方案： 机械结构与防震架（上游 20261231-1005c69f）：Ø52 × 168 mm 筒身、1,620 孔蜂窝金属色网罩、四区八段橙色硅胶弹力绳悬架、顶部内凹触控静音盘 + 导光环、底端 90 槽滚花阻尼增益旋钮、0.88 kg 钢配重台座（兼容 5/8"-27 与 3/8"-16 悬臂）。
- **English**：Studio USB-C Condenser Streaming Microphone with Tap-to-Mute, Shockmount, 4-Layer PCB, UAC1 Firmware & Browser Vocal DSP Mixer QuadMic USB solves three everyday pain points of desktop streaming and podcast microphones: desk/keyboard vibration rumble, hard-to-reach mute switches, and sudden shout clipping.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥378 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| A+B+C+G 结构耗材 | PETG 深蓝含试片与支撑余量 | 0.32 | kg | 65.00 | 20.80 | 淘宝散料按消耗分摊 自印工时另计 |
| H 托架及细件 | 韧性树脂小批精细件含 I07 I12 I13 I17 | 1 | 批 | 16.00 | 16.00 | 嘉立创三维或本地光固化估价 |
| M12 蜂窝罩 | 外径51.68 高65 壁1.22 精细树脂金属色涂装样件 | 1 | 件 | 38.00 | 38.00 | 嘉立创三维询样预算 量产换金属需重报 |
| M13 防喷棉 | 开孔海绵 约2.3厚 裁成65高筒 | 1 | 片 | 3.50 | 3.50 | 淘宝音频辅料 |
| B02 钢配重 | 低碳钢外径135 厚8 中孔10.4 含倒角防锈 | 1 | 块 | 32.00 | 32.00 | 1688激光切割加车修估价 |
| B01 止滑底垫 | 硅胶厚2 外径124 内径20 背胶 | 1 | 片 | 4.00 | 4.00 | 淘宝硅胶板裁片 |
| B08 台座螺柱 | 3/8-16 BSW 低头配肩螺钉 有效长30.5 | 1 | 件 | 8.00 | 8.00 | 淘宝摄影五金需核头高或车修 |
| B09 法兰螺套 | 外径20 法兰23.4 5/8-27内牙 总长31.6 | 1 | 件 | 26.00 | 26.00 | 1688黄铜车件单样估价 |
| B10 变径套 | 5/8-27外牙转3/8-16 BSW内牙 长24 | 1 | 件 | 9.00 | 9.00 | 淘宝麦架转接件 核长度与牙型 |
| Y04 锁紧旋钮 | M5 有效22至23 滚花头外径约22 | 2 | 件 | 6.50 | 13.00 | 淘宝夹具五金 |
| S03 轴套 | M5 黄铜圆套 外径7 长9 | 2 | 件 | 1.50 | 3.00 | 淘宝嵌件 胶固型 |
| Y02 摩擦垫 | 硅胶外径16.6 孔5.4 厚3.6 | 2 | 片 | 1.20 | 2.40 | 淘宝垫片裁切 |
| S04 护筒及 I16 衬套 | 硅胶薄片0.4及0.2含粘接层 | 1 | 组 | 4.00 | 4.00 | 淘宝薄片裁切 |
| S05 弹力绳 | 橙色硅胶圆绳直径3 取8段 | 1 | m | 6.00 | 6.00 | 淘宝弹性线材 |
| F 装饰条与导眼 | 细树脂环16导眼和铜色贴条及轴盖 | 1 | 组 | 12.00 | 12.00 | 本地自印加淘宝金属贴条 |
| M03 B11 软料 | 阻尼垫和防尘塞 TPU样件 | 1 | 组 | 3.00 | 3.00 | 淘宝线料分摊 |
| M15 导光件 | 扩散透明树脂环 外径45.8 高4 | 1 | 件 | 8.00 | 8.00 | 嘉立创三维透明打印估价 |
| I08 主板支撑 | M2外螺纹铜柱 5高 配2长尾及背母 | 4 | 组 | 0.80 | 3.20 | 淘宝电子五金 实装按板厚配杆 |
| I09 固定螺丝 | M2配套短螺丝及绝缘垫 | 4 | 组 | 0.30 | 1.20 | 淘宝电子五金 |
| I06 四层主控板 PCB | 100x36x1.6mm FR4 4层沉金 JLC04161H-7628 AGND/DGND隔离 | 1 | 片 | 16.00 | 16.00 | 嘉立创4层样板5片起订折合单片约16元 |
| U5 主控模组 | ESP32-S3-WROOM-1-N16R8 16MB Flash/8MB PSRAM 原生USB-OTG | 1 | 颗 | 24.50 | 24.50 | 立创商城 C2913202 |
| U1 低噪前置运放 | OPA1656IDR SOIC-8 2.9nV/rtHz 超低噪双JFET音频运放 | 1 | 颗 | 9.80 | 9.80 | 立创商城 C2682552 |
| U2 24位音频ADC | PCM1808PW TSSOP-14 24-bit 48kHz 99dB SNR I2S ADC | 1 | 颗 | 6.50 | 6.50 | 立创商城 C110443 |
| U8 24位立体声DAC | PCM5102APWR TSSOP-20 112dB SNR 监听回放DAC | 1 | 颗 | 8.50 | 8.50 | 立创商城 C528781 |
| U7 零延迟耳放 | MAX97220AETE+T QFN-16 DirectDrive 无隔直电容立体声耳放 | 1 | 颗 | 7.20 | 7.20 | 立创商城 C2687733 |
| U4 模拟低噪LDO | LP5907MFX-3.3 SOT-23-5 6.5uVrms 模拟专用3.3V稳压 | 1 | 颗 | 2.20 | 2.20 | 立创商城 C80670 |
| U6 数字稳压LDO | AP2112K-3.3TRG1 SOT-23-5 600mA 数字3.3V稳压 | 1 | 颗 | 0.60 | 0.60 | 立创商城 C51118 |
| U9 限流保护开关 | SY6280AAC SOT-23-5 450mA 硬件限流开关 (SELV安全) | 1 | 颗 | 0.90 | 0.90 | 立创商城 C173262 |
| U10 USB ESD保护 | USBLC6-2SC6 SOT-23-6 +/-15kV 低容值USB2.0防静电 | 1 | 颗 | 0.50 | 0.50 | 立创商城 C7519 |
| U11 拍击静音IC | TTP223-BA6 SOT-23-6 电容触摸感应IC 含M16铜箔电极 | 1 | 套 | 2.50 | 2.50 | 立创商城 C80757 及淘宝背胶铜箔 |
| I14 电容拾音头 | 25mm侧向驻极体电容咪芯(标配) 或 双ICS-43434/INMP441 V02 MEMS阵列二选一 | 1 | 套 | 28.00 | 28.00 | 淘宝电声元件(25mm单芯28元;双MEMS子板约22元) |
| D1-D12 环形状态灯 | WS2812B-2020 可寻址RGB贴片灯珠及顶部环形灯板 | 12 | 颗 | 0.45 | 5.40 | 立创商城 C2976072 另含环形灯板分摊 |
| Q1/SW1-2/J1-6 接插件与开关 | AO3401A防浪涌PMOS + 贴片微动×2 + JST-GH 1.25mm线对板座×6 | 1 | 组 | 7.50 | 7.50 | 立创商城 C15127/C318884/C160404-406 |
| R/C/FB 精密阻容包 | 0.1%音频薄膜电阻(2.2k/10k/47k/100k)+5.1k CC电阻+X7R/NP0电容+磁珠共46颗 | 1 | 组 | 6.50 | 6.50 | 立创商城基础库+扩展库散件汇总 |
| I01 USB-C 后面板座 | USB2.0 6P面板母座及JST-GH 1.25mm短屏蔽线束 (对齐M:+7.5 z29) | 1 | 组 | 5.50 | 5.50 | 淘宝面板座 实装复核后壁开孔 |
| I04 3.5mm 监听座 | 3.5mm TRS 立体声面板母座及4P线束 (对齐M:-7.5 z29) | 1 | 组 | 3.50 | 3.50 | 淘宝面板连接器 |
| M06 增益旋转编码器 | EC11 6mm轴带按压阻尼编码器及5P线束 (对齐底部Z21) | 1 | 只 | 5.00 | 5.00 | 淘宝小型阻尼编码器 |
| USB-C 屏蔽数据线 | USB2.0 带编织屏蔽软线 1.5m (5V SELV) | 1 | 条 | 12.00 | 12.00 | 淘宝成品屏蔽数据线 |
| 装配辅料 | 结构胶 硅胶底涂 绝缘麦拉片 热缩管与焊锡辅料 | 1 | 批 | 12.00 | 12.00 | 淘宝材料分摊 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 180 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 22 个嵌入式固件源码与测试文件
- `software/` — 15 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 [固件与 PCB 工程指南](docs/firmware-pcb-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/model.glb`](hardware/3d-models/model.glb)
- [`hardware/3d-models/print/plates/A_base_1.3mf`](hardware/3d-models/print/plates/A_base_1.3mf)
- [`hardware/3d-models/print/plates/B_fork_1.3mf`](hardware/3d-models/print/plates/B_fork_1.3mf)
- [`hardware/3d-models/print/plates/C_suspension_1.3mf`](hardware/3d-models/print/plates/C_suspension_1.3mf)
- [`hardware/pcb/fabrication/quadmic-usb-gerber-jlcpcb.zip`](hardware/pcb/fabrication/quadmic-usb-gerber-jlcpcb.zip)
- [`docs/firmware-pcb-guide.md`](docs/firmware-pcb-guide.md)

## 预览图集 / Gallery

![hero.jpg](docs/images/hero.jpg)
![hero.jpg](docs/images/hero.jpg)
![mixer_desktop_live.png](docs/images/mixer_desktop_live.png)
![mixer_desktop_live.png](docs/images/mixer_desktop_live.png)
![mixer_desktop_muted.png](docs/images/mixer_desktop_muted.png)
![mixer_desktop_muted.png](docs/images/mixer_desktop_muted.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
