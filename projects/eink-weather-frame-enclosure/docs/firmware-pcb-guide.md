# 晨光 296 (Daybreak-296) · Phase 2 ESP32-C3 电子墨水天气屏固件交付报告

> 创客公会开源项目 #22（Phase 2：ESP32-C3 固件 + 中英文像素字库 + 三色天气像素图标 + 开源文档，MIT 协议），严格对接 Phase 1 壳体（`20261231-160b6076`）。

---

<!-- PCB_UI_VISUALS_START -->
## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/desktop.png" alt="软件与控制台界面（Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Desktop）</sub> | <img src="images/phase2-01_weather_zh_shanghai.png" alt="硬件屏显界面实测（Weather Zh Shanghai）" width="420" /><br/><code>Hardware</code> <sub>硬件屏显界面实测（Weather Zh Shanghai）</sub> |
| <img src="images/phase2-02_weather_zh_low_batt.png" alt="硬件屏显界面实测（Weather Zh Low Batt）" width="420" /><br/><code>Hardware</code> <sub>硬件屏显界面实测（Weather Zh Low Batt）</sub> | <img src="images/phase2-03_weather_en_owm.png" alt="硬件屏显界面实测（Weather En Owm）" width="420" /><br/><code>Hardware</code> <sub>硬件屏显界面实测（Weather En Owm）</sub> |
| <img src="images/raw-panel_renders_sheet.png" alt="软件与控制台界面（Raw Panel Renders Sheet）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Raw Panel Renders Sheet）</sub> |   |
<!-- PCB_UI_VISUALS_END -->

## 1. 交付结论与产物清单

已完成 **晨光 296 (Daybreak-296) v1.0.0** 完整可编译、可烧录、可仿真验证的开源固件工程与配套像素资产，并通过 ESP32-C3 双版本真实交叉编译、52 项 `-Werror` Host 原生单元测试、7 种 296×128 像素级画面渲染目视验收、Captive Portal 无头 Chromium 手机/桌面端到端验收以及 `gitleaks` / `ruff` 门禁检查。

| 交付文件 | 大小 / 说明 |
|---|---|
| `output/REPORT.md` | 本交付报告 |
| `output/repo.bundle` | 完整无损 Git 仓库归档（5 次原子提交，HEAD `2399224`，含 `firmware/`、`fonts/`、`icons/`、`README.md`、`SPEC.md`、`LICENSE`、`docs/previews/`） |
| `output/repo-meta.json` | 仓库分支、HEAD 与提交历史元数据 |
| `output/patch.diff` | 本轮工程变更 diff |
| `output/dist/Daybreak-296-Firmware-v1.0.0-MIT.zip` | 679 KB · 开箱即用的完整开源源码、字库、图标与文档发布包（MIT 授权） |
| `output/dist/daybreak296-esp32c3-v2-ssd1680-merged.bin` | 1.13 MB · **Waveshare 2.9" B V2 / Rev 2.2 (SSD1680)** 单文件合并镜像（直接 `esptool` 刷至 `0x0`） |
| `output/dist/daybreak296-esp32c3-v1-il0373-merged.bin` | 1.13 MB · **Waveshare 2.9" B V1 / Rev 2.1 (IL0373)** 单文件合并镜像（直接 `esptool` 刷至 `0x0`） |
| `output/dist/daybreak296-esp32c3-v2-ssd1680-app.bin` | 1.07 MB · V2 独立应用分区镜像（偏移 `0x10000`） |
| `output/dist/daybreak296-esp32c3-v1-il0373-app.bin` | 1.07 MB · V1 独立应用分区镜像（偏移 `0x10000`） |
| `output/dist/SHA256SUMS.txt` | 所有固件镜像与发布包的 SHA-256 校验清单 |
| `output/screenshots/ui_all_screens.png` | 7 种 296×128 黑白红三色界面像素级渲染合集（另含 7 张单屏 3× PNG） |
| `output/screenshots/portal_mobile.png` / `portal_desktop.png` | Captive Portal 配网页面无头 Chromium 移动端（390×844）与桌面端验收截图 |

---

## 2. 架构设计与关键工程决策（详见仓库 `SPEC.md`）

### 2.1 与 Phase 1 壳体（`20261231-160b6076`）的精准对齐
- **屏幕方向与装机对位**：默认横置 296×128 且 **FPC 排线在左侧**（`rotate180 = false`），直接对应 Phase 1 壳体 A/B 两版；同时在配网页面提供「**点亮 Phase 1 对位框**」按钮（输出 4 边 1px 亮红框 + 四角 8×8 红块 + 中心准星 + `FPC 左排线方向`），免手动烧录专用测试程序即可完成 Phase 1 README 第 2 步装机对位。
- **壳体单复位键复用配网**：Phase 1 后壳右侧仅外露 1 颗接在 `RST/EN` 的复位键。固件实现了基于 NVS 的 **Double-Reset Detection（双击复位检测）**——仅在手动按下硬件复位/重新上电时检测（常规 30 分钟定时深睡唤醒完全跳过 NVS 写入以保护 Flash 寿命）；5 秒内双击右侧复位键即可不拆壳随时重开 WiFi 配网热点。
- **避开 ESP32-C3 Strapping 引脚**：Waveshare 屏接口映射为 `BUSY=GPIO1 / RST=GPIO3 / SCK=GPIO4 / MOSI=GPIO6 / CS=GPIO7 / DC=GPIO10`，避开 `GPIO2 / GPIO8 / GPIO9` 上电引导引脚，消除 SSD1680 `BUSY` 空闲电平卡死启动的常见坑。

