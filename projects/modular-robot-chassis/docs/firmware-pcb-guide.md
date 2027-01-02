# 创客公会项目 #32 · R150 模块化机器人底盘 — ESP32 固件与电机驱动 PCB 交付报告

<!-- PCB_UI_VISUALS_START -->
## PCB 3D 与电路实图预览 / PCB & Schematic Previews

> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。

| | |
|:---:|:---:|
| <img src="../hardware/pcb/renders_3d/r150_motor_board__3d_top.png" alt="PCB 3D PCBA 正面渲染（88×68mm · 2层）" width="420" /><br/><code>3D 正面</code> <sub>PCB 3D PCBA 正面渲染（88×68mm · 2层）</sub> | <img src="../hardware/pcb/renders_3d/r150_motor_board__3d_bottom.png" alt="PCB 3D PCBA 背面渲染（88×68mm · 2层）" width="420" /><br/><code>3D 背面</code> <sub>PCB 3D PCBA 背面渲染（88×68mm · 2层）</sub> |
| <img src="images/phase2-pcb_layout.png" alt="PCB 2D 正面 / 布局图（Pcb Layout）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Layout）</sub> | <img src="../hardware/pcb/fab/preview/pcb_layout.svg" alt="PCB 2D 正面 / 布局图（Pcb Layout）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（Pcb Layout）</sub> |
| <img src="../hardware/pcb/fab/preview/r150_fit_overlay.svg" alt="PCB 2D 正面 / 布局图（R150 Fit Overlay）" width="420" /><br/><code>2D 正面</code> <sub>PCB 2D 正面 / 布局图（R150 Fit Overlay）</sub> | <img src="../hardware/pcb/fab/preview/schematic_overview.svg" alt="电路原理图（Schematic Overview）" width="420" /><br/><code>原理图</code> <sub>电路原理图（Schematic Overview）</sub> |


## 软件与界面截图 / Software & UI Screenshots

![软件与控制台界面（Web Panel Desktop）](images/phase2-web_panel_desktop.png)

*软件与控制台界面（Web Panel Desktop）*
<!-- PCB_UI_VISUALS_END -->

## 1. 交付摘要与产物清单

面向已完成的 R150 双层差速机器人底盘（上游任务 `20261231-7bbf3f43`，Ø150 mm 圆板、40 mm 层间净空、上板 10 mm M3 孔阵、双 N20 电机、Ø65 mm 轮子、双节 18650 电池仓、车头 HC-SR04、侧向双红外与车底巡线位），完成全套 **ESP-IDF 5.x + C 嵌入式固件**与 **KiCad 8 双层电机驱动与主控 PCB 工程及 JLCPCB 生产制造包**。

### 核心交付文件（`output/`）

| 交付文件 | 说明 |
|---|---|
| `output/REPORT.md` | 本交付主报告（架构、引脚映射、验收证据、复现与打样指南） |
| `output/repo.bundle` | 完整无损 Git 仓库归档（`main` 分支 4 个原子提交，HEAD `1cc12d1`） |
| `output/repo-meta.json` | 仓库元数据（分支、提交列表与统计） |
| `output/patch.diff` | 本轮完整源码与工程增量补丁 |
| `output/dist/kicad/` | KiCad 8 完整工程（`r150_motor_board.kicad_pro` / `.kicad_sch` / `.kicad_pcb` / 库表） |
| `output/dist/fab/r150_gerbers.zip` | **JLCPCB 直传 Gerber + Excellon 钻孔压缩包**（8 个生产文件，88 × 68 mm 2 层板） |
| `output/dist/fab/bom_jlcpcb.csv` / `bom.csv` | JLCPCB 贴片 BOM（全部 77 颗物料均匹配真实 LCSC 料号）与人工采购表 |
| `output/dist/fab/cpl_jlcpcb.csv` | JLCPCB SMT 坐标贴片文件（Pick-and-Place，77 颗元件 1:1 匹配） |
| `output/screenshots/` | Web 控制面板桌面/移动端实测截图、PCB 布线图、R150 机械配合叠图与原理图架构图 |

---

## 2. 系统架构、R150 机械对齐与关键工程决策

完整架构与接口契约见仓库根目录 `SPEC.md`。

