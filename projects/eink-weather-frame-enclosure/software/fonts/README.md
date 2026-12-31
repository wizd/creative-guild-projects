# 中英文像素字体资产 (`fonts/`)

本目录包含 **晨光 296 (Daybreak-296)** 2.9 寸 296×128 黑白红电子墨水屏专用的 1-bit 像素点阵字库及自动化生成脚本。

## 字库清单

| 头文件 | 规格 | 覆盖范围 | Flash 占用 |
|---|---|---|---:|
| `bitmap/font_ascii_6x12.h` | 6 × 12 px 固定宽度 | ASCII `0x20–0x7E`（95 字，含手工优化 `W`） | 1.1 KB |
| `bitmap/font_ascii_8x16.h` | 8 × 16 px 固定宽度 | ASCII `0x20–0x7E`（95 字，含手工优化 `W`） | 1.5 KB |
| `bitmap/font_temp_large.h` | 44 px 高（比例宽度） | `0–9`, `-`, `+`, `.`, `°`, `C`, `F`, `%` | 2.6 KB |
| `bitmap/font_cn_12.h` | 12 × 12 px 点阵 | 659 常用简体中文（天气/日期/UI/350+城市/报错提示） | 17.1 KB |
| `bitmap/font_cn_16.h` | 16 × 16 px 点阵 | 659 常用简体中文（天气/日期/UI/350+城市/报错提示） | 22.4 KB |

- 字体渲染采用 **WenQuanYi Zen Hei Sharp**（内置 12px/16px 手工点阵字形）、手工优化的 `W` / `°` 像素字形与 **Liberation Sans Bold**（超大温度数字），无抗锯齿灰阶模糊，在 1-bit 墨水屏上保持极致锐利。
- 中文字库按 Unicode 码点升序排列，固件侧使用 `O(log N)` 二分查找，全套 5 个字库总计仅 **44.2 KB PROGMEM**（45,256 B）。

## 增补自定义城市或汉字

如果您的城市名包含内置字库之外的生僻字，可直接运行生成器自动扩充并同步到固件：

```bash
python3 fonts/generator/generate_fonts.py --extra-chars "歙县婺源邛崃"
```

生成结果会自动更新 `fonts/bitmap/*.h`、`fonts/bitmap/font_manifest.json`、`fonts/preview/fonts_preview.png`，并自动同步至 `firmware/include/assets/`。

![字体预览](preview/fonts_preview.png)
