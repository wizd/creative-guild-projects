# 组装与制造指南 / Assembly & Manufacturing Guide — ESP32-C3 桌面番茄钟（固件 + KiCad PCB）

> **Project**: ESP32-C3 Desktop Pomodoro Timer (Firmware + KiCad PCB) (`esp32-pomodoro-timer`)  
> **Category**: 电子硬件 / Electronics · **Difficulty**: ★★★☆☆ (3/5) · **Est. Cost**: ¥45 (元器件 LCSC 估算)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/assembly.png" alt="装配指引图（Assembly）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly）</sub> | <img src="images/wiring.png" alt="电气接线与布线图" width="420" /><br/><code>Step 02</code> <sub>电气接线与布线图</sub> |
| <img src="images/wiring.svg" alt="电气接线与布线图" width="420" /><br/><code>Step 03</code> <sub>电气接线与布线图</sub> |   |
<!-- ASSEMBLY_VISUALS_END -->

## 项目操作说明 / Build & Print Instructions

# ESP32-C3 桌面番茄钟

一块 50×40 mm 的开源番茄钟：0.96 寸 OLED 显示倒计时，EC11 旋钮操作，4 颗 WS2812B 围着旋钮从绿渐变到红，到点用蜂鸣器播旋律。USB-C 供电和充电，也能用锂电池。固件用 ESP-IDF，硬件用 KiCad 7，生产文件适配嘉立创 SMT。

| 正面 | 背面 |
|---|---|
| ![正面](images/board-top.png) | ![背面](images/board-bottom.png) |