### 2.1 R150 机械接口 1:1 对齐
直接读取上游 `cad_source.py` 参数进行机械配合设计：
- **板形尺寸**：`88.0 × 68.0 mm`（2 层 FR4，1.6 mm，1 oz 铜，在 JLCPCB `100 × 100 mm` 特价打样档内）。
- **安装孔位**：4 颗 M3 安装孔（`H1–H4`，Ø3.2 mm 钻孔），孔距 **`80.0 × 60.0 mm`**，居中安装于 R150 `deck_upper` 的 10 mm M3 孔阵 `(±40, ±30)` 上，零误差对齐。
- **结构避让**：左右两侧距上板 4 处走线槽 `(±50, ±30)` 保持 **3.0 mm** 净距（左右电机+编码器接口 `J_MOT_L` / `J_MOT_R` 正好紧邻走线槽），距前后 4 根 M3×40 铜柱 `(±30, -50)` / `(±40, +50)` 保持 **16.0 mm** 净距。
- **运动学常数同步**：固件 `firmware/main/board_config.h` 直接锁死 R150 实测参数（轮径 `65.0 mm`、轮距 `182.8 mm`）。

![R150 上板机械配合叠图](../hardware/pcb/fab/preview/r150_fit_overlay.svg)

### 2.2 硬件电路架构（KiCad 8）
- **主控与自动烧录**：`ESP32-WROOM-32E-N4`（LCSC `C701341`，天线置于顶部中央 `X∈[34,54], Y∈[0,7]` 净空区，B.Cu 铺铜避让）+ `CH340C`（内置晶振，LCSC `C84681`）+ USB-C 16P（5.1 kΩ CC 下拉 + `SS34` 防倒灌）+ 双 `S8050` DTR/RTS 自动复位电路，免按 BOOT 一键 `idf.py flash`。
- **双路电机驱动与编码器**：板载 TI **`DRV8833PWPR`**（HTSSOP-16-EP，2.7–10.8 V，1.5 A RMS / 2.0 A 峰值每路，MOSFET 压降极低，比 L298N 更适配 2S 18650 驱动 6 V N20 电机），配 `0.2 Ω` 电流采样电阻（1.0 A 限流保护）、`nSLEEP` 10 kΩ 上电安全下拉及 `nFAULT` 故障检测；同时在固件 Kconfig 中原生支持 **`L298N`** 驱动切换。左右各提供 6-pin XH2.54 电机+霍尔编码器接口（兼容无编码器 2 线 N20 与 6 线编码器 N20）。
- **电源树与保护**：2S 18650（`6.0–8.4 V`）经 `KF301-2P` → `3 A PPTC` 自恢复保险丝 → `SW_PWR` 拨动开关 → `AO3401A` P-MOS 防反接 → `470 µF` 电机储能电容；`MP1584EN` 降压输出 `5.00 V`（`43 kΩ / 8.2 kΩ` E24 精确分压）供超声波与红外传感器；`AMS1117-3.3` 输出 `3.3 V` 供 ESP32 与扩展总线；`100 kΩ / 47 kΩ` 分压至 WiFi 安全的 `ADC1_CH0`（GPIO36）实时监测电量。
- **传感器与无冲突扩展总线**：
  - **HC-SR04 电平保护**：板载 `10 kΩ / 20 kΩ` 分压将 5 V `ECHO` 安全钳位至 ≤3.33 V 接入 `GPIO4`。
  - **I2C 红外传感中枢（`U5: PCF8574T @ 0x20`）**：单次 I2C 读取（~50 µs）同时采集 5 路车底巡线传感器（`P0–P4`）、R150 左右侧向红外避障传感器（`P5–P6`）与板载模式切换按键（`P7`），从而将 ESP32 原生 **`I2C0`（含 Qwiic/STEMMA QT）、`SPI3`（VSPI 6-pin）、`UART2`（4-pin）** 扩展口完整保留、零引脚复用冲突。
  - **零启动引导冲突**：全部 23 个 ESP32 GPIO 均避开 Flash 引脚（GPIO6–11）、WiFi 冲突的 ADC2 及 Strapping 陷阱（GPIO12 蜂鸣器基极 10 kΩ 下拉确保上电为 LOW）。

