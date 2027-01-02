# RainPaws · 中小型犬机能反光雨衣背带套装

**Technical Waterproof Pet Raincoat & Harness Vest · S / M**  
Creative Guild · Batch 2 · #42 · `pet-utility-raincoat-harness` · `plush` · MIT

![RainPaws M，透明软檐与双侧快拆腰带](images/thumb.jpg)

<!-- ASSEMBLY_VISUALS_START -->
## 组装与结构实图参考 / Assembly Visual Plates

| | |
|:---:|:---:|
| <img src="images/assembly_guide.png" alt="装配指引图（Assembly Guide）" width="420" /><br/><code>Step 01</code> <sub>装配指引图（Assembly Guide）</sub> | <img src="images/assembly_S.png" alt="装配指引图（Assembly S）" width="420" /><br/><code>Step 02</code> <sub>装配指引图（Assembly S）</sub> |
| <img src="images/placement_M.png" alt="零件排布与下料工艺图（Placement M）" width="420" /><br/><code>Step 03</code> <sub>零件排布与下料工艺图（Placement M）</sub> | <img src="images/placement_S.png" alt="零件排布与下料工艺图（Placement S）" width="420" /><br/><code>Step 04</code> <sub>零件排布与下料工艺图（Placement S）</sub> |
| <img src="images/qa_sheet.png" alt="工程质检与多视图总览（Qa Sheet）" width="420" /><br/><code>Step 05</code> <sub>工程质检与多视图总览（Qa Sheet）</sub> |   |
<!-- ASSEMBLY_VISUALS_END -->

## 中文

雨天走过路沿，犬只的腹部容易被前爪溅湿。RainPaws 用一片窄胸桥从前腿之间穿过，再向两侧展开包住胸腹。腰翼从背部向下搭接，打开两侧和一侧肩口即可穿脱。设计从户外犬具与护腹雨衣这一品类获得启发，纸样、造型、代码与说明独立设计。

日光黄 TPU 复合防泼水面料配深青护腹和透气网里。软透明檐与双片帽可向后卷收。背领抽绳和挡毛片分开布置。反光包边绕前、侧、后布置。雨盖下方留出独立 Y 形胸背的 D 环通道。**牵引绳只扣在经过选配的独立胸背上。雨衣、反光带与腰翼不承受牵引力。**

| 尺码 | 背长 | 穿好胸背后的胸围 | 另加胸围松量 | 高弧 / 长弧腹中长 |
|---|---:|---:|---:|---:|
| S | 28 cm | 38–44 cm | 2.5 cm | 16.8 / 21 cm |
| M | 35 cm | 46–54 cm | 3 cm | 21 / 26.25 cm |

1. 从颈根量至尾根，再绕前腿后胸部最宽处量一圈。背长和胸围应同时符合。42–46 cm 附近请按实际读数核对，44–46 cm 之间的空档需改版。
2. 选 [S 码 A4](patterns/S/patterns_a4_1to1.pdf) 或 [M 码 A4](patterns/M/patterns_a4_1to1.pdf)，原尺寸单面打印。先验 100 mm 标尺，沿十字拼齐。红虚弧为高避让可选线，面里同剪。
3. 对照 [配对图 S](renders/assembly_S.png) / [M](renders/assembly_M.png)、[定位图 S](renders/placement_S.png) / [M](renders/placement_M.png) 与 [缝制压胶指南](SEWING.md)。先试胚、定穿环位和腹弧，后开孔、封胶、装里、包边。
4. 先戴独立胸背，套上衣片，将胸桥放在两前腿间，扣合肩口和两翼，确认呼吸、迈步、视野、如厕无干涉。卷帽时露出环口，收好绳尾。全程监护，热天或剧烈运动时脱下。

查看 [工程报告](REPORT.md)、[采购清单](BOM.csv)、[自检](check_report.json)、[重建说明](source/BUILD.md)。`patterns/` 根层为双码合版，子目录各自独立。`cut_only/` 为按料展开的长弧版，主版含不可切的文字与定位线。`scene.blend`、`draped.glb` 对应 M，带 `_S` 后缀的是 S。

## English

The design takes its cue from the outdoor dog-gear category. A narrow chest bridge passes between the forelegs and broadens into a lined belly guard. The yellow TPU laminate sheds splash, while a dark teal lower panel carries two adjustable side closures. The two-piece hood rolls back with its soft clear visor. Reflective binding follows the front, sides and rear. A shingled opening lets the dog's existing harness ring through.

**Clip the lead to a separately fitted, suitable Y harness only.** The shell and hook-and-loop tabs carry no leash loads. The included harness interface uses a purchased harness. No tensile, waterproof or visibility rating has been established.

| Size | Back | Girth over harness | Extra ease | High / long belly centre |
|---|---:|---:|---:|---:|
| S | 280 mm | 380–440 mm | 25 mm | 168 / 210 mm |
| M | 350 mm | 460–540 mm | 30 mm | 210 / 262.5 mm |

1. Measure the nape to tail root and the widest chest behind the forelegs with the harness on. Check both measurements. Adjust the pattern if the dog falls between ranges.
2. Print the selected A4 set at 100% on one side. Measure the 100 mm bar. Align registration crosses with an 8 mm overlap. Use one belly curve for both shell and lining. Use the higher dashed curve when more clearance is needed.
3. Make a full-scale mock-up. Mark the actual ring position. Bond the patch, finish the slit and sew the storm flap. Assemble the hood and visor, join one shoulder, fit the shielded opening, seal the laminate seams and add the mesh. Bind exposed edges and fit the two side tabs. See [sewing notes](SEWING.md#english-workshop-notes).
4. Put on the harness first. Position the bridge between the forelegs, close the shoulder and both sides, and expose the harness ring. Check breathing, gait, vision and toilet clearance. Stow the cords and roll the hood away from the ring. Supervise wear and remove in warm conditions.

The Blender scenes show a simulated back panel and fitted accessory geometry on original stylised mannequins. Test a physical sample before production. See [build instructions](source/BUILD.md) for the editable patterns, solver and export checks.

## 开源 / License

Copyright (c) 2026 Creative Guild Contributors. [MIT License](LICENSE). 本项目自主设计的纸样、模型、源代码、渲染与文档按 MIT 授权。再分发时保留版权及许可声明。外部工具、字体及另购配件各自适用其原有许可或说明。

The original pattern geometry, models, code, renders and documentation are released under MIT. Retain the copyright and license notice when redistributing. External tools, fonts and purchased components remain subject to their own terms.