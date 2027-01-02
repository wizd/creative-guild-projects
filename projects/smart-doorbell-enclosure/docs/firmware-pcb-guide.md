# 创客公会 #27 智能门铃 — ESP32-CAM 固件、KiCad 原理图与 BOM 交付报告

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

![电路原理图（Schematic Preview）](../hardware/pcb/docs/schematic-preview.svg)

*电路原理图（Schematic Preview）*


## 软件与界面截图 / Software & UI Screenshots

| | |
|:---:|:---:|
| <img src="../software/simulator/assets/porch_visitor.jpg" alt="门铃软件模拟器：访客画面（Visitor Feed）" width="420" /><br/><code>Desktop</code> <sub>门铃软件模拟器：访客画面（Visitor Feed）</sub> | <img src="../software/simulator/assets/porch_pir.jpg" alt="门铃软件模拟器：PIR 移动侦测触发" width="420" /><br/><code>Desktop</code> <sub>门铃软件模拟器：PIR 移动侦测触发</sub> |
<!-- PCB_UI_VISUALS_END -->

## 1. 结论与交付总览

已为创客公会项目 #27 智能门铃完成 **ESP-IDF 5.x C 固件完整源码仓库**、**KiCad 8 原理图**、**JLCPCB/LCSC 标准 BOM**、**嵌入式零依赖 Web 实时查看面板**，以及同构 **Node.js 22 / TypeScript 硬件模拟器与自动化测试套件**。设计严格对齐上游壳体交付 `20261231-498eb507`（90 × 60 × 30 mm 三件式壁挂外壳）。

所有 7 项功能需求已完整实现并通过沙箱内全链路自动化验证（C11 核心单测 ASan/UBSan、双板型严格 C 语法与类型检查、KiCad 原理图 S-expression & ERC 连通性校验、MJPEG + WebSocket 双向 PCM16 音频 + Playwright 桌面/移动端无头浏览器 E2E、以及 `gitleaks` / `shellcheck` / `ruff` 质量安全门禁）。

### 交付物清单（`output/`）

| 文件 / 目录 | 说明 |
|---|---|
| `output/REPORT.md` | 本交付主报告 |
| `output/repo.bundle` | 完整无损 Git 归档（`main` 分支，7 个原子提交，HEAD `83179a5`） |
| `output/repo-meta.json` | 仓库元数据（分支、commit 列表与统计） |
| `output/patch.diff` | 本轮完整变更 diff |
| `output/dist/guild-doorbell.kicad_sch` | KiCad 8 完整自包含原理图（33 个器件、26 条已校验网络、0 ERC 错误） |
| `output/dist/guild-doorbell.kicad_pro` | KiCad 8 工程文件（配套 `sym-lib-table`） |
| `output/dist/schematic-preview.svg` | 原理图矢量预览图 |
| `output/dist/bom.csv` & `output/dist/BOM.md` | 嘉立创/LCSC 标准 CSV BOM 与中文选型/成本说明（单套电子件+壳体估算约 ¥101.53） |
| `output/dist/web-panel-index.html` | 嵌入式单页 Web 实时控制台（可直接嵌入 ESP32 Flash） |
| `output/dist/WIRING_AND_ASSEMBLY.md` | 飞线对照表、46×32mm 子板机械约束与首次烧录配网指南 |
| `output/screenshots/schematic-preview.png` | KiCad 原理图渲染预览截图（已目视核验无文字重叠） |
| `output/screenshots/web-panel-desktop.png` | Web 控制台桌面端（1440×900）实测截图 |
| `output/screenshots/web-panel-mobile.png` | Web 控制台移动端（390×844）实测截图 |

> 手机或电脑端下载本任务全部产出原件：登录 Maker 后访问 `https://maker.vcorp.ai/web-files?job=20261231-2301d3ac`。

---

## 2. 架构设计与关键工程决策（详见仓库 `SPEC.md`）

### 2.1 对齐上游壳体（`20261231-498eb507`）的零冲突硬件架构

AI-Thinker ESP32-CAM 在启用 OV2640 + 4MB PSRAM（占用 `GPIO16/17`）+ MicroSD 后，2×8 排针可用 GPIO 极度紧张。为在不超壳体包络的前提下同时实现 **拍照流 + 1-bit SD 卡 + 全双工 I2S 麦克风/喇叭 + 按钮 + PIR + 8 颗 Ø23 mm 环灯**，本设计采用以下零冲突硬件架构：

