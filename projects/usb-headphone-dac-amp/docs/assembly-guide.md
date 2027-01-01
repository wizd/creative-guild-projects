# HiFiDesk DAC — 桌面 Hi-Fi USB-C 解码耳机放大器

**HiFiDesk DAC: 32-Bit / 384 kHz USB-C Audiophile Headphone DAC & Pre-Amp**

- **Creative Guild Project**: Batch 3 #71 (`slug: usb-headphone-dac-amp`, Category: `electronics`)
- **License**: [MIT License](./LICENSE) (`Copyright (c) 2026 Creative Guild Contributors`)
- **Originality Statement**: Inspired by the popular Amazon/Walmart desktop USB-C Hi-Fi DAC & headphone amplifier category (e.g., compact desktop DAC/amp form factors), **100% independently designed from scratch** (original 4-layer KiCad schematics/PCB, parametric CAD enclosure, C++17 Biquad/BS2B DSP firmware, and browser PEQ studio). Contains zero third-party logos, trademarks, or copyrighted industrial designs.

---

## 1. 核心亮点 / Key Highlights

- **4 层数模严格分区低噪声 PCB（92 × 68 mm）**：左半区纯数字域（USB-C + SA9123L + 双晶振 + RP2040），右半区纯模拟域（PCM5102A + OPA1656 + 双路 BUF634A + OMRON 继电器），内层 `In1.Cu` 数模地分离并在 PCM5102A 正下方单点星形桥接（`R_STAR1`）。
- **独立超低噪声供电树**：双颗 **TI TPS7A2033**（6.5 µVrms）分别隔离供给 `DVDD_3V3` 与 `AVDD_3V3`；**LM27762** 低噪声负压电荷泵 + 双路 LDO 生成干净的 `±5V` 模拟耳放双电源。
- **16Ω–300Ω 全阻抗大推力耳放 + 继电器防冲击静音**：TI **OPA1656**（2.9 nV/√Hz FET 输入运放）复合 **双路 BUF634A**（250 mA 缓冲级），配合前置 **6.35mm + 3.5mm 耳机孔**、后置 **镀金双 RCA 线路输出**、**ALPS RK097** 模拟电位器（30mm 滚花大旋钮）、**硬件高/低增益拨动开关（0 dB / +10 dB）**，以及 **OMRON G6K-2F-Y-DC5** 2.5 秒开机延时静音 + TLV803E 掉电瞬断保护。
- **硬件 10 段参量均衡（PEQ）+ BS2B 护耳交叉馈送（C++17）**：64-bit TDF-II 双二阶滤波引擎（扫频实测精度误差 `< 2.5e-7 dB`）、防溢出软限幅与 Q1.31 饱和保护、BS2B 交叉馈送（减少头中效应与听觉疲劳）、采样率 LED 指示及 CRC-16/CCITT 校验的 WebHID/WebSerial 协议。
- **浏览器对数频响 PEQ 编辑器（`software/hifidesk-eq/`）**：20 Hz – 20 kHz 可交互拖拽节点对数曲线、内置 Harman 2018 / 中性监听 / 人声增强 / IEM 低频 / Flat 预设、支持标准 **AutoEQ / EqualizerAPO 文本导入与导出**、WebSerial 实时同步与内置虚拟 DAC 模拟器。
- **桌面斜角 CNC 风格开源外壳**：完整水密可打印 `.stl` 零件包 + 多材质 PBR `.glb` 装配模型（适配 FDM/SLA 3D 打印或 CNC 铝合金加工）。

---

## 2. 技术规格 / Technical Specifications

| 指标 / Parameter | 规格 / Specification |
| :--- | :--- |
| USB 音频接口 / USB Audio | USB-C UAC 1.0/2.0 异步传输，支持 44.1 kHz – 384 kHz / 32-bit PCM（SA9123L + 22.5792/24.576 MHz 双晶振） |
| 解码芯片 / DAC Chip | TI PCM5102APWR（112 dB SNR，-93 dB THD+N，2.1 Vrms 直出） |
| 耳机放大级 / Headphone Amp | TI OPA1656 + 2× TI BUF634A 复合电流缓冲，±5V 独立模拟供电 |
| 适配阻抗 / Headphone Impedance | 16 Ω – 300 Ω（输出阻抗 `< 0.15 Ω`，硬件拨动开关 Low 0 dB / High +10 dB） |
| 音频输出 / Outputs | 前置 6.35mm TRS + 3.5mm TRS（G6K-2F 防冲击继电器保护）；后置双 RCA 线路输出 |
| 硬件 DSP / Embedded DSP | RP2040 10-Band RBJ Biquad PEQ（PK/LSC/HSC/LP/HP）+ BS2B Crossfeed + 软限幅防溢出 |
| 供电与安全 / Power & SELV Safety | USB-C 5V SELV 供电，1.1A PPTC 自恢复保险丝 + SMBJ5.0A TVS + USBLC6-2SC6 ESD |
| PCB 尺寸与工艺 / PCB Spec | 92.0 × 68.0 mm，4 层 FR4 1.6mm（JLC04161H-7628，沉金 ENIG） |
| 外壳尺寸 / Enclosure Size | 98.0 × 74.0 × 30.9 mm（含桌面倾角底座与 30mm 36 齿滚花大旋钮） |
| 单套 DIY 散买估算成本 / Est. BOM | 约 **¥268.20 CNY**（见 [`BOM.csv`](./BOM.csv)） |

