# 菌光 Myco · 创客公会开源项目 #21（Phase 2：ESP32-C3 固件与内置 Web 仪表盘）

<!-- PCB_UI_VISUALS_START -->
## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 结论与交付总览

已完成与 Phase 1 壳体（`refs/20261231-b3907a14/`，无排针 ESP32-C3 SuperMini + PMS5003 + Ø50 mm 12× WS2812B 灯环 + USB-C 5V）完全对齐的 **ESP32-C3 嵌入式固件（`firmware/`）**、**零依赖内置 Web 仪表盘（`web/`）** 及完整工程文档（`README.md`、`SPEC.md`、`LICENSE`），MIT 开源许可。

全部核心算法单元测试（C++17 5/5 套件）、**真实 ESP32-C3 RISC-V 交叉编译**（PlatformIO `espressif32@6.9.0`）、`esptool.py` 镜像校验、Web 配色无障碍校验、无头 Chromium Playwright 端到端与视觉验收（浅色/深色桌面端 + 移动端）及 `gitleaks` 密钥扫描均已实测通过。

### 交付文件清单（`output/`）

| 文件 / 目录 | 说明 |
| --- | --- |
| `output/REPORT.md` | 本交付报告 |
| `output/repo.bundle` | 完整无损 Git 归档（分支 `main`，HEAD `aeab93c`，6 个原子 commit，含 `firmware/`、`web/`、`README.md`、`SPEC.md`、`LICENSE`） |
| `output/patch.diff` | 本轮完整源码变更 diff |
| `output/repo-meta.json` | 仓库分支、HEAD 与提交元数据 |
| `output/dist/firmware/myco-airlight-esp32c3-merged.bin` | 983 KB 合并烧录镜像（直接刷入 `0x0`，含 bootloader + partitions + boot_app0 + app） |
| `output/dist/firmware/{bootloader,partitions,boot_app0,firmware}.bin` | 分区独立固件镜像 |
| `output/dist/web/{index.html,index.html.gz}` | 单文件 Web 仪表盘（48 KB 源码 / 13.4 KB Gzip） |
| `output/dist/myco-airlight-phase2-MIT.zip` | 完整源码 MIT 发行压缩包（免 Git 直接解压可用） |
| `output/screenshots/dashboard-desktop-light.png` | Web 仪表盘浅色桌面端实测截图（含十字准星悬浮提示） |
| `output/screenshots/dashboard-desktop-dark.png` | Web 仪表盘深色桌面端实测截图（PM2.5 & PM10 双曲线） |
| `output/screenshots/dashboard-mobile.png` | Web 仪表盘移动端（390×844）实测截图 |

---

## 架构、硬件对齐与关键决策

详细接口契约与模块拆分见仓库内 `SPEC.md`。核心工程决策与假设如下：

1. **严格对齐 Phase 1 壳体与 ESP32-C3 SuperMini 硬件约束**
   - 启用原生 USB-CDC（`-DARDUINO_USB_MODE=1 -DARDUINO_USB_CDC_ON_BOOT=1`），日志串口走 `GPIO18/19`，完整释放 `GPIO20`（RX ← PMS5003 TXD）与 `GPIO21`（TX → PMS5003 RXD）给 `HardwareSerial(1)`，与 SuperMini 丝印一致且避开启动 Strapping 引脚冲突。
   - 12× WS2812B 数据线接 `GPIO4`（建议串 330 Ω 电阻），供电直连 USB-C 5V VBUS（严禁接 3.3V 引脚）。软件层实现 **Gamma 2.2 校正** 与 **400 mA 电流预算限幅**（默认亮度 45%），保护标准 5V USB 端口并抑制 PETG 罩内温升。
   - 板载 `GPIO9`（`BOOT` 键）支持短按切换 `CN / US` 标准、长按 5 秒清 WiFi 进入配网热点；板载 `GPIO8` 蓝灯正常工作时熄灭避免半透明灯罩漏光，仅在 AP 配网模式闪烁。
