# 「执行力小达人」（ZXDR-V1）全栈技术细节与项目组协同总览真源（Rev D）

- **项目代号**：`ZXDR-V1`（执行力小达人 · 中国家庭本土化儿童/青少年/ADHD 智能执行力与无线 AI 陪伴终端）
- **当前工程基线版本**：接口契约 `v1.2` / 硬件三板 **`Rev D`**（`96 × 64 mm` 紧凑主板 + PCB2 + PCB3 `J31` 底面换面与 `Z52` 净距 `1.146 mm`） / 结构 CAD **`Rev D`** / 装配图册 **`Rev D`**
- **发布/制造状态**：三板 Rev D 保存关闭重开原生严格 DRC = `0 / 0 / 0`、10 页原理图 ERC = `0`、结构 190 实体 17,955 对静态 + 5,429 次动态带线合壳 OCCT = `0.0 mm³`、6 件 STL 全水密、6 张 3200×1800 Rev D 装配图 0 叠字与固件/服务端代码已全部真实验收闭环；**实物打样与投板制造当前为 `HOLD`（待关口 H0–H6 及 4 项原理图/选型级 P0 ECO 最终签核后放行）**

- **基线核验日期**：`2026-12-19`

---

## 1. 项目协同入口与在线真源矩阵（团队一站式导航）

| 资源类别 | 名称 / 标识 | 链接 / 路径 | 状态与说明 |
|---|---|---|---|
| **嘉立创云端 EDA 工程** | `ZXDR_V1_ESP32S3_Mainboard`（EasyEDA Pro） | `https://pro.lceda.cn/editor#id=5827b40c036442c7b0192739f96ac66e` | Board1（Rev D `96×64mm`）/ Board2 / Board3（含 J31 底面 + Z52 `1.146mm`）；工程保持 `NOT RELEASED` 未下单 |
| **三板 PCB Rev D（核心）** | `Board1/2/3_RevD_Fab.zip`、`PCB1_RevD_Placement.csv`、`DXF`、194 项对比表、正反实图 | `https://maker.vcorp.ai/advanced#20261218-1e9eb422` | `done` · 总包真实验收通过（三板重开严格 DRC = `0/0/0`，10 页 ERC = `0`，总铜线 `-52.97%`） |
| **结构 CAD Rev D** | 6 件水密 STL / 4 盘 3MF / 190 实体 STEP / `wiring.glb` / 4 页 PDF 工程图 | `https://maker.vcorp.ai/advanced#20261218-0a55be3a` | `done / pass`（17,955 对静态 + 5,429 次动态带线合壳 OCCT = `0.0 mm³`，孔位与 U6 偏差 `0.000 mm`） |
| **生产装配指南 Rev D** | 6 张 3200×1800 PNG、6 页 A3 无损 PDF、SOP、59 组 BOM、91 行逐针、104 段路径 | `https://maker.vcorp.ai/advanced#20261218-4f2c495c` | `done / pass`（189 网格 QA 0 错误、381 文字框 0 叠字、0 过时尺寸残留） |
| **产品基线官网** | 面向家长与外部展示页 | `https://zhixing-xiaodaren.instai.dev` | `done / pass`（任务 `20261216-db4afeed`） |
| **3D 概念交互展示页** | 可旋转 GLB 外观与场景展示 | `https://zhixing-xiaodaren-concept.instai.dev` | `done / pass`（任务 `20261216-86e45eb3`） |
| **全栈总包文件下载** | 规格书、接口契约 v1.2、Rev D 三板/CAD/装配预览归档、固件与服务端源码 | `https://maker.vcorp.ai/web-files?job=20261216-d4ce0703` | 总包任务 `20261216-d4ce0703` |
| **60 秒正式宣传视频** | 1080p 家庭互动展示成片 | `https://maker.vcorp.ai/advanced#20261216-492bf2bf` | `done / pass`（已同步微信群） |

---

## 2. 核心芯片、功能模块与外购总成选型总表（含厂家、型号、采购渠道、文档链接与工程注意点）

> **说明**：板上贴片与插装件共 **59 组 / 141 件**（Board1 47 组 126 件、Board2 5 组 6 件、Board3 7 组 9 件，全量 146 位号含 4 孔与 J8 DNP），完整 Rev D 坐标、安装面与采购数据见 `20261218-4f2c495c/BOARD_BOM.csv`（每项均含立创 `C` 料号与 `https://item.szlcsc.com/...` 直达采购页，库存快照标注日期 `2026-12-17`，采购前须复核）。

### 2.1 核心有源 IC 与无线模组（PCB 板上核心器件）

