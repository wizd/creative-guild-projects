# SoundCalm Mini — 无循环数字白噪音与风扇助眠仪
# SoundCalm Mini: Non-Looping Procedural White/Pink/Brown Noise Sleep Machine

> **创客公会（Creative Guild · https://guild.vcorp.ai）Batch 3 开源硬件项目 #70**  
> Slug: `digital-white-noise-sleep-machine` · Category: `electronics` · License: **MIT**

---

## 设计灵感与原创声明 / Design Inspiration & Originality

市面上大量廉价助眠白噪音机依赖 10–30 秒短音频循环（MP3/WAV Loop），安静夜里极易听出“循环接缝”让人更加清醒；刺眼的蓝白光 LED 与粗糙按键也会破坏褪黑素分泌。  
受桌面级无循环助眠白噪音品类痛点启发（借鉴 Amazon 热销品类方向如 LectroFan Classic 与 Yogasleep 机械风声的使用场景，**100% 独立原创设计，不含任何第三方商标、Logo 或受版权保护的专有外观**），我们打造了这款完全开源（MIT）的 **SoundCalm Mini**：

Inspired by the user ergonomics and non-looping acoustic goals of desktop sleep machines, **SoundCalm Mini** is a 100% original, MIT-licensed open-source hardware + C11 DSP + WebAudio Studio reference design. It synthesizes 10 sleep soundscapes continuously in real time with zero loop seams, pairs a low-noise I2S Class-D amplifier with a tuned bass-reflex fabric-textured cylindrical enclosure, and uses ultra-dim 595 nm warm amber indicators for nighttime eye safety.

---

## 核心亮点 / Key Features

1. **真正非循环（Non-Looping）实时声学 DSP（C11，零堆分配）**
   - 基于 128 位 `xoshiro128++` 伪随机源（周期 $2^{128} - 1$）与实时滤波器网络合成 **10 种助眠音景**：
     - `0` 纯白噪音（`pure_white`，实测频谱斜率 `+0.20 dB/oct`）
     - `1` Paul Kellet 7 极点粉红噪音（`paul_kellet_pink`，实测 `-2.87 dB/oct`，理论 `-3.0 dB/oct`）
     - `2` 布朗 / 深海浪涌噪音（`brown_deep_ocean`，实测 `-5.94 dB/oct`，理论 `-6.0 dB/oct`，无理数双 LFO 潮汐呼吸）
     - `3–6` 4 档机械电风扇声（桌面静音 / 经典箱扇 / 强力循环扇 / 暖声涡轮，内置 2–3 组细微双二阶叶片与风道共振峰）
     - `7` 窗外轻雨（低通粉红雨幕 + 泊松过程微雨滴共振）
     - `8` 夜雨暴雨与远雷（厚实雨帘 + 随机低频远方滚雷包络）
     - `9` 冬夜壁炉柴火（50–320 Hz 温暖火床 + 火焰摇曳调制 + 泊松随机木柴噼啪微音）
   - 内置 **5 段参数均衡器**（60 Hz / 230 Hz / 910 Hz / 3.6 kHz / 10 kHz，±12 dB）、**低通音调微调**（800 Hz – 18 kHz）、**15 分钟余弦 S 曲线平滑淡出**以及透明 `tanh` 软限幅与 TPDF 抖动，**全音景 0 削波、0 启动爆音**。

2. **Ø88 mm 圆形低噪声声学主板（KiCad 8/9）**
   - **主控**：`RP2040`（双核 Cortex-M0+ @ 133 MHz，原生 PIO I2S 输出；可按同引脚习惯移植 `ESP32-C3`）+ `W25Q16JV` 2 MB QSPI Flash + `12 MHz` 晶振。
   - **音频功放与耳机切换**：`MAX98357AETE+T` I2S D 类数字功放直推 3W 4Ω Ø50mm 全频喇叭，底噪极低；搭配 `PJ-320A` 3.5mm TRS 耳机母座（带 `HP_DET` 插入检测自动拉低功放 `SD_MODE` 静音喇叭）。
   - **极简夜用盲操人机**：正中心 `EC11E` 阻尼编码旋钮（旋转调音量、按压切换音色微调）+ 4 颗静音硅胶轻触键（电源 / 模式 / 定时 30·60·90min / 童锁）+ 4 颗 595 nm 超暗琥珀夜光 LED（串联 4.7 kΩ + 极低占空比 PWM，暗室柔和不刺眼）。
   - **供电与锂电续航**：USB-C 16P（5.1 kΩ CC 电阻 + `USBLC6-2SC6` ESD 防护 + 500 mA PTC 自恢复保险丝）+ `TP4056`（500 mA 线性充电）+ `DW01A/FS8205A` 锂电保护 + `AO3401A` 电源路径切换 + 3.7V 2000 mAh 锂电池（续航 ≥ 16 小时）。