2. **双层可测架构（`airlight_core` 便携纯 C++17 库 + ESP32 适配层）**
   - 将 PMS5003 32 字节帧状态机与校验和（`pms5003_parser`）、中国 HJ 633-2012 与 US EPA 2024 AQI 分段插值（`aqi_calculator`）、5 档 AQI 灯效与 50 FPS 渲染（`led_mapper`：优-绿色 4s 呼吸、良-黄色常亮、轻度-橙色常亮、中度-红色常亮、重度-紫色 1s 闪烁）及 288 桶 × 5 分钟 24 小时环形缓冲 + NTP 时间戳回填（`history_buffer`）抽离为无 Arduino 依赖的纯 C++17 库，既可在本机 `g++` 高严苛告警下做 100% 单元测试，又直接链接进 ESP32-C3 固件。
3. **零外链内置 Web 仪表盘 + mDNS + 可选 MQTT**
   - `web/src/` 无任何第三方前端框架或外部 CDN 依赖；`web/scripts/build.mjs` 将 HTML/CSS/JS 内联压缩为 **13,380 B Gzip** 并自动生成 `firmware/include/web_assets.h` 烧入 Flash PROGMEM，通过 `Content-Encoding: gzip` 直接下发，离线局域网秒开。
   - 趋势图使用单 Y 轴 SVG 折线图（AQI 模式单序列 + 10% 浅色填充，PM2.5 & PM10 双序列带图例，支持 `1h / 6h / 24h` 筛选、`趋势图 / 数据表` 切换、十字准星悬浮提示、键盘左右方向键浏览与浅色/深色主题切换），双序列色板经过 `dataviz` 校验脚本验证色盲区分度与对比度。
   - `WifiMdnsManager` 支持 NVS 持久化 STA 连接、断网/未配网自动回退 `Myco-AirLight-XXXX` SoftAP + DNS Captive Portal（`192.168.4.1`）、`http://airlight.local` mDNS 广播及 NTP 同步。
   - `MqttTelemetryClient` 默认关闭，Web 页面开启后按周期发布 `<prefix>/state`、LWT `<prefix>/availability` 及可选 Home Assistant MQTT 自动发现配置。
4. **未引用用户个人档案额外文件**：本次为开源社区固件与前端开发任务，未调用 `/workspace/library/我的设定/` 中的个人媒体素材，仅延续了高壁垒嵌入式工程与可复现验证的工程标准。

---

## 实测验证证据

| 检查项 | 实测命令 | 结果 |
| --- | --- | --- |
| **1. C++17 核心单元测试** | `g++ -std=c++17 -Wall -Wextra -Werror -O2 -Ifirmware/lib/airlight_core firmware/lib/airlight_core/*.cpp firmware/test/test_core.cpp -o /workspace/.dev-cache/test_core -lm && /workspace/.dev-cache/test_core` | **PASS**：`ALL 5 CORE TEST SUITES PASSED!`（零警告，覆盖 PMS5003 噪声同步/错校验/错长度、CN HJ 633 & US EPA 2024 断点、5 档灯效/呼吸/闪烁/限流、24h 环形覆写与 NTP 重基准） |
| **2. ESP32-C3 真实交叉编译** | `pio run -e esp32c3_supermini`（`espressif32 @ 6.9.0`, `toolchain-riscv32-esp @ 8.4.0`） | **PASS**：`SUCCESS`（耗时 164.19s），RAM **15.9%**（52,020 / 327,680 B），Flash **68.9%**（903,096 / 1,310,720 B） |
| **3. 镜像结构与校验和检查** | `esptool.py --chip esp32c3 merge_bin ...` & `esptool.py --chip esp32c3 image_info firmware.bin` | **PASS**：`Checksum: c4 (valid)`，`Validation Hash: ... (valid)`，生成 983 KB 合并镜像 `myco-airlight-esp32c3-merged.bin` |
| **4. Web 资源打包与头文件生成** | `node web/scripts/build.mjs` | **PASS**：`raw=48286 B, gzip=13380 B -> firmware/include/web_assets.h` |
| **5. 图表色板可访问性验证** | `node .../dataviz/scripts/validate_palette.js`（Light `#2a78d6,#eb6834` on `#fcfcfb`；Dark `#3987e5,#d95926` on `#1a1a19`） | **PASS**：明暗双模式全项通过（CVD ΔE 24.7 / 26.8，正常视觉 ΔE 33.6 / 31.8，对比度均 ≥ 3:1） |
| **6. Web 仪表盘 E2E 与视觉验收** | `node "$OVM_DEV/dev-service.mjs" run --cwd work/repo/web --cmd "PORT=4173 node scripts/mock-server.mjs" --health "http://127.0.0.1:4173/health" --test "node tests/e2e.mjs"` | **PASS**：桌面浅色/深色、移动端 390×844（零横向溢出）、十字准星悬浮、CN/US 切换、PM2.5/PM10 切换、数据表视图、5 档灯效试机全通过，0 console/page errors；已目视检查 3 张截图并修复移动端 X 轴刻度密集与设备参数列换行问题 |
| **7. 密钥扫描与导出洁净度** | `node "$OVM_DEV/dev-check.mjs" --repo work/repo --clean-export` | **PASS**：`gitleaks` 0 密钥泄露，`heavy_dirs_found: []` |

