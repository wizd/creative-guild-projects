# EnvMon v1.0 — ESP32-S3 环境监测仪交付报告

## 1. 交付摘要

已为创客公会开源项目完成 **EnvMon v1.0**（MIT 授权）的全套固件（ESP-IDF v5.5.7）、KiCad 7 电路与 60×45 mm 双层 PCB 嘉立创 SMT 生产包、零外部依赖内嵌 Web 仪表盘及完整文档，并通过主机单元/芯片模型测试、双目标编译、QEMU 全量 28 项端到端与浏览器验收及安全/规范门禁。

- **Git 仓库**：分支 `main`，HEAD `e02d0ec`（共 9 个原子提交，工作区洁净）
- **原件下载**：交付文件均位于 `output/`，可在 Maker 网页端获取：`https://maker.vcorp.ai/web-files?job=20261231-36eb4138`
- **档案引用说明**：本任务遵循用户档案（`PROFILE.md`）中的 `[P7]` 零信任安全防线与 ESP32-S3 / KiCad 嘉立创生产包重工程交付规范，未引用档案中的其他素材文件。

### 交付文件清单（`output/`）

| 文件 | 大小 | 用途 |
|---|---:|---|
| `output/REPORT.md` | — | 本交付报告 |
| `output/repo.bundle` | 1.0 MB | 完整 Git 历史归档（含 `firmware/`、`hardware/`、`web/`、`docs/`、`SPEC.md`、`README.md`、`LICENSE`） |
| `output/repo-meta.json` | 2.0 KB | 分支、HEAD 与提交元数据 |
| `output/patch.diff` | 24 KB | 本轮增量变更补丁（`c359044..e02d0ec`） |
| `output/dist/envmon-1.0.0-factory.bin` | 8.0 MB | 合并出厂镜像（含 bootloader、分区表、ota_data 与主固件，直接写至 `0x0`） |
| `output/dist/envmon-1.0.0-ota.bin` | 1.1 MB | 网页 OTA 升级包（`envmon.bin`，1,066,480 B） |
| `output/dist/envmon_gerber.zip` | 125 KB | 嘉立创 Gerber 与钻孔包（RS-274X / Excellon，10 文件） |
| `output/dist/bom_jlcpcb.csv` | 1.1 KB | 嘉立创贴片 BOM（20 种 / 42 颗正面 SMT，含 LCSC 料号） |
| `output/dist/cpl_jlcpcb.csv` | 2.4 KB | 嘉立创 SMT 坐标文件（已按 LCSC 官方焊盘逐脚校正旋转角与原点） |
| `output/dist/envmon_schematic.pdf` | 418 KB | 完整原理图 PDF |
| `output/dist/SHA256SUMS.txt` | 511 B | 上述全部生产与固件产物的 SHA-256 校验值 |
| `output/screenshots/*.png` | 6 张 | 无头 Chromium 实测截图（桌面浅/深色、悬停联动、缺传感器、移动端、设置弹窗） |

---

## 2. 架构与关键工程决策

完整接口与引脚契约见仓库根目录 `SPEC.md`。

### 硬件（`hardware/`）
- **核心选型**：ESP32-S3-MINI-1-N8（天线置于右上角板边双层禁铜区）、BME280（`0x76`，左下角双侧 1 mm 隔热铣槽 + 四周禁铜）、BH1750（`0x23`）、PMS5003（J2 1.25 mm 8P，UART1 + SET/RESET 控制）、1.3 寸 SH1106 OLED（J3 1×4 排母，`0x3C`，配 JP1/JP2 支持市售模块 VCC/GND 反序跳线）、EC11 编码器（SW3）、USB-C 5 V（CC1/CC2 5.1 kΩ 下拉 + 1.1 A 自恢复保险 + USBLC6 ESD + AMS1117-3.3）。
- **板型与制造**：60×45 mm 双层板（1.6 mm，最小线宽/间距 0.2/0.15 mm，最小过孔 0.6/0.3 mm）。除 SW3（EC11）与 J3（OLED 排母）外全部正面 SMT；CPL 已对照 LCSC 官方封装修正 BME280（+90°）、AMS1117（+180°）、USBLC6（+270°）与 USB-C 原点。

### 固件与内嵌 Web（`firmware/` + `web/`）
- **分层设计**：
  - `components/envcore/`：平台无关纯 C 核心（HJ 633-2026 / US EPA 2024 AQI、BME280 补偿与 Magnus 温度偏置湿度重算、PMS5003 解帧与风扇占空比、720×120 s = 24 h 环形历史、JSON/InfluxDB 行协议/Home Assistant Discovery 报文、EC11 分频、1bpp SH1106 渲染与 Noto Sans CJK SC 子集字库）。
  - `components/drivers/`：I2C（400 kHz + 掉线总线恢复）、BME280、BH1750、PMS5003（UART1）、SH1106（差分刷屏）、EC11（PCNT）。
  - `main/`：2 s 采样主循环、20 ms OLED 刷新、WiFi STA + 首次/断网 5 min 自动 WPA2 配网热点、mDNS（`<hostname>.local`）、MQTT（state/influx/status LWT + 8 个 HA Discovery 实体）、HTTP API + gzip 内嵌网页 + 8 位屏幕管理码鉴权（防 CSRF + 5 次错码锁定 60 s）+ 双分区 OTA 校验与试用回滚（需完成 10 次采样且联网确认，300 s 超时或中途断电自动回退）。