3. **声学倒相孔织物感圆柱外壳（`.stl` / `.glb`）**
   - 外径 Ø96 mm × 总高 65 mm（含旋钮），三件套均为数学验证水密闭合流形网格（0 非流形边、0 退化三角面）：
     - `hardware/enclosure/soundcalm_enclosure_top.stl`（72 道细微织物感竖纹 + 36 槽顶部声学格栅 + 中心旋钮沉槽）
     - `hardware/enclosure/soundcalm_enclosure_bottom.stl`（Ø88 mm PCB 支撑台 + 后置倒相声学腔体 + 底部硅胶防滑垫凹槽）
     - `hardware/enclosure/soundcalm_knob.stl`（Ø24 mm 微滚花阻尼旋钮帽）
     - `hardware/enclosure/soundcalm_mini_assembly.glb`（多材质 PBR 整机装配模型）

4. **浏览器助眠音景混音与预设导出台（`software/soundcalm-studio/`）**
   - 基于 TypeScript + Vite + WebAudio API `AudioWorkletNode`（与 C 固件算法完全同源），支持在浏览器零安装实时试听全部 10 种音景、调节 5 段 EQ / 音调 / 定时 / 琥珀亮度 / 童锁，并一键导出 `soundcalm.preset.v1` JSON 配置或直接生成 C 固件 `soundcalm_config_t` 初始化代码。

---

## 核心参数规格 / Specifications

| 项目 / Parameter | 规格 / Value |
| :--- | :--- |
| 整机尺寸 / Dimensions | Ø96.0 mm × 65.0 mm (PCB: Ø88.0 mm 2-Layer FR-4 1.6 mm) |
| 音频采样与合成 / Audio DSP | 48 kHz 16-bit PCM, `xoshiro128++` Non-Looping, 10 Soundscapes |
| 功放与扬声器 / Amp & Speaker | MAX98357A I2S Class-D -> 3W 4Ω Ø50mm Full-Range + 3.5mm TRS Jack |
| 人机交互 / Controls | EC11E Damped Rotary Encoder + 4 Blind-Tactile Keys + 4× 595nm Amber LEDs |
| 电源与续航 / Power & Battery | USB-C 5V SELV (500 mA PTC) + 3.7V 2000 mAh LiPo (~16h playback) |
| 散买 DIY BOM 成本 / Est. Cost | ¥64.57 CNY (~$8.9 USD, 见 `BOM.csv`) |

---

## 仓库目录结构 / Repository Layout

```text
├── LICENSE                            # MIT License (Copyright 2026 Creative Guild Contributors)
├── README.md                          # 中英双语说明文档
├── BOM.csv                            # 国内淘宝/嘉立创/1688 真实散买物料清单
├── SPEC.md                            # 系统架构与接口契约规范
├── hardware/
│   ├── kicad/                         # KiCad 8/9 原理图 (.kicad_sch) 与 Ø88mm PCB (.kicad_pcb)
│   ├── manufacturing/                 # RS-274X Gerber + Excellon 钻孔 + ZIP + 嘉立创 BOM/CPL
│   ├── enclosure/                     # 3D 打印水密外壳 (.stl) + 整机装配模型 (.glb)
│   └── scripts/                       # 硬件参数化生成、Gerber 导出与静态 ERC/DRC 校验脚本
├── firmware/
│   ├── include/soundcalm_dsp.h        # 便携 C11 音频 DSP 公共头文件
│   ├── src/soundcalm_dsp.c            # 10 种无循环音景 + 5 段 EQ + 15 分钟淡出引擎
│   ├── src/board_rp2040.c             # RP2040 GPIO/旋钮/按键/耳机检测/微光 LED 映射
│   ├── src/main_embedded.c            # 嵌入式主循环入口
│   └── tests/                         # 主机端 5 秒 WAV 渲染测试与 Python FFT 频谱斜率验证
└── software/
    └── soundcalm-studio/              # WebAudio API 浏览器混音台与 5 段 EQ 预设导出工具
```

