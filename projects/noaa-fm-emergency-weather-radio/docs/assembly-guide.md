# SolarAlert Radio — 开源全波段太阳能应急气象收音机与 SOS 信标
# SolarAlert Radio: Open-Source FM/AM/NOAA Weather Band Emergency Solar Radio

> **Creative Guild（创客公会 · https://guild.vcorp.ai）Batch 3 开源样例项目 #77**  
> **Slug**: `noaa-fm-emergency-weather-radio` · **Category**: `electronics` · **License**: MIT License (100% Original Design)

---

## 一、设计灵感与核心亮点 / Design Inspiration & Highlights

**设计灵感 / Inspiration**：本项目汲取亚马逊与沃尔玛热销应急防灾气象收音机（如 Midland / FosPower 应急手摇太阳能气象收音机品类）在户外露营、停电防汛、飓风/地震应急场景下的真实用户痛点，以 **100% 独立原创 MIT 开源硬件、固件与 Web 配置器** 重新设计：

- **全波段双芯数字接收 / Full-Band Dual-Chip RF**: `ESP32-C3` 主控通过共享 I2C 总线驱动 `Si4735-D60`（FM 64–108 MHz / AM 520–1710 kHz / SW）+ `Si4707-B20`（北美 NOAA 7 频道 162.400–162.550 MHz 气象警报波段），配合 380 mm 拉杆天线、AM 磁棒天线及 **3.5 mm 耳机线 FM 天线复用（100 nH RF 隔离电感）**。
- **1050 Hz 警报音 Goertzel 检测与自动唤醒扬声器 / 1050 Hz Alert Auto-Wake**: 固件内置 8 kHz 采样 + 汉宁窗 1050 Hz Goertzel 窄带检测器（带 950 Hz / 1150 Hz 边带抗误报守卫与连续帧消抖），在关屏休眠守望时一旦检测到真实气象警报音即自动唤醒 `PAM8403` 3W 清晰人声功放与 OLED 屏幕。
- **太阳能 MPPT + USB-C 双源供电与 5V 应急充电宝 / Dual-Source Solar MPPT & Reserve-Safe Powerbank**: 6V 1.5W 单晶硅太阳能板经 `CN3791`（5.4 V MPPT 涓流/恒流恒压充电）与 USB-C 5V 快充共同为单节 18650（`DW01A + FS8205A` + 10k NTC 温度保护）供电；`IP5306` 提供 5V 反向 USB-A 应急手机充电，并在电芯跌至 **3.35 V（约 15% 留电线）** 时软件自动切断外放充电，确保气象收音机与 SOS 信标始终保有救命电力。
- **1W 聚光手电 + ITU 莫尔斯 SOS 红白警示信标 / 1W Spotlight & Morse SOS**: 内置 1W 冷白聚光手电（关/25%/100%/爆闪）与红白高对比度 LED + 扬声器同步莫尔斯 `SOS (... --- ...)` 声光信标。
- **112 × 64 mm 三防主板 + 带提手防摔外壳 / Rugged PCB & Enclosure**: 2 层 FR-4 112 × 64 mm 圆角主板（含完整 KiCad 8/9 工程、RS-274X Gerber、Excellon 钻孔与嘉立创 BOM/CPL）+ 参数化 OpenSCAD / 水密 `.stl` & PBR `.glb` 户外防摔带提手外壳。
- **浏览器频段表与防灾应急包配置器 / Web Band Table & Kit Configurator**: 位于 `software/solaralert-web/`，支持按城市/地区（西雅图、旧金山、迈阿密、纽约、北京、东京等）管理 FM/AM/NOAA 频率预设、一键导出固件 C 头文件（`.h`）与 JSON、模拟地形与天线信号强弱自动搜台（RSSI 排序）、在线运行 1050 Hz Goertzel DSP 测试及太阳能续航估算。

---

## 二、核心技术规格 / Specifications

| 项目 / Parameter | 规格 / Specification |
| :--- | :--- |
| **主板尺寸 / PCB Size** | `112.0 × 64.0 mm`，2-Layer FR-4 1.6 mm，R4 圆角 + 4× M3 安装孔 |
| **外壳尺寸 / Enclosure** | `134 × 76 × 44 mm` 主体（含顶部一体防滑提手与四角橙色 TPU 防摔护角） |
| **主控 MCU** | `ESP32-C3-WROOM-02-N4`（RISC-V 160 MHz / 4 MB Flash / 原生 USB-C） |
| **收音芯片 / RF Chips** | `Si4735-D60-GU`（I2C `0x11`）+ `Si4707-B20-GM`（I2C `0x63`） |
| **覆盖频段 / Bands** | FM `64.0–108.0 MHz` · AM `520–1710 kHz` · NOAA WB 7ch `162.400–162.550 MHz` |
| **音频功放 / Audio** | `PAM8403DR` 3 W Class-D BTL + 40 mm 4 Ω IP65 防水人声喇叭 + 3.5 mm TRS 耳机/天线复用口 |
| **充电与电源 / Power** | `CN3791` 6V MPPT 太阳能充（500 mA）+ USB-C 5 V + `IP5306` 5 V 反向输出 + 1×18650（3200 mAh）+ `DW01A/FS8205A` |
| **典型功耗与续航 / Runtime** | NOAA 关屏守望 ~14 mA（~217 h / 9 天，1.5W 太阳能日均 4.5 h 即可离网自持）；关屏收听 ~42 mA（~72 h） |
| **照明与信标 / Light & SOS** | 1W 6000K 聚光手电（PWM 调光/爆闪）+ 红白双色莫尔斯 SOS 信标 |
| **参考散买 BOM 成本** | 约 **¥160.00 CNY**（见 `BOM.csv`，覆盖淘宝/嘉立创/1688 散件与 3D 打印耗材） |