- **本轮收尾修复（commit `4b7fdc5`）**：
  1. `firmware/main/http.c`：新增 `send_error_unread()`，在 POST 接口提前返回 401/413/422/429/503 且存在未读请求体时，发送 `Connection: close` 与响应后调用 `shutdown(fd, SHUT_WR)` 避免 TCP RST，并以 4 KB 分块在 4 MB / 10 s 上限内排空后返回 `ESP_FAIL`，彻底消除 `esp_http_server` 默认 32 B 排空循环导致大包拒绝时服务器阻塞及 DoS 风险。
  2. `firmware/main/net_sim.c`：通过 `esp_register_shutdown_handler()` 在 `esp_restart()` 前停止 QEMU `open_eth` MAC，防止软复位后未重置的 `open_eth` DMA 将在途帧写入新启动 DRAM 导致偶发卡死。
  3. `firmware/test_qemu/test_e2e.py`：消除 `ota_0`/`ota_1` 分区名硬编码并将试用确认日志检查限定于最新一次 `probation` 之后。

### 关键工程假设
- 未收到额外上传素材，所有设计均按需求及公开器件手册完成；项目默认语言为简体中文，AQI 默认 HJ 633-2026（可在设置中切换 US EPA 2024）。
- 历史曲线存内存（重启归零），长期归档推荐通过内置 InfluxDB 行协议 + Telegraf 写入外部时序库。

---

## 3. 验证证据

所有软件与仿真测试均在本会话最终代码上实测通过，且 `output/repo.bundle` 与 `output/dist/SHA256SUMS.txt` 均已完成完整性校验：

| 层级 | 命令 | 结果 |
|---|---|---|
| 主机单元测试 + 芯片模型驱动测试（ASan+UBSan） | `make -C work/repo/firmware/test_host clean test` | **PASS**：`test_drivers` 3,539 checks / 0 failures；`test_core` 212,103 checks / 0 failures；8 条 Home Assistant Discovery JSON 解析全通过 |
| 硬件目标固件编译（ESP-IDF v5.5.7） | `bash /workspace/.dev-cache/fw.sh hw build` | **PASS**（0 error / 0 warning）：`envmon.bin` 1,066,480 B（`0x1045f0`），3 MB OTA 分区余 66% |
| QEMU 仿真目标固件编译 | `bash /workspace/.dev-cache/fw.sh sim build` | **PASS**（0 error / 0 warning）：`envmon.bin` 702,304 B（`0xab760`），分区余 78% |
| Playwright 浏览器仪表盘测试（无头 Chromium） | `bash /workspace/.dev-cache/e2e.sh -v test_dashboard.py` | **PASS：6/6**（77.88 s）——桌面浅/深色、移动端响应式、6 图联动十字光标与键盘导航、时间窗与数据表、缺传感器断线与空历史、设置保存重启与网页 OTA；6 张截图已存入 `output/screenshots/` 并目视核验 |
| QEMU 全量端到端测试（API/MQTT/HA/Influx/OTA） | `bash /workspace/.dev-cache/e2e.sh -v test_e2e.py` | **PASS：22/22**（317.33 s）——2 s 采样周期、24 h 历史、gzip 静态资源、管理码鉴权与 12 组非法配置拒绝、Mosquitto 鉴权 MQTT/HA 8 实体/Influx 行协议/LWT/掉电持久化、4 类坏镜像 OTA 拒绝（含 3 MB+ 413）、未确认断电自动回滚、确认后持久生效、5 次错码锁定 60 s、60 轮接口压测无内存泄漏及无崩溃/看门狗告警 |
| 硬件 EDA 校验（KiCad 9 + gerbv） | `hardware/tools/build.sh`（于 commit `9a35a9e`/`4efc6f0` 验收） | **PASS**：ERC 0 errors；DRC 0 errors、0 unconnected、0 schematic parity issues；Gerber 60×45 mm 外形与 BME280 隔热铣槽经 `gerbv` 核验 |
| 安全与导出规范门禁 | `node "$OVM_DEV/dev-check.mjs" --repo work/repo --clean-export` | **PASS（`ok: true`）**：`gitleaks` 0 密钥泄露；`shellcheck` 1/1 脚本清洁；`ruff` 报 12 条非阻断风格提示（`SIM115`/`RUF007`/`EXE001`，位于 `hardware/tools/` 辅助生成脚本，未改动已验证的硬件生成链路）；已清理 `managed_components/`、`test_host/build/`、`__pycache__/` 与 `.ruff_cache/` |
| 归档与产物完整性 | `git bundle verify` & `sha256sum -c SHA256SUMS.txt` | **PASS**：`output/repo.bundle` 完整校验通过（HEAD `e02d0ec`）；`output/dist/` 全部 6 项生产与固件文件 SHA-256 校验通过 |

