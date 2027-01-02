# 青芽 80（Sprout 80）· Phase 2 交付报告（ESP32-C3 固件 + KiCad 7 单层电路 + 内置 Web 配置页）

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/sprout80_esp32c3__3d_top.png" alt="PCB 3D PCBA 正面渲染（76.2×55.88mm · 1层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（76.2×55.88mm · 1层）</sub> | <img src="../hardware/pcb/renders_3d/sprout80_esp32c3__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（76.2×55.88mm · 1层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（76.2×55.88mm · 1层）</sub> |
| <img src="../hardware/pcb/schematic/preview/pcb_single_layer.svg" alt="电路原理图（Pcb Single Layer）" width="420" /><br/><code>原理图</code> <sub>电路原理图（Pcb Single Layer）</sub> | <img src="../hardware/pcb/schematic/preview/schematic.svg" alt="电路原理图（Schematic）" width="420" /><br/><code>原理图</code> <sub>电路原理图（Schematic）</sub> |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 1. 结论与交付总览

已完成创客公会开源项目 #20「智能植物养护器（青芽 80 · Sprout 80）」Phase 2 的全部软硬件工程交付，采用 **MIT 开源授权**，并与上游 Phase 1 三件式壳体（`refs/20261231-4b4044b5`）的电气包络与过线结构对齐：

- **`firmware/`**：完整 ESP32-C3 PlatformIO（Arduino-ESP32）固件工程 + 跨平台 C++17 核心库 `sprout_core` + 本机单元测试（89/89 通过），并已在沙箱中**完成真实 RISC-V 交叉编译**，产出可直接烧录的 4 MB 合并固件镜像（RAM 占用 **14.2%**，Flash 占用 **53.1%**）。
- **`web/`**：零外部依赖的响应式单页 Web 配置与监控台（mDNS `http://plant.local`），经 `web/build_header.py` 压缩为 **7,879 字节 Gzip PROGMEM 头文件**嵌入固件，并通过本地模拟服务 + 无头 Chromium Playwright 端到端测试与桌面/移动端双屏目视验收。
- **`hardware/schematic/`**：KiCad 7 工程、原理图（`.kicad_sch`）、单层 `F.Cu` 简易 PCB（`.kicad_pcb`，2.54 mm 洞洞板网格对齐 + 20 根标注飞线跳线，数学校验 **0 处跨网铜皮交叉**）、BOM、网表 JSON、洞洞板/壳体干仓焊接指南及矢量预览图。
- **`README.md` / `SPEC.md` / `LICENSE`**：完整复现、烧录、配网、Home Assistant / InfluxDB 集成与安全说明。

### `output/` 交付产物清单

| 产物路径 | 大小 | 说明 |
| :--- | :---: | :--- |
| `output/REPORT.md` | — | 本交付报告（主文档） |
| `output/repo.bundle` | 118 KB | 完整 Git 历史归档（`main @ bd5e202`，含 5 个原子提交，0 脏文件） |
| `output/patch.diff` | 499 KB | 本轮全部新增代码与设计的完整 diff |
| `output/repo-meta.json` | 1.5 KB | 分支、HEAD、提交列表与统计元数据 |
| `output/dist/firmware/sprout80_esp32c3_merged.bin` | 1.1 MB | 一键烧录合并镜像（含 `bootloader.bin` + `partitions.bin` + `firmware.bin`，偏移 `0x0`） |
| `output/dist/firmware/{bootloader,partitions,firmware}.bin` | 1.1 MB | 分区独立镜像（供 PlatformIO / OTA 使用） |
| `output/dist/Sprout80-Phase2-MIT.zip` | 1.4 MB | 完整源码 + 原理图 + 预编译固件一体化发布包 |
| `output/screenshots/web_ui_desktop.png` | 131 KB | Web 配置页桌面端验收截图（1280×840） |
| `output/screenshots/web_ui_mobile_lockout.png` | 164 KB | Web 配置页移动端空转锁定告警截图（390×844） |
| `output/screenshots/kicad_schematic_preview.png` | 148 KB | KiCad 7 原理图五分区可视化预览 |
| `output/screenshots/kicad_pcb_single_layer_preview.png` | 154 KB | 单层 `F.Cu` PCB + 飞线布局可视化预览 |

