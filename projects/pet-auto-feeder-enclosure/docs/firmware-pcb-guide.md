# 小爪 · 创客公会项目 #26 宠物自动喂食器（ESP32 固件 + KiCad 原理图 + BOM）交付报告

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

![电路原理图（Guild Feeder Schematic）](../hardware/pcb/kicad/guild_feeder_schematic.svg)

*电路原理图（Guild Feeder Schematic）*


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/ui-desktop.png" alt="软件与控制台界面（Ui Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Ui Desktop）</sub> | <img src="images/ui-mobile.png" alt="移动端界面预览（Ui Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Ui Mobile）</sub> |
<!-- PCB_UI_VISUALS_END -->

## 1. 结论与交付物清单

已完成创客公会项目 #26「小爪 · 500 mL 干粮宠物自动喂食器」的 **ESP-IDF 5.x C 固件完整源码仓库、嵌入式 Web 控制面板、KiCad 8 独立原理图、完整电子与结构 BOM / 接线指南，以及 Node.js 22 / TypeScript 本地硬件仿真与自动化验收套件**。全部硬件尺寸、电气边界与运动行程均与上游机械壳体交付（`20261231-bc1aaf00`）1:1 对齐。

### 交付目录一览（`output/`）

| 路径 | 用途 | 关键说明 |
|---|---|---|
| `output/REPORT.md` | 主交付报告 | 架构、引脚/API 契约、实测证据、还原与烧录指引、限制说明 |
| `output/repo.bundle` | 完整 Git 仓库归档 | `main` 分支 4 个原子提交（HEAD `99a2cc3`），已实测 `git clone` 无损还原 |
| `output/patch.diff` | 本轮全量补丁 | 完整源码变更 diff |
| `output/repo-meta.json` | 仓库元数据 | 分支、提交列表、字节数与洁净度（`dirty_count: 0`） |
| `output/dist/guild-feeder-26-src.tar.gz` | 源码压缩包 | `git archive HEAD` 生成，可直接解压使用 |
| `output/dist/kicad/` | KiCad 8 原理图包 | `guild_feeder.kicad_sch`（内嵌全部 20 个符号库）、`guild_feeder.kicad_pro`、`sym-lib-table`、`guild_feeder_schematic.svg` |
| `output/dist/bom/` | BOM 与装机文档 | `bom.csv`（含 LCSC 料号与预算）、`BOM.md`（中文分项）、`WIRING.md`（接线表/红外标定/首装检查） |
| `output/screenshots/` | 目视验收截图（6 张） | 原理图渲染图 + Web 控制面板桌面/移动/定时/日志/设置全页面截图 |

> 如需在手机或电脑直接下载以上原件，可在任务同步后登录 Maker：`https://maker.vcorp.ai/web-files?job=20261231-a902da9d`。

---

## 2. 需求覆盖与上游壳体对齐

### 2.1 七项核心功能实现矩阵