---

## 如何从 `repo.bundle` 还原、编译、烧录与本地预览

### 1. 还原完整 Git 仓库

```bash
git clone output/repo.bundle myco-airlight-phase2
cd myco-airlight-phase2
```

### 2. 直接烧录预编译固件（最快上手）

```bash
esptool.py --chip esp32c3 --baud 921600 write_flash 0x0 output/dist/firmware/myco-airlight-esp32c3-merged.bin
```

### 3. 从源码二次开发与编译烧录

```bash
# 修改 web/src/ 后重新生成嵌入式 PROGMEM 头文件
cd web && node scripts/build.mjs && cd ..

# 使用 PlatformIO 编译并烧录到 ESP32-C3 SuperMini
cd firmware
pio run -e esp32c3_supermini -t upload
pio device monitor -b 115200
```

### 4. 无硬件本地预览 Web 仪表盘

```bash
cd web
PORT=4173 node scripts/mock-server.mjs
# 浏览器访问 http://127.0.0.1:4173
```

---

## 已知限制（实话实说）与下一步建议

1. **未连接实体硬件进行实机通电验证**：本云端沙箱无实体 ESP32-C3 SuperMini、PMS5003 传感器与 12× WS2812B 灯环，也无局域网物理路由与真实 MQTT Broker；固件虽已完成真实 RISC-V 交叉编译与 `esptool` 镜像校验、算法已完成本机 C++ 单测、Web 仪表盘已完成本地 REST 模拟与无头 Chromium 实测，但仍需在实物装机时完成以下现场联调：
   - 确认所购 ESP32-C3 SuperMini 的 `GPIO20/21` 与 PMS5003 `TXD/RXD` 交叉连接无误，串口 115200 bps 看到 `[PMS5003]` 每 5 秒打印有效读数；
   - 确认 WS2812B 5V 直连 USB-C VBUS 且首颗灯珠正常响应 `GPIO4`，先用默认 45% 亮度通过 Web 仪表盘「5 档试机」逐档核验颜色在半透明 PETG 罩下的透光观感（必要时微调 `led_mapper.cpp` 中绿色/黄色/橙色通道配比以适配实际 PETG 透光色偏）；
   - 在真实局域网验证 `http://airlight.local` mDNS 解析及 MQTT/Home Assistant 自动发现实体入库。
2. **建议的 Phase 3 增强方向**：
   - 增加 Web OTA（`/update`）在线无线升级固件，装壳封盖后免拆螺丝更新；
   - 增加夜间自动降亮度时段（基于 NTP 本地时间，例如 23:00–07:00 自动降至 10% 亮度）；
   - 增加 PMS5003 休眠/间歇采样节能选项以延长激光头与风扇寿命。