> 如需在手机浏览器直接下载原件，可在任务同步产出后访问 `https://maker.vcorp.ai/web-files?job=20261231-f615a98b`。

---

## 2. 架构与关键工程决策

详细契约见仓库内 `SPEC.md`。核心工程设计如下：

### 2.1 引脚分配与硬件防呆（ESP32-C3-MINI-1）
- **避开 ADC2 WiFi 冲突**：电容式土壤湿度传感器接 **`GPIO0`（`ADC1_CH0`）**，使用 **3.3V** 供电 + `10kΩ / 100nF` RC 滤波，避免 WiFi 开启时 ADC2 不可用及 5V 过压损坏引脚。
- **开机防误抽水与防掉电复位**：水泵控制引脚 **`GPIO4`** 经 `220Ω` 串阻驱动低侧逻辑电平 N-MOSFET（`AO3400A` / 洞洞板替代 `IRLZ44N`），**强制配备 `10kΩ` 栅极下拉电阻**确保 MCU 复位/烧录期间水泵绝对关闭；水泵两端反并 **`1N5819` 续流二极管**；5V 轨就近并 **`470µF/10V` 电解电容 + `100nF`** 防启动瞬间拉低电压导致 ESP32 掉电复位。
- **USB-C PD 5V 握手**：USB-C 母座 `CC1`/`CC2` 各接 `5.1kΩ` 下拉电阻 + `1A PPTC` 自恢复保险丝，确保 Type-C 充电头正常输出 5V。
- **保留原生 USB 与安全 Strapping**：`GPIO18/19` 保留为原生 USB-Serial/JTAG；`GPIO5/6` 为 SSD1306 OLED I2C（`0x3C`，400 kHz）；`GPIO3` 接 DHT22（`10kΩ` 上拉）；`GPIO7` 预留可选水箱低水位浮球开关；`GPIO8` 状态 LED 上拉至 3.3V；`GPIO9` 复用 BOOT/用户键（短按手动浇水/停泵/解锁，长按 5 秒恢复出厂）。

### 2.2 固件核心功能与三重防空转保护
1. **ADC 周期采样（默认每 30 秒）与自动浇水**：每次采样连续采集 16 个 `analogReadMilliVolts` 样本，排序去上下 25% 极值取均值，再按 NVS 中校准的 `adcDryMv` / `adcWetMv` 线性映射为 `0–100%`；同时检测 `<150 mV`（短路）与 `>3150 mV`（开路）故障并屏蔽误浇。低于湿度阈值且冷却期（默认 300 秒）结束后自动启动水泵指定时长（默认 8 秒）。
2. **0.96 寸 SSD1306 OLED 状态显示**：128×64 布局同屏展示土壤湿度大字百分比 + 带阈值刻度的进度条、DHT22 温度/湿度、上次浇水时间（`Never` / `45s ago` / `12m ago` / `2h ago`）、水泵运行倒计时/冷却/空转锁定反白告警，以及 WiFi/AP IP 与 MQTT 状态。
3. **WiFi 上报（MQTT + HTTP）与生态集成**：
   - **MQTT（`PubSubClient`）**：自动发布 `<base_topic>/state` JSON 状态、LWT 遗嘱 `<base_topic>/status`、订阅 `<base_topic>/cmd`（支持 `WATER` / `STOP` / `RESET_LOCKOUT` 及 JSON 指令），并支持 **Home Assistant MQTT 自动发现**（自动注册土壤湿度、温度、空气湿度 3 个 sensor 及水泵运行、空转告警 2 个 binary_sensor）。
   - **HTTP / InfluxDB v2**：支持通用 JSON Webhook（可选 Bearer Token）与原生 **InfluxDB v2 Line Protocol**（`Authorization: Token ...`）。