| # | 功能需求 | 固件模块（`firmware/main/`） | 实现要点 |
|---|---|---|---|
| 1 | **SG90 舵机控制喂食门开关** | `servo_gate.c/.h` | LEDC 50Hz / 14-bit PWM（`GPIO18`），精准匹配上游壳体闭门 `0°`（500 µs）与逆时针全开 `80°`（1388 µs）；支持 Web 微调校准、10° 平滑步进、防卡粮微抖（anti-jam wiggle）、5000 ms 超时强制闭门与空闲释放 PWM 防堵转发热 |
| 2 | **Wi-Fi 配网 + NTP 对时** | `wifi_ntp.c/.h`, `dns_server.c/.h` | NVS 凭据自动 STA 重连（5 次失败自动兜底）；无凭据或长按按键 5 s 自动启动 SoftAP `GuildFeeder-XXXX`（APSTA 模式可扫描周边 2.4 GHz Wi-Fi）+ UDP:53 Captive Portal 弹窗配网；联网后通过 ESP-IDF 5.x `esp_netif_sntp` 对时（默认 `ntp.aliyun.com` / `pool.ntp.org` 与 `CST-8`） |
| 3 | **定时喂食计划** | `scheduler.c/.h`, `nvs_store.c/.h` | 最多 12 组计划（启用开关、24h 时分、星期 7-bit 掩码、1–10 份、标签），NVS 掉电持久化；首次启动预置早晚示例计划；防未对时误触发（`tm_year < 124` 拦截）+ 分钟级去重 |
| 4 | **手动喂食（物理按键 + App 远程）** | `button_led.c/.h`, `web_server.c`, `feed_engine.c` | 物理按键（`GPIO27`，40 ms 软件去抖 + 100 nF 硬件去抖）：短按立即喂食默认份数，长按 5 s 清除 Wi-Fi 重进 SoftAP；远程 App / Siri 捷径 / Web 通过 `POST /api/feed`（支持可选 `X-API-Token` 常时间比对鉴权）触发 |
| 5 | **喂食记录日志** | `feed_log.c/.h` | 100 条环形缓冲区 NVS 掉电保存，记录单调序号、Unix 时间戳、来源（`schedule`/`button`/`web`/`app`）、计划 ID、份数、预估克重、开门时长、低粮标志与结果；提供近 7 日克重统计与 `GET /api/logs.csv` 一键导出 |
| 6 | **Web 控制面板** | `web/index.html`, `web_api.c`, `web_server.c` | 零外部 CDN 依赖的单文件中文响应式 SPA，通过 `EMBED_TXTFILES` 编译进 ESP32 Flash；含实时旋转门 SVG 动画、7 日克重柱状图、一键出粮、定时计划 CRUD、记录筛选与 CSV 导出、SG90 标定测试、红外模式配置与 Wi-Fi 扫描配网 |
| 7 | **低粮量检测（红外传感器）** | `ir_sensor.c/.h` | 同时支持数字比较器（`GPIO35` DO，配外部 10 kΩ 上拉）与模拟 ADC1（`GPIO34 / ADC1_CH6`，与 Wi-Fi 共存无冲突）；3 次连续采样去抖 + 可调阈值/迟滞带宽防震动误报；联动琥珀色告警 LED（`GPIO26`）、Web 顶部横幅与出粮日志 `low_food_warn` |

### 2.2 与上游机械壳体（`20261231-bc1aaf00`）的物理/电气契约对齐

- **主控板包络**：上游底座托条预留 `52 × 29 × ≤14 mm` → 选用 **ESP32-WROOM-32D 30-Pin 窄版 DevKit**（`51.5 × 28.5 mm`，无长排针低矮安装）。
- **后置供电口**：上游后壁预留 `14 × 8 mm`、M2 孔距 `20 mm` → 选用带安装耳 **USB-C 5V/2A 面板母座（`J1`）**，原理图内置 `R1/R2`（5.1 kΩ CC1/CC2 下拉电阻，兼容 C-to-C PD 充电头）、`F1`（2A 自恢复保险丝 PTC）与 `D1`（`SMBJ5.0A` TVS 浪涌钳位）。
- **电源域隔离**：严格遵循上游提醒，SG90 舵机从 `+5V_BUS` 经独立星形分支 `+5V_SERVO` 供电并配 `C1 (470 µF)` + `C2 (100 nF)` 吸收启动/堵转浪涌，严禁接 ESP32 3.3V 引脚；红外传感器（`J3`）严格由 `+3V3` 供电，防止 5V 损坏 ESP32 GPIO。
- **避开全部启动 Strapping 引脚**：未使用 `GPIO0/2/5/12/15` 及内部 Flash 引脚 `GPIO6–11`，且原理图对 `U1` 全部 19 个未用引脚显式标注 `no_connect` 旗标。

---

## 3. 架构设计、假设与档案引用

