# GUILD 16 · 创客公会 #23 WiFi 像素时钟固件与硬件原理图交付报告

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

![电路原理图（Schematic Preview）](../hardware/pcb/kicad/schematic_preview.svg)

*电路原理图（Schematic Preview）*


## 软件与界面截图 / Software & UI Screenshots

![软件与控制台界面（Desktop）](images/desktop.png)

*软件与控制台界面（Desktop）*
<!-- PCB_UI_VISUALS_END -->

## 一、交付结论与产物清单

已完成 **GUILD 16（创客公会项目 #23）** WiFi 像素时钟的完整 **ESP-IDF 5.x + C 固件源码仓库**、**离线 Web 控制面板与 AP 配网强制门户**、**KiCad 8 控制器原理图** 与 **嘉立创/LCSC 生产级 BOM**，并与上游已完成壳体（任务 `20261231-e47ca87c`，`180 × 180 × 30 mm` 机身、16×16 刚性 WS2812B 矩阵、左上 `55 × 29 × 11 mm` 主控仓、右下 `50 × 27 × 12 mm` 电源仓、5V/3A 供电预算及合壳无外部 USB 约束）完整对齐。

| 交付文件 | 路径 | 说明 |
| :--- | :--- | :--- |
| **主报告** | `output/REPORT.md` | 本文档 |
| **完整 Git 归档** | `output/repo.bundle` | 完整提交历史（4 个原子提交，HEAD `1b8ad70`，MIT 许可） |
| **仓库元数据** | `output/repo-meta.json` | 分支、HEAD、提交清单与统计信息 |
| **本轮变更补丁** | `output/patch.diff` | 本次开发全部代码与硬件文件 Diff |
| **源码压缩包** | `output/dist/guild16-clock-v1.0.0.tar.gz` | 一键解压即用的完整仓库包（含固件 + KiCad + BOM + 模拟器） |
| **KiCad 8 原理图** | `output/dist/guild16_clock.kicad_sch`（及 `.kicad_pro`、`sym-lib-table`、`schematic_preview.svg`） | 内嵌完整 `lib_symbols`，KiCad 8.0+ 开箱即用 |
| **生产与装配 BOM** | `output/dist/BOM.csv` / `output/dist/BOM.md` | 42 颗 PCB 器件（含立创 LCSC 料号）+ 免画板方案 + 壳体耗材对照 |
| **可视化验收截图** | `output/screenshots/*.png` | Web 控制面板（数字时钟 / 彩虹动画 / 火箭像素画板）、手机端 AP 配网门户、KiCad 原理图矢量渲染（共 5 张） |

> 若需在手机浏览器下载原件，可在任务完成后登录 Maker：`https://maker.vcorp.ai/web-files?job=20261231-52320a77`

---

## 二、架构设计与关键工程决策（详见仓库 `SPEC.md`）

### 1. 固件分层架构（ESP-IDF 5.x + C11）
- **纯 C11 平台无关核心库 (`firmware/components/clock_core/`)**：零动态分配、全定点整数运算，同时编入 ESP32-S3 固件与本机测试/模拟器。
  - `matrix_map.c`：16×16 坐标映射，支持蛇形（Serpentine）/逐行（Progressive）、横/纵向优先、4 个首灯角、0°/90°/180°/270° 旋转，全 64 种组合已做双射数学证明。
  - `power_limiter.c`：**Perceptual Gamma 2.2 + 逐帧软件限流器**。针对上游壳体 5V/3A（15 W）与 256 颗灯全白 15.36 A 的供电矛盾，出厂默认亮度 30%（`76/255`）、**默认 LED 电流上限 `1800 mA`**（Web 可调 `300–2400 mA`），超限时自动等比例缩放亮度，为 ESP32-S3 WiFi 发射峰值与散热留足余量。
  - `clock_render.c` + `pixel_font.c`：3×5 / 4×6 / 5×7 点阵字体，3 套数字表盘（Stacked 双行大字、Compact 单行+星期条、Minimal 5×7 极简），支持 12/24 小时制、秒进度条、冒号闪烁、未对时角标提示，以及 AP 配网 / WiFi 连接 / OTA 进度条（0–100%）全屏状态指示。
  - `pixel_anim.c`：6 种零浮点实时动画（彩虹波浪、复古等离子、黑客矩阵雨、像素壁炉火、闪烁星空、律动红心），速度 1–10 可调。
  - `custom_pattern.c` + `config_codec.c`：16×16 RGB888 自定义图案（1536 字符 Hex 编解码 + 6 套内置预设：`guild16` / `smiley` / `invader` / `rocket` / `heart` / `coffee`）与零外部依赖的严格 JSON 配置编解码器。
