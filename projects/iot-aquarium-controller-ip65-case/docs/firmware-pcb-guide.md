# 创客公会项目 #31 — 物联网鱼缸控制器（ESP32 固件 + KiCad 8 双层 PCB）交付报告

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/aquarium_controller__3d_top.png" alt="PCB 3D PCBA 正面渲染（80×60mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（80×60mm · 2层）</sub> | <img src="../hardware/pcb/renders_3d/aquarium_controller__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（80×60mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（80×60mm · 2层）</sub> |
| <img src="../hardware/pcb/docs/enclosure_fit.svg" alt="PCB 2D 正面 / 布局图（Enclosure Fit）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Enclosure Fit）</sub> | <img src="../hardware/pcb/docs/pcb_top_bottom.svg" alt="PCB 2D 背面图（Pcb Top Bottom）" width="420" /><br/><code>2D 背面</code> <sub>PCB 2D 背面图（Pcb Top Bottom）</sub> |
| <img src="../hardware/pcb/docs/schematic_block.svg" alt="电路原理图（Schematic Block）" width="420" /><br/><code>原理图</code> <sub>电路原理图（Schematic Block）</sub> |   |


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="images/phase2-dashboard_alarm_dark.png" alt="告警与异常状态界面（Dashboard Alarm Dark）" width="420" /><br/><code>Desktop</code> <sub>告警与异常状态界面（Dashboard Alarm Dark）</sub> | <img src="images/phase2-dashboard_desktop.png" alt="软件与控制台界面（Dashboard Desktop）" width="420" /><br/><code>Desktop</code> <sub>软件与控制台界面（Dashboard Desktop）</sub> |
| <img src="images/phase2-dashboard_mobile.png" alt="移动端界面预览（Dashboard Mobile）" width="420" /><br/><code>Mobile</code> <sub>移动端界面预览（Dashboard Mobile）</sub> |   |
<!-- PCB_UI_VISUALS_END -->

## 1. 交付摘要与产出清单

本任务承接上游 IP65 防水壳体交付件（`20261231-7db2c2ab`，130 × 90 × 40 mm 透明整盖防水壳体，主板空间 80 × 60 mm、安装孔距 72 × 52 mm），完成了完整的 **ESP-IDF 5.x + C11 嵌入式固件工程** 与 **KiCad 8 双层 PCB 工程及嘉立创可打样制造包**，并全部纳入 Git 版本归档与自动化验证闭环。

### 交付物总览（`output/`）

| 路径 | 用途说明 |
|---|---|
| `output/repo.bundle` | 完整无损 Git 仓库归档（`main` 分支，HEAD `0383c7d`，5 个原子提交，含全部固件源码、KiCad 工程、制造文件与测试脚本） |
| `output/patch.diff` | 本轮全量变更 Diff 补丁 |
| `output/repo-meta.json` | 仓库元数据（分支、HEAD Commit、提交记录与统计） |
| `output/dist/aquarium_controller_kicad8_v1.0.zip` | 完整 KiCad 8 工程包（原理图 + 双层 PCB + Gerber + BOM + CPL + 工程图） |
| `output/dist/gerber_aquarium_controller_v1.0.zip` | 嘉立创（JLCPCB）/ PCBWay 直接下单用 RS-274X Gerber + Excellon 钻孔压缩包（11 个标准制造层文件） |
| `output/dist/bom_jlcpcb.csv` | 嘉立创标准 BOM 表（72 颗电子件，全部含 LCSC 料号与参考单价，整板预估 BOM 约 `$7.63`） |
| `output/dist/cpl_jlcpcb.csv` | 嘉立创 SMT 贴片坐标表（62 颗顶面贴片件，Gerber 坐标系与标准旋转角） |
| `output/dist/drc_erc_report.json` | 独立 ERC / DRC / 机械孔位匹配 / 制造文件校验报告（0 错误、0 警告） |
| `output/screenshots/` | 6 张实测验收图：Web 仪表盘桌面/深色告警/移动端截图，及 PCB 双面布局、IP65 壳体 1:1 配合、电路架构框图 |

> 手机浏览器下载原件：用户登录 Maker 后可在 `https://maker.vcorp.ai/web-files?job=20261231-f84eee79` 直接获取 `output/` 下全部压缩包、BOM/CPL 与图片原件。

---

## 2. 系统架构与机械/电气 1:1 对齐

详细架构与接口契约见仓库根目录 `SPEC.md`。

### 2.1 与上游 IP65 防水壳体（`20261231-7db2c2ab`）机械精准匹配

