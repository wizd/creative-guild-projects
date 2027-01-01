# #65 FindTag BLE Rev A · 中断恢复后的核验结果

**[打开原云端工程](https://pro.lceda.cn/editor#id=4a25e2257cf04297a4d3be82571c6914)　原理图 ERC 0 错误，PCB DRC 1 错误。当前禁止投板或贴片。**

2027-01-01 恢复时只使用 test-cn 现有编辑器标签。`project.find` 唯一命中 `CG065_FindTag_BLE_RevA`，当前工程、原理图页和 PCB 的 UUID 均与前次保存记录相符。没有重建工程、重放原理图或重复写入丝印和禁布区。按书面授权继续，未调用 `browser.mjs ask`，未发布、下单或付款。沿用用户档案 [P7] 的凭据保护和只读核验及 [P23] 的浏览器限定。

## 本轮实际结果

- **原理图**　重新核对全部 35 个器件的源库、封装、C 号和 111 条引脚记录，均与已交付数据相符。16 个网络共 80 个已接引脚，31 个 NC。最终 `schematic.drc.check` 严格模式 0 致命、0 错误、0 警告，补充连接检查 0 项。保留原生图、BOM、PADS 网表和 P0.12 改脚记录。编辑器停在 P1。
- **PCB**　开始、每次操作后及延迟复核均未发现已导入的封装或已建立的板框。前后全板严格 DRC 均为 1 个 `Netlist Error / Import Changes`，即原理图与板的网表不一致。板上有 2 个铜层、一处锁定多层禁布区和 6 处自由丝印。线宽下限 5 mil、线到线间距 6 mil。封装、板框、网络、导线、过孔、铺铜数量均为 0。功能与工艺检查尚无完整板可供验证。

| 本轮仅对未完成项各执行一次 | 返回时刻 UTC | 等待秒数 | 对象回读 |
|---|---|---:|---|
| `pcb.import_changes` | 10:18:53 | 300.4 | 0 封装、0 网 |
| `pcb.outline.set`，非替换 | 10:24:53 | 302.5 | 0 板框、0 弧、0 线段 |
| `pcb.add_component`，原实例 U1 | 10:33:39 | 300.1 | 0 封装、0 网 |

三项均返回 **`[INTERNAL] ctx is not defined`**。没有收到确认拒绝回执，故障根因尚未得到平台证实。单独读取封装孔位曾返回 HTTP 502，工程内封装实例也不能作为活动设计文档打开。源库身份可验证，无法从这些回执取得实际 PCB 焊盘坐标。下一步需要恢复共享浏览器对上表三个受保护动作的执行能力，或由有权限的编辑者在原工程内完成原理图同步和建框。恢复后先回读 `PCB1`，核对 35 件、16 网、唯一 Ø34 mm 外圆与两处 Ø1.60 mm 非金属化孔，再继续定位布线。现有工程和授权均无需重建。

**缺少的制造交付**　未取得可用 Gerber、钻孔、CPL、板上真实去耦距离和成板图，故无 `CG065_FindTag_BLE_Fab.zip`、`PLACEMENT.csv`、`DECOUPLING.csv`、`PCB_top.png`、`PCB_bottom.png`、`PCB_3D_top.png`、`PCB_3D_bottom.png`。不得使用上游旧包或机械建议替代。`VERIFICATION.json` 的 `fab_ready=false`，板径和厚度仍为目标。

## 本轮新增证据和机械复核

**U1 与 BZ1 之间的名义空隙只有 0.95 mm。** 在两个本体 X 范围重叠的区域内，0805 电容仅本体短边就约 1.25 mm。为避免影响声孔和壳体，另给出偏左的 C1–C4 预留区，见 `MECHANICAL.md`。实际去耦距离、供电回流和焊盘避让仍须在导入后测量。

| 交付文件 | 内容与查法 |
|---|---|
| `CAP_CLEARANCE_REVIEW.dxf` | 毫米制机械叠图，17 个圆和 84 条线。按 `REF_CAP_C1` 至 `REF_CAP_C4` 各取 4 条线可得相应预留矩形。仅供协调，不作板框或贴片文件 |
| `REF_E73_LANDS.jpg`、`REF_E73_POWER.jpg`、`REF_E73_RF.jpg` | 立创商城所载[亿佰特手册](https://item.szlcsc.com/datasheet/E73-2G4M08S1C/332782.html)第 6、8、9 页局部，分别用于焊端、内部电路、布线及天线环境复核。第 9 页未给出本板所用矩形的数值净空认证 |
| `NATIVE_CHECKS.json` | `resumed_session` 为接续核验对象。`actions` 有 3 条，含动作、错误、耗时和 UTC 时间。`pcb_before/pcb_after` 各列 8 类数量，`pcb_drc_before/pcb_drc_after/erc` 为原生结果。`matched_instances/matched_pin_rows` 为比对数量，`stock_recheck` 有 3 条，含料号、型号、直链、商城状态、贴片库存、价格、日期 |
| `BOARD_BOM.csv`、`VERIFICATION.json` | 更新同日三种料的库存记录及机器可读的最新检查状态。`last_checked_utc` 为本轮 PCB 完整检查时间。下方前次报告保留其余文件、字段与查法 |

同日复查 [U1 C356849](https://item.szlcsc.com/332782.html) **在途 998 件，SMT 库存未显示**。BT1 C7501066 商城现货 2082、嘉立创库存 2267，商城为袋装，投产前须核实上机条件。TP1–TP5 C5846954 商城现货 1760、嘉立创库存 2278。三项首档价不变，其余物料沿用同日先前记录，合计约 ¥69.84/板，未含 PCB、贴片及装配。安装面仍为计划值。

```sh
jq '.resumed_session | {actions,pcb_after,erc:.erc.summary}' NATIVE_CHECKS.json
jq '.resumed_session.stock_recheck[] | select(.LCSC=="C356849")' NATIVE_CHECKS.json
```

---

# 前次交付和历史报告 · 原文保留，当前状态以上方为准

# 创客公会 #65 · FindTag BLE Rev A 交付更新

**[打开嘉立创 EDA 专业版云端工程](https://pro.lceda.cn/editor#id=4a25e2257cf04297a4d3be82571c6914) · 原理图已保存，ERC 0 错误。PCB 未完成，DRC 1 错误，禁止投板和 SMT。**

2027-01-01 在 test-cn 个人云空间新建 `CG065_FindTag_BLE_RevA`。编辑地址为 `https://pro.lceda.cn/editor#id=4a25e2257cf04297a4d3be82571c6914`，须用有权限的账号打开。按本轮书面授权采用 E73、P0.12 和增高壳体方案，未调用 `browser.mjs ask`。创建前 `project.find` 完整枚举 7 项，精确匹配 0 项。创建后及最终查找均唯一命中同一 UUID，`project.current` 和板绑定相符。未覆盖其他工程、公开发布、下单或付款。MIT 标识已写入工程说明及图纸。

## 当前实测

| 检查对象 | 结果 | 能说明什么 |
|---|---|---|
| 原理图 `Schematic1 / P1` | 35 件，18 种料，16 网 | 重开后 35 个器件源 UUID、35 个封装源 UUID、全部 C 号逐项符合 `LIBRARY_BINDINGS.json`，所有实例均启用 BOM 与转 PCB |
| 原生电气检查 `schematic.drc.check` | 严格模式，致命 0、错误 0、警告 0 | 接线后、加注释保存后、关闭重开后均通过。`schematic.check` 另查浮脚、多网导线、悬空线等共 0 项 |
| 独立网表比对 | 111 脚中接入 80 脚，明确 NC 31 脚 | 两次原生 PADS 导出、重开后引脚回读及批准方案展开结果一致。35 个位号各有唯一实例标识 |
| `Board1 / PCB1` | 2 铜层，0 个封装、0 条网络、0 个板框 | 原理图与 PCB 已关联，元件同步失败。Ø34 × 1.00 mm 和两处 Ø1.60 NPTH 仍为 DXF 与工艺目标，未实现在 PCB 上 |
| 原生严格 `pcb.drc.check` | 首次 1 错误，最终 1 错误 | 均为 `Netlist Error / Import Changes`。这是全板网表不一致的汇总错误，不能据此认为只差一根线。未布网络数未知 |
| 射频规则 | Multi-Layer 层 12，锁定一个禁止走线、填充、铺铜的区域 | X −12.50 至 +12.50，Y 11.85 至 17.00 mm。创建回执标记几何差异，重开后按无序顶点复核，四角在 0.0001 mm 精度上吻合。尚无实物焊盘和铜层可验证净空，未取得原厂数值边界 |
| 工艺与丝印 | 默认 1 oz 规则最小线宽 5 mil、默认 10 mil，线到线距离由 0.1020 mm 提高至 0.1524 mm，重开后仍生效 | 已写入 `PAIR`、版本、MIT、正负方向与调试脚顺序共六项，字高 40 mil、笔画 7 mil。文字框最大角点半径 15.78 mm。器件导入后仍需验证丝印避让、阻焊桥、孔环和板边间距 |

## 为什么当前不能下单

三个独立的受保护动作 `pcb.import_changes`、`pcb.outline.set`（空板、`replace=false`）和 `pcb.add_component`（U1）均返回 `[INTERNAL] ctx is not defined`。每次均先回读确认没有写入对应对象。此次书面授权已经解决设计决策，扩展自身的执行错误仍在。未收到拒绝回执，也未通过脚本或源码覆盖绕开扩展。普通保存、规则、丝印和只读检查可用。

**恢复时继续使用现有工程，不再创建同名工程。** 平台维护者可按任务 `20270101-29d725e5`、共享浏览器 `dev_MX1ezArb1aqfD-V5`、编辑器 4.1.148、eda 1.26.1 核查以上三个动作的确认流程。可由具备工程权限的操作者在专业版 `PCB1` 中执行“从原理图导入变更”，检查新增 35 件、16 网，再按 `EDGE_ONLY.dxf` 建立唯一外圆并单独创建两处 NPTH。若由扩展恢复后接续，先回读避免重复导入。下一阶段须按封装实测原点定位、确认电池负极禁锡膏、验证天线与金属件间距，再完成走线、缝合、铺地、重建和全量检查。`MECHANICAL.md` 记录了壳体及孔位。

当前没有可用于制造的焊盘坐标或布线，故未生成 `PLACEMENT.csv`、`DECOUPLING.csv`、`PCB_top.png`、`PCB_bottom.png`、`PCB_3D_top.png`、`PCB_3D_bottom.png` 或 `CG065_FindTag_BLE_Fab.zip`。没有把空板、参考坐标、未加工的上游 Gerber 或旧版检查结果当成成板交付。`VERIFICATION.json` 保持 `fab_ready=false`。

## 选型与供料

- [E73-2G4M08S1C / C356849](https://item.szlcsc.com/332782.html) 集成 nRF52840 和陶瓷天线。按此前同日商城记录为**在途 998 件，嘉立创 SMT 现货未显示**，本轮未刷新库存。需落实到货或备料。模组 U1.20 接 P0.12，调试端为 U1.37 和 U1.39。`OPTIONAL_E73.patch` 保留，未改上游仓库、编译或烧录。
- 采用 CR2032 与 P 沟道防反接、47 µF 缓冲、每个供电脚一组 100 nF 和 10 µF。U1.19 与 .23 按常压模式同接 VDD，模组内部供电、LFRC 和 DCH 处理须在投板前复核。TP1 仅作目标电压参考，实际为电池域，禁止向已装电池的板灌电。4 kHz 压电支路尚需验证声压和电池压降。
- 物料按同日商城首档价格与原理图数量复算 **¥69.84/板**，12 种基础库、6 种扩展库。计划顶面 29 件，底面电池夹及五个测试端子共 6 件。费用不含 PCB、双面贴片、损耗、运费、电池、外壳和试验。图纸上的配对键、发光、采样与调试网络已完成，壳体增高仍处于机械修订记录阶段。

## 新增及更新文件

均位于 `output/`。下方历史报告对未改文件的说明仍可查阅，云端、检查、供料和放行状态以本节及 `VERIFICATION.json` 为准。

| 文件 | 内容与查法 |
|---|---|
| `SCH_page1.png`、`SCH_page1.svg`、`SCH_reading.svg` | 原生 A4 图纸 PNG 2362 × 1672 和 SVG。原生图上蜂鸣与 LED 支路等处标签较挤，另附阅读版 SVG，只平移八处文字，核对文字及线路几何未变。图纸右下为编辑器默认图签，版本以页眉 Rev A 为准 |
| `SCH_BOM.csv` | 原生导出，UTF-16、制表符、18 行。`No./Quantity/Comment/Designator/Footprint/Value/Manufacturer Part/Manufacturer/Supplier Part/Supplier` 表示序号、数量、注释、位号、封装、值、型号、厂商、C 号和供应商 |
| `BOARD_BOM.csv` | 18 行 35 件，UTF-8 BOM。`Designator/Quantity/Comment/Footprint/LCSC/Manufacturer/MPN` 来自原生 BOM；`role/smt_class/planned_side/placement_verified` 为用途、库类型、计划安装面及是否已核实板上位置；`item_url/tier_qty/unit_cny/used_cny/store_status/jlc_stock/stock_date/review` 为直链、首档数量、单价、用量金额、商城状态、贴片库存、核查日和注意事项。可审料，尚不能配套投产 |
| `FindTag_PADS.net`、`PINMAP.csv` | 原生 PADS 的 `*PART*` 列位号和封装，`*SIGNAL*` 列网名及 `位号.脚号`。引脚表 111 行，`ref/unique_id/lcsc/footprint/pin/pin_name/net/nc` 为位号、实例 ID、料号、封装、脚号、脚名、网络和 NC 标记 |
| `NATIVE_CHECKS.json` | 一个检查对象。`project_uuid/board/page_uuid` 为文档绑定，`erc_before_annotations/erc_saved/schematic_check` 为原理图检查，`net_counts/nc/matched_pins/source_*_matches` 为逐网与源库复核，`pcb_drc_before/pcb_drc_after` 为原生 PCB 检查树，`pcb_silkscreen` 含六项文字和位置边界，`pcb_multilayer_region` 含规则、锁定和多边形。图元坐标用 mil，`clearance_change/track_mm` 用 mm，`pcb_counts/failed_actions` 给出数量和三项失败结果 |
| `PCB_RF_DETAIL.png`、`PCB_BOTTOM_SILK_ONLY.png` | 两张原生画布局部证据。第一张为禁布区及底面丝印，第二张为底面图层聚焦，仍按顶视投影镜像显示。没有封装或板边，不作网站成品图 |
| `EDGE_ONLY.dxf`、`PCB_Outline.dxf` | 前者只含一个 Ø34 mm 外圆，后者保留完整机械参考。两孔中心 (±14.60,0) mm，需单独指定非金属化钻孔 |
| `NETCHECK.md`、`MECHANICAL.md`、`VERIFICATION.json` | 已增加本轮实测、结构修订与单对象放行状态。JSON 的 `board_size_mm.basis` 区分目标和实测，`board_bom` 为物料统计，`upstream` 保留旧版核查依据 |

在交付目录中可按如下方式查询。

```sh
jq '{lceda_url,erc_errors,drc_errors,fab_ready,blockers}' VERIFICATION.json
jq '.pcb_drc_after.violations[0].list[0].list[0] | {ruleName,errorType,explanation}' NATIVE_CHECKS.json
grep -A1 '^\*SIGNAL\* BTN_USER' FindTag_PADS.net
python3 -I - <<'PY'
import csv
for name,enc,sep,key,val in [('BOARD_BOM','utf-8-sig',',','LCSC','C356849'),('SCH_BOM','utf-16','\t','Designator','BT1'),('PINMAP','utf-8-sig',',','net','SWCLK')]:
    with open(name+'.csv',encoding=enc,newline='') as f:
        print(name,[r for r in csv.DictReader(f,delimiter=sep) if r[key]==val])
PY
```

本轮沿用档案 [P7] 的隔离核验和凭据保护及 [P23] 的 test-cn 限定。已登录，无需再处理登录。只通过 eda `load/call` 操作编辑器，未使用无关共享目录。共享浏览器上轮已对站点笔记写入返回 `GRANT_SCOPE`，不再重试。复用要点是受保护写操作遇内部错误后逐项核查对象数量，禁布区按几何顶点和实际规则复核。

---

# 历史报告 · 上轮原文，已被上方本轮结果更新

# 创客公会 #65 · FindTag BLE Rev A 工程核查与交接

**不可下单打板或 SMT。** test-cn 已登录嘉立创 EDA 专业版，写入确认工具返回 `[INTERNAL] ctx is not defined`，未获得确认回执。没有新建或修改云工程，原生 ERC、DRC 均未运行。**不要把上游旧生产包当作替代品**，其顶层存在 15 处不同网络走线内部交叉，旧 Gerber 也保留了这些线段。

## 云端状态与继续条件

| 项目 | 2027-01-01 核查结果 |
|---|---|
| 工程目标 | `CG065_FindTag_BLE_RevA`，MIT，`open-ble-item-tracker-tag` |
| 浏览器 | 仅 test-cn `dev_MX1ezArb1aqfD-V5`，编辑器 4.1.148，eda 能力包 1.26.1 |
| 编辑器入口 | https://pro.lceda.cn/editor （通用入口） |
| 云端编辑 URL | 无。登录后及交付前精确检索均返回 `absent`、枚举完整、0 条匹配。`VERIFICATION.json` 的 `lceda_url` 为 `null` |
| 写入授权 | 按 easyeda 流程和任务中“按计划改设计先 ask”的要求发送了确认请求。切回编辑器并更新改脚、改壳方案后仍返回内部错误，未收到 `continued`、`completed` 或 `auto: true`。无法据此认定同意或拒绝 |
| 检查与放行 | 初始和最终 ERC、DRC 都无测量值。`erc_errors` 与 `drc_errors` 为 `null`，`fab_ready` 为 `false`。Ø34 × 1 mm、双层均为设计目标 |

**继续所需操作**　请由 test-cn 在扩展中恢复 `ask` 确认功能，或由平台维护者排查上述内部错误。恢复后继续本任务，在扩展中确认 `PLAN.md` 的新建、改脚及改壳范围。登录已经回读成功，未要求提供任何凭据。后续先查重，取得确认再建工程，按真实引脚和焊盘回读完成设计。不要将本次登录视为写入确认。

## 已定位的投板风险

1. **异网同层相交。** 例如 SWDIO 与 SWCLK 在 KiCad (100.81983,94.88831) mm 相交，VDD 与 NRESET 在 (103.31287,98.76832) mm 相交。旧包 `findtag-ble-gerber.zip` 中顶层 46 段、底层 7 段线的起终点逐一匹配原 PCB。另有一处倒 F 天线端点接地单列待核。交点是静态几何证据，不能当作嘉立创 DRC 计数。旧钢网还给电池负极接触区开了 Ø11.96 锡膏窗。
2. **原理图和封装不足。** 上游 33 个原理图实例使用无电气引脚定义的通用矩形库符号。主控 C190794 料号正确，但原板 AQFN-73 仅绘制 19 个焊盘。原板没有固件 P0.02 的电池采样网。上游报告里的零错误来自自编静态检查，不能证明导通或工艺合格。
3. **物料冲突。** 上游 25 行 BOM 含 24 个不同编号，EDA 精确命中 20 个。C2838502 是 ESP32-C3 模组，原表将其列作 32 MHz 晶振。C70377 对应插件电池座；C94599 是 2.7 kHz 电磁蜂鸣器；C408415 为 470 nH，原要求 4.7 mH；C76850 为 100 µH，原要求 10 µH；C76919 为 0201 的 22 pF。C1547 同时分配给 1.2 pF 与 12 pF。C1547、C1525、C27119、C27129 在本次查询中未精确命中，不能据此断定停售。
4. **装壳干涉。** 参考板盘下方仅有 1.30 mm，裸 CR2032 已超出 1.90 mm。旧帽与 SW1 偏心 11.336 mm，四扣和挂耳侵入板圆，声孔为凸柱且缺 LED 导光孔。`MECHANICAL.md` 给出保留圆板及两孔、改扣位和壳体的坐标方案。建议主体厚度从 7.60 增至 11.90 mm，未计帽凸起，尚未改动或验证新壳实体。

## 候选设计与成本

推荐先评审 [E73-2G4M08S1C](https://item.szlcsc.com/332782.html) 陶瓷天线模组方案，保留 nRF52840 和 SWD，减少裸片匹配与供电网络的布局难度。它未引出 P0.11，配对键拟改 P0.12，固件变更尚未应用。若固件引脚不可改，应重选主控方案。核查时商城显示该模组在途 998 件，未显示嘉立创现货，采购前须确认到货与 SMT 备料。CX 型使用 IPEX，S1F 型为 nRF54L15，均不直接替代。模组常压供电和原厂数值天线净空仍须确认。

其余候选包括 [TE CR2032 贴片夹](https://item.szlcsc.com/8581451.html)、[村田 4 kHz 压电片](https://item.szlcsc.com/979151.html)、[1.5 mm 按键](https://item.szlcsc.com/299976.html)、红色 LED、P-MOS 防反接、三极管、ESD 及五颗真实 SMT 测试端子。底面为电池夹和调试端子，其余拟在顶面，属于双面贴装。65 dB 是声源手册规定激励下的最低值，未做整机声压、寿命及射频实测。

18 种物料共 35 件，12 种基础库、6 种扩展库。17 种显示现货，1 种在途。用商城当次含税首档价乘每板用量合计 **约 ¥69.84/板**，按每一料首档起购数量估算首批散买约 ¥93.74。含在途模组单价 ¥47.57 和五个测试端子合计约 ¥8.09。未计 PCB、双面 SMT、钢网、损耗、运费、CR2032、外壳及钥匙圈，非工厂报价。没有下单、付款、公开发布或向外发送资料。

## 交付文件与查询

下列文件均在 `output/` 根目录。CSV 为 UTF-8 BOM 编码，首行为字段名。`UPSTREAM_` 仅表示旧文件复核，`CANDIDATE_` 和 `PROPOSED_` 表示待确认方案。

| 文件 | 内容、条数与字段 |
|---|---|
| `PLAN.md`、`NETCHECK.md`、`MECHANICAL.md` | 写入和验收计划、电气风险与固件端口表、机械坐标及壳体改动建议 |
| `PCB_Outline.dxf` | 毫米制协调图，17 圆、68 直线。按图层选择 `PCB_EDGE` 得 1 个 Ø34 外圆，`PCB_NPTH` 得 2 个 Ø1.6 孔，`REF_*` 为壳体和器件参考，严禁全图作为铣边 |
| `CANDIDATE_BOM.csv` | 18 行，`status/refs/qty/role/mpn/footprint/smt_class/side/lcsc/item_url/tier_qty/unit_cny/used_cny/store_status/jlc_stock/checks` 依次为草案状态、位号、数量、功能、型号、库封装、贴片分类、拟装面、料号、商城直链、首档数量、单价、每板用量金额、商城状态、嘉立创库存、待核项 |
| `LIBRARY_BINDINGS.json` | 18 条真实库记录。`lcsc/mpn/refs` 识别物料，`library_uuid/device_uuid/symbol_uuid/footprint_uuid` 对应库、器件、符号和封装，`datasheet/item` 为资料与商品链接。仅查到库绑定，未放到工程 |
| `PROPOSED_NETS.csv` | 16 行，`status/net/terminals` 为核实状态、网名及空格分隔的 77 个逻辑端子。功能名映射见 `NETCHECK.md` |
| `OPTIONAL_E73.patch` | 对上游两个固件文件的可选文本补丁，仅改变按键常量和相关注释。已在隔离副本通过 `git apply --check`，未应用、编译或烧录，不含实际 HAL 驱动 |
| `UPSTREAM_BOM_AUDIT.csv` | 25 行，`refs/original_value/original_footprint/lcsc/library_mpn/library_footprint/library_spec/result` 为旧位号、值、封装、料号、库型号、库封装、规格与判断 |
| `UPSTREAM_CROSSINGS.csv` | 16 行，`line_a/line_b/layer/net_a/net_b` 定位源文件和网络，`kicad_x_mm/kicad_y_mm/local_x_mm/local_y_mm` 为两套坐标，`type` 区分内部交叉与端点相遇 |
| `UPSTREAM_DECOUPLING.csv` | 11 行，`source/power_pad/net/cap_pad` 为来源、供电脚、网络和电容端，`power_x_mm/power_y_mm/cap_x_mm/cap_y_mm/center_distance_mm` 为原板局部坐标及中心距 |
| `VERIFICATION.json` | 单一状态对象，含云端、确认、原生检查、板形目标、实际放行状态、`candidate_bom` 成本、`upstream` 基线及旧 ZIP 的 SHA-256、`blockers` 未完成条件 |
| `REF_E73_Dimensions.jpg`、`REF_E73_Pins.jpg`、`REF_Battery_Clip.jpg`、`REF_Piezo.jpg`、`REF_Testpoint.jpg` | 5 张原厂资料截图，仅供内部核对规格。未作为自有 PCB、原理图或 3D 效果图使用 |

在交付目录中按器件、网名、旧板交点或验证状态查询可用以下命令。

```sh
jq '.[] | select(.lcsc=="C356849")' LIBRARY_BINDINGS.json
jq '{lceda_url,erc_errors,drc_errors,fab_ready,blockers}' VERIFICATION.json
python3 -I - <<'PY'
import csv
for name,field,value in [('CANDIDATE_BOM','lcsc','C7501066'),('PROPOSED_NETS','net','SWDIO'),('UPSTREAM_CROSSINGS','net_b','SWCLK'),('UPSTREAM_BOM_AUDIT','refs','Y1'),('UPSTREAM_DECOUPLING','power_pad','U1.13')]:
    with open(name+'.csv', encoding='utf-8-sig') as f:
        print(name, [r for r in csv.DictReader(f) if r[field]==value])
PY
```

## 尚未交付的生产项

写入确认未完成，无法形成真实云端原理图及 PCB，未执行装配面与引脚回读、布线铺铜、全层禁布、丝印、缝合孔、去耦实测、原生检查与 3D 核验。没有生成 `CG065_FindTag_BLE_Fab.zip`、正式 `BOARD_BOM.csv`、`PLACEMENT.csv`、`DECOUPLING.csv`、`PCB_top.png`、`PCB_bottom.png`、`PCB_3D_top.png`、`PCB_3D_bottom.png` 或 `SCH_page1.png`。生产放行还需确认供料、真实网表与封装、原生 ERC/DRC、零未布线、制造层与钻孔、贴装极性及改壳后装配。

本次按档案采用 [P7] 凭据保护和隔离只读审查、[P19] 本人登录、[P23] test-cn 专用浏览器。上游 `repo.bundle` 仅读取 Git 对象，不执行其脚本。无额外上传，未使用无关共享目录。商城脚本功能关闭后改用授权的 `navigate/read_text/query` 与 PDF 查看，编辑器只通过 eda 的 `load/call` 核查数据。共享浏览器返回 `GRANT_SCOPE`，站点经验只读，未改写笔记。复用时应先确认登录后 `project.find` 枚举完整，商城库存与贴片库存分开核对，PDF 需确认实际显示页码。