| 子系统 | 位号 | 厂家 | 完整型号与封装 | 立创料号 & 采购直达链接 | 官方/权威数据手册与文档链接 | 库存快照 / SMT 库 | 核心技术参数与 Rev D 工程注意点 |
|---|---|---|---|---|---|---|---|
| **主控模组** | `U1` | ESPRESSIF（乐鑫） | `ESP32-S3-WROOM-1-N16R8`（SMD-41P） | `C2913202` · `https://item.szlcsc.com/3198300.html` | PDF: `https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf`<br>产品页: `https://www.espressif.com/en/products/modules/esp32/esp32-s3-wroom-1` | 21,022 / 扩展库 | 双核 Xtensa LX7 240MHz，16MB QIO Flash + 8MB Octal PSRAM（占 GPIO35–37）；**Rev D 移至 `(67.0, 46.95)` Top 0° 紧贴 `J1 (69.5, 18.0)` 正上方（横向偏移仅 2.50mm，零跨板飞线）**；天线区 `X58–76, Y57–64` 全层禁铜且整机零侵入 |
| **音频播放 Codec** | `U2` | Everest-semi（顺芯） | `ES8311`（WQFN-20 3×3mm） | `C962342` · `https://item.szlcsc.com/1044199.html` | PDF (乐鑫官方镜像): `https://dl.espressif.com/dl/schematics/Audio_ES8311.pdf` | 75,640 / 扩展库 | I2C 地址 `0x18`，低功耗单声道 DAC 播放；由低噪 3.3V LDO (`U9`) 独立供电；Rev D 紧邻主控音频岛，I²S 五网总长由 404.21mm 暴降至 **121.50mm (-70.0%)** |
| **音频拾音与 AEC ADC** | `U3` | Everest-semi（顺芯） | `ES7210`（QFN-32 4×4mm） | `C365743` · `https://item.szlcsc.com/339925.html` | 立创商品与手册页: `https://item.szlcsc.com/339925.html`<br>JLCPCB 详情: `https://jlcpcb.com/partdetail/339925-ES7210/C365743` | 19,746 / 扩展库 | I2C 地址 `0x40`，4 通道 TDM ADC（`DIN=IO6`）；2 路模拟硅麦 + 1 路功放回采参考（硬件 AEC 支持随时打断）；Rev D 中 `MIC_SW / MIC_RAW` 缩短至 **36.16 / 19.63 mm** |
| **音频 D 类功放** | `U4` | Nsiway（纳芯威） | `NS4150B`（MSOP-8） | `C189961` · `https://item.szlcsc.com/207582.html` | 原厂产品页: `https://en.nsiway.com.cn/list_38/82.html`<br>立创页: `https://item.szlcsc.com/207582.html` | 130,950 / 扩展库 | 3W 单声道防破音 D 类功放，BTL 差分输出（`SPK_P/N` 30mil，严禁接地或并接第二只 4Ω 喇叭）；Rev D `PA_EN` 缩短至 **24.53 mm (-78%)** |
| **16 位 I2C IO 扩展** | `U5` | TI（德州仪器） | `TCA9555PWR`（TSSOP-24） | `C465732` · `https://item.szlcsc.com/470950.html` | 官方 PDF: `https://www.ti.com/lit/ds/symlink/tca9555.pdf` | 16,445 / 扩展库 | I2C 地址 `0x20`，中断脚 `GPIO44`；集中管理顶键/音量/静音状态/触摸/LCD/功放/灯；注：本批板数据中 `P06/P07` 为无网预留 |
| **环境光传感器** | `U6` | ROHM（罗姆） | `BH1750FVI-TR`（WSOF-6） | `C78960` · `https://item.szlcsc.com/80097.html` | 立创原厂 PDF: `https://atta.szlcsc.com/upload/public/pdf/source/20160723/1469258984787.pdf` | 18,849 / 扩展库 | I2C 地址 `0x23`；**Rev D 锁定 Bottom 0° `(48.000, 62.400)`（精准映射旧 `(65.0, 83.4)`，相对整机偏差 `2.85×10⁻¹⁴ mm` 零漂移）**；经 Ø2 弯导光接前壳 Ø3.5 采光窗（出光隙 `0.150 mm`） |
| **实时时钟 RTC** | `U7` | NXP（恩智浦） | `PCF8563T/5,518`（SOIC-8） | `C7440` · `https://item.szlcsc.com/7917.html` | 官方 PDF: `https://www.nxp.com/docs/en/data-sheet/PCF8563.pdf` | 50,189 / 扩展库 | I2C 地址 `0x51`，配 NDK `32.768kHz` 晶振（`Y1`, `C280830`）与 `CR1220` 电池座（`BT1`, `C48601334`）+ 双肖特基 `BAT54WS`（`D15/D16`, `C2991936`） |
| **主电源同步 Buck** | `U8` | Silergy（矽力杰） | `SY8089AAAC`（SOT-23-5） | `C78988` · `https://item.szlcsc.com/80125.html` | 官方 PDF: `https://us1.silergy.com/download/downloadFile?ftype=note&id=3758&type=product` | 31,563 / 扩展库 | 5V → 3.3V 2A 同步降压，配顺络 `2.2uH` 电感（`L1`, `C279948`）；Rev D 去耦与回流地孔 17/17 全达标（≤1.79 / ≤0.76 mm） |
| **音频模拟低噪 LDO** | `U9` | RICHTEK（立锜） | `RT9013-33GB`（SOT-23-5） | `C47773` · `https://item.szlcsc.com/48778.html` | 官方产品页: `https://www.richtek.com/en/Products/Linear%20Regulator/Single%20Output%20Linear%20Regulator/RT9013.aspx` | 209,244 / 扩展库 | 5V → 3.3V 500mA 低噪 LDO 独立供音频（AGND 经 `R10` 0Ω 单点连 GND）。**⚠️供应链提示：原厂标 EOL，量产前决策备选 Pin-to-Pin 料（SGM2019-3.3 / AP2112K-3.3）** |
| **LCD 背光升压 IC** | `U10` | TI（德州仪器） | `TPS61040DBVR`（SOT-23-5） | `C7722` · `https://item.szlcsc.com/8199.html` | 官方 PDF: `https://www.ti.com/lit/ds/symlink/tps61040.pdf` | 53,561 / 扩展库 | `GPIO18` 20kHz 无频闪 PWM 调光；配 `L2 22uH`、`R14 20Ω` 与 `D17 BZT52B24 + R35 1kΩ` 24V OVP 防开路；**P0-3 停检：锁定真实屏 Vf/If 后核验余量与开路测试** |
| **WS2812 电平转换** | `U11` | TI（德州仪器） | `SN74AHCT1G125DBVR`（SOT-23-5） | `C7484` · `https://item.szlcsc.com/7961.html` | 官方 PDF: `https://www.ti.com/lit/ds/symlink/sn74ahct1g125.pdf` | 19,435 / 扩展库 | 将 `GPIO38` 3.3V RMT 抬升至 5V TTL 驱动 12 颗 WS2812C-2020；Rev D `WS2812_DIN` 缩短至 **26.08 mm** |
| **USB ESD 保护** | `U21` | ST（意法半导体） | `USBLC6-2SC6`（SOT-23-6） | `C7519` · `https://item.szlcsc.com/7996.html` | 官方 PDF: `https://www.st.com/resource/en/datasheet/usblc6-2.pdf` | 24,117 / 扩展库 | 位于后壳 Board2（USB-C 子板），提供低结电容 D+/D- 与 VBUS ESD 防护 |

