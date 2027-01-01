# FM-Link Car — 老车无损蓝牙转 FM/AUX 车载音频桥接器与电瓶电压表

**FM-Link Car: Open-Source Bluetooth A2DP to Stereo FM/AUX Car Adapter & Battery Voltage Monitor**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Hardware: KiCad 8/9](https://img.shields.io/badge/Hardware-KiCad%208%2F9-2b7489.svg)](./hardware/kicad/)
[![Firmware: ESP-IDF](https://img.shields.io/badge/Firmware-ESP--IDF%20C%2FC%2B%2B-e7352c.svg)](./firmware/)
[![Configurator: WebSerial + Offline Sim](https://img.shields.io/badge/Web%20Config-TypeScript%20%2B%20WebSerial-3178c6.svg)](./software/fmlink-config/)

> **Creative Guild 创客公会开源样例 #76** (`bluetooth-car-fm-aux-transmitter` · `electronics`)
> 100% 独立原创 MIT 开源硬件、固件、3D 外壳与浏览器配置器。灵感汲取自亚马逊/沃尔玛常青爆款车载蓝牙 FM 发射器，彻底解决市售廉价成品「电流底噪啸叫、电瓶电压不准、盲操易误触、频点串台难调、无开源可定制性」五大老车升级痛点。

---

## 一、设计灵感与核心亮点 / Design Inspiration & Highlights

大量 2005–2018 年出厂的经典燃油老车只有原厂 FM 收音机或 3.5mm AUX 接口，没有蓝牙音乐与快充口。市面热销的百元内点烟器蓝牙发射器往往存在三大缺陷：点烟器位置偏低导致开车低头盲操危险、共地充电引发严重的发电机电流啸叫（Alternator Whine）、以及无法自定义 RDS 文本与空白频点记忆。

**FM-Link Car** 采用「仪表台/空调口磁吸主机 + 点烟器独立宽压供电线」的分体式人体工学方案，将所有高频操作抬升至视线平齐位置：

- **双通道无损音频桥接 (Dual-Path Hi-Fi Audio)**：ESP32 经典蓝牙 A2DP 接收 → 32-bit **PCM5102A** I2S DAC（独立低噪声 LDO 模拟供电）→ 一路经 **B600 600Ω:600Ω 音频隔离变压器** + 共模电感输出**零电流啸叫 3.5mm AUX**（插拔自动检测切换）；另一路驱动 **QN8027 / KT0803L** 合规微功率立体声 FM 发射（87.5–108.0 MHz，0.1 MHz 步进，支持 RDS 歌名/电台名广播）。
- **12V/24V 车规级宽压双口快充 + 精密电瓶健康诊断**：输入级具备 P-MOS 防反接 + 3A 自恢复保险丝 + SMBJ30A 汽车抛负载 TVS 防护；两颗独立 **LMR33630** 36V 同步降压提供双路 **5V/3A** 独立输出；0.1% 精密 11:1 分压监测电瓶电压，自动识别 12V 轿车 / 24V 货车，熄火静态 `< 11.8V` 欠压告警、发电 `> 14.8V` 过压告警。
- **1.3" 高对比度 OLED + 盲操大旋钮**：大尺寸滚花 EC11 旋钮支持行车免低头盲操（旋转调音量/调频、单击播放暂停、双击下一曲、三击上一曲、长按 1.5s 轮切 3 组空白频点预设）。
- **浏览器车载调频与 RDS 配置器 (`software/fmlink-config/`)**：免安装驱动，支持 WebSerial 直连硬件或**全功能离线模拟面板**，可视化查看频谱占用、一键推荐 3 组空白频道、自定义 RDS PS/RT 文本、调节低音增强 EQ（Off / +3 / +6 / +9 dB）并实时查看 QN8027/KT0803L 寄存器十六进制值。
- **整机 BOM 成本约 ¥97.20**（国内立创/淘宝/1688 真实散买价，4 层沉金/无铅喷锡主板 + 耐高温 ASA 3D 打印外壳）。

---

## 二、核心技术规格 / Technical Specifications

| 规格项 / Parameter | 指标 / Specification |
| :--- | :--- |
| **主板尺寸 / PCB Size** | 72.0 × 48.0 mm，4 层 FR-4（1.6 mm，沉黑阻焊，4× M2.5 安装孔） |
| **主控与蓝牙 / MCU & BT** | ESP32-WROOM-32E-N4（Bluetooth Classic A2DP Sink + AVRCP 1.6 + 自动回连） |
| **音频 DAC / Audio DAC** | PCM5102A（I2S 32-bit / 44.1–48 kHz，112 dB SNR，独立 AP2112K-3.3 模拟供电） |
| **调频发射 / FM TX** | QN8027（固件兼容 KT0803L），87.5–108.0 MHz @ 0.1 MHz 步进，20 dB 衰减网络（≤ 10 nW ERP 合规微功率），支持 RDS Group 0A/2A |
| **AUX 线路输出 / AUX Out** | 3.5mm TRS（带插入检测 `AUX_DET`）+ B600 600Ω:600Ω 隔离变压器（>1 kVrms 隔离，消除地环路电流声） |
| **供电与快充 / Power** | 9.0–32.0 V DC（兼容 12V/24V 车辆，瞬态耐压 36V）；双路独立 5V/3A（USB-A + USB-C，TPS2514A DCP） |
| **电瓶电压表 / Voltage Monitor** | 11:1 0.1% 精密分压 + ADC 滤波；12V 阈值：`< 11.8V` 欠压告警 / `11.8–12.85V` 静态正常 / `12.86–14.8V` 发电正常 / `> 14.8V` 过压告警 |
| **人机交互 / UI** | 1.3" SH1106 128×64 I2C OLED + Ø24mm 滚花盲操 EC11 旋钮 + WS2812B 状态灯 |
| **安装方式 / Mounting** | 空调出风口弹簧夹 + 中控台 N52 磁吸快拆双用底座（建议耐高温 ASA/ABS 打印） |

---

## 三、仓库目录结构 / Repository Layout

```text
bluetooth-car-fm-aux-transmitter/
├── LICENSE                       # MIT License (Copyright 2026 Creative Guild Contributors)
├── README.md                     # 中英双语项目总说明
├── BOM.csv                       # 国内散买真实物料清单（合计 ¥97.20）
├── SPEC.md                       # 完整架构、接口契约、寄存器数学与验证矩阵
├── hardware/
│   ├── kicad/                    # KiCad 8/9 工程、原理图与 72×48mm PCB
│   ├── production/               # 嘉立创 Gerber/钻孔包 + jlcpcb_bom.csv + jlcpcb_cpl.csv
│   ├── reports/                  # ERC/DRC 静态验证报告（0 Errors）
│   └── scripts/                  # KiCad 生成与几何 ERC/DRC 自动化验证脚本
├── mechanical/
│   ├── stl/                      # 4 件独立可打印 STL（上盖、底壳、盲操旋钮、出风口磁吸座）
│   ├── glb/                      # 全装配 PBR 渲染模型 (fm_link_car_assembly.glb)
│   └── scripts/                  # 参数化水密网格生成与流形校验脚本
├── firmware/
│   ├── CMakeLists.txt            # ESP-IDF v5.x 顶层工程
│   ├── components/fmlink_core/   # 纯 C11 核心库（QN8027/KT0803L、RDS、电瓶诊断、预设、BT FSM、协议）
│   ├── main/                     # ESP32 硬件驱动与主循环（A2DP/AVRCP、I2S、OLED、EC11、NVS）
│   └── tests/                    # 原生 C 单元测试（频率寄存器、RDS、电瓶分级、CRC、状态机）
└── software/
    └── fmlink-config/            # TypeScript 浏览器车载调频 & RDS 配置器（含离线模拟面板与 E2E）
```

---

## 四、快速上手 / Quick Start

### 1. 运行浏览器调频与 RDS 配置器（离线模拟 / WebSerial）
```bash
cd software/fmlink-config
pnpm install   # 仅需开发依赖或直接使用内置 Node 22 + tsc
pnpm run build
pnpm run start # 访问 http://127.0.0.1:4176
```

### 2. 运行固件核心单元测试（原生 GCC，无需开发板）
```bash
cd firmware
gcc -Wall -Wextra -Werror -std=c11 -Icomponents/fmlink_core/include \
  components/fmlink_core/src/*.c tests/test_fmlink_core.c -lm -o /tmp/test_fmlink_core
/tmp/test_fmlink_core
```

### 3. 硬件打样与 3D 打印组装指南 / Assembly Guide
1. **PCB 打样**：直接将 `hardware/production/fm-link-car-gerbers.zip` 上传嘉立创下单（4 层板、72×48mm、1.6mm 厚度）；如需 SMT 贴片，直接导入 `jlcpcb_bom.csv` 与 `jlcpcb_cpl.csv`。
2. **耐高温外壳打印**：**强烈建议使用 ASA 或 ABS**（切勿使用普通 PLA，夏季车内暴晒温度可达 70–85°C 导致变形）。层高 0.20mm，壁厚 3 圈，填充 25% 陀螺仪，无需过多支撑。
3. **磁铁与铜螺母压装**：底壳底部 4 个 Ø10×2mm 槽位与磁吸底座对应槽位用耐高温 AB 胶粘接 N52 磁铁（注意 N/S 极性对齐！）；底壳立柱热熔压入 4 颗 M2.5×4mm 铜螺母。
4. **烧录与配置**：使用 ESP-IDF v5.2+ 执行 `idf.py set-target esp32 && idf.py build flash`，插上 USB-C 打开 `software/fmlink-config` 即可可视化配置 3 组本地空白频点与 RDS 广播文本。

---

## 五、安全与合规声明 / Safety & Regulatory Compliance

1. **无线电合规 (RF Micro-Power Compliance)**：本设计在 QN8027 射频输出端强制串联 **20 dB Pi 型电阻衰减器**并在固件层锁定 PA 功率寄存器上限，确保辐射场强严格处于汽车座舱近场微功率合规范围内（符合 FCC Part 15.239 ≤ 250 µV/m @ 3m 及中国微功率短距离无线电发射设备技术要求）。严禁擅自拆除衰减器或外接高增益天线，以免干扰公共广播频段。
2. **车规电气安全 (Automotive Electrical Safety)**：点烟器线束必须内置 5A 熔断保险丝，板端已配置 3A 自恢复保险丝 + SMBJ30A 瞬态抑制二极管 + P-MOS 反接保护。所有外部接口均属安全特低电压（SELV ≤ 32V DC）。
3. **行车安全 (Driving Safety)**：请勿在行驶过程中低头操作手机配置器；日常驾驶请使用盲操大旋钮切换预设频点与曲目。
4. **原创与开源声明 (Originality & Open-Source)**：本项目仅参考亚马逊/沃尔玛车载蓝牙 FM 发射器品类的共性用户需求，全部电路原理图、PCB 版图、固件代码、3D 外壳模型与 Web 配置器均为 100% 独立原创设计，以 **MIT 协议** 开源发布，不含任何第三方商标或专有版权内容。
