# NurseryGuard Local

零云端局域网隐私母婴与宠物看护仪 · Zero-Cloud LAN Privacy Baby & Pet Video/Cry Monitor  
Creative Guild · Batch 3 · #93 · `local-privacy-baby-pet-monitor` · `online-service` · 结构设计 · MIT

![NurseryGuard Local](thumbnail.png)

## 中文

**这是可复现的机械原型，供成人在台架上验证。** 家庭看护设备往往让用户难以确认镜头是否真的被挡住。本设计用藏在面罩内的一片实体滑盖解决这个问题。面向镜头把橙色拨块推到左端，橙色遮片覆盖整个中央孔。推到右端恢复通光。拾音与供电独立，滑盖不会关闭麦克风。

本阶段交付外壳、支臂、带限位的双轴结构、滑盖、热床排版和硬件接口。局域网视频、哭声识别、云端隔离是整机目标，未交付电路板布线、联网固件或应用。封面中的镜头、灯珠及亮灯效果用于展示预期装机外观。请用 [装配 STEP](assembly.step) 或 [GLB](assembly.glb) 查看实际机械件。

![左图开，右图关 / Open on the left, closed on the right](renders/privacy.png)

| 机械接口 | 标称规格 |
|---|---|
| 本体 | Ø76 × 104 mm，含 1.6 mm 防滑圈。球头半径 33 mm，轴心高 71 mm |
| 调节 | 手动水平 ±120°、俯仰 ±35°。预留摩擦轮和右侧内六角驱动接口。外置电机、夹臂不计入本体 |
| 光学 | OV2640 或 OV5640 参考转接板，镜筒 Ø12，喉口 Ø13.2，滑盖行程 14.65 mm，4 × Ø5.4 的 940 nm 灯窗 |
| 音频与照明 | 顶部 5 × Ø1.7 拾音孔，底部 3.5 mm 高的暖白扩散环 |
| 底座 | Ø62 × 1.6 圆板，PCD 53 上四根 M2.5 柱，后置 14 × 6.8 USB-C 窗，通风隔舱、钢配重、1/4″-20 UNC 六角螺母窝 |

### 制作与使用

1. 先读 [机械接口](MECHANICAL_INTERFACE.json) 和 [工程报告](REPORT.md)。用 [参考装配](interface-fit.step) 的 `REF_` 实体比对实际器件。传感器型号不能确定镜筒尺寸或安装孔距。
2. 导入 [parts.3mf](parts.3mf) 时保留独立对象。A1、0.4 mm 喷嘴、0.16–0.20 mm 层高，先单独打面罩、滑盖和背板。TPU、半透件与硬壳分次打印，使用报告列出的支撑。外购件见 [BOM](BOM.csv)。
3. 从杯内固定金属螺母、绝缘配重及温湿度探头，盖好隔舱后装圆板。将转盘穿过止推垫和定盖，从下方胶接止退圈。线束穿过中轴，先留足活动余量。
4. 安装镜头、灯珠与遮光内衬。滑盖放入面罩背槽，拨块伸出前窗。闭合背板，确认开闭顺畅再粘合周边。将支臂与球头预装成一组，最后粘入转盘。先干装并确认走线，再固定灯环和定盖。
5. 通电前在台架上检查防坠、限位、夹线和小件固定。用实际镜头、强侧光及 940 nm 照明验证闭盖无可辨图像，验证开盖无暗角。尚未通过实测时，请断电保护隐私。

**安全边界**　请将设备、夹具及所有线缆置于婴幼儿和宠物够不到的位置，线缆与婴儿床至少相距 1 m，禁止把本原型夹在婴儿床上或悬在睡眠区上方。未做防坠、勒颈、夹伤、光生物、阻燃、温升或电气认证。设备不能替代成人看护或医疗监护。只允许外接合规隔离的 5 V 安全特低电压电源，需输入保护、绝缘、分路限流和过温关断。940 nm 仍有眼部危害，光安全评估完成前保持红外关闭。

## English

**结构设计 is a mechanical bench prototype for adult evaluation.** The design addresses a common concern with indoor monitors. A visible physical barrier lets the user check the camera state at a glance. Facing the camera, slide the orange tab fully left to cover the optical path and right to open it. The microphone and power remain independent.