### 2.2 关键机电开关与连接器（Rev D 锚点与停检点）

| 类别 | 位号 | 厂家 | 型号 | 立创料号 & 采购链接 | 文档链接 | 核心参数与 Rev D 工程注意点 |
|---|---|---|---|---|---|---|
| **USB-C 16P 母座** | `J21`（Board2） | 韩国韩荣 | `TYPE-C-31-M-12` | `C165948` · `https://item.szlcsc.com/177331.html` | 立创页含封装与规格书 | 16Pin 混装（MIXED，SMT 需确认外壳脚补焊）；双 `5.1kΩ Rd`；口面外伸板边 1.12mm，内沉 4mm |
| **40P / 6P FPC 屏与触摸座** | `J1 / J2`（Board1） | XUNPU（讯普） | `FPC-05F-40PH20` / `FPC-05F-6PH20` | `C2856812`（`3056910.html`） / `C2856796`（`3056894.html`） | 立创商品页 | Rev D 锚点 `J1 (69.5, 18.0)` / `J2 (29.2, 6.3)` Top 0°；0.5mm 下接掀盖；**H4 屏厂触点面与针序签核前禁上电** |
| **8P / 6P 板间排插** | `J3, J31` / `J4` | JST | `BM08B-GHS-TBT(LF)(SN)` / `BM06B-GHS-TBT(LF)(SN)(N)` | `C133062`（`144364.html`） / `C485353`（`493775.html`） | JST GH 系列: `https://www.jst-mfg.com/product/index.php?lang=2&series=105`<br>GH PDF: `https://order.jst-mfg.com/InternetShop/app/pdf_show?kbn=1&key=GH.pdf` | Rev D：`J3 (6.0, 44.0) -90°`、`J4 (35.0, 59.0) 180°`；Board3 `J31` Bottom 0° `(19.00, 31.70)`，朝机内 `-X` 拔出 `9.70 mm` 零干涉 |
| **2P / 3P / 4P PH2.0 座** | `J5 / J7 / J6, J22` | JST | `B2B-PH-SM4` / `B3B-PH-SM4` / `B4B-PH-K-S` | `C265003` / `C265082` / `C131334` | JST PH 系列: `https://www.jst-mfg.com/product/index.php?lang=2&series=199` | Rev D：`J5 (12.0, 19.6) 90°`、`J6 (46.0, 8.5) 180°`、`J7 (87.5, 12.75) 180°`；**3A 方案 `J6/J22` 不装 Pin 1 端子**，独立 5V `(37.5, 6.0)` / GND `(34.5, 6.0)` 焊孔直焊 |
| **顶键轻触微动** | `SW31, SW32`（Board3） | CAX（创都） | `TS-1187UWS-6x6x4.3-260` | `C49274335` · `https://item.szlcsc.com/51719963.html` | 立创商品页 | 6×6×4.3mm 两端子，间距 24mm 并联，与顶键 1.5mm 行程堆叠对齐 |
| **音量微动** | `SW33, SW34`（Board3） | XKB Connection（中国星坤） | `TS-1187A-B-A-B` | `C318884` · `https://item.szlcsc.com/299976.html` | 立创商品页 | 5.1×5.1×1.5mm，中心距 14mm；Rev D 中 **`KEY_VOL_DN` 距 Z52 背托窗线铜净距提升至 `1.146 mm`（≥1.0 mm，0 重叠）** |
| **物理静音开关（⚠️P0 决策 H3）** | `SW35`（Board3） | HanElectricity（瀚源） | `MSK12C02G20-B` | `C22435662` · `https://item.szlcsc.com/24065936.html` | 立创商品页 | SPDT 拨动开关，物理切断 `MIC_RAW → MIC_SW` 并接地。**⚠️当前实库为侧拨柄，与外壳 06 拨片 `+X` 垂直传动不一致，投板前需拍板改直拨 SPDT 或加 L 形连杆** |