---

## 三、仓库结构 / Repository Layout

```text
├── LICENSE                            # 标准 MIT License (Copyright 2026 Creative Guild Contributors)
├── README.md                          # 中英双语说明文档
├── BOM.csv                            # 完整散买物料清单 (CNY)
├── SPEC.md                            # 系统架构、引脚契约与验证矩阵
├── hardware/
│   ├── kicad/                         # KiCad 8/9 工程 (.kicad_pro/.kicad_sch/.kicad_pcb)
│   │   ├── fab/gerbers/               # RS-274X Gerber 7层 + Excellon .drl
│   │   ├── fab/solaralert-radio-gerbers.zip
│   │   ├── fab/bom_jlc.csv            # 嘉立创 SMT BOM
│   │   └── fab/cpl_jlc.csv            # 嘉立创 SMT CPL 坐标文件
│   ├── enclosure/                     # 参数化 OpenSCAD + 水密 STL (前壳/后壳/提手护角/总装) + PBR GLB
│   └── scripts/                       # 硬件工程生成与静态 ERC/DRC/Gerber 校验脚本
├── firmware/                          # ESP-IDF v5 C/C++ 固件 + 原生 Host 单元测试
│   ├── components/solaralert_core/    # 零依赖可移植核心库 (调谐/搜台/NVS+CRC32/1050Hz Goertzel/电源/SOS)
│   ├── main/                          # ESP32-C3 HAL 与 FreeRTOS 主程序
│   └── tests/                         # CMake/CTest C++17 单元测试套件
└── software/solaralert-web/           # Node 22 + TypeScript + Vite 浏览器频段表与应急包配置器
```

---

## 四、快速上手与组装指南 / Quick Start & Assembly Guide

### 1. 硬件打样与组装 / PCB Fabrication & Assembly
1. 将 `hardware/kicad/fab/solaralert-radio-gerbers.zip` 上传至嘉立创（JLCPCB），选择 **2 层 1.6 mm FR-4（推荐哑光黑油白字）**，按需上传 `bom_jlc.csv` 与 `cpl_jlc.csv` 进行 SMT 贴片。
2. 在本地安装 KiCad 8/9 后可打开 `hardware/kicad/solaralert-radio.kicad_pro` 审阅原理图与 PCB，并运行官方 CLI 复核：
   ```bash
   kicad-cli sch erc hardware/kicad/solaralert-radio.kicad_sch
   kicad-cli pcb drc hardware/kicad/solaralert-radio.kicad_pcb
   ```
3. 3D 打印外壳：前壳与后壳使用 **PETG**（0.2 mm 层高、3 壁厚、25% 填充），提手与防摔护角使用 **安全橙色 TPU 95A**；在后壳 4 处支柱热压 M3 滚花铜螺母，安装 18650 电池盒、40 mm 防水喇叭、0.96 寸 I2C OLED、6V 太阳能板与 380 mm 拉杆天线。

### 2. 固件编译与单元测试 / Firmware Build & Host Tests
- **在任意 Linux/macOS/Windows 主机运行核心算法单元测试（无需硬件）**：
  ```bash
  cmake -S firmware -B firmware/build-host
  cmake --build firmware/build-host --parallel
  ctest --test-dir firmware/build-host --output-on-failure
  ```
- **在已安装 ESP-IDF v5.2+ 的环境交叉编译烧录至 ESP32-C3**：
  ```bash
  cd firmware
  idf.py set-target esp32c3
  idf.py build flash monitor
  ```

### 3. 启动浏览器配置器 / Run Web Configurator
```bash
cd software/solaralert-web
pnpm install
pnpm test        # 运行 Vitest 单元测试
pnpm dev         # 本地开发预览 http://127.0.0.1:4173
pnpm build       # 构建静态发布包 dist/
```

---

## 五、安全注意事项与开源合规声明 / Safety & Open-Source Notice

1. **安全特低电压（SELV）与锂电安全**：整机仅使用 ≤ 6 V 直流特低电压供电，严禁接入市电。18650 电芯必须选用带安全阀的正品动力/容量锂电，禁止短路、反接或穿刺；固件内置 NTC 低温（< 0 °C）与高温（> 45 °C）停充保护，且在电芯电压 ≤ 3.35 V 时自动阻断 USB-A 5V 反向充电以保留应急通讯电量。
2. **应急救灾免责提示**：本开源项目面向创客学习、户外露营与防灾备灾演示，并未取得商业医疗或官方生命安全认证（如 FCC/UL 认证）；在极端灾害场景中请务必同时遵循当地应急管理部门官方渠道预警。
3. **100% 原创 MIT 开源声明**：本项目仅从沃尔玛/亚马逊应急收音机品类汲取用户需求与功能方向，所有原理图、PCB、外壳 3D 几何、C/C++ 固件、Web 配置器与图示均为 100% 独立原创设计，不包含任何第三方商标、受版权保护外观或专有固件代码。采用 **MIT License** 开源发布（`Copyright (c) 2026 Creative Guild Contributors`）。