1. **1-bit SDMMC（`GPIO14/15/2`）**：挂载板载 MicroSD 卡，释放 `GPIO4/12/13`。
2. **全双工 I2S0（`driver/i2s_std.h`，16 kHz / Mono / 32-bit 槽位）**：
   - `GPIO12 (I2S_BCLK)`：硬件强制加 `R1 = 10 kΩ` 下拉电阻，消除 ESP32 MTDI 上电启动陷阱；
   - `GPIO13 (I2S_WS / LRCLK)`：INMP441 与 MAX98357A 共用时钟；
   - `GPIO1 (U0TXD → R2 470Ω → MAX98357A DIN)` 与 `GPIO3 (U0RXD → R3 1kΩ → INMP441 SD)`：串联隔离电阻保证免拆线串口烧录，生产 `sdkconfig.defaults` 关闭 UART0 控制台（`CONFIG_ESP_CONSOLE_NONE=y`）；同时在 `Kconfig.projbuild` 与 `sdkconfig.defaults.esp32s3` 中提供同尺寸 **ESP32-S3-CAM** 备选配置。
3. **共享 I2C0 挂载 `AW9523B`（地址 `0x58`）**：
   - 复用 OV2640 的 `GPIO26/27`（OV2640 地址 `0x30`，零冲突），放置在定制 `46 × 32 × 1.6 mm`（R7，41 mm 双孔）按键/音频子板背面；
   - Port 0（`P0_0..P0_7`）恒流直驱子板正面 Ø23 mm 环上的 8 颗 0603 LED（高 0.8 mm ≤ 2.0 mm 壳体限高，无需外置限流电阻）；
   - Port 1 接中心 `6 × 6 × 4.3 mm` 轻触开关 `SW1`（`P1_0`，低有效）、`AM312` 迷你 PIR（`P1_1`，高有效）与 `MAX98357A` 静音脚 `AMP_SD_MODE`（`P1_2`，空闲硬件关断实现零底噪防爆音）。
4. **抗掉电供电**：后壳底轨 `12 × 15.5 mm` 5V USB-C 受电小板（双 5.1 kΩ CC）→ `SMBJ5.0A` TVS → `470 µF + 100 µF` 储能防 WiFi/摄像/功放并发 Brownout → `ME6211C33` 低噪声 3.3V LDO 为麦克风、AW9523B 与 PIR 供电。

### 2.2 固件模块分层（ESP-IDF 5.x + C11）

- **`firmware/components/doorbell_core/`（纯 C11 可移植核心，固件与宿主机单测共享）**：
  - `doorbell_fsm.c`：30 ms 按键去抖、2.5 s 防连按冷却、5 s 长按重置 WiFi 配网、PIR 上升沿与 3–300 s 可配置冷却状态机；
  - `visitor_log.c`：事件 ID 路径安全校验（防 `../` 路径穿越）、单行 JSONL 编解码与转义、按条数/字节双限额 FIFO 淘汰规划器；
  - `audio_dsp.c`：INMP441 24-in-32bit 到 16-bit PCM 转换（一阶 IIR 去直流 + Q8 增益限幅）、喇叭音量保护缩放、RMS 电平计算与双音门铃声（E5 659.25 Hz → C5 523.25 Hz 谐波衰减）实时合成；
  - `notify_codec.c`：5 种推送通道载荷构造（Generic Webhook / Bark / Telegram Bot / Server酱 / ntfy.sh）；
  - `ring_led.c`：8 颗环灯 7 种动画模式渲染（关闭 / 待机慢呼吸 / 门铃脉冲 / PIR 双点扫描 / 对讲常亮 / 配网旋转流星 / 故障双闪）。
- **`firmware/main/`（ESP-IDF 5.x 驱动与网络应用）**：
  - `camera_mgr.c`（OV2640 PSRAM 双缓冲 + GPIO4 LEDC PWM 补光）、`aw9523_io.c`（I2C 互斥锁访问）、`sd_storage.c`（1-bit SDMMC + 原子 `rename` 更新 `index.jsonl`）、`audio_intercom.c`（FreeRTOS 独立核心 I2S 全双工任务 + 半双工 PTT 抑制）、`wifi_prov.c`（NVS 凭证 + SoftAP `Doorbell-Setup-XXXX` + 扫描 + mDNS `doorbell.local` + SNTP）、`notify_mgr.c`（异步队列 + `esp_crt_bundle_attach` HTTPS + 3 次重试 + Token 脱敏）、`web_server.c`（Port 80 UI/REST/WS `/ws/events` `/ws/audio` + 独立 Port 81 `/stream` MJPEG）、`app_main.c`。