### 2.3 非 PCB 外购功能模块与结构配件（整机级供应链）

| 模块名称 | 规格型号 | 推荐采购渠道（国内现货） | 参考文档 / 资料 | 估算单价（100 套 / 1k 套） | 工程接口与验收要求 |
|---|---|---|---|---|---|
| **7.0 寸 IPS 电容触摸屏总成** | 1024×600 RGB565（ST7262/EK9716 + 汇顶 GT911），`165.0×100.0×5.8mm`，AA `154.2×85.9mm`，40P+6P 0.5mm FPC | 深圳启明云端 / 微雪电子（Waveshare）/ 华强北通用标品 | GT911 数据手册: `https://files.waveshare.com/wiki/common/GT911_EN_Datasheet.pdf` | ¥68.00 / ¥56.00 | **H2/H4 停检**：采购锁型后核对 40P/6P 接触面、背光 Vf/If，先用 1:1 纸样试折 |
| **4028 封闭腔体扬声器** | `40×28×14mm`，4Ω / 3W 全频带腔体，带 PH2.0 2P 线 | 深圳电声供应链 / 淘宝工业件 / 1688 | 声腔尺寸见 `INTERFACE_CONTRACT.md §1` | ¥6.50 / ¥4.80 | 仅装设备右侧腔体一只（左侧保留占位）；单路 4Ω BTL 禁并接第二只 |
| **双路模拟硅麦小板 + 声学垫** | 2× 全向模拟硅麦（SNR ≥ 62dB）+ 2× 硅胶密封垫 + GH 6P 线 | 深圳麦克风模组厂定制/打样（孔距 84mm，`X=±42, Z=136`） | 接主板 `J4`（`MIC1P/N, MIC2P/N, MIC_SW, AGND`） | ¥3.60 / ¥2.60 | 声孔居中密封禁串音；5 脚 `MIC_SW` 严禁绕开 `SW35` 接常电 |
| **底部 12 灯柔板夜灯环** | 12× `WS2812C-2020-V1`（Worldsemi 世林，LCSC `C2976072`）环形 FPC + PH 3P 线 | 立创买珠 `https://so.szlcsc.com/global.html?k=C2976072` + 嘉立创 FPC 打样 | WS2812C-2020 PDF: `https://www.mouser.com/pdfDocs/WS2812C-2020_Datasheet.pdf` | ¥2.64 / ¥1.92（灯珠） | 嵌于后壳底环 12 灯穴（单穴 `3.4×3.4×2.2mm`），2700K 暖白主调 |
| **3D 打印结构外壳（6 件 / 4 盘）** | PLA+ / 韧性 PLA+ / 透光 PLA，Rev D 实心折算 **`409.08 g`** | 本地 Bambu A1 自打 / 嘉立创三维猴 / 深圳手板复模 | `20261218-0a55be3a` 4 盘 3MF & 6 件水密 STL | ¥18.00 / ¥9.50 | **Rev D 紧固件升级**：内圈主板改 4× M3 短热熔嵌件（底孔 Ø4.4 深 4.10，试配外径 ~4.5 长 4.0）+ **M3×5 机丝**；外圈合壳 4× Ø4.6 长 5 嵌件 + **M3×10 沉头机丝**，两组严禁混用 |
| **国标 3C 电源适配器与线** | AC 100-240V → DC 5V / 3A 3C 认证充电头 + 1.5m 编织 USB-C 线 | 深圳 3C 认证电源厂（合规标品） | 国家 3C 儿童安全绝缘规范 | ¥9.50 / ¥7.50 | 裸机 BOM 估算 **¥166.84（100 套）/ ¥125.82（1k 套）**；含适配器 **¥176.34 / ¥133.32**（Rev D 主板进入 ≤100×100mm 特价档可进一步降本） |

---

## 3. 三板 PCB Rev D 紧凑 Floorplan 重构与 194 项实测飞跃（`20261218-1e9eb422`）

### 3.1 三板工程规格总表