4. **内置 Web 配置页（mDNS `http://plant.local`）**：无配置或连网超时 25 秒自动拉起 `Sprout80-XXXX` SoftAP（`192.168.4.1`）；全功能支持 WiFi/mDNS、浇水阈值/时长/冷却、防空转上限、一键干/湿 ADC 校准、MQTT/HA、HTTP/InfluxDB 配置，并通过 `POST /api/config` 写入 NVS 实时生效；密码与 Token 下发接口严格脱敏（仅返回 `has_*` 标志位）。
5. **防水泵空转保护（硬上限 60 秒）**：
   - 固件常量 `kHardMaxContinuousRunSec = 60`（60,000 ms），任何配置、Web 手动或 MQTT 远程指令均在参数校验与 `PumpController::tick()` 双重强制夹紧，且通过累计连续运行时长防止短间隔（<5 秒）连发绕过；达到 60 秒立即断泵并进入 `LOCKOUT_DRY_RUN`（`CONTINUOUS_MAX_60S`）。
   - 连续 N 次（默认 3 次）自动浇水后土壤湿度无上升（`<2%`）自动触发 `NO_MOISTURE_RISE` 空转锁定；启用可选 `GPIO7` 浮球开关时低水位立即触发 `WATER_LEVEL_LOW` 锁定。锁定后需人工检查水箱并通过 Web 按钮、MQTT `RESET_LOCKOUT` 或物理按键解除。
6. **NVS 持久化存储**：全部参数及 `lastWateredEpoch` 通过 ESP32 `Preferences` 持久化在命名空间 `sprout80`，重启自动恢复并校验安全边界。

### 2.3 与 Phase 1 壳体（`refs/20261231-4b4044b5`）的假设与适配
- Phase 1 下座干仓台面按 `18 × 24 × 10 mm`（ESP32-C3 SuperMini 类小板）预留，而单层洞洞板原型 PCB（`sprout80_esp32c3.kicad_pcb`）为方便无打板创客手工焊接设计为 `76.20 × 55.88 mm`（2.54 mm 网格）。`hardware/schematic/perfboard_wiring.md` 中同时提供了「外置单层原型板」和「SuperMini + 微型 12×15 mm 泵驱动子板直装 Phase 1 干仓」两种落地装配形态，两者引脚定义与固件二进制完全一致。
- 本次任务依据用户档案中「重工具链工程可验证交付」与零信任安全实践（[P7]），全流程通过独立测试与密钥门禁验证。

---

## 3. 实测验证证据

| 验证项 | 执行命令 | 实测结果 |
| :--- | :--- | :--- |
| **1. C++17 核心逻辑单元测试** | `g++ -std=c++17 -Wall -Wextra -Werror -Ilib/sprout_core lib/sprout_core/*.cpp test/test_core/test_main.cpp -o /tmp/sprout_test_runner && /tmp/sprout_test_runner` | **89 passed, 0 failed**（覆盖 ADC 去极值滤波/故障检测、配置边界夹紧、自动浇水与冷却、60s 硬上限防绕过、连续无回升锁定、浮球开关、32 位 `millis()` 溢出安全、HA/InfluxDB 格式化） |
| **2. ESP32-C3 真实固件交叉编译** | `PLATFORMIO_CORE_DIR=/workspace/.dev-cache/platformio PLATFORMIO_BUILD_DIR=/workspace/.dev-cache/pio-build PLATFORMIO_LIBDEPS_DIR=/workspace/.dev-cache/pio-libdeps /workspace/.dev-cache/pio-venv/bin/pio run -e esp32c3` | **SUCCESS**（耗时 53.56s，0 错误；RAM `14.2%` / 46,460 B；Flash `53.1%` / 1,044,680 B；生成 `bootloader.bin`、`partitions.bin`、`firmware.bin` 及 `sprout80_esp32c3_merged.bin`） |
| **3. Web 配置页 E2E + 视觉验收** | `node "$OVM_DEV/dev-service.mjs" run --cwd work/repo --cmd "node web/dev_server.mjs" --health "http://127.0.0.1:8089/api/status" --test "SHOT_DIR=.../output/screenshots node web/e2e_test.mjs"` | **PASSED**（0 console errors, 0 page errors；验证实时遥测、60s 超限夹紧、MQTT/InfluxDB 切换、手动浇水/停泵、空转锁定告警与一键解锁；桌面端及移动端截图均经目视核验） |
| **4. KiCad 7 语法、ERC 与单层平面 DRC** | `python3 hardware/schematic/verify_kicad.py` | **PASSED**（34 个原理图符号、34 个 PCB 封装、57 段 `F.Cu` 单层铜皮走线且 **0 处跨网交叉**、20 条顶层绝缘飞线标注、23 个网络、0 处 ERC/DRC 违规；原理图与 PCB 矢量渲染 PNG 经目视核验） |
| **5. 安全与代码卫生门禁** | `node "$OVM_DEV/dev-check.mjs" --repo work/repo --clean-export` | **PASSED**（`gitleaks` 0 密钥泄漏，`ruff` 0 告警，缓存已清理） |

