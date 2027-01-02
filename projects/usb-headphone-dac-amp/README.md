# #71 桌面 Hi-Fi USB-C 解码耳机放大器（HiFiDesk DAC） / HiFiDesk DAC: 32-Bit/384kHz USB-C Audiophile Headphone DAC & Pre-Amp

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![HiFiDesk DAC: 32-Bit/384kHz USB-C Audiophile Headphone DAC & Pre-Amp](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![3D 成品外观主预览图](docs/images/thumb.jpg)

*3D 成品外观主预览图*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/hifidesk-dac__3d_top.png" alt="PCB 3D PCBA 正面渲染（92×68mm · 4层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（92×68mm · 4层）</sub> | <img src="hardware/pcb/renders_3d/hifidesk-dac__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（92×68mm · 4层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（92×68mm · 4层）</sub> |


### 软件与控制台界面

| | |
|:---:|:---:|
| <img src="docs/images/01-eq-studio-desktop.png" alt="软件与控制台界面（Eq Studio Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Eq Studio Desktop）</sub> | <img src="docs/images/02-autoeq-modal.png" alt="软件与控制台界面（Autoeq Modal）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Autoeq Modal）</sub> |
| <img src="docs/images/03-eq-studio-mobile.png" alt="移动端界面预览（Eq Studio Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Eq Studio Mobile）</sub> |   |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：层数模严格分区低噪声 PCB（92 × 68 mm）：左半区纯数字域（USB-C + SA9123L + 双晶振 + RP2040），右半区纯模拟域（PCM5102A + OPA1656 + 双路 BUF634A + OMRON 继电器），内层 In1.Cu 数模地分离并在 PCM5102A 正下方单点星形桥接（R_STAR1）。 独立超低噪声供电树：双颗 TI TPS7A2033（6.5 µVrms）分别隔离供给 DVDD_3V3 与 AVDD_3V3；LM27762 低噪声负压电荷泵 + 双路 LDO 生成干净的 ±5V 模拟耳放双电源。
- **English**：License: MIT License (Copyright (c) 2026 Creative Guild Contributors)

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★★☆ (4/5) |
| 估算成本 / Est. Cost | ¥268 |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 4-Layer FR4 PCB (ENIG) | 92x68mm 1.6mm JLC04161H-7628 Matte Black Immersion Gold (5pcs min / prorated 1pc) | 1 | pcs | 28.00 | 28.00 | 嘉立创打样 (4层沉金小板拼单折算单价) |
| SA9123L USB Audio Bridge | LQFP-48 Asynchronous UAC1/2 32-bit/384kHz I2S Master (LCSC C2893104) | 1 | pcs | 18.50 | 18.50 | 立创商城 / 淘宝散片 |
| RP2040 Dual-Core MCU | QFN-56 ARM Cortex-M0+ DSP/PEQ/Control + W25Q16JV 16Mbit Flash (C2040+C2843335) | 1 | set | 7.80 | 7.80 | 立创商城 (RP2040 + QSPI Flash) |
| PCM5102APWR Stereo DAC | TSSOP-20 32-bit/384kHz 112dB SNR DirectPath DAC (LCSC C51910) | 1 | pcs | 14.50 | 14.50 | 立创商城 / 优信电子 |
| OPA1656IDR Audio Op-Amp | SOIC-8 SoundPlus Ultra-Low-Noise 2.9nV/rtHz FET Dual Op-Amp (C2687738) | 1 | pcs | 19.00 | 19.00 | 立创商城 / 德州仪器代理散买 |
| BUF634AIDR Output Buffer | SOIC-8 250mA High-Speed Open-Loop Headphone Buffer (C2845120) | 2 | pcs | 16.50 | 33.00 | 立创商城 (左右声道各1颗) |
| LM27762DSSR Split +/-5V Regulator | WSON-12 Low-Noise Inverting Charge Pump + Dual LDO +/-5VA (C181414) | 1 | pcs | 15.00 | 15.00 | 立创商城 |
| TPS7A2033PDBVR Ultra-Low-Noise LDO | SOT-23-5 6.5uVrms 3.3V LDO (Isolated DVDD & AVDD / C2687735) | 2 | pcs | 4.20 | 8.40 | 立创商城 (数模独立供电各1颗) |
| OMRON G6K-2F-Y-DC5 Signal Relay | DPDT 5V Low-Signal Anti-Pop Mute Relay + TLV803E Supervisor + MMBT3904 (C14518) | 1 | set | 13.50 | 13.50 | 立创商城 / 淘宝欧姆龙正品 |
| Dual Audio TCXO Oscillators | 22.5792MHz + 24.5760MHz 3225 Low-Jitter SMD Oscillators + 12MHz XTAL | 1 | set | 12.00 | 12.00 | 淘宝晶振专营 / 立创商城 |
| ALPS RK097 Dual Log Potentiometer | A10K 10kOhm Dual-Gang Audio Taper Horizontal Volume Pot (C2691852) | 1 | pcs | 11.50 | 11.50 | 淘宝阿尔卑斯正品散件 |
| Front 6.35mm & 3.5mm TRS Jacks | Gold-Plated PJ-612A 6.35mm + PJ-320A 3.5mm Audio Jacks (C381082+C95562) | 1 | set | 6.50 | 6.50 | 立创商城 / 淘宝音频接插件 |
| Rear Gold Dual RCA + USB-C 16P | AV2-8.4 Gold RCA L/R + HRO TYPE-C-31-M-12 16-Pin Receptacle | 1 | set | 5.20 | 5.20 | 立创商城 / 淘宝 |
| Hardware Gain DPDT Toggle Switch | Dailywell 2M Miniature Metal Bat DPDT Toggle Switch (0dB/+10dB / C2847392) | 1 | pcs | 4.80 | 4.80 | 淘宝 / 立创商城 |
| Precision Passives & Protection Kit | 0.1% Thin-Film Audio Resistors + C0G/X7R MLCC + 1.1A PPTC + SMBJ5.0A + USBLC6 + 4x 0603 LEDs | 1 | kit | 16.50 | 16.50 | 立创商城基础库+扩展库散配 |
| CNC-Style 3D Printed Enclosure Set | Matte Dark-Gray PETG/ASA or SLA Resin (Bottom + Top + Faceplate + Knurled Knob) | 1 | set | 24.00 | 24.00 | 嘉立创3D打印 (光敏树脂/尼龙) 或自备FDM耗材 |
| Machined Aluminum Knurled Knob (Optional) | 30x18mm Solid Anodized Aluminum 6mm D-Shaft Knob + 4x M3 Standoffs & Screws + Silicone Feet | 1 | set | 18.00 | 18.00 | 淘宝 / 1688 音响旋钮及五金件 |
| USB-C Shielded Audio Cable | 1.0m Braided Shielded USB-C to USB-C/A Data Cable (5V/2A) | 1 | pcs | 12.00 | 12.00 | 淘宝 / 1688 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 38 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 12 个嵌入式固件源码与测试文件
- `software/` — 16 个配套 Web 应用/服务端/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 6 张高清渲染/截图

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/enclosure/hifidesk-assembly.glb`](hardware/3d-models/enclosure/hifidesk-assembly.glb)
- [`hardware/3d-models/hifidesk-assembly.glb`](hardware/3d-models/hifidesk-assembly.glb)
- [`hardware/pcb/fab/hifidesk-dac-gerbers.zip`](hardware/pcb/fab/hifidesk-dac-gerbers.zip)

## 预览图集 / Gallery

![01-eq-studio-desktop.png](docs/images/01-eq-studio-desktop.png)
![01-eq-studio-desktop.png](docs/images/01-eq-studio-desktop.png)
![02-autoeq-modal.png](docs/images/02-autoeq-modal.png)
![03-eq-studio-mobile.png](docs/images/03-eq-studio-mobile.png)
![02-autoeq-modal.png](docs/images/02-autoeq-modal.png)
![03-eq-studio-mobile.png](docs/images/03-eq-studio-mobile.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
