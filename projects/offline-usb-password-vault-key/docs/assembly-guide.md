# ZeroVault USB — 离线硬件密码与双因素密钥管家
# ZeroVault USB: Air-Gapped Hardware Password Vault & TOTP Key

> **Creative Guild Batch 2 Open-Source Sample #53** · Slug: `offline-usb-password-vault-key` · Category: `electronics` · License: **MIT**

![ZeroVault USB Product Hero](images/thumb.jpg)

---

## 中文说明 (Chinese)

### 1. 设计灵感与原创声明
本项目受海外众筹离线硬件密码输入器品类（如 Crowd Supply ZeroKeyUSB）启发，面向重视隐私与零信任安全的开发者与创客，打造了一款 **100% 独立原创、MIT 开源** 的 U 盘钥匙扣形态硬件密码库与 RFC 6238 TOTP 动态口令管家。所有 PCB 原理图/版图、3D 滑盖外壳模型、C11 零信任密码学固件与 Python 离线管理 CLI 均为从零独立设计，不含任何第三方商标或专有代码。

### 2. 核心亮点
- **真正物理隔离（Air-Gapped）**：无 Wi-Fi、无蓝牙、绝不联网；免驱 USB-HID 键盘模拟自动键入密码与 6/8 位 TOTP 动态口令，**完全绕过系统剪贴板**，杜绝剪贴板木马窃取。
- **物理按键确认门控**：专设独立硬件确认键（`BTN_CONFIRM`, `GPIO13`），固件层硬性门控（单次消费锁存），不按物理确认键绝不向主机输出任何击键。
- **现代认证加密 + 防爆破自毁**：支持 **Argon2id (RFC 9106)** 与 **PBKDF2-HMAC-SHA256** 密钥派生 + **AES-256-GCM (NIST SP 800-38D)** 全头认证加密（64 字节二进制头作为 AAD 防篡改）；连续 5 次输错 PIN 触发指数退避锁定（30s → 60s → 120s → 240s → 480s），连续 10 次触发可选 Flash 自毁擦除。
- **离线精准 TOTP 计时**：板载 `DS3231MZ+`（±5 ppm MEMS 温补晶振 RTC）+ 背面 `CR1220` 纽扣电池，拔电数年仍可离线精准生成 RFC 6238（SHA-1 / SHA-256 / SHA-512）动态口令。
- **极致紧凑钥匙扣形态**：68 × 26 mm 2 层沉金/哑黑 PCB + 3 件套水密 3D 打印外壳与防尘保护滑盖（附 `.stl` 打印件与 `.glb` 网页 3D 预览模型），单套散买 BOM 成本仅约 **¥49.80**。
- **全栈离线工具链与跨语言互通**：`software/zerovault-cli` 支持从 KeePass 2.x / Bitwarden CSV 一键离线构建加密 `.zvault` 镜像、生成/校验带 SHA-256 校验词的 12/16 词恢复短语，并与 C11 固件完成端到端二进制加解密互通实测。

### 3. 硬件参数规格
| 规格项 | 参数 |
| :--- | :--- |
| 主控芯片 | Raspberry Pi RP2040（双核 Cortex-M0+，264 KB SRAM，QFN-56） |
| 外部存储 | Winbond W25Q32JVSSIQ（4 MB QSPI NOR Flash，支持双槽 Vault + 独立锁定扇区） |
| 显示屏幕 | 0.96 英寸 128×64 单色 SSD1306 I2C OLED（地址 `0x3C`） |
| 人机交互 | 5 向导航拨动开关（`GPIO8–12`）+ 独立物理确认键（`GPIO13`）+ 状态 LED（`GPIO14`）+ 隐藏 BOOTSEL 键 |
| 实时时钟 | DS3231MZ+（I2C `0x68`，±5 ppm TCXO）+ CR1220 纽扣电池座（可兼容低成本 PCF8563） |
| USB 与防护 | 边沿贴片 USB-C 公头（5.1kΩ CC 下拉）+ USBLC6-2SC6 低容值 ESD + RT9080-33GJ5 3.3V LDO |
| 尺寸规格 | PCB `68.0 × 26.0 × 1.6 mm`；带滑盖闭合外廓 `76.0 × 30.8 × 13.6 mm`；3.5 mm 钥匙扣挂孔 |
| 散买总成本 | 约 **¥49.80 CNY**（详见 [`BOM.csv`](BOM.csv)） |

### 4. 快速开始与复现指南

#### 4.1 硬件打样与 3D 打印
- **PCB 生产包**：将 [`hardware/fabrication/zerovault-usb-gerbers.zip`](hardware/fabrication/zerovault-usb-gerbers.zip)、`jlcpcb-bom.csv`、`jlcpcb-cpl.csv` 直接上传嘉立创打样/SMT；KiCad 8/9 工程位于 `hardware/kicad/`。
- **外壳打印**：将 `hardware/mechanical/` 下的 `zerovault-body-bottom.stl`、`zerovault-body-top.stl`、`zerovault-slider-cap.stl` 按 0.16mm 层高（PETG 或光固化树脂）切片打印；`zerovault-usb.glb` 可直接用于网页 3D 预览。