| 板卡 | 尺寸 / 工艺 | 层数 & 叠层 | 器件数 / 网络 / 过孔 | 保存关闭重开原生严格 ERC / DRC | 关键 Rev D 工程特征与状态 |
|---|---|---|---|---|---|
| **Board1 主板（Rev D）** | **`96.0 × 64.0 × 1.6 mm`**（面积 **-44.4%**，进入嘉立创 ≤100×100mm 四层特价档），R3，4× Ø3.2 NPTH `(5,5)/(91,5)/(5,59)/(91,59)`（孔距 `86×54 mm`） | 4 层 FR-4（`JLC04161H-3313` 推荐控阻 / `7628`）：L1 信号器件、L2 完整 GND（0 信号线）、L3 电源铜区、L4 信号+双底面件（`U6/C51` 等） | 126 已装 + 4 孔 + J8 DNP / 282 常规过孔全 `24/12 mil` | **ERC = 0 / DRC = 0** | 134 丝印全 ≥40/6 mil（`H1` 移至 `(93.6,7.7)` 无压线）；最小铜边距 `0.696 mm`；`U6` Bottom 0° `(48.000, 62.400)` 零漂移；双面贴片 |
| **Board2 USB-C 子板（Rev D）** | `18.0 × 20.0 × 1.6 mm` | 4 层 FR-4 | 6 件 / 6 网 | **ERC = 0 / DRC = 0** | `J21`（混装 MIXED）+ `USBLC6-2SC6` + 双 `5.1kΩ Rd` + `J22` + 独立 5V `(3,12.5)` / GND `(15,12.5)` Ø1.2192 焊孔；USB A 向分支差 `0.8746 mm`，投板前须复核控阻/TDR |
| **Board3 顶键+侧键合板（Rev D）** | T 形 `38.0 × 76.6 × 1.6 mm`（分板后：侧板 `16×64` + 顶板 `38×9.6`） | 2 层 FR-4 | 9 件 / 9 网 | **ERC = 0 / DRC = 0** | `J31` Bottom 0° `(19.00, 31.70)`；**`KEY_VOL_DN`（0.254mm 线）距 Z52 背托窗线铜净距由旧版重叠提升至 `1.146 mm`（≥1.0 mm PASS，0 重叠）**；已导完整双面制造包 `Board3_RevD_Fab.zip` |

### 3.2 Rev B1 (`130×85 mm`) → Rev D (`96×64 mm`) 核心实测指标对比

| 指标维度 | Rev B1 (`130×85 mm`) | **Rev D 最终实测 (`96×64 mm`)** | 目标门槛 | 结论 |
|---|---|---|---|---|
| **PCB1 / PCB2 / PCB3 严格 DRC** | `0 / 0 / 0` | **`0 / 0 / 0`（保存关闭重开复核）** | `0 / 0 / 0` | **PASS** |
| **10 页原理图 ERC & 双向网表差异** | `0` / `0` | **`0` / `0`（146 位号 / 536 逻辑脚 / 544 实体焊盘）** | `0` / `0` | **PASS** |
| **PCB1 尺寸与面积** | `130×85 = 11,050 mm²` | **`96×64 = 6,144 mm²`（-44.4%）** | `96×64` | **PASS** |
| **有效器件面积利用率** | `21.20%` | **`38.13%`** | `≥35%` | **PASS** |
| **主板全板总铜线长度** | `4,462.54 mm` | **`2,098.771 mm`（-52.97%）** | `≤2,100 mm` | **PASS** |
| **RGB565 / 原生 `RC03_RGB` 21 网** | `1,623.45` / `1,645.25 mm` | **`634.295` / `607.795 mm`（-63.1%）** | `≤650 mm` | **PASS** |
| **I²S 五网总长** | `404.21 mm` | **`121.502 mm`（-70.0%）** | `≤140 mm` | **PASS** |
| **USB 90Ω 差分（DP/DN/过孔/skew）** | `89.88 mm` | **`39.225 mm` · L1 顶层 · `0` 孔 · `0.000102 mm`** | `≤42 mm / 0 孔 / ≤0.15 mm` | **PASS** |
| **I²C_SDA / I²C_SCL 总树长** | `200.41` / `225.77 mm` | **`108.484` / `108.424 mm`** | 各 `≤110 mm` | **PASS** |
| **MIC_SW / MIC_RAW** | `84.21` / `82.14 mm` | **`36.164` / `19.629 mm`** | 各 `≤40 mm` | **PASS** |
| **PA_EN / WS2812_DIN** | `112.24` / `83.72 mm` | **`24.529` / `26.081 mm`** | `≤25` / `≤30 mm` | **PASS** |
| **17 项 IC 去耦供电脚中心距** | 14 项超标（最大 `6.528 mm`） | **`17/17 PASS`（最大 `1.7888 mm`）** | `≤2.0 mm` | **PASS** |
| **17 项去耦回流地孔中心距** | 3 项超标（最大 `1.531 mm`） | **`17/17 PASS`（最大 `0.7598 mm`）** | `≤0.8 mm` | **PASS** |
| **PCB3 `KEY_VOL_DN` 距 Z52 背托** | `3.30 mm` 重叠 | **`1.1458 mm`（0 重叠）** | `≥1.0 mm` | **PASS** |
| **投板前诚实披露超限细项（7 项）** | — | 单网最长 RGB `41.78mm` (vs 38)、RGB 均长 `28.94mm` (vs 28)、PCLK 合长 `43.43mm` (vs 38)、`I2S_MCLK 32.88mm` (vs 28)、`LED_A/K 16.14/14.32mm` (vs 12)、C2 不限容量回流对照 `0.998mm` | 保留待投板签核 | **透明披露** |

---

## 4. 3D 结构 CAD Rev D（`20261218-0a55be3a`）与 11 条机内线束定长下料规范（`20261218-4f2c495c`）