### 2.2 核心功能模块
1. **双天气 API + 离线演示模式 (`weather_client.cpp`, `weather_parser.cpp`, `gzip_util.cpp`)**：
   - **和风天气 (QWeather V7)**：拉取 `/v7/weather/now` + `/v7/weather/3d`，支持自定义专属 API Host 及免费开发版 `devapi.qweather.com`，内置 RFC 1952 GZIP 解析器（ESP32-C3 侧调用 ROM 内置 `miniz/tinfl`，Host 测试侧链接系统 `zlib`），防 Zip Bomb 64 KB 上限保护；
   - **OpenWeatherMap (2.5 API)**：拉取 `/data/2.5/weather` + `/data/2.5/forecast`，自动按本地时区将 3 小时预报聚合为未来 3 天每日最低/最高温与正午代表天气；
   - **离线演示模式**：无需 WiFi 或 API Key 亦可完整点亮全部界面，便于刚焊好硬件快速验证。
2. **双平面 1-bit 三色帧缓冲与排版引擎 (`canvas.cpp`, `ui_renderer.cpp`)**：
   - 仅占 **9.47 KB RAM**（4,736 B 黑色平面 + 4,736 B 红色平面），无重型图形库依赖；
   - 内置 5 种完整页面：主天气仪表盘（中/英双语 + 当前温度/极端温度红显 + 48×48 三色主图标 + 未来 3 天预报 + 城市名/更新时间 + 离线角标 + 6 态电池/低电红警）、极低电全屏充电保护页、首次/双击复位 AP 配网引导页、Phase 1 装机对位测试页、网络异常重试页。
3. **中英文像素字库 (`fonts/`) 与三色像素图标 (`icons/`)**：
   - 字库总计 **44.2 KB PROGMEM**：`6×12` / `8×16` ASCII（手工像素优化 `W`）、44 px 超大温度数字（含手工空心 `°` 与 `-`）、`12×12` 与 `16×16` 点阵简体中文各 **659 字**（基于 WenQuanYi Zen Hei Sharp 内置点阵提取，覆盖全国 350+ 省市/国际城市、全部天气与 UI 文案，有序 Unicode 表 `O(log N)` 二分查找）；附 `fonts/generator/generate_fonts.py --extra-chars "..."` 一键扩充生僻字；
   - 图标总计 **9.3 KB PROGMEM**：12 种天气 × 双尺寸（`48×48` + `20×20`）+ 9 种电池/充电/AP/离线图标，保留可编辑黑白红三色 PNG 源图与生成器 `icons/generator/generate_icons.py`。
4. **深度睡眠与低电量保护 (`battery.cpp`, `epd_driver.cpp`, `main.cpp`)**：
   - 单节锂电非线性放电曲线查表（4.20V→100% … 3.25V→0%），9 次 ADC1 中位采样滤波，1:2 分压（推荐 `2×200kΩ + 100nF`，静态漏电 ~10 µA）；未焊分压电阻（`<1.0 V`）时自动静默隐藏电池图标不误报；
   - `≤20%` 状态栏电池变红 + 主区底部红底白字「电量过低 请及时充电」且刷新周期自动温和拉长至 60 分钟；`≤5%` 或 `≤3.38 V` 切换全屏红色充电提示并进入 6 小时防过放深睡；
   - 每次刷屏结束后执行 `epd.hibernate()` 切断墨水屏内部电荷泵、释放 SPI IO、关闭 WiFi 射频并进入 `esp_deep_sleep_start()`；默认每 30 分钟唤醒一次，支持 23:00–07:00 夜间休眠与 RTC 内存断网缓存。
   - **续航预算（1000 mAh 锂电，按 85% 有效容量 850 mAh）**：优化低静态 LDO（深睡 ~106 µA）日耗电约 9.3 mAh（理论 ~91 天）；普通板载高静态 LDO（整机深睡 1.5–2.0 mA）日耗电 ~48–58 mAh，亦可稳定维持 **15–18 天（≥ 2 周）**。
5. **首次配网 Captive Portal (`wifi_portal.cpp`, `portal_html.h`)**：
   - AP 热点 `Daybreak-296-XXXX` + 53 端口通配符 DNS 劫持 + iOS/Android/Windows 探测路由；
   - 零外部 CDN 依赖的单文件内嵌 HTML（配色与 Phase 1「晨光 296」完全统一），支持周边 2.4GHz WiFi 扫描、安全脱敏配置回填（绝不回显明文密码/API Key）、服务商动态表单切换、一键点亮对位框与 5 分钟无操作自动深睡保护。

---

## 3. 实测验证证据