- **ESP-IDF 5.x 硬件与网络子系统 (`firmware/components/led_strip_rmt/` + `firmware/main/`)**：
  - **WS2812B 驱动 (`led_strip_ws2812.c`)**：基于 ESP-IDF 5.x 新一代 `driver/rmt_tx.h`（10 MHz 时钟 + DMA + 自定义 bytes/copy 编码器，GRB 序 + 80 µs 复位锁存），杜绝 WiFi 并发传输闪屏。
  - **WiFi 配网与闭壳盲恢复 (`wifi_manager.c`, `app_main.c`)**：STA 连网失败自动切 AP+STA 热点 `GUILD16-XXXX`（`192.168.4.1`），内置 UDP 53 端口 Captive Portal DNS 劫持与 iOS/Android/Windows 强制门户跳转 + mDNS（`http://guild16.local`）。针对**合壳后无外部按键与 USB 口**的痛点，加入 **5 秒内连续通断 DC 电源 3 次强制进入 AP 配网模式**（NVS 启动计数器，稳定运行 5 秒自动清零），同时支持板载 `SW1 (GPIO0)` 长按 5 秒重置。
  - **NTP 自动对时 (`ntp_service.c`)**：ESP-IDF 5.x `esp_netif_sntp` 多服务器配置（`ntp.aliyun.com` / `cn.pool.ntp.org` / `pool.ntp.org`），支持 POSIX 时区热更新与一键强制同步。
  - **离线 Web 控制面板 (`web_server.c`, `main/web/index.html`, `portal.html`)**：零外部 CDN，直接经 `EMBED_TXTFILES` 内嵌 Flash，提供 16×16 实时预览、功耗限流仪表条、模式/表盘/动画切换、在线点击拖拽画板、时区/矩阵走线校准与 OTA 升级。
  - **双槽 OTA + 自动回滚 (`ota_service.c`, `partitions.csv`, `sdkconfig.defaults`)**：适配 ≥4 MB Flash 的 `ota_0`/`ota_1` 双槽分区；支持浏览器直接上传 `.bin` 流式刷写（`POST /api/ota`，校验 `0xE9` 魔数并在 LED 矩阵实时绘制进度条）与 URL 拉取（`POST /api/ota/url`）；启用 `CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE=y`，新固件稳定运行 5 秒后自动确认有效，崩溃则自动回滚。