- **主壳公称尺寸**：宽 `196.0 mm` × 高 `146.0 mm` × 深 `78.0 mm`（前面板后仰 15°，含顶键高 `151 mm`，含双耳高 `172 mm`）；**02–06 五件打印件与 Rev B1 双向差 0.0 mm³（SHA-256 完全一致），已有 B1 打印件时仅需重打 01 前壳**。
- **01 前壳 Rev D 精准适配**：4 颗主板热熔柱由 `118×73 mm` 内缩至 **`86.0 × 54.0 mm`**（柱外径 Ø8.6、壁厚 2.10、盲孔 Ø4.4 深 4.10、底厚 1.70，改用 M3 短热熔嵌件 + M3×5 机丝）；4 孔轴心偏差 ≤ `3.91×10⁻¹² mm`、`U6` 光学基准相对 B1 差 `2.85×10⁻¹⁴ mm`、`U1` 天线区净空零侵入。
- **数字样机硬核验证（`20261218-0a55be3a`）**：STEP 回读 **190 个有效实体、17,955 对静态 OCCT 布尔 = `0.0 mm³`**；**426 项运动/装入/净空检具 = `0.0 mm³`**；25 个等长带线斜向合壳姿态 **5,429 次 OCCT 布尔 = `0.0 mm³`**（最大长度数值误差 `6.04×10⁻¹³ mm`）；6 份 STL 全水密（0 非流形边、0 自交、0 零面积面）。
- **Bambu A1 4 盘打印参数（0.4 喷嘴 / 0.16 层高 / 4 圈壁 / 18% 填充，总重约 `409.08 g`）**：
  - 盘 01 前壳（`part_01_front_shell.stl`）：`196×151.56×20.13 mm`，`68.43 g`，奶油白 PLA+，显示面朝床
  - 盘 02 后壳（`part_02_rear_shell.stl`）：`196×146×76.46 mm`，`270.59 g`，韧性 PLA+，背面贴床（**留意 USB 凹口局部 `0.92 mm` 薄边确认连续两道线、禁止承力**）
  - 盘 03 操作件与双耳（`part_03_top_button` 14.53g 蜜黄 + `part_04_cute_ears_pair` 26.29g 薄荷 + `part_06_mute_slider` 0.48g 薄荷）
  - 盘 04 导光环（`part_05_light_diffuser.stl`）：`178×62×7 mm`，`28.77 g`，乳白透光 PLA，灯槽向上

### 4.1 全量 8 组 / 11 条机内线束定长下料与净距表（来自 `ROUTES.csv` 104 段复算，误差 ≤`1.95×10⁻⁸ mm`）

| 支路 | 起止接口 | 截面规格 | 闭合净长 (mm) | 模型最小 R (mm) | 距 RF / 距止口 / 距主板柱 (mm) | 工艺与下料备注 |
|---|---|---|---:|---:|---|---|
| **J1 RGB 40P** | 7" 屏 40P ↔ 主板 `J1` | `20.5 × 0.2` FPC | **63.216** | `5.375` | `41.500 / 0.816 / 7.804` | X −13 下槽出，平面错位 +8.5 折返；先用 1:1 纸样试弯 |
| **J2 触摸 6P** | GT911 6P ↔ 主板 `J2` | `3.5 × 0.2` FPC | **52.092** | `5.375` | `59.682 / 0.816 / 18.405` | X +29 下槽出，平面错位 +10.2 折返；核对触点面 |
| **J3 ↔ J31 8P** | 侧板 Bottom `J31` ↔ 主板 `J3` | `Ø4.5` GH 8P | **101.000** | `10.000` | `51.350 / 53.599 / 11.390` | 1–8 同号直连，首弯 R10+2mm 直段+双半圆回弯，先插后入右壁错位双钩 |
| **J4 左麦 6P** | 左声孔麦头 ↔ 主板 `J4` | `Ø2.0` 细线 | **92.268** | `3.000` | `18.360 / 6.729 / 19.351` | 避开 U1 RF 天线净空，声孔密封防串音 |
| **J4 右麦 6P** | 右声孔麦头 ↔ 主板 `J4` | `Ø2.0` 细线 | **66.268** | `3.000` | `23.600 / 6.729 / 19.351` | 5 脚 `MIC_SW` 必须经 `SW35` 硬件断麦 |
| **J5 扬声器 2P** | 右腔喇叭 ↔ 主板 `J5` | `Ø2.4` PH 2P | **61.796** | `3.000` | `57.567 / 54.663 / 15.055` | 仅装设备右侧 4Ω/3W 一只，左座留空 |
| **J6 ↔ J22 PH 4P** | 后壳 `J22` ↔ 主板 `J6` | `Ø3.4` PH 4P | **56.478** | `3.200` | `42.415 / 44.016 / 34.109` | 3A 方案两端 **Pin 1 空置不装端子**，仅装 2–4 脚（D-/D+ 90Ω + 信号地） |
| **独立 5V 直焊** | Board2 `(3,12.5)` ↔ Board1 `(37.5,6)` | `Ø1.9` 单芯 | **77.552** | `2.400` | `46.856 / 39.958 / 27.312` | 焊点卸力；实购线材须核对 R2.4 允许弯折半径与温升 |
| **独立 GND 直焊** | Board2 `(15,12.5)` ↔ Board1 `(34.5,6)` | `Ø1.9` 单芯 | **94.757** | `2.500` | `55.204 / 39.958 / 24.320` | 核对与 PH 4 脚分流及负线开路故障保护 |
| **J7 夜灯 3P** | 底环 12 灯柔板 ↔ 主板 `J7` | `Ø2.6` PH 3P | **162.077** | `3.200` | `44.420 / 29.138 / 10.991` | 经底部穿孔 `(26,29.5,8.5)` 先接首灯 DIN |
| **PCB3 顶键 2 芯** | 侧板顶 ↔ 顶键子板 | `Ø2.4` 2 芯 | **120.800** | `2.600` | `19.409 / 22.740 / 20.916` | 去 `y64–67` 连桥后跨焊 `x17 GND / x21 KEY_TOP_BIG`，绕右上螺筒（距 3.461mm） |