完整架构、引脚定义、REST API 契约与目录结构固化在仓库根目录 [`SPEC.md`](work/repo/SPEC.md) 与 [`README.md`](work/repo/README.md)。

### 关键工程假设

1. **ESP32 型号与板卡**：采用最通用的 ESP32-WROOM-32D 30-Pin DevKit（窄版 28.5 mm，板载 5V→3.3V LDO，4 MB Flash），兼容上游 `52 × 29 mm` 底座托条；若更换 ESP32-C3 / S3，只需通过 `idf.py menuconfig` 调整 `Kconfig.projbuild` 中的 GPIO 号并重选目标芯片。
2. **红外模块选型**：默认适配 3.3V 兼容的 4 针 TCRT5000 / FC-51 反射式红外模块（带 LM393 比较器 + DO/AO 双输出），建议外贴在自然半透明 PETG 料斗约 120 mL 液位处；默认 `ir_low_active_high = true`（无粮反射弱→输出高电平），亦可在 Web 面板随时反相或切至模拟 ADC1 迟滞模式。
3. **单份克重标定**：默认单份开门 `650 ms` 对应估算 `10 g`（上游报告已提示不同干粮粒径落料差异较大），需装机后按 `WIRING.md` 称重 10 次并直接在 Web 面板填入实测克重与时长。
4. **用户档案参考**：参考用户档案中对重工具链工程（ESP32 嵌入式 + KiCad 原理图/BOM 生产级规范 + 零信任安全边界 `[P7]`）的标准，在 REST 写接口预置可选 `X-API-Token` 鉴权且 GET `/api/settings` 严禁回传明文令牌。

---

## 4. 实测验证命令与结果证据

### 4.1 ESP-IDF 5.x C 固件严格编译检查 + 宿主机单元测试

```bash
make -C work/repo/firmware/tests compile-check
make -C work/repo/firmware/tests test
```

- **全量编译检查（`gcc -std=c11 -Wall -Wextra -Werror -O2`）**：**12 / 12** 个 ESP-IDF C 源码文件（含 `app_main.c`、`web_server.c` 等全部模块）0 错误、0 警告编译通过。
- **宿主机单元测试（`test_runner`）**：**8 / 8** 测试套件全部 PASS：
  1. `test_servo_math_and_dispense`（0°/80°/180° 脉宽、14-bit LEDC 占空比、5000 ms 限幅、防卡粮微抖、闭门复位与 PWM 释放）
  2. `test_nvs_persistence_and_sanitization`（NVS 读写、越界参数清洗、Wi-Fi 凭据存取清除）
  3. `test_ir_sensor_debounce_and_hysteresis`（数字 3 次采样去抖、模拟 ADC1 迟滞带宽防抖）
  4. `test_button_short_and_long_press_fsm`（40 ms 去抖、短按释放触发喂食、5 s 长按触发配网且释放不误触发短按）
  5. `test_scheduler_crud_matching_and_dedup`（12 槽位 CRUD、未对时拦截、星期掩码、同分钟去重、`next_schedule` 计算）
  6. `test_feed_log_ring_buffer_and_csv`（105 条写入 100 槽环形覆盖、倒序输出、CSV 导出、清空）
  7. `test_dns_captive_portal_packet`（RFC1035 DNS 查询解析与 `192.168.4.1` A 记录应答包构造、截断包拒绝）
  8. `test_web_api_and_feed_engine_integration`（端到端出粮事务、低粮标志联动、JSON 解析、Token 不回泄与常时间校验）

### 4.2 KiCad 8 原理图 S-Expression / ERC 连通性 / BOM 1:1 自动化校核

```bash
python3 work/repo/hardware/scripts/generate_kicad.py
python3 work/repo/hardware/scripts/verify_kicad.py
```