### 2. KiCad 8 原理图与硬件设计 (`hardware/kicad/` & `hardware/bom/`)
- **主控与尺寸假设**：围绕 `ESP32-S3-WROOM-1-N8R2` 设计紧凑控制器原理图（建议 2 层 PCB ≤ `52 × 28 mm`，低矮卧装电解电容，总高 ≤ 10 mm，匹配背壳左上 `55 × 29 × 11 mm` 限位腔）；同时在 `BOM.md` 中给出了**免画板现成紧凑开发板替代方案**。
- **电源与隔离保护**：DC 5.5×2.1 mm 入口 → `F1 (3A PTC)` → `Q1 (AO3407A)` 低压降 P-MOS 防反接 → `D1 (SMBJ5.0A)` TVS → `C1 (1000µF)` 主储能；USB-C 初始烧录口 `J2` 经 `U4 (USBLC6-2SC6)` ESD 与双肖特基 **`D3/D4 (SS14)` 电源 ORing 隔离**进入 `U2 (AMS1117-3.3)`，确保插电脑 USB-C 烧录时**不会向 16×16 LED 灯板反灌大电流**。
- **可靠 WS2812B 电平驱动**：`GPIO4` 经 `R8 (10k)` 下拉（防上电乱闪）→ `U3 (SN74AHCT1G125)` 3.3V→5.0V 电平转换 → `R12 (330Ω)` 串联匹配 → `J3 (JST-XH 3P)` + 就近 `C11 (470µF)` 退耦。
- **扩展预留**：板载状态灯 `D2 (GPIO2)`、BOOT/RESET 轻触开关 `SW1/SW2`、UART0 调试口 `J4`、I2C 环境光传感器扩展口 `J5 (GPIO8/9, BH1750)`。
- **用户档案复用说明**：遵循用户档案中 ESP32-S3 工程化开发、KiCad/嘉立创 LCSC 料表规范与上游 MIT 署名（`创客公会 GUILD 16 contributors`）偏好。

---

## 三、实测命令与验证证据

全部自动化检查均在最终提交 HEAD (`1b8ad70`) 上通过：

| 验证项 | 执行命令 | 实测结果 |
| :--- | :--- | :--- |
| **1. `clock_core` 纯 C11 单元测试 (ASan + UBSan)** | `cmake -S work/repo/tests/host -B /workspace/.dev-cache/guild16-host-build && cmake --build /workspace/.dev-cache/guild16-host-build && /workspace/.dev-cache/guild16-host-build/test_clock_core` | **PASS** — `ALL TESTS PASSED (33140 checks)`，GCC 12.2 `-Wall -Wextra -Werror -Wpedantic -fsanitize=address,undefined` 0 警告 0 内存/未定义行为错误 |
| **2. ESP-IDF 固件 C 源码严格编译检查** | `bash work/repo/tests/idf_compile_check/run_compile_check.sh` | **PASS** — 全部 8 个 ESP-IDF C 文件（`led_strip_ws2812.c`、`app_state.c`、`wifi_manager.c`、`ntp_service.c`、`ota_service.c`、`web_server.c`、`display_task.c`、`app_main.c`）在 GCC `-Wall -Wextra -Werror` 下 0 错误 0 警告（实测提前捕获并修复了 `wifi_manager.c` 缺失 `<stdlib.h>` 的问题） |
| **3. Web 控制面板 + AP 配网门户 E2E 与目视验收** | `node "$OVM_DEV/dev-service.mjs" run --cwd work/repo --cmd "node tools/web-sim/server.mjs" --health "http://127.0.0.1:8787/health" --test "SHOT_DIR=.../output/screenshots node tests/e2e/web_ui.spec.mjs"` | **PASS** — Playwright 无头 Chromium（桌面 1280×860 + 手机 390×844）0 console/page errors；验证真实 C 引擎渲染时钟/动画/火箭预设、软件限流条实时触发（`1769 mA / 1800 mA (已限流)`）、Mock `.bin` OTA 上传、AP 扫描填表与 `/generate_204` 302 重定向；4 张截图已通过 Read 目视确认 |
| **4. KiCad 8 原理图 S-expr / 连通性 / ERC / BOM 校验** | `python3 work/repo/tools/kicad_validate.py` | **PASS** — 42 颗 BOM 器件、51 个电源/Flag 符号、92 条连线、23 个节点、18 个全局网络标签；**0 悬空导线、0 未连接引脚、0 ERC 电源驱动错误、BOM.csv 42/42 位号 100% 匹配**；矢量渲染 PNG 已目视复核并消除所有标签重叠与跨线 |
| **5. 密钥扫描与代码卫生门禁** | `node "$OVM_DEV/dev-check.mjs" --repo work/repo --clean-export` | **PASS** — `gitleaks` 0 泄露、`shellcheck` clean、`ruff` clean、已清理缓存目录 |

---

## 四、如何从 `repo.bundle` 还原、编译与部署