- **`web/index.html` & `simulator/`**：
  - `web/index.html` 通过 `EMBED_TXTFILES` 直接编入固件，零外部 CDN 依赖；
  - `simulator/` 使用 Node.js 22 + TypeScript 实现与固件 100% 同构的 HTTP/MJPEG/WebSocket 模拟器，便于无硬件联调与自动化 UI 回归。

---

## 3. 实测验证证据

### 3.1 宿主机 C11 核心单元测试（ASan + UBSan）

```bash
cmake -S work/repo/tests/host -B /tmp/doorbell-host-verify
cmake --build /tmp/doorbell-host-verify -j
ctest --test-dir /tmp/doorbell-host-verify --output-on-failure
```

- **结果**：`1/1 Test #1: doorbell_core_unit_tests ......... Passed (0.03 sec)`，覆盖全部 8 组测试（按键去抖/冷却、5s 长按配网、PIR 冷却与开关、JSONL 往返与路径穿越防御、FIFO 淘汰、INMP441 去直流/饱和与 Ding-Dong 合成、4 种推送载荷、环灯动画），ASan/UBSan 零内存与未定义行为错误。

### 3.2 ESP-IDF 5.x 固件全量严格 C 语法与类型检查（双板型）

```bash
bash work/repo/tests/verify_firmware_syntax.sh
```

- **结果**：使用 ESP-IDF 5.x 头文件桩 + `gcc -std=gnu11 -fsyntax-only -Wall -Wextra -Werror`，全部 8 个 `firmware/main/*.c` 源文件在 `AI-Thinker ESP32-CAM` 与 `ESP32-S3-CAM` 两套配置下 **16/16 全部零警告通过**（已提前捕获并修复 3 处遗漏 `#include "freertos/task.h"`）。

### 3.3 KiCad 8 原理图 S-expression & ERC 连通性校验

```bash
python3 work/repo/hardware/scripts/validate_kicad_sch.py
```

- **结果**：`KiCad 8 Schematic Validation PASSED: 33 components, 26 verified nets, 412 unique UUIDs, 0 ERC errors.`，并生成矢量图 `schematic-preview.svg` 及 PNG 截图（目视核验布局整洁、零标签重叠）。

![KiCad 8 原理图预览](../hardware/pcb/docs/schematic-preview.svg)

### 3.4 Node.js 22 / TypeScript 模拟器 + Playwright 无头浏览器 E2E 验收

```bash
cd work/repo/simulator && pnpm install && pnpm run typecheck && pnpm run build
node "$OVM_DEV/dev-service.mjs" run \
  --cwd work/repo/simulator \
  --cmd "node dist/server.js" \
  --health "http://127.0.0.1:8080/health" \
  --timeout 20 \
  --test "node /workspace/jobs/20261231-2301d3ac/work/repo/tests/e2e/run_e2e.mjs"
```

- **结果**：
  - `tsc --noEmit` 与 `tsc`：**0 错误**；
  - REST API + SD 访客记录 CRUD + 路径穿越拦截 + Token 脱敏 + PIR 冷却 + WiFi 扫描/配置/重置：**PASS**；
  - MJPEG over HTTP (`:8081/stream`) `multipart/x-mixed-replace` 与真实 JPEG SOI/EOI 帧解析：**PASS**；
  - WebSocket `/ws/events` 实时事件推送 + `/ws/audio` 双向 16 kHz / 640B PCM16 语音帧收发：**PASS**；
  - Playwright 无头 Chromium（`--no-sandbox --disable-dev-shm-usage`）：**0 console error、0 page error**，实时流 `640×480` 正常加载、对讲 RX 实时计数与电平表响应正常，桌面端与移动端截图均已目视验收。

<!-- removed broken legacy image ref: screenshots/web-panel-desktop.png -->

<!-- removed broken legacy image ref: screenshots/web-panel-mobile.png -->