![原理图功能架构与引脚映射](../hardware/pcb/fab/preview/schematic_overview.svg)
![双层 PCB 布局与布线渲染图](../hardware/pcb/fab/preview/pcb_layout.svg)

### 2.3 嵌入式固件架构（ESP-IDF 5.x + C）
9 个高内聚组件 + `main/`，严格分离纯 C 算法层与 ESP-IDF 5.x 硬件驱动层：
1. **`motor_driver`**：20 kHz 静音 LEDC 慢衰减（Slow-Decay）PWM，同时支持 DRV8833 与 L298N Kconfig 编译切换。
2. **`encoder` + `kinematics` + `pid_controller`**：ESP-IDF 5.x 新版 `driver/pulse_cnt.h`（PCNT v2）双路 4× 正交解码，RK2 中点积分里程计 `(x, y, θ, v, ω)`，50 Hz 双轮速度闭环 PID（带前馈、抗积分饱和与测量值微分滤波）。
3. **`ultrasonic`**：`esp_timer` + GPIO 中断微秒回波测距、5 点中值滤波剔除毛刺、融合侧向双红外 `obs_L/obs_R` 的四状态避障状态机（`CLEAR → SLOW_DOWN → BACKING_UP → TURNING`）。
4. **`ir_line`**：ESP-IDF 5.x 新版 `driver/i2c_master.h` 读取 `PCF8574T`，5 路加权质心误差计算、转向 PID、丢线记忆旋转找回及超声波 <15 cm 紧急暂停保护。
5. **`remote_ctrl`**：统一 WiFi WebSocket + NimBLE BLE GATT（服务 `0xFFE0`，RX `0xFFE1`，TX Notify `0xFFE2`）虚拟摇杆协议，支持死区/指数曲线整形与 **500 ms 断联看门狗自动急停**。
6. **`web_panel`**：`esp_http_server` 将 `www/index.html` / `style.css` / `app.js` 直接通过 `EMBED_TXTFILES` 打包进 Flash（100% 离线，零外部 CDN），手机连接 SoftAP `R150-Robot` 后访问 `http://192.168.4.1/` 即可触控虚拟摇杆、切换模式、在线调 PID、查看实时传感器与 2D 轨迹图，并支持手机 Chrome Web Bluetooth 直连。
7. **`expansion_bus`**：预初始化 `I2C0`（带启动自动扫描上报）、`SPI3`、`UART2`、`ADC1_CH0` 电量监测、状态灯与低电/故障蜂鸣告警。

---

## 3. 验证与测试证据

| 验证项 | 执行命令 | 结果 |
|---|---|---|
| **C 单元测试 + 闭环物理仿真**（ASan + UBSan） | `cmake -S firmware/tests -B /tmp/r150_test_build && cmake --build /tmp/r150_test_build && ctest --test-dir /tmp/r150_test_build --output-on-failure` | **6/6 测试套全部通过**（PID 速度收敛与抗饱和、差速运动学与 90°/直线里程计、DRV8833/L298N PWM 映射、超声波中值滤波与避障 FSM、5 路红外质心与丢线找回、WiFi/BLE 摇杆协议与 500 ms 看门狗） |
| **ESP-IDF 5.x 全树严格语法检查** | `bash firmware/tests/check_esp32_syntax.sh` | **8/8 ESP32 C 源文件全部通过** `gcc -std=c11 -fsyntax-only -Wall -Wextra -Werror` |
| **KiCad 8 ERC / 几何 DRC / 固件引脚同步 / Gerber 校验** | `python3 hardware/scripts/verify_hardware.py` | **`ok: true`，0 错误、0 警告**：81 封装 / 77 BOM 物料 / 69 网络，**68/68 可布网络 100% 布通（0 飞线）**，793 铜线 / 176 过孔，**0 封装重叠、0 同层异网短路、23/23 ESP32 GPIO 固件↔PCB 一致、8/8 Gerber/Excellon 格式校验通过** |
| **Web 控制面板真浏览器端到端验收**（Playwright + Headless Chromium） | `node tools/e2e_web_panel.mjs` | **`ok: true`，0 Console 错误、0 Page 错误**；实测通过 WS 遥测推流、MANUAL 虚拟摇杆拖拽驱动轮速与里程计轨迹、在线 PID 参数下发、LINE_FOLLOW/OBSTACLE_AVOID 模式切换、E-STOP 急停，并已人工目视审阅桌面与移动端截图 |
| **安全与静态代码质量门禁** | `node "$OVM_DEV/dev-check.mjs" --repo work/repo --clean-export` | **`gitleaks`（0 密钥泄露）、`shellcheck`（0 警告）、`ruff`（0 警告）全部通过** |