### 1. 还原完整 Git 仓库
```bash
git clone output/repo.bundle guild16-clock
cd guild16-clock
```
（或直接解压 `output/dist/guild16-clock-v1.0.0.tar.gz`）

### 2. 使用 ESP-IDF 5.x 编译并烧录到 ESP32-S3
```bash
. ~/esp/esp-idf/export.sh
cd firmware
idf.py set-target esp32s3
idf.py menuconfig      # 可选：核对 GPIO4 / 限流 1800mA / 时区 CST-8
idf.py build           # 生成 build/guild16_clock.bin（首次会自动拉取 espressif/mdns）
idf.py -p /dev/ttyACM0 flash monitor
```

### 3. 本地运行 C 引擎驱动的 Web UI 模拟器（无需开发板）
```bash
cmake -S tests/host -B tests/host/build && cmake --build tests/host/build
SIM_CLI_PATH=./tests/host/build/sim_cli node tools/web-sim/server.mjs
# 浏览器打开 http://127.0.0.1:8787 （配网门户：http://127.0.0.1:8787/portal）
```

### 4. 打开 KiCad 8 原理图与导入 BOM
- 用 **KiCad 8.0+** 打开 `hardware/kicad/guild16_clock.kicad_pro` → `guild16_clock.kicad_sch`（所有符号均已内嵌于 `lib_symbols`，不依赖缺失库）。
- 直接将 `hardware/bom/BOM.csv` 上传至立创商城/嘉立创 SMT 核价或按 `hardware/bom/BOM.md` 采购散件。

---

## 五、本沙箱未覆盖环节（如实说明）与下一步建议

### 本沙箱无法执行的环节
1. **未产出可烧录的 ESP32-S3 二进制 `.bin`**：当前沙箱未预装 `ESP-IDF 5.x` 与 `xtensa-esp32s3-elf-gcc` 交叉编译工具链（无 `sudo` 权限安装系统包），因此无法执行 `idf.py build` 生成最终 ELF/BIN。已通过本机 GCC + ASan/UBSan 单元测试与 ESP-IDF 5.x API 桩编译检查最大限度保障代码正确性，仍需在安装 ESP-IDF 5.x 的环境实跑一次 `idf.py build` 确认链接与 `sdkconfig` 选项。
2. **未执行官方 `kicad-cli sch erc` 与 PCB Layout（`.kicad_pcb` / Gerber）**：当前沙箱未安装 KiCad 软件，且本次需求交付范围为 **KiCad 原理图 + BOM**。原理图完整性已由自研 `tools/kicad_validate.py` 完成 S-expression、引脚连通性、电源 ERC 与 BOM 交叉验证，并经矢量渲染目视检查；导入 KiCad 8 后建议再运行一次官方 ERC 并按 `52 × 28 mm` 轮廓完成 2 层 PCB 布线。
3. **无实机硬件在环测试**：未连接实体 ESP32-S3、16×16 WS2812B 矩阵与 5V/3A 电源，尚未实测真实 WiFi 射频穿透、灯珠色序（部分批次为 RGB 而非 GRB）与合壳温升。

### 推荐下一步
1. 在 ESP-IDF 5.x 宿主机运行 `idf.py set-target esp32s3 && idf.py build`，合壳前用限流电源在默认 30% 亮度 / `1800 mA` 上限下实测输入电流与灯板走线方向，在 Web 控制面板的「时间与矩阵」页校准首灯位置和旋转角度。
2. 在 KiCad 8 中打开 `guild16_clock.kicad_sch` 执行官方 ERC，若需打板则在 PCB 编辑器内按 `≤ 52 × 28 mm` 外框布局（+5V 与 GND 走线宽度 ≥ 1.5 mm，已预设 `Power_5V_3A` 网络类）；或直接采用 `BOM.md` 中的紧凑型现成 ESP32-S3 模块方案快速装机。
3. 如后续需要自动光感调光，可直接焊接 `J5` I2C 接口外接 BH1750 模块并在 `display_task.c` 接入亮度自动调节。