- **板形尺寸**：`80.0 × 60.0 × 1.6 mm`（四角 R2.0 mm），实测与上游 `params.json`（`pcb_w=80, pcb_d=60, pcb_thick=1.6`）零偏差。
- **安装孔位**：4 颗 Ø3.2 mm 非金属化通孔（`H1–H4`）位于 `(4.0, 4.0)`、`(76.0, 4.0)`、`(4.0, 56.0)`、`(76.0, 56.0)`（中心距 `72.0 × 52.0 mm`），与壳体 4 根立柱坐标 `(±36, ±26)` 误差为 **0.0000 mm**。
- **高度裕量**：壳体板顶至透明盖内壁净高 `23.6 mm`，本板最高元件为 `K1/K2` 继电器（`15.0 mm`），顶部余量 **`8.6 mm`**；板底无高元件（纯贴片走线与测试点 ≤ 1.5 mm），相对 `7.6 mm` 板底净高余量 ≥ `6.1 mm`。
- **PG7 防水接头与端子对应**：
  - 前面板左→右：`R1+2` → `J3`（4P 5.08 mm 加热棒+水泵继电器端子）、`R3` → `J5`（2P 5.08 mm LED 灯带 PWM 端子）、`R4` → `J6`（3P 2.54 mm 喂食舵机排针）、`DC` → `J2`（2P 5.08 mm 5V 直流输入端子）。
  - 后面板左→右：`T` → `J7`（3P JST-XH DS18B20 水温探头接口）、`pH` → `J8`（3P JST-XH pH 探头/变送器接口）。
  - 调试/台面供电接口：`J1`（USB-C 16-pin，5.1 kΩ CC1/CC2 下拉 + `F1` 2A PTC 自恢复保险丝 + `D1` USBLC6 ESD + `U2` CH340C 自动下载电路）置于右板边，开盖插线即可烧录与供电，与 `J2` 经双 `SS34` 肖特基二极管防反灌合路到 `+5V`。
- **透明盖透视 6 颗状态灯**：`LED1–LED6`（0805：绿电源、蓝 WiFi、橙加热、青水泵、黄照明、红告警）沿 `Y = 42.2 mm` 居中横向等距排布，透过透明 PC 盖清晰直读。

![1:1 机械配合示意图](../hardware/pcb/docs/enclosure_fit.svg)

### 2.2 硬件核心电路亮点（KiCad 8 双层板）

![电路系统架构框图](../hardware/pcb/docs/schematic_block.svg)

<!-- removed broken legacy image ref: screenshots/pcb_layout.png -->

- **主控与天线净空**：`U1`（`ESP32-WROOM-32E-N4`，4 MB Flash）天线朝后板上沿放置，并在 `F.Cu`/`B.Cu` 设置严格无铜皮天线净空区（`X: 37..55 mm, Y: 0..6.8 mm`），经校验 0 违例。
- **高阻 pH 模拟前端**：`U5`（`MCP6002` 双运放）一路构建 `1.65 V` 虚地基准，一路做高输入阻抗跟随器，经 RC 抗混叠滤波与 `D9`（`BAT54S`）轨钳位进入 WiFi 无冲突的 `GPIO34`（`ADC1_CH6`）。
- **水泵故障电流采样**：在 `K2` 水泵常开输出回路串联 `R_SHUNT`（`0.05 Ω / 1W / 2512`）并配 `U4`（`INA180A1`，20 V/V 增益，灵敏度 `1.0 mV/mA`）送入 `GPIO35`（`ADC1_CH7`），实现干转/开路（`<80 mA`）、堵转过流（`>2500 mA`）及关断漏流/继电器粘连（`>150 mA`）精准检测。
- **安全低压与上电防误动**：`K1`/`K2` 继电器驱动（`Q3`/`Q4` S8050 + `D5`/`D6` SS14 续流）与 `R3` 灯带低边 N-MOSFET（`Q5` AO3400A + `D7` SS34）均配置 `10 kΩ` 下拉电阻，保证上电/复位期间执行器严格保持关闭；`C1`（470 µF）+ `C14`（220 µF）储能电容防止继电器吸合或舵机启转导致 ESP32 掉电重启。

### 2.3 固件模块架构（ESP-IDF 5.x + C11）

