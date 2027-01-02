# GROW-02 远程花园浇水器 — 固件源码、KiCad 8 原理图与完整 BOM 交付报告

> **创客公会项目 #28** · 与上游壳体 **GROW-02 R1**（`20261231-0cae89b6`，`120 × 80 × 50 mm` IP54 DIN 导轨控制盒）机械孔位、面板接口与透明盖板 LED 可视区完全对齐。MIT 许可开源。

---

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/kicad/preview_grow02_controller.svg" alt="PCB 2D 正面 / 布局图（Preview Grow02 Controller）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Preview Grow02 Controller）</sub> | <img src="../hardware/pcb/kicad/preview_sheet_mcu_power.svg" alt="PCB 2D 正面 / 布局图（Preview Sheet Mcu Power）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Preview Sheet Mcu Power）</sub> |
| <img src="../hardware/pcb/kicad/preview_sheet_valve_driver.svg" alt="PCB 2D 正面 / 布局图（Preview Sheet Valve Driver）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Preview Sheet Valve Driver）</sub> |   |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 1. 交付摘要与产物清单

本次在 Git 仓库 `work/repo/`（3 次原子提交，最终 HEAD `0ae059e`）完成了全部 7 项固件功能、双板模块化 KiCad 8 分层原理图、LCSC/整机 BOM，以及主机端 C 测试、真实固件 Web 模拟器与 Playwright 浏览器 E2E 验证。

| 交付产物 | 路径 | 说明 |
|---|---|---|
| **主工程报告** | `output/REPORT.md` | 本报告（架构、验证证据、编译烧录与硬件装配指南） |
| **完整 Git 仓库归档** | `output/repo.bundle` | 含完整固件源码、嵌入式 Web UI、测试套件、KiCad 8 原理图与 BOM（140 KB，可直接 `git clone`） |
| **本轮完整 Diff** | `output/patch.diff` | 本轮全部变更补丁 |
| **仓库元数据** | `output/repo-meta.json` | 分支 `main`、HEAD `0ae059e` 及提交清单 |
| **KiCad 8 原理图（直取包）** | `output/dist/kicad/` | `grow02_controller.kicad_pro` + 3 份 `.kicad_sch` + 3 份矢量预览 `.svg` |
| **完整 BOM（直取包）** | `output/dist/bom/` | `BOM.csv`（87 颗电子料，含立创 LCSC 料号）+ `BOM.md`（含电磁阀/传感器/太阳能/壳体整机清单） |
| **验收截图** | `output/screenshots/` | Web 面板桌面/历史/移动端实机截图 + 3 张 KiCad 原理图渲染预览 |

---

## 2. 功能实现与架构决策（详见 `SPEC.md`）

### 2.1 七大核心功能实现对照

| 需求项 | 核心模块 | 实现亮点 |
|---|---|---|
| **1. ESP32 驱动电磁阀** | `main/valve_ctrl.[ch]` | 支持 4 路低边 N-MOSFET（高电平有效，默认）与常见光耦继电器模块（低电平有效）在 Web 面板在线切换；单次最长超时保护（`max_run_sec`）、全区急停（`valve_ctrl_emergency_stop_all`）、深睡前强制关阀 + `gpio_hold_en` 电平保持 + 硬件 100kΩ 下拉防误动作。 |
| **2. WiFi 配网 + NTP 对时** | `main/wifi_mgr.[ch]`<br>`main/ntp_sync.[ch]` | NVS 持久化凭据，STA 自动重连；无配置/连网失败/长按物理键 3 秒自动启动 `GROW02-Setup-XXXX` SoftAP 配网与周边热点扫描；支持 mDNS（`http://grow02.local`）；基于 ESP-IDF 5.x `esp_netif_sntp` 双源对时（`ntp.aliyun.com` + `pool.ntp.org`），自定义 POSIX 时区（默认 `CST-8`），`RTC_DATA_ATTR` 跨深睡保持同步时间戳。 |
| **3. 土壤湿度传感器读取** | `main/soil_sensor.[ch]` | 4 路电容式传感器全部接 **ADC1**（`GPIO36/39/34/35`，WiFi 并发安全无冲突）；`GPIO25` 驱动 `2N7002 + AO3401A` 高边电源门控，平时彻底断电省 ~20 mA 且防探针电解腐蚀；16 次采样去极值中位均值滤波、每路独立干/湿两点标定（默认 2650/1150 mV）、`<200mV` 短路与 `>3200mV` 断线故障检出。 |
| **4. 智能浇水策略** | `main/irrigation_engine.[ch]` | 每区域独立配置三种策略：`hybrid`（定时触发 + 湿度达标智检跳过记 `skipped_wet` + 极端干旱 `emergency_low_pct` 应急补水）、`moisture`（湿度滞回，低于下限开/达到上限提前停）、`schedule`（2 组独立星期掩码 + `HH:MM` 计划）。内置冷却间隔、雨滴/缺水干接点跳过（`GPIO13`）与 12V 电池低电压（默认 11.2V）硬保护。 |
| **5. Web 控制面板** | `main/api_router.[ch]`<br>`main/web_server.[ch]`<br>`main/web/*` | 零外部 CDN 依赖，经 `EMBED_TXTFILES` 内置 Flash；支持自动/手动全局切换、急停、立即采样、4 路实时湿度表盘与手动开阀、区域策略/定时/标定弹窗、64 条 NVS 掉电持久化浇水历史表（按区筛选与清空）、太阳能深睡配置与 WiFi 扫描（GET 绝不回显明文密码）。 |
| **6. 多区域支持（最多 4 路）** | `main/garden_types.h`<br>`main/irrigation_engine.c` | 全栈原生 4 路数据结构与硬件通道；默认激活 Zone 1–2 对齐 GROW-02 R1 双水口壳体，Zone 3–4 可在 Web 面板一键启用（经右侧 `AUX` PG7 扩展）；默认 `max_concurrent_valves=1` 单阀顺序排队，保护家庭水压与 12V 电池峰值电流，支持调至 1–4 并发。 |
| **7. 太阳能低功耗深度睡眠** | `main/power_mgr.[ch]` | 定时唤醒采样，自动计算 `min(wake_interval_sec, next_schedule - 10s)` 精确唤醒避免错过定时计划；控制盒按键（`GPIO33` EXT0 唤醒）进入 10 分钟 Web 维护窗口且浏览器访问自动续期；低电量进入 3600s 保命长睡；硬件采用 `AP63203WU-7`（Iq 22 µA）降压 + 仅 VBUS 供电 `CH340C`，深睡静态电流约 **40–150 µA**（12V 7Ah LiFePO4 + 10W 光伏板阴雨续航 > 14–30 天）。 |