> 注：表中净长只计模型出线面间中心线，下料前须按实物增加端子插入、剥皮、焊接与分叉余量。

---

## 5. 引脚分配、I2C 地址、固件架构与服务端 API 规范

### 5.1 ESP32-S3-N16R8 33 路 GPIO 零冲突冻结表 & I2C / TCA9555 映射
- **避让禁区**：严格零触碰 SPI Flash（`GPIO26–32`）与 Octal PSRAM（`GPIO35–37`）；开发调试统一走原生 USB-JTAG（`GPIO19/20`），释放 `GPIO43` 给 `LCD_G7`、`GPIO44` 给 `IO_EXP_INT`。
- **RGB565 16 位数据 + 4 同步 + 背光**：`R[3..7]`=IO1,2,42,41,40；`G[2..7]`=IO21,39,47,45,48,43；`B[3..7]`=IO14,13,12,11,10；`HSYNC`=IO46、`VSYNC`=IO3、`DE`=IO5、`PCLK`=IO7（14MHz）；`LCD_BL_PWM`=IO18（20kHz 无频闪）。
- **I2S/TDM 全双工音频（5 线）**：`MCLK`=IO4、`DIN`(ES7210)=IO6、`DOUT`(ES8311)=IO15、`BCLK`=IO16、`LRCK`=IO17。
- **I2C 共享总线（`SDA=IO8`, `SCL=IO9`, 400kHz，6 颗器件唯一地址）**：
  - `0x18` ES8311 | `0x20` TCA9555PWR | `0x23` BH1750FVI | `0x40` ES7210 | `0x51` PCF8563 | `0x5D` GT911
- **其余系统脚**：`IO0` BOOT、`IO19/20` USB D-/D+、`IO38` WS2812_DIN、`IO44` IO_EXP_INT。
- **TCA9555 16 路扩展 IO**：输入 `P00` 顶键 / `P01` 音量+ / `P02` 音量- / `P03` 物理静音检测 / `P04` TP_INT / `P05` RTC_INT（`P06/P07` 本批板数据为无网预留）；输出 `P10` TP_RST / `P11` LCD_DISP_EN / `P12` PA_EN / `P13` 静音琥珀灯 / `P14` Wi-Fi 灯。

### 5.2 嵌入式固件（ESP-IDF v5.3+ / LVGL 9 / ESP-SR，源码位于 `output/firmware/`）
- **官方文档入口**：
  - ESP-IDF: `https://docs.espressif.com/projects/esp-idf/en/latest/esp32/get-started/index.html`
  - ESP-SR（唤醒词/VAD/AFE AEC）: `https://github.com/espressif/esp-sr/`
  - LVGL 9: `https://lvgl.io/docs`
- **16MB Flash A/B OTA 防变砖分区表（`partitions.csv`）**：
  - `nvs` (`0x9000`, 24KB) · `otadata` (`0xf000`, 8KB) · `phy_init` (`0x11000`, 4KB) · `coredump` (`0x12000`, 64KB)
  - **`ota_0` (`0x30000`, 5MB)** · **`ota_1` (`0x530000`, 5MB)** · `model` (`0xA30000`, 1.8MB 唤醒词模型) · `storage` (`0xC00000`, 4MB LittleFS 离线作息/资源库)
- **核心模块文件**：`app_config.h`、`bsp_board.c`、`audio_pipeline.c`（16kHz/Opus 20ms）、`ai_chat_ws.c`（WSS 双向+Barge-in+Tool Calling）、`ota_manager.c`（TLS+SHA-256 逐块校验+自动回滚）、`routine_store.c`（断网离线作息）、`ui_adhd.c`（5 大 ADHD 单焦点视图）、`tools/verify_firmware_spec.py`（CI 零冲突自动校验）。

### 5.3 服务端软件（Python 3.11 零外部依赖 + SQLite + Docker，源码位于 `output/server/`）
- **REST & WebSocket 核心端点**：
  - `POST /api/v1/devices/pair`（6 位家庭配对码绑定）
  - `GET /api/v1/devices/{id}/sync`（作息任务/闹钟/星星/安静时段全量同步）
  - `POST /api/v1/devices/{id}/tasks/{task_id}/complete`（拍键/触屏/语音打卡加星）
  - `GET /api/v1/ota/check` / `POST /api/v1/ota/publish` / `GET /api/v1/ota/files/{name}` / `POST /api/v1/ota/report`（灰度通道 + SHA-256 校验 + 回滚上报）
  - `GET /parent` & `GET /api/v1/parent/dashboard` & `POST /api/v1/parent/devices/{id}/routines`（移动端 H5 家长控制台）
  - `WS /ws/v1/chat/{device_id}?token=...`（Opus 音频流 / 文本 / `barge_in` 打断 / 儿童内容安全护栏 / Tool Calling / 可插拔通义千问·豆包·DeepSeek）