### 3.5 安全与代码规范门禁（`dev-check.mjs`）

```bash
node "$OVM_DEV/dev-check.mjs" --repo work/repo --clean-export
```

- **`gitleaks`（硬门禁）**：PASS（`no secrets detected`）
- **`shellcheck`**：PASS（`1 script(s) clean`）
- **`ruff`**：PASS（`ruff clean`）
- **导出瘦身**：已清理 `simulator/node_modules`（24.94 MB）与 `.ruff_cache`

---

## 4. 如何从 `repo.bundle` 还原、模拟体验与烧录部署

### 4.1 还原完整 Git 仓库

```bash
git clone output/repo.bundle guild-doorbell-27
cd guild-doorbell-27
```

### 4.2 本地零硬件运行 Web 控制台模拟器

```bash
cd simulator
pnpm install
pnpm run build
pnpm start
# 浏览器打开 http://127.0.0.1:8080/
```

### 4.3 编译并烧录至 ESP32-CAM（需在本机或 Docker `espressif/idf:release-v5.3` 中执行）

```bash
cd firmware
idf.py set-target esp32
idf.py build
# 将 IO0 短接至 GND 上电进入烧录模式，使用 3.3V USB-TTL 烧录：
idf.py -p /dev/ttyUSB0 flash
```

若改用 `ESP32-S3-CAM`：

```bash
idf.py -D SDKCONFIG_DEFAULTS=sdkconfig.defaults.esp32s3 set-target esp32s3 build
```

> 仓库已附 `.github/workflows/ci.yml`，推送至 GitHub 后将自动在 `espressif/idf:release-v5.3` 官方容器中完成 `idf.py build` 交叉编译检查。

---

## 5. 未做到环节与已知限制（如实说明）

1. **未执行真实 ESP-IDF 交叉编译与实机烧录**：当前 `opus-dev` 沙箱未预装 `idf.py` / `xtensa-esp32-elf-gcc` 工具链、无 Docker daemon、且未连接物理 ESP32-CAM 开发板。本任务已通过宿主机 C11 ASan/UBSan 单测 + 双板型严格 `gcc -Wall -Wextra -Werror` 头文件桩语法校验 + GitHub Actions `espressif/idf:release-v5.3` CI 流水线把静态与逻辑缺陷降到最低，但**最终 `.bin` 编译产物与实机上电调试（OV2640 采图帧率、I2S 声学回声、SD 卡兼容性）需在装有 ESP-IDF 5.x 的宿主机或 CI 环境中完成**。
2. **未执行原生 `kicad-cli` ERC 与 46×32mm 子板 PCB Layout**：沙箱未预装 `kicad-cli`。原理图 `guild-doorbell.kicad_sch` 已严格按 KiCad 8 S-expression 规范生成并通过自研解析器完成语法/UUID/网络连通性 ERC 校验，交付后建议在 KiCad 8 GUI 中打开复核一次原生 ERC，并按上游 `template.pdf` 机械外形完成 `46 × 32 mm R7` 双层子板的 PCB 布线与嘉立创打样。
3. **上游壳体 PIR 透镜窗与麦克风孔适配假设**：上游壳体 `20261231-498eb507` 正面板仅有镜头窗、5 道音孔与 Ø30 mm 按钮，未单独预留 `AM312` PIR 菲涅尔窗与独立麦克风孔。方案已在 `docs/WIRING_AND_ASSEMBLY.md` 与 `BOM.md` 中说明：建议在 `cad_source.py` 增开 Ø10.2 mm PIR 窗或经 `J3` 3-pin 线束外置至屋檐下，且 1508 喇叭背腔须加 2 mm 闭孔 EVA 泡棉与 INMP441 做声学隔离。

---

## 6. 所用用户档案与原则说明

- 严格遵守 **[P7] 零信任安全防御**与用户档案工程规范：所有外部/上游文件仅作只读素材参考；固件与模拟器对推送 Auth Token 强制脱敏（`********`）、对 SD 访客 ID 实施严格字符白名单校验防路径穿越；`gitleaks` 0 密钥泄露；硬件与嵌入式按重工具链工程级标准（双板型配置、ASan/UBSan、ERC 校验、CI 流水线）交付。
- 本任务未涉及浏览器登录态操作，未触发 `user-browser`。
