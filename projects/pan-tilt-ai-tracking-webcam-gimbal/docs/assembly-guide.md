# TrackCam AI · 双轴桌面云台摄像头座

**TrackCam AI: 2-Axis Pan-Tilt AI Auto-Tracking Desk Webcam Gimbal**  
Creative Guild · Batch 3 · #83 · `hybrid` · `pan-tilt-ai-tracking-webcam-gimbal` · MIT

![TrackCam AI CAD rendering](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

![多视角与结构工程表（Sheet）](images/sheet.png)

*多视角与结构工程表（Sheet）*
<!-- ASSEMBLY_VISUALS_END -->

## 中文

视频会议中，讲解者需要离开座位、切换机位，也需要一种看得见的隐私状态。这个开源项目借鉴热销自动追踪摄像头的使用场景，采用可折叠配重夹脚、磁吸快装托架和朝下锁定的镜头舱。**结构设计 是可打样的机械设计。** 接口预留给后续人脸追踪控制板和软件，本包没有自动追踪程序、整机电路或实物性能认证。

| 项目 | 规格 |
| --- | --- |
| 桌面包络 | 底座 Ø64，整机平视 75.5 × 64 × 98 mm，右侧含电机罩 |
| 水平 | 20 方短身步进、608 轴承、机械限位 ±140° |
| 俯仰 | Ø12 同轴减速步进，取景 −30° 至 +60°，−90° 朝下驻停 |
| 主板 | Ø54 × 1.6 mm，3 个 M2.5 柱，后置 USB-C 窗和独立出线口 |
| 快装 | 两对 Ø6 × 2 mm 磁铁及双定位销，内置 OV 系列模块或 10 mm 绑带夹板 |
| 底部 | 1/4 英寸 20 牙 UNC，带配重和摩擦铰链的屏顶夹 |

### 从打印到使用

1. 先查 [机械接口](MECHANICAL_INTERFACE.json) 与 [BOM](BOM.csv)。电机、轴套、镜头伸出量及法兰螺母要实量。`parts.3mf` 收录全部 13 件，装内置相机时用 01–11、13，USB 版用 01–06、12、13。按 [工程报告](REPORT.md) 设置支撑。金属件、电机及板卡仅在参考总装中显示。
2. 在 02 装钢棒和法兰螺母，穿入 01 的铰轴及摩擦垫。桌面和三脚架模式锁上两颗 M2。屏顶模式先卸去锁钉，翻开夹脚，贴软垫，调铰链摩擦力，挂安全绳。先在废板上试夹，禁止压住显示区。
3. 先试装圆板及 USB-C，再从 03 下方定位水平电机，从上方装 608、轴套及带挡销的 04。保留 0.5 mm 转盘间隙，嵌入 05。将 06 放入叉内，再装轴销、弧槽挡销、俯仰电机及 13。胶液须远离转动副。
4. 对极后胶固磁铁。内置版从后装入摄像头并引出软排线，封 08，前面按 09、10、11 顺序粘接。外置版把带子沿 X 穿过 12，夹紧摄像头后再落座。试装尺寸为 30 × 20 × 24 mm，含凸镜，初试建议不超过 25 g。更换外形要重做干涉和防脱测试。
5. 手动检查线环和行程。隐私模式让内置镜头朝向黑垫，断开俯仰驱动后插左边的 Ø2 驻停销。恢复驱动前必须拔销。确认视频画面完全遮蔽，敏感场合断开摄像头供电。外置镜头的视角与位置各异，须加镜头盖或单独验证。

仅使用隔离的 5 V 安全特低电压电源，按供电能力限流，加输入保护和电机相电流限制。电机不得直接接 USB，避免裸露触点和夹线。磁铁与小件须远离儿童。保持夹具、磁吸头及活动部件的安全距离，首次运行限速且有人看护。

## English

The design draws on a common video-call problem. A presenter needs to move, switch mounts and see at a glance when a camera is parked. This original mechanism combines a weighted folding foot, a keyed magnetic saddle and a downward parking lock. **结构设计 covers the mechanical prototype.** The electronics envelope supports future face tracking. Firmware, board routing, tracking performance and physical qualification are outside this release.

| Feature | Specification |
| --- | --- |
| Desk envelope | Ø64 mm base, 75.5 × 64 × 98 mm overall including the side cap |
| Pan | 20 mm square short stepper, 608 bearing, ±140° hard stops |
| Tilt | Ø12 geared stepper, −30° to +60° framing, −90° park |
| PCB | Ø54 × 1.6 mm, three M2.5 posts, rear USB-C and separate cable exit |
| Quick release | Two pairs of Ø6 × 2 magnets and two locating pins, internal OV carrier or strap plate |
| Foot | 1/4-20 UNC insert and a friction hinge with twin steel weights |

### Build and use

1. Match actual hardware to the [interface](MECHANICAL_INTERFACE.json) and [BOM](BOM.csv). Check shaft lengths, flange size and lens projection first. Print 01–11 and 13 for the camera module, or 01–06, 12 and 13 for USB. Use support under the plinth roof, bearing recess and large transverse bores. Bridge the strap tunnel along its short span. The GLB and assembly STEP include purchased reference envelopes. Print only the individual meshes or the plate.
2. Fit the steel rods and top-loaded tripod insert to 02. Hinge it between the ears on 01 with friction washers. Fit both M2 locks for desk or tripod use. Remove them before unfolding. Use soft pads and a safety tether. Test on a scrap board before fitting a rigid bezel and keep pressure off the active display.
3. Check PCB and USB-C alignment. Seat the pan motor from below and the bearing from above. Assemble the sleeve, pan stop and yoke with a 0.5 mm air gap, then fit pad 05. Drop 06 between the arms before inserting the pivot, travel pin, tilt motor and cap 13. Keep adhesive off all moving surfaces.
4. Verify magnet polarity before bonding. Insert the module from behind, route the flex through 08 and bond rings 09–11 to the front in order. Alternatively, thread a 10 mm strap through 12 along X and secure the camera before docking it. The USB fit model covers a 30 × 20 × 24 mm body including the lens. Start below 25 g and recheck travel and retention for each payload.
5. Check the external service loops through the entire range. Park at −90°, disable the tilt motor and insert the Ø2 locking pin from the left. Remove it before applying power. Check the live image for light leakage. Use a separate lens cover for third-party cameras and unplug for sensitive use.

Use an isolated 5 V SELV supply with input protection, a current budget appropriate to the USB source and current-limited stepper drivers. Insulate metal parts, protect flex cables and keep small magnets away from children. Test slowly under supervision and keep hands away from pinch points.

## 复现 / Rebuild

Python 3.11 · `src/requirements.txt` records tested versions. Use a fresh destination for each revision. 每次修改 `src/model.py` 中的 `PARAMS` 后换空目录导出，同步更新外购件尺寸、接口文件与校核记录。`params.json` 是本版快照。

```sh
python src/release.py build83
python src/verify.py build83/checks
python src/balance.py build83/assembly.glb > build83/checks/balance.json
python src/studio.py build83/assembly.glb build83/thumbnail.png 2048 24 14 78
```

With the optional Opus CAD tools, run both print checks and generate the technical sheets. 在配有 `cad` 工具的环境中可重建两版检查图。

```sh
cad run src/model.py --bed a1 --out module-build
cad run src/model.py --bed a1 --set usb_mode=True --out usb-build
```

`assembly.glb` shows the level module. `privacy.glb`, `monitor.glb` and `usb_fit.glb` show the parked head, open foot and USB envelope respectively. `checks/` contains the nominal simulation results. The rendered lens coating and lighting are illustrative.

## 开源与原创 / License and origin

本项目仅借鉴沃尔玛、亚马逊热销电子品类的使用需求。交付的几何、外观、程序和文档均为独立原创，采用 [MIT](LICENSE) 许可。未使用第三方品牌标识、专有产品模型或外观素材。外购件名称仅用于说明兼容性，相关商标归原权利人所有。

All supplied geometry, styling, code and documentation are original work released under the [MIT License](LICENSE). Retail webcam categories informed the use case. No vendor CAD, brand artwork or proprietary product styling was imported. Component names identify compatibility only. Retain the license and copyright notice when redistributing.