### 2.2 与上游壳体 GROW-02 R1（`20261231-0cae89b6`）对齐设计

- **双板模块化设计直接匹配壳体柱位**：
  - **Sheet 1：MCU 与太阳能电源载板**（`28 × 51 mm`，孔距 `22 × 45 mm`）→ 原位安装在壳体右侧 ESP32 载板柱位；系统状态绿灯 `D7` 透过透明 PC 盖板可见。
  - **Sheet 2：4 路低边 MOSFET 电磁阀驱动板**（`50 × 36 mm`，孔距 `44 × 30 mm`）→ 原位替换壳体左侧双路继电器柱位；采用 4 颗 `AOD4184A`（40V/50A DPAK）+ `SS34` 续流二极管 + 4 颗蓝光状态灯 `LED1–LED4`，相比机械继电器省去 70 mA/路 线圈保持功耗且可在相同面积内塞入完整 4 路。
  - 若用户已采购成品双路/四路光耦继电器模块，只需在 Web 面板「太阳能与低功耗」页取消勾选“电磁阀高电平驱动”即可无缝兼容。
- **关键假设**：
  - 默认主控选型为 `ESP32-WROOM-32E-N4`（避开所有 Strapping 引脚与 Flash/PSRAM 引脚），同时在 `board_pins.h` 与 `sdkconfig.defaults.esp32s3` 中提供 `ESP32-S3` 完整引脚映射。
  - 默认关闭深度睡眠（`deep_sleep_enabled = false`）方便首次桌面联调与 WiFi 配网，部署户外太阳能后在 Web 面板一键开启。

---

## 3. 验证证据

### 3.1 主机端 C 单元与集成测试（9/9 全部通过）

使用 GCC 12.2.0 在严格告警门禁（`-Wall -Wextra -Werror -O2 -std=gnu11`）下直接编译运行全部固件核心 C 模块（`config_store`, `history_log`, `valve_ctrl`, `soil_sensor`, `irrigation_engine`, `power_mgr`, `wifi_mgr`, `ntp_sync`, `api_router`）：

```bash
GROW02_BUILD_DIR=/workspace/.dev-cache/grow02-host-build ./scripts/run_host_checks.sh
```

结果：`Summary: 9 tests run, 0 failed`（全部 PASS）：
- `test_config_store_defaults_and_persistence` — 默认值、非法参数钳位、NVS 读写往返
- `test_soil_sensor_filter_calibration_and_faults` — 去极值滤波、干湿标定、断线/短路故障检出、采样后自动关断传感器供电、12V VBAT 分压换算
- `test_valve_polarity_and_estop` — MOSFET 高电平 / 继电器低电平极性切换与急停
- `test_moisture_hysteresis_and_cooldown` — 湿度滞回与冷却间隔
- `test_hybrid_schedule_skip_and_sequential_queue` — 智能混合湿润跳过（`skipped_wet`）与 4 路并发=1 顺序排队晋升
- `test_rain_and_low_battery_interlocks` — 雨感跳过与 11.2V 低压即时中止
- `test_history_ring_wraparound` — 64 条环形缓冲写入 80 条的回绕与倒序读取
- `test_solar_deep_sleep_scheduler` — 精确提前 10s 定时唤醒、维护窗口/浇水期阻断深睡、低电 3600s 休眠
- `test_api_router_end_to_end` — 全套 REST JSON API、WiFi 密码零回显安全检查、400/404 错误码