---

## 4. 还原、烧录、制造与部署步骤

### 4.1 还原完整源码仓库
```bash
git clone output/repo.bundle envmon
cd envmon
```

### 4.2 烧录固件到 ESP32-S3-MINI-1-N8
- **方式 A（直接使用合并出厂镜像，无需安装 ESP-IDF）**：
  ```bash
  esptool.py --chip esp32s3 write_flash 0 output/dist/envmon-1.0.0-factory.bin
  ```
- **方式 B（从源码编译烧录，需 ESP-IDF 5.4/5.5）**：
  ```bash
  cd firmware
  idf.py set-target esp32s3
  idf.py build flash monitor
  ```
- **后续无线升级（OTA）**：访问 `http://envmon.local` →「设置」→ 输入 OLED 屏幕上的 8 位管理码 → 上传 `output/dist/envmon-1.0.0-ota.bin`。

### 4.3 嘉立创打板与贴片
1. 上传 `output/dist/envmon_gerber.zip`（2 层、1.6 mm）、`bom_jlcpcb.csv` 与 `cpl_jlcpcb.csv`。
2. 下单前在嘉立创 3D 预览逐项核对 `hardware/README.md#下单前检查`：U1 天线朝板边、U2/U3/U4 一脚方向、J1/J2 朝向、D1/D2 阴极；**备注「不洗板」**避免助焊剂进入 BME280 感应孔。
3. 手工焊接 SW3（EC11，LCSC `C202365`）与 J3（1×4 排母，LCSC `C2718488`）；插接 SH1106 与 PMS5003 前务必按 `README.md` 核对线序（OLED 可通过 JP1/JP2 对调 VCC/GND；PMS5003 严防同向/反向线接反烧毁数据脚）。

### 4.4 首次配网与集成
- 首次通电连接热点 `EnvMon-XXXXXX`（密码为 OLED 屏幕 8 位管理码），访问 `http://192.168.4.1` 配置 WiFi 与 MQTT。
- **Home Assistant**：填入 MQTT Broker URI 即可通过 MQTT Discovery 自动发现 8 个传感器实体。
- **InfluxDB**：勾选「同时发布 InfluxDB 行协议」，使用 `README.md` 中的 Telegraf `inputs.mqtt_consumer` 片段入库。

---

## 5. 已知限制与建议下一步

1. **BOM 成本与 ¥55 目标差距（已如实披露于 `README.md`）**：
   - 按 2026-12-31 嘉立创全球站实时 API 报价（1 USD = 6.6754 CNY）核算，仅板上元件小计单台约 **¥139**（10 台均价 **¥125**，100 台均价 **¥94**），其中 BME280 单颗约 ¥78.2、ESP32-S3-MINI-1-N8 约 ¥31.4、Alps EC11 约 ¥15.8；另加 PMS5003（约 ¥108，查询时缺货）、OLED 模块、PCB 与贴片费，按指定器件现价无法达到 ¥55。
   - **降本建议**：若需压低成本，可将 BME280 替换为 AHT20（约 ¥5，舍弃气压）或 BMP280+AHT20 组合，并改用国产通用 EC11（在 `menuconfig` 调整每格脉冲数为 4）及国内立创商城/散件渠道采购 PMS5003。
2. **尚未实物打样上板验证**：
   - 当前验证覆盖主机算法/驱动芯片模型、QEMU 真实网络/MQTT/OTA 栈及 KiCad ERC/DRC，但**尚未在真实 PCB 上通电实测**。建议首批打样 2~5 片，重点实测：
     - WiFi STA/SoftAP 射频表现与 mDNS 局域网解析；
     - AMS1117-3.3 搭配 22 µF 陶瓷输出电容在 WiFi 发射峰值时的 3.3 V 纹波（必要时换用钽电容或串联小阻值 ESR 电阻）；
     - BME280 隔热铣槽实际自热温升与 `temp_offset` 校准值；
     - EC11 每格脉冲数与 SH1106 实物显示对比度。
3. **非阻断代码风格项**：`hardware/tools/` 下 3 个辅助脚本在 `ruff` 检查中有 12 条低级别风格提示（如文件句柄上下文管理与 `itertools.pairwise`），不影响生产文件与固件；后续迭代若修改硬件脚本可一并清理。