> **状态：rev 1.0，尚未打样。** 设计通过了 ERC/DRC，固件在电脑和 QEMU 里测过，但还没有焊过实物。第一次请先做 5 片小样，按[首板检查](#首板检查)逐项确认后再量产。

## 目录

| 路径 | 内容 |
|---|---|
| `firmware/` | ESP-IDF v5.5 工程 |
| `hardware/` | KiCad 7 工程、`Gerber.zip`、`BOM.csv`、`CPL.csv`、`schematic.pdf` |
| `docs/images/` | 原理图、接线图、装配图、界面图 |
| `SPEC.md` | 架构、接口、测试矩阵 |

## 使用手册

![屏幕](images/screens.png)

| 操作 | 效果 |
|---|---|
| 旋转 | 未运行时每格 ±1 分钟（1–99）。待开始时改的是该模式的默认时长，下次还在；暂停时只改这一段。运行中不响应，防误碰 |
| 短按 | 开始 / 暂停 / 继续 |
| 长按 0.7 秒 | 未运行：工作 → 短休息 → 长休息切换。运行中：跳过当前这段 |
| 按住再右转 | 信息页：WiFi、网页地址、电量。短按返回 |
| 按住 8 秒 | 清除 WiFi，重启进入配网 |
| 休眠时按下 | 唤醒，暂停的进度还在 |

- **流程**：工作 25 分钟 → 短休息 5 分钟，第 4 轮工作后改为长休息 15 分钟，然后重新开始。每段结束后等你按下再继续，也可以在网页里打开「自动开始下一段」。
- **屏幕**：顶部是模式、时钟、WiFi 和电量，中间是倒计时和进度条，底部方块是轮次（实心为已完成）。
- **灯环**：随进度顺时针点亮，颜色绿 → 黄 → 红。暂停时呼吸，到点闪烁 5 秒。
- **休眠**：未在计时且 5 分钟没有操作，进入深度睡眠。**计时运行中不会休眠**，否则到点无法提醒。

### 连 WiFi 和改设置

1. 首次开机，屏幕会显示热点名（`Pomodoro-XXXX`）和 8 位随机密码。用手机连上它。
2. 通常会自动弹出设置页，没弹就打开 `http://192.168.4.1`。
3. 填 WiFi（仅 2.4 GHz）并保存，设备重启后联网对时。之后在信息页查看它的新地址。

<img src="images/web.png" width="320" alt="网页配置">

网页可以改工作、短休息、长休息的时长和轮数，还有亮度、音量、时区、NTP 服务器，也能远程操作。连不上 WiFi 时热点会重新出现。不联网也能正常计时，只是没有时钟。

网页没有登录密码，**同一局域网里的人都能操作它**，请不要映射到公网。WiFi 密码保存在芯片里，网页不会显示它；Flash 没有加密，转让设备前请先清除。

## 烧录

**直接烧录**：用数据线连 USB-C，安装 `pip install esptool`，然后：

```bash
esptool.py --chip esp32c3 write_flash 0x0 pomodoro-v1.0.0-esp32c3.bin
```

合并固件会清掉已保存的设置。识别不到串口时，按住 BOOT、点一下 RST、再松开 BOOT。

**从源码编译**：先[安装 ESP-IDF v5.5](https://docs.espressif.com/projects/esp-idf/zh_CN/v5.5/esp32c3/get-started/index.html)，然后：

```bash
cd firmware
idf.py build
idf.py -p /dev/ttyACM0 flash monitor    # Windows 用 COM3 之类
```

旋钮方向反了，在 `idf.py menuconfig` → Pomodoro 里打开 *Swap knob direction*。

## 电路

[![原理图](images/schematic.png)](hardware/schematic.pdf)

| GPIO | 用途 | 说明 |
|---|---|---|
| 0 | 电池电压 | 1M/1M 分压，ADC1 |
| 1 | 灯环电源开关 | 高电平打开，睡眠时断电 |
| 3 / 4 / 5 | 编码器 A / B / 按键 | IO5 属于 RTC 域，能唤醒深度睡眠（C3 只有 IO0–5 可以） |
| 6 / 7 | I2C SDA / SCL | |
| 10 | 蜂鸣器 | |
| 18 / 19 | USB D− / D+ | 烧录和日志 |
| 20 | WS2812B 数据 | |
| 2 / 8 / 9 | 启动配置脚 | IO9 接 BOOT 按键 |

- **供电**：插 USB 时系统走 VBUS，电池只负责充电；拔掉后 MOSFET 自动切到电池。
- **充电**：TP4056 设为 500 mA，适合 500 mAh 以上电池。更小的电池把 R3 换大：`R3(kΩ) = 1200 / 充电电流(mA)`。
- **保护**：TP4056 本身不带过放和短路保护，所以加了 DW01A + FS8205A。
- **睡眠电流**：按手册估算约 0.1 mA，主要来自 LDO 和 OLED 模块，未实测。

### 用模块搭面包板

![接线图](images/wiring.png)

不打板也能玩：买一块 ESP32-C3 开发板，按图接线，刷同一份固件。IO1 和电池采样可以不接。

## 下单（嘉立创）

1. 上传 `hardware/Gerber.zip`。双层，50×40 mm，1.6 mm，其余默认。
2. 选 SMT 贴片，**正面**，上传 `BOM.csv` 和 `CPL.csv`。64 个贴片、30 种物料都在正面。
3. **在贴片预览里逐个核对方向**，重点看 U1、J1、LS1、D1–D8、U2–U5、Q5。封装零度方向的换算表来自社区，U1、WS2812B、蜂鸣器不在表里。
4. 手工焊接：J2 电池座、J3 排母（插 OLED）、SW1 编码器。位置见[装配图](images/assembly.png)。

> ⚠️ **电池**：J2 左侧（方焊盘，丝印 `+`）是正极。PH2.0 电池线的正负极没有统一标准，插入前用万用表量。接反会烧板，甚至起火。
>
> ⚠️ **OLED**：排母顺序是 GND-VCC-SCL-SDA。市面上也有 VCC-GND 开头的版本，不能直接插。

### 成本

| 项目 | 单台（元） |
|---|---|
| 贴片物料 | 34.3，其中 ESP32-C3 模组 20.4 |
| J2、J3 | 0.7 |
| OLED、EC11、旋钮 | 约 10（估价） |
| **合计** | **约 45** |

元件按 2026-12-31 LCSC 美元单价 × 6.675 折算，不含 PCB、贴片费、运费和电池。**比 ¥35 的目标高约 ¥10**，差距主要在模组。多买几片模组拼单，通常是最有效的降价办法。明细在 `hardware/BOM_full.csv`。

## 首板检查

1. 先不接电池和 OLED。量 3V3、VSYS 对地不短路，再插 USB，3V3 应为 3.3 V。
2. 烧录固件，断电插上 OLED，屏幕应正立显示。
3. 试旋钮方向、短按、长按。灯环应从右上角开始顺时针亮起。
4. 开始后长按跳过，或把时长调成 1 分钟，听旋律音量。
5. 量电池极性后接入，CHG 灯亮，充电电流约 0.5 A。拔掉 USB，设备不应重启。
6. 静置 5 分钟，确认休眠，量电池电流，再按旋钮唤醒。
7. 装进外壳后检查 WiFi 信号。模组天线端不要贴金属，也不要压着电池。

## 开发

```bash
make -C firmware/components/pomo_core/test    # 核心逻辑单元测试，只要 gcc
python3 firmware/test/e2e_qemu.py build-qemu  # 在 QEMU 里启动真固件测 HTTP，用法见文件开头
hardware/build.sh                             # 从脚本重新生成全部硬件文件
```

原理图和 PCB 由 `hardware/scripts/` 生成。直接在 KiCad 里改也可以，但再运行 `build.sh` 会覆盖手工改动。

## 许可

[MIT](LICENSE)。`hardware/lib/` 中的符号和封装来自 KiCad 与乐鑫官方库，沿用 CC-BY-SA 4.0 及其设计例外，见[说明](hardware/lib/README.md)。


---

## 工程验证报告 / Engineering & Verification Report

# ESP32-C3 桌面番茄钟：交付报告

## 结论

固件、KiCad 电路板、嘉立创生产文件和 README 都已完成，7 项固件功能全部实现。**板子还没有打样，固件也没在真芯片上跑过**，建议先做 5 片小样，按 README「首板检查」逐项确认，再给公会批量下单。

两处和需求有出入：

- **成本约 ¥45，超出 ¥35 目标约 ¥10**，还不含 PCB、贴片费、运费和电池。ESP32-C3 模组一项就占 ¥20.4。元件按 LCSC 2026-12-31 美元单价折算；其中 OLED、编码器和旋钮共约 ¥10，是我的估价。
- **计时运行中不会休眠**。照字面 5 分钟无操作就睡，25 分钟的番茄钟会中途睡着、到点不响。所以只在未开始或暂停时休眠，暂停的进度唤醒后还在。

## 下单和上电前必须人工确认

1. **贴片方向**：在嘉立创预览里逐个核对，重点是 U1 模组、4 颗 WS2812B、蜂鸣器、USB 座、二极管和各芯片。方向换算用的是社区表，U1、WS2812B、蜂鸣器不在表里。
2. **电池极性**：PH2.0 电池线的正负极没有统一标准，插入前用万用表量。板上左侧（丝印 `+`）为正。
3. **OLED 脚序**：板子按 GND-VCC-SCL-SDA 设计，VCC-GND 开头的版本不能直插。
4. **三个元件的手册我没看到原文**：蜂鸣器 MLT-8530 的焊盘参照了一块开源板，FS8205A 引脚和 WS2812B-V6 的电平要求来自二手资料。请对照手册看一眼。你的规则 [P23] 要求中国网站只用 test-cn 浏览器，本任务没绑定它，所以我没访问立创的网站。

## 文件

| 路径（`output/` 下） | 内容 |
|---|---|
| `dist/pomodoro-v1.0.0-esp32c3.bin` | 合并固件，从地址 0x0 烧录 |
| `dist/Gerber.zip` `BOM.csv` `CPL.csv` | 嘉立创下单三件套 |
| `dist/BOM_full.csv` `schematic.pdf` | 含手焊件和价格的完整物料表、原理图 |
| `repo.bundle` | 完整 Git 仓库：`firmware/`、`hardware/`、`README.md`、`SPEC.md`、MIT 许可 |
| `screenshots/` | 原理图、板子、接线图、装配图、屏幕、网页 |
| `patch.diff` `repo-meta.json` | 本轮改动和仓库信息 |

## 设计要点

- 固件用 ESP-IDF v5.5，没有第三方组件。计时、显示、输入解码等核心逻辑不依赖硬件，可在电脑上测试。
- 「自定义时间段」按可设置工作、短休息、长休息时长和轮数来实现，另有 25/5、50/10、90/20 三个预设。如果你指的是按钟点排日程，目前没有。
- 需求之外加了：电池过放和短路保护（TP4056 自身没有）、插 USB 时由 USB 直接供电、睡眠时切断灯环电源、USB 防静电。
- 电路图和 PCB 由脚本生成，走线由 freerouting 自动布线，都能用 KiCad 7 打开修改。
- 首次配网用设备自己的加密热点，密码随机并显示在屏幕上。网页没有登录密码，同一局域网的人都能操作，不要映射到公网。

## 验证结果

| 检查 | 结果 |
|---|---|
| 网表核对（KiCad 导出 vs 独立手写） | 42/42 一致 |
| ERC（KiCad 8 检查） | 0 |
| DRC（KiCad 8 检查） | 0 错误、0 未连接、与原理图一致；37 条丝印警告，未处理 |
| 第三方工具重新解析 Gerber | 11 个文件全部识别，板框 50.00×40.00 mm |
| 全新克隆里重新生成硬件文件 | 通过，BOM 和 CPL 逐字节一致 |
| 正式固件编译 | 通过，占用 58% 分区 |
| 单元测试（带内存检查） | 10 组 1168 项通过 |
| QEMU 端到端测试 | 8 项通过：启动、计时、完整周期、旋律触发、设置保存、重启、进入深睡等 |
| 浏览器测试网页 | 手机、窄屏、桌面深色均正常，0 个页面错误；QEMU 里 NTP 对时成功 |
| 密钥扫描、shellcheck、ruff | 通过 |

QEMU 测的是专用编译版本：用模拟有线网代替 WiFi，1 分钟缩成 0.4 秒，蜂鸣器改为日志输出。测试中发现并修复了一个真问题：灯环发送异常会冻住整个计时。

**中断恢复后复核（2026-12-31）**：从 `repo.bundle` 全新克隆，重跑了单元测试、硬件生成（含网表核对、ERC、DRC）、两种固件编译和 QEMU 端到端测试，结果与上表一致。重新生成的 BOM 和 CPL 与交付文件逐字节相同；9 个 Gerber 图层图元完全相同，只有书写顺序和时间戳不同；两个钻孔文件的内容也相同。浏览器测试和 NTP 对时这次没有重跑。代码没有改动。

**没有验证的**：WiFi 连接和配网热点、OLED、灯环、蜂鸣器音量、旋钮手感、电池电量、充电、按键唤醒、天线性能、睡眠电流（按手册估算约 0.1 mA）。沙箱里没有实物，QEMU 也不模拟这些。

## 还原与使用

```bash
git clone repo.bundle pomodoro && cd pomodoro
esptool.py --chip esp32c3 write_flash 0x0 ../dist/pomodoro-v1.0.0-esp32c3.bin   # 直接烧录
cd firmware && idf.py build flash monitor                                      # 或从源码编译，需 ESP-IDF v5.5
make -C components/pomo_core/test                                              # 单元测试，只要 gcc
```

硬件重新生成见 `hardware/build.sh`，端到端测试见 `firmware/test/e2e_qemu.py` 开头。

## 下一步

1. 打 5 片小样，走完「首板检查」，把实测睡眠电流和充电电流补进 README。
2. 想压到 ¥35，先比较模组的批量价；其次可省掉 USB 防静电和电量采样，但省得不多。
3. 外壳还没有设计。天线端要避开金属和电池。

## 其他

- 仓库只在本地，没有推送到任何远端。
- 没有用到你的 Windows 电脑和 Chrome。用户档案里只参考了嘉立创生产包（Gerber/BOM/CPL）这一交付习惯。
