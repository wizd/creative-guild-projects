# MemoFrame WiFi · 家庭电子相框

**Creative Guild · Batch 3 · #92**  
`wifi-touch-cloud-digital-photo-frame` · `online-service` · 结构设计 · MIT

![暖色木框与湖畔散步插画](images/thumb.jpg)

## 中文

家庭照片适合摆在客厅，也值得由家人自己保管。这个项目从 Amazon 与 Walmart 的 Wi-Fi 礼品相框品类中提炼了三个需求——免订阅、横竖可换、可以自行维护。本阶段提供自托管相框的**机械外壳、支架、展示工程和打印源文件**。屏幕上是原创插画《湖畔散步》。相册服务、固件、驱动电路和联网功能留给后续阶段。

### 先确认实物

|接口|设计值|
|---|---|
|机身|198 × 132 × 22 mm，含背盖，拆下支架和外接线测量|
|显示|7 英寸 1024 × 600 IPS 电容触屏，净窗 154 × 86 mm，角半径 1 mm|
|选屏假设|居中模组 165 × 100 × 5 mm，胶厚 0.25 mm。按供应商图核对黑边、驱动板、触控尾排和弯折空间|
|主板二选一|Zero 2 W 无排针，孔距 58 × 23 mm。90 × 60 mm P4 项目载板，孔距 82 × 52 mm，按需要配 Wi-Fi 协处理器|
|散热、感光与供电|上下共 56 槽，背面 Ø4.8 mm 探头窗。底边和后盖下部各有 12 × 6 mm 开口，单路受电|
|姿态|背部双柱旋扣，转入 35°，换向 90°。横放和顺时针竖放均后仰 13°，另有两个壁挂锁孔|

1. 用 A4、实际大小 100% 打印 [核对纸](fit-check-A4.pdf)，关闭适应纸张。先量校准线，再比对玻璃外形、有效区和四个安装孔。显示像素比例与净窗比例有差异，按实际面板选择等比裁切或留边。
2. 对照 [机械契约](MECHANICAL_INTERFACE.json) 复核三维限高。2 mm 隔柱下，板厚加朝屏元件建议不超过 6.7 mm，背面元件不超过 1.5 mm。优先选择低背软排线。先空装核对压线、天线和接插件，尤其是独立 HDMI 驱动板的空间。
3. 参考 [BOM](BOM.csv) 选件。价格为国内小批预算，基准选用 Zero 2 W。P4 孔距是本项目约定，采购前须核对具体板图。

### 打印与装配

- `3mf/` 每文件一盘，每盘一个零件，按 220 × 220 mm 居中。`stl/` 是相同形状的二进制毫米文件。切片器中保持 100%，各打印一件。3MF 不含机型或温度配置。建议 0.4 mm 喷嘴、0.16 mm 层、4 圈以上外壁、PETG。框体 20–30% 填充，支架 40–60%，锁槽周围局部加密。木纹效果可用浅木色耗材加表面转印，屏显与纹理不会写入 STL。
- 01 正面、02 宽平边、03 后壳外侧、04 圆盘平面朝热床。01 外框和 02 内斜边、04 支脚悬挑按切片预览加可拆支撑。避免支撑堵住导孔、沉头和弧槽。198 mm 长边居中后两侧各余 11 mm，注意机器的夹具禁区。先试印局部孔槽和柱头配合。
- 断电，在 01 背面放入 02，推至 2.7 mm 止口，在外周侧缝点少量中性固定胶。沿黑边布置 0.25 mm 泡棉胶，居中贴屏。检查透光区和触控边缘，胶层不得压有效区。完全固化后再合盖。
- 用四组 M2.5 紧固件和 2 mm 绝缘隔柱把选中的板装到 03 内侧，元件面朝屏。固定感光片并遮掉内部漏光。桌面选后盖低位进线，壁挂优先底边出线。插座贴近外口，另做止拉，封住不用的孔。留维修余量，勿让线缆进入锁孔、旋座或挤压屏背。预固定旋座内侧三只防转螺母，再用六颗 2.5 × 10 塑料用沉头螺钉交叉轻锁后盖。
- 支撑机身，先装两侧 M3 柱头，头下留 4.7–4.9 mm。把一对相对的大孔套入，**从背面看顺时针旋入约 35°** 至盲端，装中心 M3 防松螺钉，轻锁三颗。换向时断电、托稳机身、取下中心螺钉、松两柱，逆转退到入口并取下。机身从正面看顺时针转 90°，支脚仍指桌面，改用另一对槽锁回。勿硬推过槽端。
- 壁挂时拆下支架和凸出螺钉，使用相应朝上的锁孔、适配墙材的锚固件、垫块和独立防坠绳。先验证承载，再装屏使用。背向探头在靠墙时可能需要重新校准。保持通风，避免儿童拉扯、桌沿倾倒和热源。

### 供电与许可

限用经认证的外置隔离 SELV 5 V 电源，设计总预算不超过 3 A。按电源宣告能力、线材、连接器和实际负载四者中的最低额定值限流。使用带 CC 识别、过流保护和防反灌的低压受电组件，绝缘固定裸露端子。禁止把市电引入框内、强制高压快充或双路并供。装配后核查极性、短路、温升、跌落风险和触控时抗倾覆能力。此版已做数字几何检查，尚无实体和通电测试。