固件位于 `firmware/`，采用可移植 HAL 分层设计，核心控制逻辑与平台解耦：
- `components/aquarium_hal/`：ESP-IDF 5.x 真机驱动（`hal_esp32.c`：GPIO、LEDC 1kHz/12-bit 调光、LEDC 50Hz/14-bit 舵机、ADC1 oneshot + eFuse 校准、临界区 1-Wire 时序）与宿主机仿真驱动（`hal_sim.c`）。
- `components/ds18b20/`：1-Wire 非阻塞 750 ms 转换、Dallas CRC-8 校验、85°C 上电复位假值过滤、全 `0xFF`/`0x00` 断路/短路识别与连续 3 次失败置故障。
- `components/ph_sensor/`：16 次 ADC 采样排序去极值中值均值滤波、2 点缓冲液校准（4.01 / 6.86 / 9.18）、Nernst 温度斜率补偿、电极断线/短路及斜率老化检测。
- `components/aquarium_ctrl/`：
  - `thermostat.c`：目标温度 ± 迟滞（默认 25.0 ± 0.5°C）、30 s 最小开/关防频繁启停保护、32.0°C 硬超温急停（优先级高于手动覆盖）、探头故障强制断开。
  - `pump_ctrl.c`：启动 3 s 浪涌屏蔽、干转/堵转/粘连 3 拍防抖判定、堵转过流立即切断并锁存保护、喂食联动自动暂停水泵 5 分钟。
  - `light_ctrl.c`：每日定时开关（支持跨午夜时段）、分钟级日出日落平滑渐变、Gamma 2.2 感知亮度曲线映射 12-bit PWM、手动调光覆盖。
  - `feeder_ctrl.c`：最多 4 组每日定时槽（时/分/1–3 份）、防同分钟重复触发、非阻塞舵机倾倒-保持-回位-释放 PWM 状态机（空闲释放防舵机嗡鸣发热）。
  - `alarm_mgr.c`：10 类细粒度告警位掩码、防抖与高危急停即时锁存、32 条环形事件日志、联动 `LED6` 红灯与 `BZ1` 蜂鸣器、支持 Web 一键确认消音。
  - `aquarium_engine.c`：统一主控步进、288 点（24 小时 / 5 分钟粒度）环形历史存储、零外部依赖 C JSON 编解码与参数范围校验。
- `components/wifi_ntp/`：NVS 持久化 WiFi 凭据、STA 自动重连（6 次失败自动拉起 `AquariumCtrl-XXXX` 配网 SoftAP）、双服务器 SNTP（`ntp.aliyun.com` / `pool.ntp.org`）与 `CST-8` 时区对时、长按板载 `SW3` 按键 5 秒重置配网。
- `components/web_server/`：`esp_http_server` REST API + 内嵌单页响应式 Web 仪表盘（通过 `scripts/embed_web.py` 编译为 `web_dashboard_html.h`，无需额外 SPIFFS 分区即可开箱即用）。

### 2.4 Web 仪表盘视觉验收

遵循数据可视化规范：采用独立单轴双曲线（水温蓝色曲线 + 目标区间带 + 告警虚线；pH 青绿色曲线 + 安全区间带，配色经 Light/Dark 双模式色盲安全 ΔE 脚本校验通过）、支持十字准星悬停读数、24h/6h/1h 时间窗切换、曲线/数据表视图切换与深浅色主题切换。

| 桌面端正常态（1440×900） | 深色模式实时高温告警态（`TEMP_HIGH`） | 移动端响应式（390×844） |
|---|---|---|
| <!-- removed broken legacy image ref: screenshots/dashboard_desktop.png --> | <!-- removed broken legacy image ref: screenshots/dashboard_alarm_dark.png --> | <!-- removed broken legacy image ref: screenshots/dashboard_mobile.png --> |

---

## 3. 验证证据与质量门禁

> **沙箱工具链说明**：本沙箱预装 GCC 12、CMake、Node 22、Python 3.11、`ruff`、`gitleaks` 与无头 Chromium/Playwright，未预装 `idf.py`/Xtensa 交叉编译器及 `kicad-cli` 二进制。针对上述两项我们分别构建了**ESP-IDF 5.x 严格头文件桩编译门禁**与**独立 KiCad 8 语法/ERC/DRC/机械/Gerber 全项校验器**，并在真实运行态下跑通全部控制算法与 Web UI 端到端测试。