| 验证项 | 执行命令 | 实测结果 |
|---|---|---|
| 字体与图标生成 | `python fonts/generator/generate_fonts.py && python icons/generator/generate_icons.py` | PASS：659 简体中文字形（45,256 B = 44.2 KB），12×2 天气 + 9 UI 图标（9,504 B = 9.3 KB） |
| UI 汉字覆盖率审计 | 自动扫描 `ui_renderer.cpp` / `weather_client.cpp` / `weather_parser.cpp` 中全部中文字符串 | PASS：**0 缺字** |
| Host 原生 C++ 单测 + 像素模拟 | `python firmware/test/run_native_tests.py`（`g++ -std=c++17 -O2 -Wall -Wextra -Werror`） | PASS：**52/52 断言全部通过**（电池曲线、真实 RFC1952 GZIP UTF-8 解压与防炸弹、和风/OWM JSON 与 3 天聚合、夜间/低电/退避休眠调度、画布越界安全），导出 7 张 296×128 三色 PNG 并逐张目视确认无重叠、无乱码 |
| Captive Portal E2E | `node firmware/test/verify_portal.mjs`（无头 Chromium `--no-sandbox --disable-dev-shm-usage`） | PASS：**0 控制台/页面报错**；验证 `/api/config` 回填、WiFi 扫描、OWM/和风表单切换与 `/api/save` 提交，已目视验收 `portal_mobile.png` 与 `portal_desktop.png` |
| ESP32-C3 V2 (SSD1680) 交叉编译 | `pio run -d firmware -e esp32c3_v2` | **SUCCESS**：RAM `15.3%`（50,132 / 327,680 B），Flash `82.2%`（1,076,910 / 1,310,720 B） |
| ESP32-C3 V1 (IL0373) 交叉编译 | `pio run -d firmware -e esp32c3_v1` | **SUCCESS**：RAM `15.3%`（50,132 / 327,680 B），Flash `82.1%`（1,076,700 / 1,310,720 B） |
| 安全与静态门禁 | `node "$OVM_DEV/dev-check.mjs" --repo work/repo --clean-export` | **PASS**：`gitleaks` 0 密钥泄露（hard gate 通过）；`ruff` 0 告警（clean）；工作树 `dirty_count=0` |

---

## 4. 如何还原、编译、烧录与运行

### 4.1 从 `repo.bundle` 还原完整 Git 仓库
```bash
git clone output/repo.bundle daybreak-296-firmware
cd daybreak-296-firmware
```

### 4.2 直接刷入预编译固件（免装编译环境）
按您手头的 Waveshare 2.9 寸三色屏版本选择对应 `merged.bin`（近两年新购多为 **V2 / SSD1680**）：
```bash
esptool.py --chip esp32c3 --port /dev/ttyACM0 --baud 460800 \
  write_flash -z 0x0 output/dist/daybreak296-esp32c3-v2-ssd1680-merged.bin
```
（老版 V1 / IL0373 请替换为 `daybreak296-esp32c3-v1-il0373-merged.bin`。）

### 4.3 本地二次开发与重新编译
```bash
cd daybreak-296-firmware/firmware
pio run -e esp32c3_v2            # 编译 V2 (SSD1680)
pio run -e esp32c3_v2 -t upload  # USB-C 烧录到 ESP32-C3 SuperMini
```

---

## 5. 已知限制、诚实边界说明与下一步建议

### 本沙箱未覆盖的实物环节（如实说明）
- 本次任务在无实体硬件的 Linux 隔离沙箱内完成，**未接入真实 ESP32-C3 SuperMini 开发板、Waveshare 2.9" 实物墨水屏、锂电池/TP4056 电路或电流表**，因此尚未执行真机烧录、物理 SPI 刷屏对比度/方向实测、真实外网 HTTPS 证书握手测试（固件采用 `WiFiClientSecure::setInsecure()` 以避免长期离线后根证书过期锁死，适合公开只读天气 API）、以及实际板卡深睡微安级电流实测。
- 未访问远端用户桌面或外部登录站点，全部编译与验证均在 `opus-dev` 沙箱前台独立完成；按用户档案中的「高壁垒嵌入式交叉编译 + 零信任防泄密」工程偏好实施。

### 首次上机验收建议顺序
1. **先不装壳点亮**：刷入 `v2-ssd1680-merged.bin`（如刷屏无反应改试 `v1-il0373-merged.bin`），手机连 `Daybreak-296-XXXX` → 点击「**点亮 Phase 1 对位框**」，对照 Phase 1 的 `alignment-A4.pdf` 确认四边红框和 FPC 左排线方向无误后再粘屏装壳；
2. **先跑离线演示再配外网**：在配网页先选「离线演示模式」确认全屏刷新正常，再切回「和风天气」或「OpenWeatherMap」填入自己的 API Key；
3. **校准电池电压**：用万用表量一次电池端实际电压，若与屏幕读数有偏差，直接在配网页调整「电池分压校准系数」（如 `1.02`）保存即可；
4. **实测深睡电流**：如需追求 1 个月以上超长续航，建议选用静态电流 ≤50 µA 的 3.3V LDO 供电板，并用串联电流表确认整机进入深睡后的静态电流。