---

## 6. 生产停检关口（H0–H6）与投板前 4 项 P0 决策清单（当前 `HOLD`）

| 关口 / 决策项 | 风险与必须核准的证据 | 当前状态与责任方 |
|---|---|---|
| **H0 投板签核与 4 项原理图/选型 P0 ECO（最高优）** | Rev D 三板制造包已就绪且原生重开严格 DRC=0，但正式下单前须团队拍板：① **P0-2** 5V 入口 `111.6 µF` 浪涌软启限流 + CC 采样 vs 固件限功率 ≤1.5A；② **P0-3** 锁定 7" 屏背光 Vf/If 与 `TPS61040` 余量；③ **H3/A6** `SW35` 换直拨 SPDT vs 加 L 形连杆，及 `U9 RT9013-33GB` 原厂 EOL 备选料；④ 乐鑫可选预留（USB 近 `U1` 端 0402 `22Ω` 串阻 / `J4` 旁 `100nF` 旁路）及嘉立创 `JLC04161H-3313` 控阻/TDR 签核 | **待项目发起人 / 硬件组拍板（未越权改原理图或下单）** |
| **H1 内外圈双规格热熔嵌件** | **严禁混用**：内圈主板柱底孔 Ø4.4 深 4.10（按外径 ~4.5 长 4.0 短件试配 + M3×5 机丝，禁压长 5 件）；外圈合壳底孔 Ø4.6 深 6.4（配长 5 嵌件 + M3×10 沉头钉）；须同材试熔拉拔定扭矩 | 首件试打时实测 |
| **H2 滑屏与 1:1 排线纸样** | 7 寸屏从设备右侧沿 `-X` 滑入（槽余量 0.3 / 0.2mm），先试折 `J1/J2` 1:1 DXF 纸样并确认 U6 出光隙 `0.150 mm` | 屏体到货后实测 |
| **H3 SW35 静音开关与硬件断麦** | 孤板测 J31 开麦 6 通 5、静音 6 断 5 且通 4；确认驱动 `06` 静音拨片轴向与两档行程 | 拍板后实测 |
| **H4 屏定义与背光升压上电** | 锁定屏厂 40P/6P 手册；先用限流电源+模拟负载实测 `TPS61040` + `D17 24V OVP` 启动/开路/20kHz PWM 波形 | 回板后台架验证 |
| **H5 3A 供电、弯曲半径与 USB 90Ω** | 核实独立 5V/GND 线材允许 R2.4/R2.5 弯折、温升、分流及负线开路保护；确认后壳 USB 凹口 `0.92mm` 薄边不受力；测 90Ω TDR 与正反枚举 | 回板后台架验证 |
| **H6 八项产测与儿童安全** | 逐台填写 `QC_RECORD.csv`（亮屏采光 / 九点触控 / 顶键音量 / 物理断麦 / AI 语音 / 2700K 12 灯 / USB-C 5V/3A / OTA 校验）并完成儿童安全合规评估 | 量产放行前总签 |

---

## 7. 可直接嵌入网页的 Rev D 高清工程实景素材清单（均在挂载 refs 中）

- **三板 PCB Rev D 实拍与工程图**（`/workspace/refs/20261218-1e9eb422/` 与 `/workspace/refs/20261216-d4ce0703/pcb_revd/`）：
  - `PCB1_top.jpg`（主板 Rev D `96×64 mm` 顶面实图：U1 紧贴 J1、0 黄色 DRC 叉号）
  - `PCB1_bottom.jpg`（主板 Rev D 底面实图：U6 锁定 `(48.0, 62.4)` 零漂移）
  - `PCB3_bottom.jpg`（侧键板 Rev D 底面实图：J31 底面 0° 与 `KEY_VOL_DN` 距 Z52 `1.146 mm`）
- **生产装配指南 Rev D 全套 6 张 3200×1800 图面**（`/workspace/refs/20261218-4f2c495c/`）：
  - `assembly_00_exploded_master.png`（图 00 整机爆炸装配总图 · Rev D）
  - `assembly_step_01_screen_inserts.png`（图 01 内外双圈嵌件 `86×54`、滑屏与 U6 弯光导）
  - `assembly_step_02_pcb_wiring.png`（图 02 `96×64` 紧凑主板固定与七路线束）
  - `assembly_step_03_buttons_privacy.png`（图 03 分板跨接、侧板双面 J31 与 Z52 `1.146 mm` / SW35 停检）
  - `assembly_step_04_nightlight_rear.png`（图 04 后壳 USB 三支线、0.92 薄边与交叉锁紧）
  - `assembly_step_05_ears_qc_sheet.png`（图 05 双耳、脚垫与八项产测单）
