# LaserTape Mini — 口袋 ToF 激光测距仪 & 双轴电子水平尺
### Pocket Time-of-Flight Laser Distance Meter & Dual-Axis Digital Level

> **Creative Guild (创客公会 · https://guild.vcorp.ai) Batch 3 开源硬件样例项目 #78**  
> **Slug**: `tof-digital-laser-distance-meter` · **Category**: `electronics` · **License**: MIT (100% Independent Original Design)

---

## 一、设计灵感与定位 / Design Inspiration & Vision

装修、木工、定制橱柜与 3D 建模测绘中，便携式数字激光测距仪（如亚马逊工具热销品类 Bosch Blaze / Huepar 便携测距仪）解决了传统卷尺单手拉尺难、高处测高麻烦的痛点。但在创客、开源家装与 CAD 测绘工作流中，市售成品大多封闭协议、无法直接向电脑吐出结构化毫米数据，更无法边测边画 2D 户型草图。

**LaserTape Mini** 是 100% 独立原创的 MIT 开源软硬件全栈方案：
- **硬件（82×36 mm 紧凑直尺双层主板）**：`ESP32-C3` + `ST VL53L4CX` 多目标 ToF 激光测距传感器（Class 1 人眼安全 940 nm 红外，1 cm – 6 m）+ 低功率 Class 1/2（`<1 mW`）650 nm 红色瞄准激光驱动 + `ICM-42688-P`（兼容 `MPU6050`）6 轴数字水平倾角仪 + `1.14"` ST7789V IPS 竖屏 + 3 颗快捷测量键 + USB-C 锂电充放保护。
- **外壳（88×42×16.5 mm 直尺机身 `.stl` / `.glb`）**：带精密平直**垂直基准边（Y=0）**、与固件 88.0 mm 基准补偿严格齐平的后端面，以及独立加强筋贯通**挂绳孔**。
- **固件（ESP-IDF C/C++）**：多采样 IQR 异常值剔除 + 1D 自适应卡尔曼滤波、前/后/三脚架基准自动补偿、面积/体积/单双勾股间接测高/倾角投影、±0.1° 双轴电子气泡水平仪，以及 CRC-8 保护的 BLE 5.0 GATT & USB-C Serial 实时数据推送。
- **伴生网页工具（`software/lasertape-sketch/`）**：零安装浏览器打开即用，支持 **WebBLE / WebSerial** 实机接入与**离线模拟测距演示**，自动将连续测量的墙长绘制成带毫米标注的 2D 房间户型草图，实时计算多边形面积（㎡）与闭合误差，一键导出 **SVG 工程图** 与 **CSV 测量笔记**。

---

## 二、核心参数规格 / Technical Specifications

| 项目 Item | 参数 Specification |
| :--- | :--- |
| **主控 MCU** | `ESP32-C3-MINI-1-N4` (RISC-V 160 MHz, 4 MB Flash, BLE 5.0, Native USB Serial/JTAG) |
| **测距传感器 ToF** | `ST VL53L4CX` — 940 nm Class 1 人眼安全红外多目标 ToF，量程 `10 mm – 6000 mm` |
| **辅助瞄准激光 Aiming** | 650 nm 红光二极管，低边 MOSFET 开关 + 68 Ω 硬件限流（`<1 mW` Class 1/2）+ 30 s 自动关断 |
| **电子水平尺 IMU** | `ICM-42688-P` 6 轴陀螺仪+加速度计（兼容 `MPU6050`），双轴 ±0.1° 分辨率，±0.5° 水平锁定 |
| **显示屏 Display** | 1.14 英寸 ST7789V IPS 竖屏（135×240 RGB，SPI2 + PWM 背光） |
| **按键 Controls** | 3 颗快捷测量键：`SW1` 单次/长按连续 · `SW2` 模式切换 · `SW3` 前/后/三脚架基准切换 + `SW4` 复位 |
| **电源与充放 Power** | 5 V USB-C（5.1 kΩ CC 下拉 + ESD TVS）→ `TP4056X`（400 mA）→ 3.7 V 500 mAh 锂电（`DW01A+FS8205A` 保护）→ `ME6211C33` 3.3 V LDO |
| **主板 / 整机尺寸** | PCB `82.0 × 36.0 mm` (2 层 FR-4) / 外壳 `88.0 × 42.0 × 16.5 mm`（后端基准偏移 `88.0 mm`） |
| **预估单台散买成本** | **¥93.40 CNY**（详见 `BOM.csv`，50 台小批量约 ¥62/台） |

---

## 三、仓库目录结构 / Repository Structure

```text
.
├── LICENSE                         # 标准 MIT License (Copyright 2026 Creative Guild Contributors)
├── README.md                       # 本双语说明文档
├── SPEC.md                         # 完整系统架构、引脚映射、协议契约与验证矩阵
├── BOM.csv                         # 淘宝/嘉立创/1688 真实散买物料清单
├── hardware/
│   ├── kicad/                      # KiCad 8/9 工程 (.kicad_pro / .kicad_sch / .kicad_pcb)
│   ├── production/                 # RS-274X Gerber + Excellon 钻孔 + 嘉立创 BOM / CPL
│   └── scripts/                    # 可复现生成脚本与静态 ERC/DRC/生产包校验器
├── enclosure/
│   ├── lasertape-mini-bottom.stl   # 下壳（垂直基准边 + 挂绳孔 + 光窗 + USB-C + M2 定位柱）
│   ├── lasertape-mini-top.stl      # 上壳（1.14" 屏视窗 + 3 按键孔 + 毫米刻度凹槽）
│   ├── lasertape-mini-buttons.stl  # 三联防脱按键帽
│   ├── lasertape-mini-assembly.glb # 6 部件 PBR glTF 2.0 3D 装配模型
│   └── generate_enclosure.py / verify_mesh.py
├── firmware/
│   ├── components/lasertape_core/  # 平台无关纯 C 算法库（卡尔曼/几何/电子气泡/BLE 编解码）
│   ├── main/                       # ESP-IDF v5.x ESP32-C3 驱动与 FreeRTOS 主任务
│   └── test_host/                  # 本机 GCC/CMake 全量核心算法单元测试
└── software/lasertape-sketch/      # TypeScript WebBLE/WebSerial 测量笔记与 2D 户型草图工具
```

---

## 四、快速开始 / Quick Start

### 1. 运行浏览器 2D 户型草图与离线模拟演示 (Web App)
```bash
cd software/lasertape-sketch
pnpm run test         # TypeScript 严格编译 + 协议/几何/导出单元测试
pnpm run start        # 启动本地预览 http://127.0.0.1:4173
```
在浏览器打开 `http://127.0.0.1:4173`：
- 点击 **Run Demo Room** 立即体验 L 型客厅 / 标准主卧 / 木工工作室离线模拟测距演示；
- 使用右侧 **Capture Wall** + 方向按钮手动采点，或通过 **Connect WebBLE / Connect WebSerial** 连接实机；
- 点击 **Export SVG** / **Export CSV** 导出带毫米工程标注线的 2D 户型图纸与测量笔记。

### 2. 编译与测试固件核心算法 / Firmware Build & Host Unit Tests
```bash
# 运行本机 C 单元测试（卡尔曼滤波、基准补偿、面积/体积/勾股、电子水平气泡、BLE CRC-8 协议）
cmake -S firmware/test_host -B firmware/test_host/build
cmake --build firmware/test_host/build
ctest --test-dir firmware/test_host/build --output-on-failure

# 烧录 ESP32-C3（需安装 ESP-IDF v5.2+）
cd firmware && idf.py set-target esp32c3 && idf.py build && idf.py flash monitor
```

### 3. 硬件打样与 3D 打印组装 / Hardware Fab & Assembly Guide
1. **PCB 打样与 SMT**：将 `hardware/production/lasertape-mini-gerber.zip` 上传嘉立创下单 2 层 1.6 mm 哑光黑板，可选配合 `lasertape-mini-jlcpcb-bom.csv` 与 `lasertape-mini-jlcpcb-cpl.csv` 贴片（建议投产前用桌面 KiCad 8/9 打开 `hardware/kicad/lasertape-mini.kicad_pro` 做一次最终人工 ERC/DRC 复核与铺铜重绘）。
2. **外壳 3D 打印**：使用哑光黑 PETG/PLA+ 打印 `bottom.stl` 与 `top.stl`（层高 0.16 mm，免支撑），橙色耗材打印 `buttons.stl`。
3. **总装步骤**：
   - 将 502540 3.7 V 500 mAh 锂电池用双面胶固定于下壳底部腔体，插好 PH1.25 端子 `J2`；
   - 将焊接好 VL53L4CX、650 nm 瞄准激光模组与 1.14" IPS 屏的主板落入下壳 4 颗 M2 定位柱并拧紧螺丝；
   - 将按键帽放入上壳孔位，对准前端光学亚克力窗口与后端挂绳孔合拢上壳并锁紧；
   - 穿入 3 mm 尼龙腕带挂绳，USB-C 接入 5 V 充电并烧录固件即可使用。

---

## 五、安全注意事项与开源声明 / Safety & Originality Notice

1. **激光安全（Laser Safety）**：测距主器件 `ST VL53L4CX` 为 Class 1 人眼安全 940 nm 红外激光；辅助红色瞄准激光二极管（650 nm）串联 `68 Ω` 限流电阻并由 `100 kΩ` 下拉 MOSFET 控制（上电默认关闭、固件 30 秒空闲自动熄灭），请勿拆除限流电阻或直视红光光束，远离儿童眼部。
2. **锂电与电气安全（SELV Power Safety）**：整机工作在安全特低电压（≤ 5 V DC），内置 `TP4056X` 400 mA 恒流限流及 `DW01A+FS8205A` 过充/过放/短路保护；焊接电池端子时严禁反接或短路。
3. **100% 独立原创声明（Originality & License）**：本项目仅汲取便携式激光测距仪品类方向与用户痛点，所有电路原理图、PCB、3D 外壳几何、固件代码、软件界面与文档均为 **100% 独立原创**，不含任何第三方商标、专利外观或受版权保护资产，依据 **MIT License** 开源共享（Copyright © 2026 Creative Guild Contributors）。