---

## 快速开始与复现验证 / Quick Start & Verification

### 1. 运行 C 固件主机端 DSP 渲染与频谱验证
```bash
make -C firmware test
```
编译 `soundcalm_dsp.c`（`-std=c11 -O2 -Wall -Wextra -Werror`），生成全部 10 种音景 5 秒 48 kHz 16-bit WAV 文件与淡出测试音频，并自动校验无削波、无爆音、非循环低相关性以及白/粉红/布朗频谱斜率。

### 2. 运行浏览器助眠音景 Studio（WebAudio + 5 段 EQ）
```bash
cd software/soundcalm-studio
pnpm install
pnpm test      # 单元测试 (preset schema & C struct export)
pnpm dev       # 本地启动 http://127.0.0.1:4173 实时试听与导出 JSON
pnpm build     # 构建静态生产包 dist/
```

### 3. 硬件打样、KiCad 复核与 3D 打印组装指南
1. **PCB 打样与贴片**：
   - 将 `hardware/manufacturing/soundcalm_mini_gerber.zip` 上传至嘉立创 PCB（2 层 FR-4，1.6 mm，推荐哑光黑阻焊 + 沉金/喷锡）；SMT 可直接导入 `jlcpcb_bom.csv` 与 `jlcpcb_cpl.csv`。
   - **量产前建议**：在本地安装了 KiCad 8/9 的电脑上打开 `hardware/kicad/soundcalm_mini.kicad_pro`，运行官方 `kicad-cli sch erc` 与 `kicad-cli pcb drc` 复核最终生产规则。
2. **3D 打印外壳**：
   - 使用哑光暖灰/燕麦色 PLA 或 PETG 打印 `soundcalm_enclosure_top.stl`、`soundcalm_enclosure_bottom.stl`（0.2 mm 层高，3 圈外壁，15% 网格填充，免支撑倒置打印顶壳）及 `soundcalm_knob.stl`。
3. **总装步骤**：
   - 将 Ø50 mm 3W 4Ω 全频喇叭压入底座声学腔并用少量硅胶密封边缘，连接 `SPK1`（PH2.0）；
   - 将 3.7V 2000 mAh 锂电池用双面泡棉固定在底座电池区，插入 `J3`（注意红正黑负极性！）；
   - 用 4 颗 M2.5×6 mm 螺丝将 Ø88 mm PCB 固定于底座支撑柱，确保 USB-C 与 3.5 mm 接口对齐侧壁开孔；
   - 扣合织物感上壳，压入阻尼编码器旋钮帽，贴上底部硅胶防滑减震圈即可完成。

---

## 安全注意事项 / Safety Notes

- **安全特低电压（SELV）**：整机仅使用 5V USB-C 供电与单节 3.7V 锂电池，严禁接入高压交流电源。
- **锂电池安全**：请务必选购自带 NTC/保护板的合格 3.7V 聚合物锂电池，安装前用万用表核对 `J3` 端子正负极性，切勿刺穿或挤压电芯。
- **听力保护（特别是婴儿房场景）**：长期整夜播放助眠声时，建议将设备放置在距床头 ≥ 1.5 米处，并使用 Studio 中的「婴儿房柔和低频」预设（低通 ≤ 4.2 kHz，环境声压控制在 50 dBA 以下）。

---

## 开源许可 / License

本项目全部硬件原理图/PCB、3D 外壳模型、C/C++ 固件代码、WebAudio Studio 源码及文档均采用 **MIT License** 开源发布（`Copyright (c) 2026 Creative Guild Contributors`），欢迎自由学习、修改、二次开发与商业衍生，仅需保留版权与许可声明。
