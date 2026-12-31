# 家庭任务看板 · 工程交付报告

本任务为创客公会开源项目交付了完整的**家庭任务看板**（MIT 授权，硬件估价约 ¥78，不含壳体与电源）：包含 Next.js 16 实时 Web 后台、ESP32-S3 + 3.5 寸 ILI9488 SPI 触摸屏固件（ESP-IDF v5.5 + LVGL 9.6）、KiCad 9 接线原理图与 BOM，以及配套测试与文档。

---

## 1. 交付摘要与产出清单

### 仓库结构（分支 `main`，HEAD `bc40a57`）

| 路径 | 说明 |
| :--- | :--- |
| `web/` | Next.js 16 + 自定义 Node 服务（同进程同端口 3000）：任务 CRUD REST API、WebSocket `/ws` 实时同步、家庭成员管理、OpenWeather 天气缓存、中国农历/节气/节日/调休月历、可选微信服务号模板消息提醒、SQLite（WAL）持久化、Vitest 与 Playwright 端到端测试、多阶段非 root `Dockerfile` 与 `docker-compose.yml` |
| `firmware/` | ESP-IDF v5.5 工程（目标 ESP32-S3 N16R8）：纯 C 核心 `components/board_core`（数据模型、JSON 协议、触摸校准数学）、纯 LVGL 9.6 界面 `components/board_ui`（含基于 Noto Sans CJK SC 转换的 Flash 点阵字库与图标，SIL OFL 1.1）、外设与网络 `main/`（ILI9488 SPI、XPT2046、WiFi/AP 配网、WebSocket 自动重连、5 分钟无触摸深睡与 T_IRQ/BOOT 唤醒）、PC 端 ASan/UBSan 单元测试与渲染工具 `host_test/` |
| `hardware/` | KiCad 9 接线原理图 `family_board.kicad_sch`、自定义符号库 `family_board.kicad_sym`、导出的接线 PDF `family_board.pdf`、物料表 `BOM.csv`（合计约 ¥78）及与固件 Kconfig 引脚交叉核对脚本 `check_pins.py` |
| `README.md` / `SPEC.md` / `LICENSE` | 开源项目总览与部署说明、架构与接口契约、MIT 许可证（字库许可证见 `firmware/components/board_ui/assets/OFL.txt`） |

### `output/` 交付文件

| 文件 / 目录 | 说明 |
| :--- | :--- |
| `output/REPORT.md` | 本交付报告 |
| `output/repo.bundle` | 完整无损 Git 仓库归档（约 2.1 MB，共 9 个原子提交） |
| `output/repo-meta.json` | 仓库分支、HEAD 提交与提交历史元数据 |
| `output/patch.diff` | 从仓库初始化到 HEAD (`root..bc40a57`) 的完整可读补丁 |
| `output/dist/family-board-esp32s3-merged.bin` | 真机 ESP32-S3（N16R8, 16MB Flash）单文件合并烧录镜像（4.5 MB，含 `0x0` Bootloader、`0x8000` 分区表、`0x10000` 应用固件，对应构建 `d53a694`，与 `bc40a57` 代码完全一致） |
| `output/dist/family_board.pdf` | KiCad 导出的模块接线原理图（免安装 KiCad 即可查阅） |
| `output/dist/BOM.csv` | 硬件物料清单与参考估价（合计约 ¥78，不含 USB 线、电源与壁挂壳体） |
| `output/dist/SHA256SUMS.txt` | `output/dist/` 交付文件 SHA-256 校验值 |
| `output/screenshots/` | 12 张实测验收截图：4 张浏览器界面（桌面、编辑任务、成员管理、移动端暗色）+ 8 张 QEMU 真实固件联调屏幕截图（配网、任务、完成态、推送更新、天气、日历、离线重连、令牌拒绝） |

---

## 2. 架构设计、关键决策与工程假设

完整数据模型、REST 路由、WebSocket v1 协议及固件任务划分详见仓库内 [`SPEC.md`](work/repo/SPEC.md)。以下列出关键工程决策与默认假设：