### 3.2 真实固件模拟器 + Playwright 无头 Chromium E2E 验收

通过 `dev-service.mjs run` 拉起链接真实 C 固件核心与 `main/web/` 静态资源的 POSIX HTTP 模拟器 `grow02_sim`，运行 `node tests/e2e_web.mjs`：
- 结果：`E2E_WEB_PASS: All UI interactions verified with 0 console/page errors.`
- 实测路径：验证 4 路卡片渲染 → 切换 `手动 MANUAL` → 开启 Zone 1 电磁阀（模拟器土壤湿度实时上升 32% → 34%）→ 关闭阀并核验历史日志新增记录 → 弹窗启用 Zone 3 并改为纯湿度策略 → 切回 `自动 AUTO` 后引擎自动触发 Zone 3 干燥浇水 → 开启深睡并核验状态条更新 → WiFi 扫描列表点击自动填入 SSID。
- 目检截图：
  - `output/screenshots/web_dashboard_desktop.png`（桌面控制总览与实时浇水态）
  - `output/screenshots/web_history_desktop.png`（64 条历史日志与湿度变化表）
  - `output/screenshots/web_dashboard_mobile.png`（390×844 移动端响应式布局与 Zone 3 自动触发态）

### 3.3 KiCad 8 原理图 S-expression ERC 校验 + BOM 1:1 核对

运行 `python3 hardware/scripts/validate_kicad.py`：
- 结果：`KICAD_ERC_PASS: 3 schematics valid, 824 unique UUIDs, 87 components 100% matched with BOM.csv, 56 nets verified (>=2 pins each, 0 dangling).`
- 已生成 3 张原理图预览图并完成目检：`output/screenshots/schematic_root.png`、`output/screenshots/schematic_mcu_power.png`、`output/screenshots/schematic_valve_driver.png`。

### 3.4 安全与代码卫生门禁

运行 `node "$OVM_DEV/dev-check.mjs" --repo work/repo --clean-export`：
- `gitleaks`：PASS（0 密钥/凭据泄露）
- `shellcheck`：PASS（`scripts/build_idf.sh`、`scripts/run_host_checks.sh` 0 告警）
- `ruff`：PASS（`hardware/scripts/*.py` 0 告警）

---

## 4. 还原仓库、编译烧录与复现步骤

```bash
# 1. 从归档还原完整 Git 仓库
git clone output/repo.bundle grow02-waterer
cd grow02-waterer

# 2. 在本机（无需 ESP32 硬件）运行全套单元测试与原理图/BOM 校验
./scripts/run_host_checks.sh

# 3. 安装 ESP-IDF 5.1+ 后编译并烧录至 ESP32（或 --target esp32s3）
. "$IDF_PATH/export.sh"
./scripts/build_idf.sh --target esp32 --port /dev/ttyUSB0

# 4. 打开 KiCad 8 原理图与立创 BOM
# KiCad 8 打开：hardware/kicad/grow02_controller.kicad_pro
# 立创 SMT 导入：hardware/bom/BOM.csv
```

---

## 5. 已知局限与后续建议

1. **沙箱环境未预装 ESP-IDF Xtensa 交叉工具链与 `kicad-cli`**：本轮所有 C 核心逻辑已通过主机端 GCC 12.2 `-Wall -Wextra -Werror` 严格编译与 9 组单元/集成测试，ESP-IDF 专用胶水文件（`app_main.c`、`web_server.c`、`wifi_mgr.c`、`ntp_sync.c`、`soil_sensor.c`、`power_mgr.c`）严格按 ESP-IDF 5.x 官方头文件 API 编写，首次在装有 ESP-IDF 5.x 的开发机上执行 `idf.py build` 时建议做一次实板交叉编译并验证 `espressif/mdns` 组件自动拉取。
2. **PCB Layout 与实测**：当前交付为完整 KiCad 8 原理图与 BOM，下一步可在 KiCad 8 PCB 编辑器中按 GROW-02 R1 壳体参数（载板 `28 × 51 mm` 孔距 `22 × 45 mm`；驱动板 `50 × 36 mm` 孔距 `44 × 30 mm`）导入网表完成双层板布线（12V 电磁阀走线建议 ≥ 1.2 mm 宽 / 1oz 铜），打样后实测深度睡眠静态电流与电磁阀感性关断波形。
3. **手机端下载提示**：若需在手机浏览器获取本任务原件（如 `repo.bundle`、`BOM.csv` 或截图），可登录 Maker 在 `https://maker.vcorp.ai/web-files?job=20261231-9b051176` 下载。

> 档案使用说明：本交付遵循用户档案中的安全与工程质量标准（零凭据硬编码、完整测试与脱敏输出）。
