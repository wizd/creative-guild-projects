# Alchemist’s Library · 炼金术士古书房

Creative Guild · Batch 2 · #43  
`alchemist-library-paper-booknook` · `papercraft` · MIT

![四层书房模型，暖金色日轮窗照亮翡翠药瓶与天球仪 / Render of the paper theatre](thumbnail.png)

## 一间夹在书页间的书房

从石门向里看，藏书架斜向两旁，桌上的天球仪遮住了螺梯的一小段。稍稍移动视线，便能看到台阶从桌腿间延伸出来。书架嵌景和日式纸剧场启发了这款作品。它用四片独立的剪影制造视差，台阶、古籍和玻璃器皿是景片上的原创插画。日轮窗芯透光，后盖可以取下。适合夹在已经站稳的书之间作装饰，请勿用它承托书本。

**先下载 [彩色版](papercraft_a4_color.pdf) 或 [涂色版](papercraft_a4_coloring.pdf)，两版任选一份。** 每份 12 页，单面 A4，300 DPI。P1–P11 用 200–250 g/m² 哑光卡纸，建议 220 g/m²。P12 单独换成 90 g/m² 可打印硫酸纸。打印机不支持该介质时，可用普通纸打印 P12 再描到硫酸纸上。设置实际尺寸 100%，关闭缩放和无边距扩印。先量一页的 50 mm 校准尺。

| 规格 | 数值 |
|---|---|
| 标称外形，宽 × 深 × 高 | 110 × 160 × 195 mm |
| 景框次序及距前沿距离 | P4 石门 3 mm，P5 书架 36 mm，P6 工作台 72 mm，P7 螺梯彩窗 116 mm |
| 锁定结构 | 顶底共 16 槽，20 对编号胶舌，五翼免胶后盖 |
| 窗芯与灯仓 | 68 × 78 mm 窗芯，后方约 44 mm 深，底部出线 |
| 难度与工时 | 进阶，亲子分工约 150–210 分钟，另计涂色和干燥 |

1. 对照 [拼装图](assembly_guide.png)，先上色，再压折线，最后裁切。粗黑实线剪开，短虚线山折向背，点划线谷折向印面。细装饰线保留。成人负责开槽、挖窗和刀具。
2. P1 地板印面向上，P8 天花印面向下。每板开 8 个槽。P2 和 P3 长边预折向印面，暂不粘。把 P12 整片从背后贴到 P7，日轮朝门。
3. P4 至 P7 全部朝向门口。先穿 P1，再套上 P8。试插无误后，露出的短舌朝后折平粘牢。最后将 P2、P3 的长舌贴在上下板内侧浅色边，外侧贴 P10、P11。
4. 只使用低温成品 3 V LED。将绝缘灯串固定在 P9 内面，避开通气孔和折线。线从底槽引出，电池盒留在外部。五翼稍向外张，轻推合盖。禁用明火、发热灯泡和裸线。离开前关灯。

[组装详解与校验记录](REPORT.md) · [三视图](preview_sheet.png) · [交互模型](model.glb) · [物料清单](BOM.csv) · [检测清单](papercraft_manifest.json)

## A library between books

Look through the stone arch, then move slightly sideways. The spiral stairs reappear beneath the workbench as the shelves shift against the window. Book nooks and Japanese paper theatres inspired the format. Four slotted paper silhouettes create the depth. The books, staircase, flasks and armillary sphere are illustrations on those panels. The window has its own translucent insert. This is a decorative shelf insert. Support heavy books separately.

**Choose either [full color](papercraft_a4_color.pdf) or [color your own](papercraft_a4_coloring.pdf).** Print at 100% on single-sided A4. Disable fit-to-page and borderless enlargement. Check the 50 mm scale first. Use eleven sheets of 200–250 gsm matte card and one sheet of printer-compatible 90 gsm vellum for P12. Alternatively, trace P12 onto vellum by hand. Allow 2½–3½ hours plus coloring and drying. Adults handle knives and lighting.

- The nominal size is 110 × 160 × 195 mm, width × depth × height. The four planes sit 3, 36, 72 and 116 mm from the front. The last 44 mm house the light. Each PDF has 12 pages at 300 DPI.
- Color before cutting. Score first. Cut heavy solid outlines and the marked openings. Dashes fold away from the printed face. Dash-dot lines fold toward it. Leave fine decorative lines intact. Open eight 22 × 0.8 mm slots each in P1 and P8.
- Keep P12 rectangular. Center it behind P7, with its top edge 13 mm below the panel top, artwork facing the arch. Glue only around the perimeter. Insert P4–P7 into P1, then lower P8 over the upper tabs. All scenery faces forward. Match the numbers in the [guide](assembly_guide.png). Fold the protruding tabs to the rear and glue outside.
- Fold the P2 and P3 flanges inward and glue their blank backs to the side strips inside P1 and P8. Laminate P10 to P2 and P11 to P3, blank faces together. Mount a finished, insulated 3 V LED string inside P9. Route the wire through the lower notch. Leave the battery pack outside and vents clear. Splay the five wings slightly for a removable fit. Never use a flame or hot bulb. Switch off when unattended.

## 源码复建 / Rebuild from source

在解压后的项目根目录运行。使用空的构建目录。脚本在本地生成全部插画和几何。  
Run from the extracted project root with an empty destination. Artwork and geometry are generated locally.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r src/requirements.txt
.venv/bin/python src/build.py build
```

测试环境为 Debian、Python 3.11.2、Blender 5.3.0、Liberation 和 Noto Sans CJK 系统字体。`blender` 需在 PATH 中，也可传入 `--blender`。其他系统可在 `src/art.py` 修改字体路径。`--no-render` 仅重建纸样、模型和检测数据。安装专用纸艺 CLI 后可加 `--cli` 重放通用展开对照流程。最终文件在 `build/output/`。

Tested on Debian with Python 3.11.2 and Blender 5.3.0. Install the system fonts `fonts-liberation` and `fonts-noto-cjk`, or update the font paths in `src/art.py`. Put Blender on PATH or use `--blender`. For a faster print and model build use `--no-render`. The optional `--cli` mode additionally runs the specialized host’s `papercraft` commands. The default build is self-contained apart from the listed tools, fonts and libraries. Inspect `build/output/` for the result. The renders simulate lighting. Physical fit and operating temperatures have not been tested.

## 开源许可 / License

原创几何、图案、代码、纸样与文档按 [MIT](LICENSE) 授权。仅借鉴产品类别与观赏形式，未使用第三方产品图、商标、模型或专有图样。工具与系统字体各自遵循其原有许可。  
Original geometry, artwork, code, print sheets and documentation are available under the [MIT License](LICENSE). Only the general format inspired this independent design. No third-party product imagery, logos, models or proprietary patterns are included. Tools and system fonts retain their respective licenses.

Copyright © 2026 Creative Guild Contributors