1. **单进程同端口 Web 后端**：`web/server.ts` 托管 Next.js 与 WebSocket `/ws`，所有写操作在同一个 SQLite 事务内递增 `rev` 并产生唯一事件；浏览器端通过 HttpOnly Cookie 鉴权，ESP32 设备通过 `Authorization: Bearer <DEVICE_TOKEN>` 鉴权（REST 仅允许只读 GET，任务完成态切换走 WS `task.setStatus`）。
2. **数据隐私边界**：成员的 `wechat_openid` 仅在后端提醒调度中使用，不出现在快照及设备可见接口中（对外仅暴露 `wechatBound: boolean`）。
3. **固件无锁 UI 与防误触设计**：WebSocket 收包任务仅负责拼帧入队，UI 任务独占 LVGL 与看板状态机；点击任务后乐观更新并延迟 1.5 秒重排以防手指下列表跳动，5 秒内未收到 `ack` 或失败则自动回滚并提示；离线时禁止修改状态。
4. **深睡省电与引脚约束**：5 分钟无触摸后关背光、屏幕休眠并进入 ESP32-S3 Deep Sleep；由 `T_IRQ`（GPIO4）或 `BOOT`（GPIO0）唤醒。背光控制（GPIO7）、复位（GPIO8）及两个 SPI 片选（GPIO10/GPIO14）全部位于 GPIO0–21，深睡时启用 GPIO Hold 锁住电平；默认假设使用 **ESP32-S3 N16R8（16MB Flash + 8MB 八线 PSRAM）**，避开 PSRAM 占用的 GPIO35–37，且屏幕 `SDO(MISO)` 悬空以避免与 XPT2046 争抢 SPI 总线。
5. **中文字库与存储权衡**：内置约 3 MB 的自定义 Flash 点阵字库（覆盖 GB2312 + 常见人名用字，不占 RAM，生僻字显示方框、自动滤除 Emoji），因此要求 16MB Flash 模组（4MB 型号装不下）。
6. **默认局域网部署假设**：默认运行在家庭局域网（树莓派 / NAS / 迷你主机）；如需公网访问，需置于 HTTPS 反向代理后并设置 `COOKIE_SECURE=1` 与 WebSocket `Upgrade` 透传。微信提醒需**已认证服务号**且默认关闭（未配置凭证时不报错、不影响主功能）。

---

## 3. 实测验证证据

所有验证均在最终代码基线上实际执行并通过（最近一次仅追加了 3 个 Python 脚本的 `+x` 权限提交 `bc40a57`，不涉及业务逻辑代码改动，且已复跑脚本与门禁）：

| 层级 | 执行命令 | 结果 |
| :--- | :--- | :--- |
| **Web 类型检查** | `cd work/repo/web && npx tsc --noEmit` | **PASS**（0 errors） |
| **Web 单元测试** | `cd work/repo/web && pnpm test` | **PASS**（Vitest 7 个测试文件，**43/43** 通过） |
| **Web 生产构建** | `cd work/repo/web && pnpm build` | **PASS**（Next.js 16.5.3 Turbopack + esbuild server 成功） |
| **Web 浏览器 E2E** | `CHROMIUM_PATH=/usr/bin/chromium SCREENSHOT_DIR=... pnpm test:e2e` | **PASS**（Playwright 无头 Chromium **8/8** 通过：REST CRUD、鉴权与跨站拦截、无 JS 登录安全、设备↔浏览器双向 WS 实时同步、UI 交互、移动端响应式与暗色模式、断线补齐、微信提醒去重链路） |
| **固件 PC 端单测 + UI** | `ctest --test-dir firmware/host_test/build --output-on-failure` | **PASS**（ASan/UBSan **2/2** 通过：`core`、`ui`） |
| **固件真机交叉编译** | `. /workspace/.dev-cache/esp/env.sh && cd firmware && idf.py build` | **PASS**（ESP-IDF v5.5.7，Bootloader `0x57c0` B 剩余 31%，`family_board.bin` `0x45fc20` B / 4.4 MB，8 MB app 分区剩余 45%） |
| **固件 QEMU 全链路联调** | `FLASH_IMAGE=... QEMU_BIN=... SCREENSHOT_DIR=... pnpm test:device` | **PASS**（QEMU esp32s3 9.2.2 + 真实 `web/dist/server.js` **7/7** 通过：首次开机 AP 配网与非法表单校验、点击完成与重排、横滑切页不误改任务、网页变更实时推送到屏、服务器重启自动重连、令牌轮换 401 提示与恢复、全程无崩溃重启） |
| **原理图电气规则检查** | `kicad-cli.sh sch erc --severity-all --exit-code-violations family_board.kicad_sch` | **PASS**（**0 Errors, 0 Warnings**） |
| **原理图↔固件引脚核对** | `KICAD_CLI=... ./check_pins.py` | **PASS**（**15 项连接，0 个问题**） |
| **安全与静态门禁** | `node "$OVM_DEV/dev-check.mjs" --repo work/repo --clean-export` | **PASS**（`gitleaks` 0 密钥泄露、`hadolint` 1 Dockerfile 清洁、`ruff` 0 告警；已清理 825 MB `node_modules` 及固件构建缓存，`work/repo` 瘦身至 8.1 MB） |

