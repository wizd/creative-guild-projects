# SPEC

现状说明，只写最新事实。

## 交付物

ESP32-C3 桌面番茄钟：`firmware/`（ESP-IDF v5.5，无第三方组件）+ `hardware/`（KiCad 7，双层 50×40 mm，单面贴片）。

## 固件架构

| 位置 | 职责 |
|---|---|
| `components/pomo_core` | 纯 C，不依赖硬件，时间由参数传入：状态机、编码器与按键解码、灯环配色、旋律、设置校验、屏幕渲染 |
| `main/main.c` | 唯一持有计时状态的 10 ms 主循环；休眠与恢复 |
| `main/board.c` `display.c` `ring.c` `store.c` | GPIO/ADC/LEDC、SSD1306、WS2812B、NVS |
| `main/net.c` | STA，失败 5 次后开 WPA2 配网热点（APSTA）+ 劫持 DNS；SNTP |
| `main/web.c` | HTTP 接口。只经队列发命令、经互斥锁读快照，不碰计时状态 |

约束：
- 灯环、屏幕缺失或故障不得影响计时。
- 只有未运行且空闲 `CONFIG_POMO_IDLE_SLEEP_S`（300 s）才休眠；暂停的计时存 RTC 内存。
- 电池连续 3 次低于 3.3 V 时休眠。
- 设置整体校验，出错则全部不生效。`settings_t` 布局变化时修改 `store.c` 的键名版本。

## HTTP 接口

| 方法与路径 | 说明 |
|---|---|
| `GET /api/state` | 阶段、运行状态、轮次、剩余毫秒、进度、时钟、电池、网络 |
| `GET /api/screen` | 1024 字节 SSD1306 页格式帧缓冲 |
| `GET /api/config` | 设置，不含 WiFi 密码（`has_password`） |
| `POST /api/config` | 表单编码：`work short long rounds auto_start brightness volume ssid password tz ntp forget_wifi`。出错 400 `{"ok":false,"field":…}`；网络或 NTP 变化时 `restart:true` |
| `POST /api/action?do=` | `press` `switch` `left` `right` |

POST 必须带 `X-Pomodoro` 头（防跨站请求），否则 403。没有登录认证，信任边界是局域网。

## 硬件约定

- 引脚以 `firmware/main/board.h` 与 `hardware/scripts/design.py` 为准，两处须一致。
- `design.py` 的 `NETS` 独立于画图代码手写，`check_netlist.py` 用它核对 KiCad 导出的网表。
- IO8 需外部上拉，不能接断电的灯环，否则睡眠时倒灌约 0.3 mA；灯环数据因此用 IO20。
- 编码器 A/B 上拉 100k：触点可能停在闭合位。
- `scripts/pomodoro.ses` 是 freerouting 的布线结果。改动布局或网表后，设 `FREEROUTING` 重新布线。

## 测试矩阵

| 层 | 命令 | 覆盖 |
|---|---|---|
| 单元 | `make -C firmware/components/pomo_core/test` | 核心逻辑，ASan + UBSan |
| 端到端 | `firmware/test/e2e_qemu.py` | 真固件启动、HTTP、完整周期、持久化、重启、休眠进入 |
| 硬件 | `hardware/build.sh`（设 `KICAD8_CLI`） | 网表核对、ERC、DRC、原理图与 PCB 一致性 |
| 实物 | README「首板检查」 | **未执行**：WiFi、OLED、WS2812B、蜂鸣器、ADC、充电、唤醒、睡眠电流 |