全部自制几何、插画、脚本与文档按 [MIT](LICENSE) 发布。保留版权与许可声明。兼容性名称仅指采购件，不代表关联或背书。未复用其他品牌的标识、专有外观或模型。复现命令见下方。

## English

### MemoFrame WiFi — Zero-Subscription Self-Hosted Family Wi-Fi Digital Photo Frame

The starting point was a common gift-electronics category on Amazon and Walmart. Families want to keep their own pictures, turn a frame upright and repair it without a subscription. **结构设计 covers the mechanical enclosure and stand.** The illustrated lake walk is original demo artwork. Network services, firmware, PCB design and a running album are outside this release.

The 198 × 132 × 22 mm body includes the lid and excludes the detachable foot and cables. A two-step bevel surrounds a 154 × 86 mm opening with 1 mm corner radii. The nominal screen is a 7-inch 1024 × 600 IPS capacitive module. Check the assumed 165 × 100 × 5 mm outline, active area, tail, driver and connector clearance against a vendor drawing. Print `fit-check-A4.pdf` at actual size and verify the 100 mm line first. Preserve image aspect ratio on the actual panel.

1. Print one copy of each of the four 3MF plates or their matching millimetre STL files, at 100% on a 220 mm bed. Start with PETG, a 0.4 mm nozzle, 0.16 mm layers and four perimeters. Use 20–30% infill for the frame, 40–60% for the leg. Support the rebates and overhanging foot as needed. Trial-fit bores and tracks. The warm grain is a finish reference.
2. With power disconnected, seat the mat from the rear, tack its outside seam, then bond the glass on 0.25 mm perimeter foam tape clear of the visible area. Allow adhesive to cure. Mount one board on 2 mm insulated spacers, components towards the display. Use the 58 × 23 mm Zero 2 W pattern without a tall header, or the project-specific 82 × 52 mm pattern on a 90 × 60 mm P4 carrier. Check the wireless companion and display interface separately. Allow up to 6.7 mm for board plus front components and 1.5 mm for backside parts.
3. Fit the sensor under the rear window. Use the low rear USB-C opening on a desk or the bottom opening on a wall. Secure the socket, relieve strain, blank the spare hole and keep all 56 vents clear. Capture three M3 nuts inside the lid before fastening the six perimeter screws. Use only one power input.
4. Leave 4.7–4.9 mm beneath the two outer screw heads. Pass the heads through opposite entry holes, rotate the foot clockwise by 35° **as seen from the rear**, fit the centre screw and snug all three. Support and unplug the body before removing the centre screw and reversing the motion. Lift the foot free and use the other pair of tracks with the body turned clockwise by 90° from the front. Both positions lean back 13°. For wall mounting remove protruding hardware, select the upright keyhole, fit rated anchors, spacers and a safety tether. Check tip resistance and wall strength with a dummy load.
5. Use a certified external isolated 5 V SELV supply, up to 3 A total. Respect the lowest negotiated and rated current limit. Provide CC detection, overcurrent and reverse-feed protection, insulation and heat clearance. Keep mains voltage outside. Do not request higher PD voltages. Check polarity, temperature and touch stability before leaving the unit in use. Mesh checks alone do not establish physical safety.

All authored geometry, artwork, scripts and documentation are independently designed and released under the MIT License, copyright 2026 Creative Guild Contributors. Retain the notice. Purchased hardware names identify fit targets only. No third-party brand artwork, proprietary housing or promotional photograph is included.

## 复现 / Rebuild

在新的空目录下建立 `output/` 并将本包 `source/` 放到其下。下列命令以该空目录为当前路径，会重新生成 `work/` 与相应输出。使用 Blender 5.3、Python 3、NumPy 和 Pillow。核对纸另用 Liberation Sans。`OVM_BLENDER` 未设置时，工作室外的装配工具采用 Blender 内置圆柱替代花枝，产品几何相同。

Use a fresh parent directory containing `output/source/`. Run from that parent with Blender 5.3, Python 3, NumPy and Pillow. The optional gauge uses Liberation Sans. The studio-specific helper is optional for rebuilding the product. Keep the original release separately.

```sh
blender -b --factory-startup --python-exit-code 1 -P output/source/frame.py
python3 -I output/source/printkit.py
python3 -I output/source/balance.py
python3 -I output/source/finishes.py
blender -b --factory-startup --python-exit-code 1 -P output/source/assembly.py
blender -b --factory-startup --python-exit-code 1 -P output/source/assembly.py -- --portrait
blender -b work/02_product.blend --python-exit-code 1 -P output/source/studio.py -- --save
python3 -I output/source/gauge.py
blender -b output/scene.blend -S '01   Sunday  /  front' -f 1
blender -b output/scene.blend -S '02   Bayonet  /  rear' -f 1
```

命令行 `-f 1` 会在文件名中追加帧号。界面内可切换 Scene 后使用 F12。`qa/` 收录本次检查，`REPORT.md` 列出验证边界。  
The CLI adds a frame suffix. For interactive rendering, select a scene and press F12. See `qa/` and `REPORT.md` for measured results and limitations.