### 视觉验收截图（`output/screenshots/`）

已通过图像检查确认排版、中文渲染、农历/节气标注、暗色主题及 480×320 屏幕显示均正常无重叠/截断：
- 浏览器端：`desktop.png`、`edit-task.png`、`family.png`、`mobile-dark.png`
- QEMU 固件端：`device-qemu-setup.png`、`device-qemu-tasks.png`、`device-qemu-done.png`、`device-qemu-pushed.png`、`device-qemu-weather.png`、`device-qemu-calendar.png`、`device-qemu-offline.png`、`device-qemu-refused.png`

---

## 4. 还原、运行与部署指南

### 4.1 从归档还原 Git 仓库

```sh
git clone output/repo.bundle family-board
cd family-board
```

### 4.2 启动 Web 后台

**方式 A：Node 22 + pnpm 直接运行**

```sh
cd web
cp .env.example .env
# 编辑 .env：设置 ACCESS_PASSWORD；DEVICE_TOKEN 可用 `openssl rand -hex 16` 生成
# 可选填写 OPENWEATHER_API_KEY / 经纬度 与微信服务号配置
pnpm install
pnpm build
pnpm start
# 浏览器访问 http://<局域网IP>:3000
```

**方式 B：Docker Compose**

```sh
cd web
cp .env.example .env   # 填写密码、设备令牌与可选配置
docker compose up -d --build
```

SQLite 数据默认保存在 `web/data/board.db`（Docker 为 `board-data` 命名卷），在线热备命令：`sqlite3 data/board.db ".backup board.bak"`。

### 4.3 硬件接线与固件烧录

1. **接线**：按 `output/dist/family_board.pdf` 或 `hardware/README.md` 连接 ESP32-S3-DevKitC-1（N16R8）与 3.5 寸 14 针 ILI9488 + XPT2046 SPI 屏（注意 `SDO` 不接、背光经 Q1 AO3401A 控制、`T_IRQ` 经 10k 上拉接 GPIO4）。
2. **方式 A：直接烧录预编译镜像（推荐）**

   ```sh
   python3 -m esptool --chip esp32s3 -p /dev/ttyACM0 -b 460800 \
     --before default_reset --after hard_reset \
     write_flash --flash_mode dio --flash_size 16MB --flash_freq 80m \
     0x0 output/dist/family-board-esp32s3-merged.bin
   ```

3. **方式 B：从源码编译烧录（ESP-IDF v5.5）**

   ```sh
   . $IDF_PATH/export.sh
   cd firmware
   idf.py build
   idf.py -p /dev/ttyACM0 flash monitor
   ```

4. **首次开机配网**：开机后按屏幕提示点击 3 个红色十字完成触摸校准 → 手机扫码连上设备热点并访问 `http://192.168.4.1` → 填写 2.4 GHz WiFi、后台地址（如 `http://192.168.1.10:3000`）与 `DEVICE_TOKEN` 即可自动同步。日后如需重置配置，运行状态下按住 `BOOT` 键 3 秒即可清除 NVS 并重新配网。

---

## 5. 已知局限与后续建议

1. **需实物硬件验证的项（沙箱与 QEMU 无法仿真）**：
   - 2.4 GHz WiFi 实际连接稳定性与 SoftAP 手机扫码配网；
   - ILI9488 实际模组的色彩序（RGB/BGR）、反色与 180° 旋转参数（不同批次模组差异已在 `idf.py menuconfig` →「家庭任务看板」中预留开关，无需改代码）；
   - XPT2046 电阻触摸实际采样线性度与 `T_IRQ` 低电平中断唤醒可靠性、Deep Sleep 整机待机电流实测。
2. **Docker 镜像构建未在真实 Daemon 运行**：当前沙箱无 Docker daemon，`web/Dockerfile` 已通过 `hadolint` 检查且之前已在临时目录模拟验证构建与运行步骤，建议在目标宿主机执行 `docker compose up -d --build` 做一次端到端容器烟雾测试。
3. **NVS 凭证存储**：配网写入的 WiFi 密码与 `DEVICE_TOKEN` 以明文存于 NVS（未开启 Flash 加密），适合家庭自用开源项目；如需更高物理防拆安全，可在量产固件中启用 ESP32-S3 Flash Encryption。
4. **CAD 壁挂壳体衔接**：交付给独立 CAD 任务的安装参考为 ESP32-S3-DevKitC-1 + 3.5 寸 14 针 SPI 屏幕模块（480×320），建议壳体留出 USB-C 供电口及 `BOOT` 键按压孔（用于 3 秒长按重置配网）。