The enclosure measures **Ø76 × 104 mm** including the foot. Its 33 mm radius head pivots 71 mm above the table. Manual pin stops provide ±120° pan and ±35° tilt. A friction rim and a hex socket provide drive interfaces. Motor mounts, torque selection, control electronics and end sensing remain open. An optional external tilt motor and a separate clamp extend beyond the body. The [fit study](interface-fit.step) uses `REF_` solids for purchased component envelopes.

The front accepts a custom 21 mm square carrier for an OV2640 or OV5640 module, a nominal 12 mm barrel, a 13.2 mm throat and four 5.4 mm windows for 940 nm emitters. The slider travels 14.65 mm. Five top microphone ports and a 3.5 mm high diffuser complete the head and base. A 62 mm circular PCB uses four M2.5 posts on a 53 mm pitch circle. The rear has a 14 × 6.8 mm USB-C slot and a separately vented sensor bay. A bonded steel ring lowers the center of mass. A metal 1/4-20 UNC nut connects to a separate stand.

### Build and test

1. Check the purchased parts against [MECHANICAL_INTERFACE.json](MECHANICAL_INTERFACE.json) before ordering a PCB. Confirm the lens, screw pattern, plug reach and flex harness. The hero image illustrates the optics and illuminated diffuser. Download [parts.3mf](parts.3mf) for the printable set.
2. Keep the objects separate. Use a 0.4 mm nozzle and 0.16–0.20 mm layers. Print the TPU foot and translucent ring separately. Support the spherical shell, USB bridge, arms, shaft and mask where needed. Test the three face pieces first.
3. Bond the nut, insulated ballast and probe in the cup. Close the probe bay and fit the PCB. Fit a 0.4 mm thrust washer, insert the hollow journal through the cap and bond the retaining collar underneath. Keep glue away from bearings.
4. Line the shutter with insulated blackout film. Insert the tab through the mask from behind. Test both stops before bonding the perimeter. Fit the camera and lights, route the flex harness and assemble the head between both arms. Seat the arms together in the turntable. Dry-fit before bonding the diffuser and cap.
5. Check the harness and stops by hand. Verify open field of view and closed opacity under visible and near-IR illumination. Disconnect power for privacy until tested. LAN streaming, audio events and cloud isolation remain system goals. No firmware, application, routed PCB or operational network service is supplied.

**Safety**　Keep the prototype, clamp and cords out of reach of children and pets. Keep cords at least 1 m away from a crib. Never mount this prototype on a crib or over a sleeping area. It has no fall, pinch, entanglement, electrical, thermal or photobiological safety certification. It cannot replace a caregiver or medical monitoring. Use a certified isolated 5 V SELV supply, input protection, insulation, current limiting and thermal shutdown. Keep 940 nm emitters disabled pending an optical safety assessment.

## 复现 / Reproduction

在具备 [所列依赖](src/requirements.txt) 的 Python 3.11 环境，从本目录运行。第一条命令使用空目录，默认参数会生成 STEP、STL、GLB、排版 3MF 和检验记录。第二条生成主图及特写。  
Run from the project root with Python 3.11 and the [listed dependencies](src/requirements.txt). Start with a new build directory. The default build exports geometry, packs the bed and checks the interfaces. The second command renders the cover and close-ups.

```sh
python src/rebuild.py rebuilt src/params.json
python src/studio.py rebuilt illustrated 1800
```

复制 `src/params.json` 并将 `open_fraction` 改成 `0`，再把副本路径作为第二个参数传给 `rebuild.py`，可导出闭合预览。自定义尺寸只输出 STEP、STL 和 GLB，须重新验证与排版。带姿态的预览不用于打印。  
Use a copy of `src/params.json` with `open_fraction` set to `0` for a closed preview. Custom builds export STEP, STL and GLB. Recheck all fits and reorient custom parts before printing. The supplied studio script expects the neutral, open assembly.

## 原创与许可 / Origin and license

本项目仅借鉴大众零售看护产品的品类方向与家庭隐私需求。交付的几何、外观、代码与文档均为独立原创，按 [MIT](LICENSE) 开源。未使用第三方商标图形或专有外观。器件型号只用于兼容性说明。  
The project draws on household privacy needs and the general retail monitor category. All supplied geometry, styling, code and documentation are original work released under the [MIT License](LICENSE). Component identifiers describe intended compatibility. No third-party branding or proprietary product design is included.

Copyright © 2026 Creative Guild Contributors