#### 4.2 编译与测试 C11 固件
```bash
# 1. 本机运行全部 64 项密码学、RFC 6238 TOTP、HID 键码与防爆破锁定单元测试
cmake -S firmware -B firmware/build
cmake --build firmware/build -j
ctest --test-dir firmware/build --output-on-failure

# 2. 交叉编译 RP2040 .uf2 固件（需本机安装 arm-none-eabi-gcc 与 Pico SDK）
export PICO_SDK_PATH=/path/to/pico-sdk
cmake -S firmware -B firmware/build-pico -DZEROVAULT_TARGET_PICO=ON
cmake --build firmware/build-pico -j
# 烧录 firmware/build-pico/zerovault_usb.uf2（按住背面 BOOTSEL 孔插入电脑拖入 RPI-RP2 盘）
```

#### 4.3 使用 `zerovault-cli` 离线制作加密密码库镜像
```bash
cd software/zerovault-cli
uv sync --extra dev
uv run pytest -v

# 离线将 Bitwarden 或 KeePass CSV 转换为 Argon2id + AES-256-GCM 加密镜像
export ZV_PIN="849201"
uv run zerovault import-csv --csv export.csv -o my.zvault --kdf argon2id --pin-env ZV_PIN

# 校验镜像完整性 & 查看条目清单（永不打印明文密码）
uv run zerovault inspect --vault my.zvault
uv run zerovault list --vault my.zvault --pin-env ZV_PIN

# 生成 12 词离线恢复短语并校验
uv run zerovault recovery-gen --words 12
uv run zerovault recovery-verify --phrase "acorn amber ..."

# 打包为 128 KiB RP2040 Flash 分区镜像（写入 0x10100000）
uv run zerovault flash-image --vault my.zvault -o vault_slot_a.bin
```

---

## English Documentation

### 1. Overview & Originality Statement
ZeroVault USB is a **100% original, MIT-licensed** air-gapped USB-C hardware password vault and RFC 6238 TOTP key inspired by the offline USB-HID password-typer category (such as Crowd Supply's ZeroKeyUSB). Every schematic, PCB trace, 3D printable sliding-cap enclosure, C11 cryptographic core, and Python CLI tool is authored from scratch with zero proprietary dependencies or third-party trademarks.

### 2. Key Features
- **True Air-Gapped USB-HID Operation**: Zero wireless radios, zero host drivers, zero clipboard exposure. Types passwords and 6/8-digit TOTP codes as a standard USB Boot Keyboard only after an explicit press of the dedicated physical **Confirm** switch.
- **Zero-Trust Cryptography (`ZeroVault v1`)**: Derives a 256-bit key via **Argon2id (RFC 9106)** or **PBKDF2-HMAC-SHA256** and seals credentials with **AES-256-GCM (NIST SP 800-38D)** authenticating the full 64-byte header as AAD.
- **Hardware Anti-Brute-Force Protection**: 5 consecutive wrong PINs enforce exponential backoff (`30s -> 60s -> 120s -> 240s -> 480s`); 10 consecutive failures optionally zeroize the QSPI Flash vault partition (`auto_wipe`).
- **Offline High-Precision TOTP**: Onboard `DS3231MZ+` (±5 ppm TCXO RTC) backed by a `CR1220` lithium coin cell keeps accurate Unix time for years without host synchronization.
- **Full Open-Source Manufacturing & CAD Pack**: 68 × 26 mm 2-layer KiCad 8/9 project, RS-274X Gerbers + Excellon drill, JLCPCB BOM/CPL, 3 watertight `.stl` enclosure parts + multi-material PBR `.glb` preview model, and a complete `zerovault-cli` offline vault builder tested bit-for-bit against the C11 firmware.

### 3. Repository Layout
- `hardware/kicad/` — KiCad 8/9 project, schematic, and 2-layer 68×26 mm PCB
- `hardware/fabrication/` — RS-274X Gerbers, Excellon drill, Gerber ZIP, JLCPCB BOM/CPL, ERC/DRC validation report
- `hardware/mechanical/` — Watertight 3D-printable `.stl` enclosure + protective sliding cap and `.glb` 3D preview model
- `firmware/` — Self-contained C11 crypto, RFC 6238 TOTP, USB-HID guard, lockout state machine, RP2040 Pico SDK HAL, and host unit tests
- `software/zerovault-cli/` — Offline Python 3.11+ CLI (KeePass/Bitwarden CSV import/export, Argon2id/PBKDF2 AES-GCM vault builder, checksummed recovery phrase verifier, 128 KiB flash image packager)

### 4. License
Released under the **MIT License** — Copyright (c) 2026 Creative Guild Contributors. See [`LICENSE`](LICENSE).