---

## 3. 快速上手与复现指南 / Quick Start & Reproduction

### 3.1 硬件制板与外壳制作 / Hardware & Enclosure
1. **PCB 打样与贴片**：将 `hardware/fab/hifidesk-dac-gerbers.zip` 直接上传至嘉立创（4 层板、1.6mm、JLC04161H-7628 阻抗层压、沉金）；如需 SMT 贴片，直接导入 `hardware/fab/jlcpcb-bom.csv` 与 `hardware/fab/jlcpcb-cpl.csv`。
2. **KiCad 原理图与 PCB 查阅**：使用 KiCad 8 或 KiCad 9 打开 `hardware/kicad/hifidesk-dac.kicad_pro`。
3. **外壳 3D 打印**：使用 `hardware/enclosure/` 下的 `hifidesk-chassis-bottom.stl`、`hifidesk-chassis-top.stl`、`hifidesk-front-plate.stl` 与 `hifidesk-volume-knob.stl`（推荐层高 0.16mm，PETG/ASA 或光敏树脂打印，底部安装 4 颗 M3 铜柱与防滑硅胶垫）。
4. **重新生成与自检**：
   ```bash
   python3 hardware/scripts/generate_kicad_and_fab.py
   python3 hardware/scripts/verify_kicad_and_fab.py
   python3 hardware/enclosure/generate_enclosure.py
   ```

### 3.2 固件编译与 DSP 单元测试 / Firmware Build & Tests
```bash
cmake -S firmware -B firmware/build -DCMAKE_BUILD_TYPE=Release
cmake --build firmware/build -j4
ctest --test-dir firmware/build --output-on-failure --verbose

# 运行宿主 DSP 模拟 CLI（输出 Harman 2018 频响点 JSON）
./firmware/build/hifidesk-dsp-cli --preset harman --rate 384000
```

### 3.3 浏览器 PEQ 编辑器 / Browser Parametric EQ Studio
```bash
cd software/hifidesk-eq
npm run build      # 编译 TypeScript -> dist/
npm run test:unit  # 运行 RBJ 滤波、AutoEQ 导入导出、CRC-16 协议单元测试
npm run serve      # 启动本地预览 http://127.0.0.1:4173
```
在支持 WebSerial 的浏览器（Chrome / Edge）中点击 **Connect USB DAC (WebSerial)** 即可将 10 段 PEQ 与 Crossfeed 实时写入 HiFiDesk DAC；未接硬件时自动运行于内置 **Virtual DAC Simulator** 演示模式。

---

## 4. 电气安全与听觉保护注意事项 / Safety Notes

1. **安全特低电压（SELV）规范**：本机仅由标准 5V USB-C 接口供电（禁止接入高压或非标快充强诱骗电源），输入端已配置 1.1A PPTC 自恢复过流保护与 5.0V TVS 瞬态抑制二极管。
2. **高灵敏度入耳耳机（IEM）护耳提示**：插拔或更换高灵敏度低阻入耳耳机前，请先将金属音量旋钮逆时针旋至最小，并将前置拨动开关置于 **LOW（0 dB）** 档位；仅在驱动 150Ω–300Ω 高阻头戴耳机时切换至 **HIGH（+10 dB）** 档位。
3. **开机防冲击延时**：上电后 OMRON G6K-2F 继电器将保持耳机端静音 2.5 秒，待 `±5V` 模拟电源稳定后自动吸合，避免开机冲击声损坏振膜。

---

## 5. 开源协议 / License

本项目采用 **MIT License** 开源，详见 [`LICENSE`](./LICENSE)。欢迎自由复刻、改进与分享！