- **结果**：**14 / 14 项检查全部 PASS（0 ERRORS）**：
  - S-expression 语法与括号平衡、KiCad 8 版本（`20231120`）、367 个全局唯一 UUID、20 个内嵌符号库
  - 电源域隔离（`GND != +3V3 != +5V_BUS`，`+5V_SERVO` 与 `+5V_MCU` 从 `F1` 后星形分支）
  - USB-C 保护（`F1` 2A PTC + `D1` TVS + `R1/R2` 5.1 kΩ CC 下拉）
  - SG90 舵机接口（`+5V_SERVO` + `C1` 470 µF + `GPIO18/R3/R4`）
  - 红外 3.3V 安全接口（`+3V3` 供电 + `GPIO35/R5` 外部上拉 + `GPIO34/R6/C6` ADC1 低通滤波）
  - 按键、双 LED、可选蜂鸣器级、ESP32 `U1` 零浮空引脚（11 有效网络 + 19 显式 NC 旗标）
  - **BOM 1:1 交叉校核**：原理图 **31 / 31** 个电子器件位号与标称值同 `hardware/bom/bom.csv` 精确一致

### 4.3 Node.js 22 / TypeScript 本地仿真器 + Playwright 无头浏览器 E2E 与目视验收

```bash
node --experimental-strip-types --test work/repo/simulator/tests/api.test.ts
node "$OVM_DEV/dev-service.mjs" run \
  --cwd work/repo/simulator \
  --cmd "node --experimental-strip-types src/server.ts" \
  --health "http://127.0.0.1:8080/health" \
  --test "SHOT_DIR=/workspace/jobs/20261231-a902da9d/output/screenshots FEEDER_URL=http://127.0.0.1:8080 node tests/e2e.mjs"
```

- **REST API 集成测试**：**7 / 7 PASS**（直接托管真实嵌入式 `firmware/main/web/index.html`，覆盖状态遥测、出粮+CSV 导出、红外低粮注入、定时计划 CRUD、API Token 鉴权保护）。
- **Playwright 无头 Chromium E2E（`--no-sandbox --disable-dev-shm-usage`）**：**5 / 5 流程 PASS，0 console errors，0 page errors**。
- **目视验收截图**（全部已使用 `Read` 目视核验，无遮挡错位与排版溢出）：
  - `output/screenshots/schematic_preview.png`（6 大功能分区原理图）
  - `output/screenshots/web_dashboard_desktop.png`（桌面端实时控台 + 低粮告警 + 旋转门状态 + 7 日柱状图）
  - `output/screenshots/web_dashboard_mobile.png`（390×844 移动端响应式布局）
  - `output/screenshots/web_schedules.png`（定时计划列表与新建表单）
  - `output/screenshots/web_logs.png`（喂食历史记录表与 CSV 导出）
  - `output/screenshots/web_settings.png`（Wi-Fi 扫描配网、SG90 40° 半开测试与红外配置）

### 4.4 安全、静态检查与打包还原验证

```bash
node "$OVM_DEV/dev-check.mjs" --repo work/repo --clean-export
node "$OVM_DEV/dev-repo.mjs" snapshot --repo work/repo --out output
git clone output/repo.bundle /tmp/verify-gf26-bundle
```

- **`gitleaks` 密钥扫描（硬门禁）**：PASS（`no secrets detected`）。
- **`ruff` Python 静态检查**：PASS（`ruff clean`）。
- **导出瘦身**：已清理 `firmware/tests/build` 与 `.ruff_cache`，仓库洁净无重型缓存。
- **Bundle 还原实测**：`git clone output/repo.bundle` 成功还原全部 4 个提交至 HEAD `99a2cc3`。

---

## 5. 还原、编译烧录与运行指南

### 5.1 从 `repo.bundle` 还原完整 Git 仓库

```bash
git clone output/repo.bundle guild-feeder-26
cd guild-feeder-26
```

### 5.2 在本机编译并烧录 ESP32 固件（需安装 ESP-IDF 5.2+）

