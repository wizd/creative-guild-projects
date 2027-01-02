# #19 执行力小达人 ZXDR-V1 智能陪伴终端硬件规格 / ZXDR-V1 Smart Study & AI Companion Hardware Architecture

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ✅ **嘉立创 EDA Pro 原生 0-ERC / 0-DRC 可打板工程（`fab_ready: true`）**

| | |
|:---:|:---:|
| <img src="hardware/pcb/revD_lceda/PCB1_RevD__3d_top.png" alt="PCB1 四层主板 3D PCBA 正面渲染（Rev D · 96×64mm · 0-DRC）" width="420" /><br/><code>3D 正面</code> <sub>PCB1 四层主板 3D PCBA 正面渲染（Rev D · 96×64mm · 0-DRC）</sub> | <img src="hardware/pcb/revD_lceda/PCB1_RevD__3d_bottom.png" alt="PCB1 四层主板 3D PCBA 背面渲染（Rev D · 底面 5 件 · U6 锁定）" width="420" /><br/><code>3D 背面</code> <sub>PCB1 四层主板 3D PCBA 背面渲染（Rev D · 底面 5 件 · U6 锁定）</sub> |
| <img src="hardware/pcb/revD_lceda/PCB2_3D_top.png" alt="PCB2 USB-C 子板 3D 正面渲染（Rev D · 4 层）" width="420" /><br/><code>3D 正面</code> <sub>PCB2 USB-C 子板 3D 正面渲染（Rev D · 4 层）</sub> | <img src="hardware/pcb/revD_lceda/PCB2_3D_bottom.png" alt="PCB2 USB-C 子板 3D 背面渲染（Rev D · 4 层）" width="420" /><br/><code>3D 背面</code> <sub>PCB2 USB-C 子板 3D 背面渲染（Rev D · 4 层）</sub> |
| <img src="hardware/pcb/revD_lceda/PCB3_3D_top.png" alt="PCB3 侧键静音子板 3D 正面渲染（Rev D · 2 层）" width="420" /><br/><code>3D 正面</code> <sub>PCB3 侧键静音子板 3D 正面渲染（Rev D · 2 层）</sub> | <img src="hardware/pcb/revD_lceda/PCB3_3D_bottom.png" alt="PCB3 侧键静音子板 3D 背面渲染（Rev D · 2 层）" width="420" /><br/><code>3D 背面</code> <sub>PCB3 侧键静音子板 3D 背面渲染（Rev D · 2 层）</sub> |
| <img src="hardware/pcb/revD_lceda/PCB1_top.jpg" alt="PCB1 四层主板正面铜层与丝印（96×64mm · 0-DRC）" width="420" /><br/><code>2D 正面</code> <sub>PCB1 四层主板正面铜层与丝印（96×64mm · 0-DRC）</sub> | <img src="hardware/pcb/revD_lceda/PCB1_bottom.jpg" alt="PCB1 四层主板背面铜层与丝印（底面 5 件 · U6 锁定）" width="420" /><br/><code>2D 背面</code> <sub>PCB1 四层主板背面铜层与丝印（底面 5 件 · U6 锁定）</sub> |
| <img src="hardware/pcb/revD_lceda/PCB2_top.jpg" alt="PCB2 USB-C 子板正面铜层（18×20mm · 4L · 0-DRC）" width="420" /><br/><code>2D 正面</code> <sub>PCB2 USB-C 子板正面铜层（18×20mm · 4L · 0-DRC）</sub> | <img src="hardware/pcb/revD_lceda/PCB2_bottom.jpg" alt="PCB2 USB-C 子板背面铜层（18×20mm · 4L）" width="420" /><br/><code>2D 背面</code> <sub>PCB2 USB-C 子板背面铜层（18×20mm · 4L）</sub> |
| <img src="hardware/pcb/revD_lceda/PCB3_top.jpg" alt="PCB3 侧键子板正面铜层（38×76.6mm · 2L · 0-DRC）" width="420" /><br/><code>2D 正面</code> <sub>PCB3 侧键子板正面铜层（38×76.6mm · 2L · 0-DRC）</sub> | <img src="hardware/pcb/revD_lceda/PCB3_bottom.jpg" alt="PCB3 侧键子板背面铜层（KEY_VOL_DN 绕行 Z52 净距 1.146 mm）" width="420" /><br/><code>2D 背面</code> <sub>PCB3 侧键子板背面铜层（KEY_VOL_DN 绕行 Z52 净距 1.146 mm）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：面向儿童与专注力训练的 7 英寸 ESP32-S3 桌面 AI 陪伴终端开源硬件基线（Rev D），含立创料号纠偏后的完整供应链 BOM、三板 PCB 布局审计与软硬接口契约。
- **English**：Rev D open hardware architecture for a 7-inch ESP32-S3 desktop focus & AI voice companion, featuring verified LCSC supply-chain BOM, 3-board PCB layout specs, and interface contracts.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 跨界组合 / Hybrid (`hybrid`) |
| 难度 / Difficulty | ★★★★★ (5/5) |
| 估算成本 / Est. Cost | ¥176 (100 套试产 BOM) |
| 当前状态 / Status | 硬件规格 Rev D (完整供应链 BOM + 三板 PCB 规范 + 接口契约) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| category | designator | part_name | spec | package | lcsc_or_supplier | qty | unit_price_cny_100 | subtotal_cny_100 | unit_price_cny_1k | notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 主控模组 | U1 | ESP32-S3-WROOM-1-N16R8 | 双核240MHz 16MB Flash 8MB Octal PSRAM Wi-Fi+BLE5 | SMD-41P | C2913202 (立创商城) | 1 | 22.50 | 22.50 | 19.80 | 核心主控，支持LVGL+ESP-SR+OTA |
| 显示与触控 | LCD1 | 7.0英寸IPS电容触摸屏模组 | 1024x600 RGB565 ST7262+GT911 40P FPC | Module 165x100mm | 深圳启明/微雪/华强北标品 | 1 | 68.00 | 68.00 | 56.00 | 护眼广视角IPS，40P RGB+6P I2C触摸（量产前须锁定具体屏型号与背光规格） |
| 音频播放Codec | U2 | ES8311 | 低功耗单声道音频编解码器 I2S/I2C | QFN-20-EP 3x3mm | C962342 (立创商城·已纠偏原C2858847) | 1 | 4.80 | 4.80 | 3.90 | 配合ESP32-S3官方驱动成熟稳定 |
| 音频拾音ADC | U3 | ES7210 | 4通道高性能音频ADC支持硬件AEC回采 | QFN-32-EP 4x4mm | C365743 (立创商城·已纠偏原C2858846) | 1 | 5.60 | 5.60 | 4.60 | 接2路硅麦+1路功放AEC参考信号 |
| 音频功放 | U4 | NS4150B | 3W单声道D类音频功放 防破音低EMI | MSOP-8 | C189961 (立创商城·已纠偏原C384773为电容) | 1 | 0.65 | 0.65 | 0.45 | 使能端接TCA9555 PA_EN |
| 腔体扬声器 | SPK1 | 4028 4Ω 3W全频带腔体喇叭 | 带PH2.0端子线 120mm | 40x28x14mm | 深圳电声供应链 | 1 | 6.50 | 6.50 | 4.80 | 童声清晰柔和，带密封声腔 |
| MEMS麦克风 | MK1/MK2 | 模拟/驻极体高信噪比硅麦 | SNR>=62dB -38dB 全向拾音 | SMD 3.76x2.95mm | 外置模拟麦模组 (原C2895515立创无匹配) | 2 | 1.80 | 3.60 | 1.30 | 双麦降噪+AEC支持3米儿童远场语音 |
| IO扩展芯片 | U5 | TCA9555PWR | 16位I2C GPIO扩展 带中断输出 地址0x20 | TSSOP-24 | C465732 (立创商城·已纠偏原C129584) | 1 | 1.90 | 1.90 | 1.40 | 管理按键/静音检测/复位/功放使能 |
| 环境光传感器 | U6 | BH1750FVI-TR | 16位数字I2C环境光传感器 地址0x23 | WSOF-6I | C78960 (立创商城) | 1 | 2.60 | 2.60 | 2.00 | 自动护眼调光与夜间睡眠模式切换（需配前壳采光柱或独立前向小板） |
| 硬件RTC芯片 | U7 | PCF8563T | 超低功耗I2C实时时钟 地址0x51 | SOIC-8 | C7440 (立创商城) | 1 | 1.35 | 1.35 | 0.95 | 断电断网维持准确时间与闹钟 |
| RTC电池座 | BT1 | CR1220贴片纽扣电池座+电池 | 3V 40mAh | SMD-CR1220 | C48601334 (立创商城·已纠偏原C70377为CR2032座) | 1 | 1.50 | 1.50 | 1.10 | 纽扣电池走时保持>3年（CR1220电池本体另配） |
| 底部夜灯珠 | D1-D12 | WS2812C-2020-V1 | 内置驱动可编程RGB/暖白LED灯珠 | 2020 SMD | C2976072 (立创商城·外置灯环) | 12 | 0.22 | 2.64 | 0.16 | 12颗环形均匀照明 2700K暖光+情绪光效 |
| 电源降压IC | U8 | SY8089AAAC | 5V转3.3V 2A 高效率同步Buck | SOT-23-5 | C78988 (立创商城·已纠偏原C78989为SY8113) | 1 | 0.55 | 0.55 | 0.38 | 数字逻辑与LCD逻辑电源 |
| 音频模拟LDO | U9 | RT9013-33GB | 低噪声3.3V 500mA LDO | SOT-23-5 | C47773 (立创商城) | 1 | 0.45 | 0.45 | 0.32 | 独立供给ES8311/ES7210与麦克风偏置 |
| 背光升压IC | U10 | TPS61040DBVR | LCD恒流背光升压 支持20kHz高频PWM | SOT-23-5 | C7722 (立创商城) | 1 | 1.10 | 1.10 | 0.80 | 护眼无频闪背光驱动（必须加装24V OVP齐纳保护防开路烧毁） |
| USB-C接口 | J_USB | TYPE-C-31-M-12 16Pin沉板/贴片母座 | 支持5V/3A 含5.1kΩ CC电阻 | SMD-16P | C165948 (立创商城) | 1 | 0.85 | 0.85 | 0.60 | 供电+原生USB-JTAG烧录（后壳子板） |
| FPC连接器 | J_LCD/J_TP | 40P+6P 0.5mm间距掀盖式FPC座 | 下接式高可靠锁扣 | SMD 0.5mm | C2856812 / C2856796 (已纠偏原C2856795为开关) | 2 | 1.10 | 2.20 | 0.80 | 连接7寸屏与GT911触摸 |
| 物理静音开关 | SW_MUTE | MSK12C02G20-B 微型拨动开关(SPDT) | 拨动行程2mm 物理切断麦线 | SMD-7P | C22435662 (立创商城·已纠偏原C128955) | 1 | 0.55 | 0.55 | 0.38 | 硬件级隐私静音+MCU状态同步 |
| 实体按键 | SW1-SW4 | TS-1187A-B-A-B 轻触开关(5.1x5.1 H1.5mm) | 需核对与CAD 4.3mm高度差 | SMD 5.1x5.1mm | C318884 (立创商城) | 4 | 0.25 | 1.00 | 0.18 | 顶部拍打大键x2并联+右侧音量+/-（若保留CAD高度需换6x6 H4.3mm） |
| 阻容电感ESD | PASSIVES | 0402/0603贴片阻容+功率电感+ESD二极管 | 含USBLC6-2SC6防静电保护及24V OVP管 | SMD | 立创基础库贴片 | 1 | 6.50 | 6.50 | 4.50 | 全选嘉立创基础库降低SMT换料费（D15/D16用C2991936、R24用C138066、L2用C167883） |
| PCB制造+SMT | PCB1 | 4层130x85mm 1.6mm沉金/喷锡板+单面SMT | JLC04161H-7628 绿色/白色阻焊 | 130x85mm | 嘉立创PCB+SMT | 1 | 14.00 | 14.00 | 7.50 | 100片分摊工程费后成本（另需配套USB-C与按键静音2块小板） |
| 外壳结构件 | MECH1 | 前壳+后壳+导光环+顶键帽+硅胶萌耳套 | ABS/PLA+3D打印或小批量复模+TPU软胶 | 196x146x78mm | 本地3D打印/深圳手板复模 | 1 | 18.00 | 18.00 | 9.50 | 含M3热熔螺母x4+M3螺丝x4+防滑脚垫 |
| 电源适配器与线 | ACC1 | 国标5V/3A 3C认证USB-C充电头+1.5m编织线 | AC100-240V 5V/3A | 成品配件 | 深圳3C认证电源厂 | 1 | 9.50 | 9.50 | 7.50 | 儿童安全绝缘3C认证 |
| 合计(预估) | TOTAL | 整机BOM总计（不含模具摊销与软件云费） | 100台小批量 vs 1000台量产估算 | - | - | 1 | 176.34 | 176.34 | 133.32 | 裸机不含适配器约¥166.84(100套)/¥125.82(1k套) |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 4 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 0 张高清渲染/图解图片

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
