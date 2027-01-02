# #53 离线硬件密码与双因素密钥管家（ZeroVault USB） / ZeroVault USB: Air-Gapped Hardware Password Vault & TOTP Key

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Creative Guild](https://img.shields.io/badge/Creative%20Guild-guild.vcorp.ai-brightgreen)](https://guild.vcorp.ai)

![ZeroVault USB: Air-Gapped Hardware Password Vault & TOTP Key](docs/images/thumb.jpg)

<!-- VISUAL_GALLERY_START -->
## 工程视觉总览 / Engineering Visual Gallery

### 3D 模型与成品预览

![整机外观主视觉渲染](docs/images/hero.png)

*整机外观主视觉渲染*


### PCB 3D / 电路预览

> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。

| | |
|:---:|:---:|
| <img src="hardware/pcb/renders_3d/zerovault-usb__3d_top.png" alt="PCB 3D PCBA 正面渲染（68×26mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（68×26mm · 2层）</sub> | <img src="hardware/pcb/renders_3d/zerovault-usb__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（68×26mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（68×26mm · 2层）</sub> |
<!-- VISUAL_GALLERY_END -->

## 项目简介 / Overview

- **中文**：ZeroVault USB 离线气隙硬件密码与 TOTP 动态口令管家：U 盘钥匙扣形态，支持本地主密码解锁、AES-GCM 加密存储、RFC 6238 TOTP 生成与 USB HID 模拟键盘自动键入，零云依赖，含 KiCad PCB、固件、CLI 与 3D 外壳。
- **English**：ZeroVault USB air-gapped keychain hardware password vault and RFC 6238 TOTP authenticator featuring encrypted local storage, physical confirmation button, USB HID auto-typing, companion CLI, complete KiCad PCB + JLCPCB fab files, and 3D-printable shell.

| 属性 / Field | 信息 / Details |
|---|---|
| 类别 / Category | 电子硬件 / Electronics (`electronics`) |
| 难度 / Difficulty | ★★★☆☆ (3/5) |
| 估算成本 / Est. Cost | ¥50 |
| 当前状态 / Status | 完整交付 (RP2040 硬件密码钥匙扣 KiCad PCB + 嘉立创 Gerber/BOM/CPL + 加密固件 + CLI 工具 + 3D 壳体 GLB/STL) |
| 组装指南 / Assembly Guide | [docs/assembly-guide.md](docs/assembly-guide.md) |
| 物料清单 / BOM CSV | [hardware/bom.csv](hardware/bom.csv) |
| 开源协议 / License | [MIT License](LICENSE) |

## 物料清单 / Bill of Materials (BOM)

| item | spec | qty | unit | unit_price_cny | subtotal_cny | source_note |
| --- | --- | --- | --- | --- | --- | --- |
| 2-Layer PCB (68x26mm) | FR-4 1.6mm Matte Black, 1oz Cu, ENIG/HASL, 2.5mm corner radius | 1 | pcs | 4.00 | 4.00 | 嘉立创免费打样/小批量折算约¥4/片(5片起约¥20) |
| RP2040 MCU | Dual Cortex-M0+ 133MHz, 264KB SRAM, QFN-56 (U1) | 1 | pcs | 5.80 | 5.80 | 立创商城 C2040 / 淘宝现货 |
| W25Q32JVSSIQ SPI Flash | 32Mbit (4MB) 3.3V QSPI NOR Flash, SOIC-8 (U2) | 1 | pcs | 1.80 | 1.80 | 立创商城 C82344 / 1688 |
| DS3231MZ+ Precision RTC | I2C RTC +-5ppm Integrated MEMS TCXO, SOIC-8 (U3) | 1 | pcs | 9.50 | 9.50 | 立创商城 C189166(可选PCF8563T降本至¥1.5) |
| 0.96-inch SSD1306 OLED | 128x64 Monochrome I2C OLED Display + 4-pin header (J2) | 1 | pcs | 9.80 | 9.80 | 淘宝/1688 0.96寸 I2C OLED 模组 |
| 5-Way Navigation Switch | SKQUCAA010 / TS-1185 SMD 10x10mm Tactile Nav (SW1) | 1 | pcs | 1.60 | 1.60 | 立创商城 C2935912 / 淘宝五向拨动开关 |
| Physical Confirm & BOOTSEL Switches | SMD Tactile Switch 5.2x5.2mm & 4.2x3.2mm (SW2, SW3) | 2 | pcs | 0.45 | 0.90 | 立创商城 C318884 / 淘宝贴片轻触开关 |
| USB-C Male Plug 16P | Mid-Mount Edge SMD USB Type-C 2.0 Male Plug (J1) | 1 | pcs | 1.80 | 1.80 | 立创商城 C2765186 / 淘宝Type-C贴片公头 |
| USBLC6-2SC6 ESD Diode Array | Low-Capacitance USB 2.0 TVS Protection, SOT-23-6 (U5) | 1 | pcs | 0.60 | 0.60 | 立创商城 C7519 |
| RT9080-33GJ5 3.3V LDO | 3.3V 600mA Low-Iq LDO Voltage Regulator, SOT-23-5 (U4) | 1 | pcs | 0.50 | 0.50 | 立创商城 C841192 |
| 12MHz Quartz Crystal | X322512MSB4SI 10ppm 18pF SMD-3225 (Y1) | 1 | pcs | 0.60 | 0.60 | 立创商城 C9002 |
| CR1220 Coin Cell & SMD Holder | SMD 12mm Retainer (BT1) + 3V CR1220 Lithium Battery | 1 | set | 2.50 | 2.50 | 立创商城 C70377 + 淘宝松下/传应 CR1220 |
| 0402/0603 Passives & Status LED Kit | 27R x2, 330R x1, 1k x2, 4.7k x2, 5.1k x2, 10k x3, 22pF x2, 100nF x4, 1uF x2, 10uF x2, 0603 Green LED x1 | 1 | kit | 2.40 | 2.40 | 立创商城基础库贴片阻容 + C72043 绿灯 |
| 3D-Printed Shell & USB-C Slider Cap | Bottom Shell + Top Bezel + Protective Slider Cap (~16.3cm3 PETG/SLA) | 1 | set | 6.50 | 6.50 | 自打FDM约¥2 / 嘉立创3D光固化树脂打印约¥6.5 |
| Keychain Split Ring & Fasteners | 304 Stainless Split Ring + Foam Spacer Tape | 1 | set | 1.50 | 1.50 | 淘宝五金辅料散买 |

## 目录与交付文件 / Directory & Deliverables

- `hardware/` — 29 个硬件/模型/纸样/PCB/BOM 文件（详见 [hardware/bom.csv](hardware/bom.csv)）
- `firmware/` — 15 个嵌入式固件源码与测试文件
- `software/` — 12 个配套 Web 应用/模拟器/工具文件
- `docs/` — [组装与制造指南](docs/assembly-guide.md) 及 1 张高清渲染/图解图片

### 核心文件快速入口 / Quick File Links

- [`hardware/3d-models/zerovault-usb.glb`](hardware/3d-models/zerovault-usb.glb)
- [`hardware/3d-models/zerovault-assembly.stl`](hardware/3d-models/zerovault-assembly.stl)
- [`hardware/3d-models/zerovault-body-bottom.stl`](hardware/3d-models/zerovault-body-bottom.stl)
- [`hardware/3d-models/zerovault-body-top.stl`](hardware/3d-models/zerovault-body-top.stl)
- [`hardware/3d-models/zerovault-slider-cap.stl`](hardware/3d-models/zerovault-slider-cap.stl)
- [`hardware/pcb/kicad/zerovault-usb.kicad_pcb`](hardware/pcb/kicad/zerovault-usb.kicad_pcb)
- [`hardware/pcb/kicad/zerovault-usb.kicad_sch`](hardware/pcb/kicad/zerovault-usb.kicad_sch)

## 预览图集 / Gallery

![hero.png](docs/images/hero.png)

## 协议 / License

本项目采用 [MIT License](LICENSE) 开源，欢迎在 [创客公会 Creative Guild](https://guild.vcorp.ai) 上浏览或基于任意阶段 Fork 衍生版本。