---

## 4. 如何从 `repo.bundle` 还原、编译与部署

```bash
# 1. 从归档包无损还原 Git 仓库
git clone output/repo.bundle sprout80-phase2
cd sprout80-phase2

# 2. 编译并烧录 ESP32-C3 固件（PlatformIO）
cd firmware
pio run -e esp32c3 -t upload -t monitor

# 或者直接烧录预编译合并镜像（无需安装编译链）：
esptool.py --chip esp32c3 --port /dev/ttyACM0 --baud 460800 \
  write_flash 0x0 /path/to/output/dist/firmware/sprout80_esp32c3_merged.bin

# 3. 本地无硬件预览 Web 配置页
cd ../web
node dev_server.mjs
# 浏览器打开 http://127.0.0.1:8089
```

---

## 5. 已知限制、沙箱未能完成的环节与下一步建议

以下环节因当前一次性 Linux 沙箱环境限制无法直接执行，特此如实说明：

1. **未在实体 ESP32-C3 硬件与真实水泵上通电实测**：沙箱无 USB 串口硬件、无实体电容式土壤探针/DHT22/SSD1306 OLED/5V 水泵，因此未执行真机烧录、实测 ADC 噪声谱、真实 2.4GHz WiFi/mDNS 局域网解析与实际抽水流量标定。已通过 RISC-V 完整交叉编译 + 89 项核心逻辑单元测试 + 模拟 HTTP API 的 Playwright 端到端测试做最大程度离线验证。
2. **未调用 KiCad 7/8 原生桌面 `kicad-cli` ERC/DRC 引擎**：沙箱未预装 `kicad-cli`，`.kicad_pro` / `.kicad_sch` / `.kicad_pcb` 由确定性脚本按 KiCad 7 S-expression 规范生成，并通过自研 S-expression 解析器 + 电气安全规则检查 + 几何单层无交叉校验 + SVG/PNG 目视核验。

### 推荐下一步动作
1. 将 `output/dist/firmware/sprout80_esp32c3_merged.bin` 烧录至实体 ESP32-C3-MINI-1 / SuperMini 开发板，连接 SSD1306 OLED 与传感器，核验 `http://plant.local` 及干/湿 ADC 基准校准值。
2. 在本机 KiCad 7/8 打开 `hardware/schematic/sprout80_esp32c3.kicad_pro`，执行一次原生 ERC/DRC 检查并根据实际采购的 USB-C 母座/MOSFET 封装微调焊盘后再打样或按 `perfboard_wiring.md` 洞洞板飞线焊接。
3. 装入 Phase 1 青芽 80 壳体前，先完成 Phase 1 要求的 24 小时断电试漏，再通电测试水泵短时点动与 60 秒空转保护锁定流程。