| 验证项目 | 执行命令 | 结果 |
|---|---|---|
| 1. C11 固件核心单元测试（ASan + UBSan） | `make -C firmware/host_tests test` | **7/7 PASS，0 失败，0 内存/未定义行为告警**（覆盖 DS18B20 CRC/85°C/断线、pH 校准/Nernst、温控迟滞/防抖/超温急停、水泵干转/堵转、灯带渐变/跨午夜、舵机扫描/防重、告警引擎/REST API） |
| 2. ESP-IDF 5.x 目标 C 文件严格编译检查 | `make -C firmware/host_tests check_idf` | **4/4 PASS**（`hal_esp32.c`、`wifi_ntp.c`、`web_server.c`、`app_main.c` 在 `-Wall -Wextra -Werror` 下 0 错误 0 警告） |
| 3. Web 仪表盘调色板色盲安全校验 | `node validate_palette.js`（Light/Dark `--pairs all`） | **ALL CHECKS PASS**（Light 最差 CVD ΔE 9.2、Dark 最差 CVD ΔE 9.4） |
| 4. 真实 HTTP 固件仿真 + Playwright 无头 Chromium E2E | `dev-service.mjs run` 启动 `aqua_sim_server 8088` + `node scripts/e2e_verify.mjs` | **PASS**：API 契约、曲线悬停、手动喂食、温控配置保存、数据表切换、`TEMP_HIGH` 实时告警注入与消音、深浅色切换、移动端零横向溢出均通过；**0 Console Error，0 Page Error** |
| 5. KiCad 8 / ERC / DRC / 机械配合 / Gerber / BOM / CPL 校验 | `python3 hardware/scripts/verify_pcb.py` | **PASS（0 错误、0 警告）**：76 原理图器件与 76 PCB 封装 100% 同步、55 条电气网络完整、0 封装重叠、最小线宽 `0.25 mm`、最小钻孔 `0.30 mm`、最小环宽 `0.15 mm`、0 天线净空违例、4 个 M3 孔位误差 `0.0000 mm`、11 个 RS-274X Gerber & Excellon 文件完整有效 |
| 6. 安全与静态质量门禁 | `node "$OVM_DEV/dev-check.mjs" --repo work/repo --clean-export` | **`gitleaks`: PASS（0 密钥泄漏）**；**`ruff`: PASS（0 Lint 错误）**；导出目录已瘦身 |

---

## 4. 还原、编译、烧录与打样指南

### 4.1 还原完整 Git 仓库

```bash
git clone output/repo.bundle aquarium-controller
cd aquarium-controller
```

### 4.2 编译与烧录 ESP32 固件（需本机安装 ESP-IDF 5.x）

```bash
cd firmware
idf.py set-target esp32
idf.py build
idf.py -p /dev/ttyUSB0 flash monitor
```

首次上电无 WiFi 配置时，设备将自动开启配网热点 `AquariumCtrl-XXXX`（IP `192.168.4.1`），手机连接后访问 `http://192.168.4.1` 点击右上角「WiFi 配网」输入 2.4 GHz WiFi 名称与密码即可自动切换 STA 模式并同步 NTP 时间。

### 4.3 宿主机本地运行 Web 仪表盘仿真（无需 ESP32 硬件）

```bash
make -C firmware/host_tests all test
./firmware/host_tests/aqua_sim_server 8080
# 浏览器打开 http://127.0.0.1:8080
```

### 4.4 KiCad 8 查看与嘉立创打样下单

1. 用 KiCad 8 打开 `hardware/kicad/aquarium_controller.kicad_pro`，查看原理图与双层 PCB，建议在正式投板前用 KiCad 8 内置 DRC 复核一次并按需重新敷铜（按 `B` 键）后复导 Gerber。
2. PCB 制板：直接上传 `output/dist/gerber_aquarium_controller_v1.0.zip`（双层 FR4，板厚 `1.6 mm`，1 oz 铜厚，绿色阻焊，无铅喷锡/沉金）。
3. SMT 贴片：上传 `output/dist/bom_jlcpcb.csv` 与 `output/dist/cpl_jlcpcb.csv`（62 颗顶面贴片件）；直插件（`K1/K2`、`J2/J3/J5/J6/J7/J8`、`C1/C14`）支持波峰焊或手工焊接。

---

## 5. 关键假设、安全边界与下一步建议

1. **安全低压边界（承接上游 IP65 壳体规范）**：本控制器外壳为缸外非接地塑料盒体，板载继电器直接切换 5V/12V/24V 安全低压水泵与加热设备。若需控制 220V 交流市电加热棒/水泵，请通过本板继电器干触点驱动外部独立合规强电箱或固态继电器（SSR），严禁将 220V 市电直接引入塑料壳体内部。
2. **模拟 pH 探头接口兼容**：`J8` 默认提供 `+5V / PH_RAW_IN / GND` 3 针接口，直接兼容市面常见 0–3.3V 输出型 pH 变送模块及高阻 BNC 转接板；若直连裸 BNC 玻璃电极且不经外部变送板，需将探头屏蔽层接 `PH_REF_1V65`（板上 `U5` 1.65V 虚地输出脚）并在 PCB 改版时增加 BNC 底座与 Guard Ring 保护环。
3. **本机实测建议**：在已安装 ESP-IDF 5.x 与 KiCad 8 的 Windows/Linux 开发机上执行一次 `idf.py build` 真机烧录，以及在 KiCad 8 PCB 编辑器内执行一次 `Inspect -> Design Rules Checker` 与 3D 视图同上游 `closed.step` 合装复核后即可小批量打样。
4. **用户档案参考**：参考用户档案中「ESP32 嵌入式工程 + KiCad/嘉立创生产包（Gerber/BOM/CPL）」高壁垒工程交付规范执行。
