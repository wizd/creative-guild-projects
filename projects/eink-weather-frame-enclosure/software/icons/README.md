# 三色天气与状态像素图标资产 (`icons/`)

本目录包含 **晨光 296 (Daybreak-296)** 2.9 寸 296×128 黑/白/红三色电子墨水屏专用的双平面 1-bit 像素图标、可编辑 PNG 源图与自动转换脚本。

## 图标清单

- **12 种天气图标 × 双尺寸**（主区 `48×48 px` + 未来 3 天预报 `20×20 px`）：
  `sunny`（晴）、`partly_cloudy`（多云）、`cloudy`（阴）、`light_rain`（小雨）、`heavy_rain`（大雨）、`thunderstorm`（雷阵雨）、`snow`（雪）、`sleet`（雨夹雪）、`fog`（雾霾）、`wind`（大风）、`night_clear`（晴夜）、`unknown`（未知）
- **电池与系统状态图标**：
  - `batt_100` / `batt_75` / `batt_50` / `batt_25`（`24×12 px`，黑色）
  - `batt_low`（`24×12 px`，醒目红色低电量警告）
  - `batt_charging`（`24×12 px`，红闪电充电指示）
  - `batt_critical_lg`（`48×26 px`，大号红色极低电保护告警）
  - `wifi_ap_lg`（`36×36 px`，AP 配网引导图标）
  - `offline_sm`（`12×12 px`，离线小标识）

## 数据格式与重新生成

每个图标存储为 `TriColorIcon { width, height, black[], red[] }` 双平面 1-bit PROGMEM 数组（行优先 MSB-first），全套 33 个图标仅占 **9.3 KB Flash**。

运行脚本即可重新生成所有 PNG 源图、C 头文件和总览图，并自动同步至 `firmware/include/assets/weather_icons.h`：

```bash
python3 icons/generator/generate_icons.py
```

![三色像素图标总览](preview/icons_sheet.png)