```bash
# 先激活本机 ESP-IDF 5.x 环境（Linux/macOS: . $IDF_PATH/export.sh；Windows: ESP-IDF PowerShell）
cd firmware
idf.py set-target esp32
idf.py menuconfig                       # 可按需微调 GPIO、默认角度、NTP 服务器
idf.py build
idf.py -p /dev/ttyUSB0 flash monitor    # Windows 替换为 COMx
```

### 5.3 打开 KiCad 8 原理图与采购装机

1. 用 **KiCad 8.0+** 直接打开 `hardware/kicad/guild_feeder.kicad_pro`（或直接打开 `output/dist/kicad/guild_feeder.kicad_sch`），所有器件符号均已内嵌，无需额外配置符号库路径。
2. 按 `hardware/bom/bom.csv` / `BOM.md` 采购物料（整机含电子件 + 执行器电源 + 壳体碗估算约 ¥80/套）。
3. 严格按 `hardware/bom/WIRING.md` 完成 **不装门片先通电 → 配网 → 空载归零 `0°` → 装单臂舵盘门片 → 10 次出粮称重标定**。

### 5.4 在电脑上零硬件预览 Web 控制面板与运行测试

```bash
# C 固件测试
make -C firmware/tests compile-check test

# KiCad 原理图与 BOM 校验
python3 hardware/scripts/verify_kicad.py

# 启动本地仿真器并访问 http://127.0.0.1:8080
node --experimental-strip-types simulator/src/server.ts
```

---

## 6. 已知限制（如实披露）与下一步建议

### 本沙箱未完成的客观环节（缺工具链 / 物理硬件）

1. **未执行真实 ESP-IDF Xtensa 交叉编译与实机烧录**：本沙箱未预装 `idf.py` / `xtensa-esp32-elf-gcc` 及物理 ESP32 开发板，因此无法产出可烧录的 `.bin` 固件镜像，也未实测真实 Wi-Fi 射频与 SG90 带载电流波形。本轮通过 **严格宿主机 `gcc -std=c11 -Wall -Wextra -Werror` 全量 12 文件编译 + ESP-IDF 5.x API Mock + 8 组逻辑/集成测试** 验证了全部固件语法与业务逻辑，但首次在本地运行 `idf.py build` 时仍建议检查 ESP-IDF 具体小版本（5.2/5.3/5.4）的 `PRIV_REQUIRES` 依赖项（如 `esp_driver_ledc`/`esp_driver_gpio` 在 ESP-IDF 5.0–5.1 中合并在 `driver` 下，5.2+ 拆分独立，当前已同时兼容声明）。
2. **未执行 KiCad 官方 `kicad-cli sch erc` 与 PCB Layout**：本沙箱未预装 `kicad-cli`，原理图校验是通过自研递归 S-expression 解析器 + 14 项电气规则 + BOM 1:1 交叉检查 + Chromium 目视渲染完成的；交付范围为原理图与 BOM，尚未绘制双层 PCB Layout / Gerber 生产包。
3. **未做物理装机出粮重复性实验**：如上游机械报告所述，干粮粒径架桥、门片卡粒与红外穿透半透明 PETG 的实际反射电压均需装机实测标定。

### 建议下一步

1. 在本地电脑（已安装 ESP-IDF 5.2+ 与 KiCad 8）克隆 `output/repo.bundle`，执行一次 `idf.py build` 与 `kicad-cli sch erc hardware/kicad/guild_feeder.kicad_sch` 完成目标工具链终验。
2. 先用面包板/万用板接通 `ESP32 + SG90 + TCRT5000 + 470 µF 电容 + 5V/2A USB-C` 验证不掉电重启与红外实测 mV 读数，再决定是否基于本原理图继续设计 52 × 29 mm 专用底板 PCB（可交给 `eda` 专业镜像出嘉立创 Gerber/CPL 生产包）。
3. 后续固件迭代可选增强：增加 **mDNS (`guild-feeder.local`)**（引入 `espressif/mdns` 托管组件）、**HTTP OTA 无线升级** 与 **MQTT / Home Assistant 自动发现**。
