# AutoScan OBD2 — 开源蓝牙/Wi-Fi 汽车 OBD-II 故障诊断与实时行车仪表棒
# AutoScan OBD2: Open-Source BLE/Wi-Fi CAN-Bus Car Diagnostic Scanner

> **Creative Guild (创客公会 · https://guild.vcorp.ai) · Electronics #68**  
> **Slug**: `ble-wifi-obd2-car-scanner` · **License**: MIT License (Copyright 2026 Creative Guild Contributors)

---

## 一、设计灵感与原创声明 / Inspiration & Originality

本项目受亚马逊与沃尔玛车载电子爆款品类（TOPDON TopScan、ANCEL BD310、Hyper Tough OBD2 诊断仪）的真实车主痛点启发：**原厂/商用诊断仪往往闭源、需要年度订阅费、无法导出原始行车日志、或协议黑盒不可扩展**。

**100% 独立原创 MIT 开源声明**：本项目仅借鉴该品类的功能方向与用户体验痛点，所有电路原理图、48×38 mm PCB 布局、防滑拔插 3D 外壳、ESP-IDF CAN/ELM327 固件、Web HUD 仪表台及故障码双语百科均为 **100% 独立原创 MIT 开源设计**，不含任何第三方商标、专有外壳外观或受版权保护的二进制固件。

*Inspired by the real-world driver pain points addressed by popular Amazon & Walmart OBD-II scanners (subscription lock-in, opaque firmware, and missing data export), **AutoScan OBD2** is a 100% independent, clean-room MIT open-source hardware, firmware, enclosure, and browser HUD platform.*

---

## 二、核心亮点 / Key Highlights

1. **车规级 48×38 mm 紧凑 OBD-II J1962 硬件（KiCad 8/9）**
   - **主控**：`ESP32-C3-MINI-1-N4`（RISC-V 160MHz，内置硬件 **TWAI CAN 控制器** + BLE 5.0 + Wi-Fi 2.4GHz + 原生 USB-C 调试）。
   - **CAN 收发与防护**：`SN65HVD230DR`（支持 3.3V 直连，兼容 `TJA1051T/3` 变体）+ `ACT45B-510` CAN 共模扼流圈 + `PESD2CAN` 汽车级总线 ESD 保护；遵循 ISO 15765-4 规范，120Ω 终端电阻通过跳线 `JP1` **默认断开**（仅桌面台架单节点测试时短接）。
   - **车规宽压耐浪涌电源**：`PPTC 500mA` 自恢复保险丝 → `SS34` 防反接肖特基二极管 → `SMBJ18A` 600W TVS 抛负载浪涌钳位 → `MP2451`（36V 宽压输入）12V→3.3V 高效降压电路。
   - **12V 蓄电池电压实时监测**：1% 精密分压电阻（`100kΩ / 15kΩ`）+ `3.3V` 齐纳钳位 + `100nF` RC 滤波接入 `GPIO0 (ADC1_CH0)`，18V 浪涌下 ADC 电压 ≤ 2.35V（安全落于 ESP32-C3 线性区）。
   - **三色状态指示灯**：绿灯（`3V3` 供电健康）、琥珀灯（`GPIO7` CAN 收发脉冲）、蓝灯（`GPIO8` BLE/Wi-Fi 连接状态）。
   - **防滑拔插 3D 外壳**：52×24×50 mm 带防滑侧筋与易拉拔尾盖的 PETG/ABS 外壳（提供水密 `.stl`、双材质 `.glb` 及参数化 `.scad` 源码）。

2. **ESP-IDF C/C++ 完整 ISO 15765-4 / ISO-TP / ELM327 固件**
   - 完整支持 **ISO 15765-4 CAN（500kbps / 250kbps，11-bit / 29-bit）** 帧格式与 **ISO 15765-2 (ISO-TP)** 单帧（SF）、首帧（FF）、流控帧（FC CTS）与连续帧（CF）多帧重组（含乱序/超时/溢出防护）。
   - 兼容 **ELM327 v1.5 AT 命令集**（`ATZ`、`ATI`、`ATE0/1`、`ATL0/1`、`ATS0/1`、`ATH0/1`、`ATSP0/6/7/8/9`、`ATDP`、`ATDPN`、`ATRV`、`ATSAFE1`）及 **BLE GATT (0xFFF0) + Wi-Fi SoftAP (TCP:35000)** 双通道。
   - **Mode 01 实时 PID 解码**：转速（`010C`）、车速（`010D`）、冷却液水温（`0105`）、节气门开度（`0111`）、进气歧管绝对压力 MAP（`010B`）、短期燃油修正 STFT（`0106`）、发动机负荷（`0104`）、进气温度（`010F`）、电瓶电压（`0142` / `ATRV`）。
   - **Mode 03 读码 & Mode 04 安全互锁清码**：完整解析 `P/C/B/U` 故障码；执行 Mode 04 清码前**强制校验发动机熄火通电（KOEO：RPM = 0 且车速 = 0）且显式确认 `ATSAFE1`**，防止行车或运转中误清码。

3. **深色车载 HUD 仪表台与双语 DTC 百科（`software/autoscan-web/`）**
   - 支持 **Web Bluetooth（BLE GATT）**、**Wi-Fi 桥接（WebSocket）** 以及 **内置离线行车模拟模式**（无需真车即可一键体验城市通勤、高速巡航、熄火通电 KOEO、多缸失火/过热故障注入 4 种工况）。
   - 实时转速 / 水温 / 电瓶电压 SVG 表盘 + 6 项辅助 PID 卡片 + 单轴交互式遥测趋势图（带鼠标悬停十字线与读数提示）。
   - 内置 **54 条高频 P0xxx / C0xxx / B0xxx / U0xxx 中英双语故障码百科**（含常见成因与排查建议）、ELM327 原始终端控制台及 **CSV / JSON 行程日志一键导出**。

---

## 三、技术规格 / Technical Specifications

| 项目 / Spec | 参数 / Value |
| :--- | :--- |
| PCB 尺寸 / Dimensions | `48.0 × 38.0 mm`, 2-Layer FR-4, 1.6 mm, 1 oz Cu, Matte Black HASL |
| 接口 / Connector | 标准 OBD-II J1962 16-Pin 弯针公头 + USB Type-C (烧录/调试) |
| 主控芯片 / MCU | ESP32-C3-MINI-1-N4 (160 MHz RISC-V, 4 MB Flash, HW TWAI, BLE 5.0, Wi-Fi) |
| CAN 收发器 / Transceiver | SN65HVD230DR (3.3V) + ACT45B-510 共模电感 + PESD2CAN ESD |
| 输入电压 / Input Supply | 9V–16V DC 标称（MP2451 36V 耐压 + SMBJ18A 600W TVS + SS34 防反接 + 500mA PPTC） |
| 支持协议 / Protocols | ISO 15765-4 CAN (11-bit/29-bit, 500kbps & 250kbps), ELM327 v1.5 AT |
| 3D 外壳材料 / Enclosure | PETG 或 ABS（耐车内高温 ≥ 85 °C；**切勿使用 PLA**） |
| 单套散买 BOM 成本 | 约 **¥38.31 CNY**（含 2 层板打样折算与 3D 打印外壳，共 22 项物料，详见 `BOM.csv`） |

---

## 四、快速上手与组装指南 / Build, Assembly & Usage

### 1. 硬件打样与外壳打印
1. 将 `hardware/kicad/fabrication/autoscan-obd2-gerbers.zip` 上传至嘉立创（JLCPCB）打样 2 层 1.6mm FR-4 PCB。
2. 如需贴片，直接上传 `hardware/kicad/fabrication/jlcpcb-bom.csv` 与 `jlcpcb-cpl.csv`（已匹配全部 LCSC 料号与坐标）。
3. 手工焊接直插 J1962 16-Pin OBD-II 公头；**注意：`JP1` 120Ω 终端电阻跳线在实车使用时保持断开（OPEN）**。
4. 使用 PETG/ABS 打印 `hardware/enclosure/autoscan_obd2_body.stl` 和 `autoscan_obd2_cap.stl`（0.2mm 层高、3 圈壁厚、25% 填充），用 2 颗 M2×6mm 螺丝固定 PCB 后扣紧尾盖。

### 2. 固件测试与烧录
- **宿主机 C11 单元测试（无需 ESP-IDF）**：
  ```bash
  cmake -S firmware/tests -B firmware/tests/build
  cmake --build firmware/tests/build
  ctest --test-dir firmware/tests/build --output-on-failure
  ```
- **ESP32-C3 交叉编译与烧录（需本机安装 ESP-IDF v5.x）**：
  ```bash
  cd firmware
  idf.py set-target esp32c3
  idf.py build flash monitor
  ```

### 3. 启动浏览器车载 HUD 仪表台
```bash
cd software/autoscan-web
pnpm install
pnpm run test      # 运行 Vitest 协议与模拟器单元测试
pnpm run dev       # 启动本地 HUD（默认打开离线行车模拟模式）
pnpm run build     # 生成可离线静态托管的 dist/
```

---

## 五、安全注意事项 / Safety & Electrical Compliance

1. **严禁行车中操作清码与分心看屏**：所有故障码清除（Mode 04）必须将车辆安全停稳、**熄火后仅打开点火开关通电（KOEO，Ignition ON / Engine OFF）** 执行。
2. **严禁误插 120Ω 终端跳线**：现代汽车 CAN 总线两端已内置 2×120Ω（并联 60Ω）终端电阻，接入实车 OBD-II 口时 `JP1` 必须保持断开。
3. **车内耐温安全**：夏季车厢温度可达 70–85 °C，外壳务必采用 PETG / ABS / 尼龙打印，切勿使用低软化点 PLA。
4. **特低电压与限流规范**：本设备仅面向 12V 乘用车 OBD-II 诊断口（SELV 安全特低电压），严禁直接接入 24V 商用重卡（除非将 TVS 更换为 SMBJ30A 并重新核算分压比）。
5. **故障码仅作辅助排查**：涉及安全气囊（SRS `B0xxx`）、制动（ABS `C0xxx`）或发动机故障灯闪烁（严重失火 `P0300`）时，请立即停车并交由持证汽修技师处理。

---

## 六、开源协议 / License

本项目采用 **MIT License** 开源，详见根目录 `LICENSE` 文件。  
Copyright (c) 2026 Creative Guild Contributors.