<!-- removed broken legacy image ref: screenshots/web_panel_desktop.png -->
<!-- removed broken legacy image ref: screenshots/web_panel_mobile.png -->

---

## 4. 恢复、编译烧录与 PCB 打样指南

### 4.1 从交付归档恢复完整 Git 仓库
```bash
git clone output/repo.bundle r150-robot
cd r150-robot
```

### 4.2 编译与烧录 ESP32 固件（需本机安装 ESP-IDF 5.2+）
```bash
cd firmware
idf.py set-target esp32
idf.py menuconfig        # 可按需切换 DRV8833/L298N、设置编码器 ticks/rev、WiFi SSID/密码
idf.py build
idf.py -p /dev/ttyUSB0 flash monitor
```
上电后手机连接 WiFi **`R150-Robot`**（默认密码 `r150maker32`），浏览器打开 **`http://192.168.4.1/`**（或使用 BLE 连接 **`R150-Bot`**，服务 UUID `0xFFE0`）。

### 4.3 本地无硬件联调 Web 控制面板
```bash
node tools/mock_robot_server.mjs
# 浏览器打开 http://127.0.0.1:18080/
```

### 4.4 KiCad 8 打开与 JLCPCB 打样贴片
1. **KiCad 8 审图与修改**：在 KiCad 8.0+ 中直接打开 `hardware/kicad/r150_motor_board.kicad_pro`（修改脚本 `hardware/scripts/generate_kicad.py` 可一键无损重建并重跑 DRC）。
2. **JLCPCB 下单**：
   - PCB 制板上传：`output/dist/fab/r150_gerbers.zip`（2 层、88 × 68 mm、1.6 mm 板厚、1 oz 铜、绿油白字）
   - SMT 贴片上传：`output/dist/fab/bom_jlcpcb.csv` + `output/dist/fab/cpl_jlcpcb.csv`
3. **装车**：使用 4 颗 M3 × 6 尼龙隔离柱将 PCB 固定在 R150 上板 `(±40, ±30)` 孔位；车底电机、编码器、电池与巡线线束从上板 4 处走线槽引出后直插板边对应接口。

---

## 5. 关键假设、环境边界与后续建议

- **工具链环境说明**：本一次性开发沙箱未预装 `xtensa-esp32-elf-gcc`（ESP-IDF 交叉编译器）与 `kicad-cli`，因此本次采用**本地原生 GCC 12（ASan/UBSan）闭环仿真单测 + 严格 ESP-IDF 5.x API 头文件语法检查 + 独立 Python S-Expression ERC/几何 DRC/Gerber 校验 + Playwright 真浏览器端到端验收**进行全链路验证。建议在实际投板与装车前：
  1. 在装有 ESP-IDF 5.2+ 的开发机执行一次 `idf.py build` 生成最终 `.bin` 烧录镜像；
  2. 在 KiCad 8 GUI 中打开 `r150_motor_board.kicad_pcb`，按 `B` 键重新灌注 `B.Cu` GND 铺铜并运行一次官方 DRC + 3D 预览核验元件机械干涉（尤其是立式电容 `C4` 与电解/接插件高度 <40 mm）。
- **编码器适配**：上游 R150 默认选型为无编码器 N20 电机，若选用带霍尔编码器的 N20（常见 7 PPR × 100:1 = 2800 ticks/rev），直接插 `J_MOT_L` / `J_MOT_R` 6-pin 座即可；若编码器减速比不同，在 `idf.py menuconfig` 修改 `CONFIG_R150_ENCODER_TICKS_PER_REV` 即可。
- **用户档案复用说明**：遵循用户档案中“重工具链嵌入式 + EDA/PCB 嘉立创生产包（Gerber/BOM/CPL）全链路工程验证”与零信任安全规范，所有固件、硬件与测试代码均按 MIT 许可原创编写。
