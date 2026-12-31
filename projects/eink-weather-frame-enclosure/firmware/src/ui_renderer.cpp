#include "ui_renderer.h"
#include "board_config.h"
#include "weather_parser.h"
#include <cstdio>
#include <cstring>

namespace ui {

namespace {

const TriColorIcon& selectBatteryIcon(const BatteryStatus& batt) {
  if (batt.charging) return ICON_BATT_CHARGING;
  if (batt.isLow) return ICON_BATT_LOW;
  if (batt.percent >= 80) return ICON_BATT_100;
  if (batt.percent >= 55) return ICON_BATT_75;
  if (batt.percent >= 30) return ICON_BATT_50;
  return ICON_BATT_25;
}

void drawStatusBarBattery(Canvas296x128& cv, const BatteryStatus& batt, bool isOffline, int16_t& leftBoundX) {
  int16_t rx = 292;
  if (batt.present) {
    const TriColorIcon& bIcon = selectBatteryIcon(batt);
    rx -= bIcon.width; // 268
    cv.drawIcon(rx, 4, bIcon);

    char pctBuf[8];
    std::snprintf(pctBuf, sizeof(pctBuf), "%u%%", static_cast<unsigned>(batt.percent));
    rx -= 3;
    InkColor pctCol = batt.isLow ? INK_RED : INK_BLACK;
    cv.drawTextRight(rx, 4, pctBuf, 12, pctCol);
    rx -= cv.measureText(pctBuf, 12) + 4;
  }

  if (isOffline) {
    rx -= ICON_OFFLINE_SM.width;
    cv.drawIcon(rx, 4, ICON_OFFLINE_SM);
    rx -= 4;
  }

  leftBoundX = rx;
}

} // namespace

void renderWeatherScreen(
    Canvas296x128& cv,
    const WeatherData& data,
    const BatteryStatus& batt,
    bool isChinese) {
  cv.clear(INK_WHITE);

  // =========================================================================
  // 1. Top Status Bar (Y: 0..21) — City | Update Time | Offline | Battery
  // =========================================================================
  int16_t rightLimitX = 292;
  drawStatusBarBattery(cv, batt, data.isOfflineCache, rightLimitX);

  // City name (16px bold pixel)
  const char* city = data.city[0] ? data.city : (isChinese ? "晨光" : "Daybreak");
  int16_t afterCityX = cv.drawText(5, 2, city, 16, INK_BLACK, 84);

  // Update timestamp right after city (12px compact)
  if (data.updateTime[0]) {
    int16_t timeX = afterCityX + 7;
    int16_t availW = rightLimitX - timeX - 2;
    if (availW >= 36) {
      // Subtle vertical tick between city and time
      cv.drawVLine(afterCityX + 3, 5, 10, INK_BLACK);
      cv.drawText(timeX, 4, data.updateTime, 12, INK_BLACK, availW);
    }
  }

  // Clean horizontal divider (signature Daybreak-296 header bar)
  cv.drawHLine(4, 21, 288, INK_BLACK);

  // =========================================================================
  // 2. Left Hero Column (X: 0..167, Y: 23..127) — Temp, 48x48 Icon, Details
  // =========================================================================
  char tempBuf[12];
  std::snprintf(tempBuf, sizeof(tempBuf), "%d°", static_cast<int>(data.tempNow));

  // Extreme temperature warning accent: >=35°C or <=0°C highlights digits in red;
  // normal range uses classic deep black digits + warm red degree ring.
  const bool extremeTemp = (data.tempNow >= 35 || data.tempNow <= 0);
  InkColor numCol = extremeTemp ? INK_RED : INK_BLACK;
  InkColor degCol = INK_RED;

  int16_t tempW = cv.measureLargeTemp(tempBuf);
  int16_t tempX = (tempW > 96) ? 4 : 7;
  cv.drawLargeTemp(tempX, 27, tempBuf, numCol, degCol);

  // Main 48x48 tri-color weather icon placed cleanly on right half of hero zone
  uint8_t condIdx = (data.condition < WX_COUNT) ? static_cast<uint8_t>(data.condition) : static_cast<uint8_t>(WX_UNKNOWN);
  int16_t iconX = 113;
  if (tempX + tempW + 4 > iconX) {
    iconX = tempX + tempW + 3;
    if (iconX > 118) iconX = 118;
  }
  cv.drawIcon(iconX, 26, WEATHER_ICONS_48[condIdx]);

  // Current weather condition text (16px)
  const char* desc = data.currentDesc[0] ? data.currentDesc : conditionDefaultLabel(data.condition, isChinese);
  cv.drawText(7, 81, desc, 16, INK_BLACK, 156);

  // Bottom details line (Y: 105, 12px): Low-battery banner OR Today range + Humidity + Wind
  if (batt.present && batt.isLow) {
    // Eye-catching red pill warning when battery <= 20%
    cv.fillRect(6, 102, 156, 19, INK_RED);
    const char* warnText = isChinese ? "电量过低 请及时充电" : "LOW BATTERY - CHARGE";
    cv.drawTextCentered(84, 106, warnText, 12, INK_WHITE);
  } else {
    char detailBuf[48];
    if (isChinese) {
      std::snprintf(detailBuf, sizeof(detailBuf), "%d~%d° 湿%u%% 风%u级",
                    static_cast<int>(data.todayMin),
                    static_cast<int>(data.todayMax),
                    static_cast<unsigned>(data.humidity),
                    static_cast<unsigned>(data.windScale));
    } else {
      std::snprintf(detailBuf, sizeof(detailBuf), "%d-%d° H:%u%% W:%u",
                    static_cast<int>(data.todayMin),
                    static_cast<int>(data.todayMax),
                    static_cast<unsigned>(data.humidity),
                    static_cast<unsigned>(data.windScale));
    }
    cv.drawText(7, 106, detailBuf, 12, INK_BLACK, 158);
  }

  // Subtle vertical dashed divider separating Hero and 3-Day Forecast
  cv.drawDashedVLine(169, 27, 95, 2, 2, INK_BLACK);

  // =========================================================================
  // 3. Right Column (X: 173..292, Y: 24..125) — 3-Day Forecast
  // =========================================================================
  uint8_t rows = (data.forecastCount <= 3) ? data.forecastCount : 3;
  for (uint8_t i = 0; i < rows; ++i) {
    const ForecastDay& fd = data.forecast[i];
    const int16_t rowY = 24 + static_cast<int16_t>(i) * 34;

    if (i > 0) {
      cv.drawDashedHLine(174, rowY - 1, 118, 1, 3, INK_BLACK);
    }

    // Col 1: Day label ("明天" / "Fri")
    cv.drawText(174, rowY + 10, fd.label, 12, INK_BLACK, 26);

    // Col 2: 20x20 Tri-color icon
    uint8_t fIdx = (fd.condition < WX_COUNT) ? static_cast<uint8_t>(fd.condition) : static_cast<uint8_t>(WX_UNKNOWN);
    cv.drawIcon(202, rowY + 6, WEATHER_ICONS_20[fIdx]);

    // Col 3: High/Low temp (top) + short condition text (bottom)
    char hiBuf[10], loBuf[10];
    std::snprintf(loBuf, sizeof(loBuf), "%d/", static_cast<int>(fd.tempMin));
    std::snprintf(hiBuf, sizeof(hiBuf), "%d°", static_cast<int>(fd.tempMax));

    int16_t loW = cv.measureText(loBuf, 12);
    int16_t hiW = cv.measureText(hiBuf, 12);
    int16_t startX = 292 - (loW + hiW);
    if (startX < 225) startX = 225;

    int16_t nextX = cv.drawText(startX, rowY + 3, loBuf, 12, INK_BLACK);
    // Highlight forecast high temp in red for crisp high/low separation
    cv.drawText(nextX, rowY + 3, hiBuf, 12, INK_RED);

    // Short weather condition below temperature (right-aligned)
    const char* fDesc = fd.desc[0] ? fd.desc : conditionDefaultLabel(fd.condition, isChinese);
    int16_t descW = cv.measureText(fDesc, 12);
    int16_t descX = 292 - descW;
    if (descX < 226) descX = 226;
    cv.drawText(descX, rowY + 18, fDesc, 12, INK_BLACK, 293 - descX);
  }
}

void renderLowBatteryScreen(
    Canvas296x128& cv,
    const BatteryStatus& batt,
    bool isChinese) {
  cv.clear(INK_WHITE);

  // Subtle red warning frame
  cv.drawRect(3, 3, EPD_WIDTH - 6, EPD_HEIGHT - 6, INK_RED);
  cv.drawRect(5, 5, EPD_WIDTH - 10, EPD_HEIGHT - 10, INK_BLACK);

  // Large centered red low-battery icon
  cv.drawIcon((EPD_WIDTH - ICON_BATT_CRITICAL_LG.width) / 2, 18, ICON_BATT_CRITICAL_LG);

  if (isChinese) {
    cv.drawTextCentered(EPD_WIDTH / 2, 54, "电量过低，请插入 USB-C 充电", 16, INK_RED);
    char sub[96];
    std::snprintf(sub, sizeof(sub), "当前电压 %.2fV (%u%%) · 已进入保护休眠",
                  batt.milliVolts / 1000.0f, static_cast<unsigned>(batt.percent));
    cv.drawTextCentered(EPD_WIDTH / 2, 82, sub, 12, INK_BLACK);
    cv.drawTextCentered(EPD_WIDTH / 2, 102, "充满后按右侧复位键立即唤醒刷新", 12, INK_BLACK);
  } else {
    cv.drawTextCentered(EPD_WIDTH / 2, 54, "BATTERY CRITICAL - PLUG USB-C", 16, INK_RED);
    char sub[96];
    std::snprintf(sub, sizeof(sub), "Voltage %.2fV (%u%%) - Deep Sleep Protection",
                  batt.milliVolts / 1000.0f, static_cast<unsigned>(batt.percent));
    cv.drawTextCentered(EPD_WIDTH / 2, 82, sub, 12, INK_BLACK);
    cv.drawTextCentered(EPD_WIDTH / 2, 102, "Press side Reset button after charging", 12, INK_BLACK);
  }
}

void renderPortalScreen(
    Canvas296x128& cv,
    const char* apSsid,
    const char* apIp,
    bool isChinese) {
  cv.clear(INK_WHITE);

  // Header bar
  cv.fillRect(0, 0, EPD_WIDTH, 22, INK_BLACK);
  if (isChinese) {
    cv.drawText(8, 3, "晨光 296 · WiFi 配网模式", 16, INK_WHITE);
  } else {
    cv.drawText(8, 3, "Daybreak-296 · WiFi Setup", 16, INK_WHITE);
  }
  cv.drawTextRight(290, 5, "v" DAYBREAK_FW_VERSION, 12, INK_WHITE);

  // Left WiFi icon panel
  cv.drawIcon(16, 40, ICON_WIFI_AP_LG);
  cv.drawTextCentered(34, 84, "AP", 16, INK_RED);
  cv.drawDashedVLine(68, 28, 92, 2, 2, INK_BLACK);

  // Right step-by-step instructions
  const char* ssid = (apSsid && apSsid[0]) ? apSsid : "Daybreak-296-AP";
  const char* ip   = (apIp && apIp[0]) ? apIp : "192.168.4.1";

  char urlBuf[40];
  std::snprintf(urlBuf, sizeof(urlBuf), "http://%s", ip);

  if (isChinese) {
    cv.drawText(78, 30, "1. 手机连接 WiFi 热点:", 12, INK_BLACK);
    cv.drawText(90, 45, ssid, 16, INK_RED, 200);

    cv.drawText(78, 68, "2. 自动弹出配网页，或打开:", 12, INK_BLACK);
    cv.drawText(90, 83, urlBuf, 16, INK_BLACK, 200);

    cv.drawText(78, 108, "3. 填完 WiFi 与天气 Key 保存重启", 12, INK_BLACK);
  } else {
    cv.drawText(78, 30, "1. Connect phone to WiFi AP:", 12, INK_BLACK);
    cv.drawText(90, 45, ssid, 16, INK_RED, 200);

    cv.drawText(78, 68, "2. Open captive portal or:", 12, INK_BLACK);
    cv.drawText(90, 83, urlBuf, 16, INK_BLACK, 200);

    cv.drawText(78, 108, "3. Save WiFi & Weather API Key", 12, INK_BLACK);
  }
}

void renderAlignmentScreen(Canvas296x128& cv) {
  cv.clear(INK_WHITE);

  // Outer 1px bright RED border at exact active-area edges (0,0)-(295,127)
  // Matches Phase 1 README step 2: "点亮四边测试图案"
  cv.drawRect(0, 0, EPD_WIDTH, EPD_HEIGHT, INK_RED);
  cv.drawRect(2, 2, EPD_WIDTH - 4, EPD_HEIGHT - 4, INK_BLACK);

  // Corner registration ticks (12px)
  cv.fillRect(0, 0, 8, 8, INK_RED);
  cv.fillRect(EPD_WIDTH - 8, 0, 8, 8, INK_RED);
  cv.fillRect(0, EPD_HEIGHT - 8, 8, 8, INK_RED);
  cv.fillRect(EPD_WIDTH - 8, EPD_HEIGHT - 8, 8, 8, INK_RED);

  // Center crosshair
  const int16_t cx = EPD_WIDTH / 2;
  const int16_t cy = EPD_HEIGHT / 2;
  cv.drawDashedHLine(16, cy, EPD_WIDTH - 32, 4, 4, INK_BLACK);
  cv.drawDashedVLine(cx, 12, EPD_HEIGHT - 24, 4, 4, INK_BLACK);
  cv.drawRect(cx - 10, cy - 10, 20, 20, INK_RED);

  // Clear central white box for crisp alignment label
  cv.fillRect(44, 34, 208, 60, INK_WHITE);
  cv.drawRect(44, 34, 208, 60, INK_BLACK);

  cv.drawTextCentered(cx, 40, "晨光 296 · 装机对位测试", 16, INK_BLACK);
  cv.drawTextCentered(cx, 62, "296 x 128 px  B/W/R", 12, INK_RED);
  cv.drawTextCentered(cx, 78, "<-- FPC 左排线方向", 12, INK_BLACK);
}

void renderErrorScreen(
    Canvas296x128& cv,
    const char* reasonZh,
    const char* reasonEn,
    uint16_t retryMinutes,
    const BatteryStatus& batt,
    bool isChinese) {
  cv.clear(INK_WHITE);

  int16_t rightLimitX = 292;
  drawStatusBarBattery(cv, batt, true, rightLimitX);
  cv.drawText(6, 2, isChinese ? "晨光 296 · 连接异常" : "Daybreak-296 · Error", 16, INK_RED);
  cv.drawHLine(4, 21, 288, INK_BLACK);

  const char* reason = isChinese
      ? ((reasonZh && reasonZh[0]) ? reasonZh : "网络或天气 API 请求失败")
      : ((reasonEn && reasonEn[0]) ? reasonEn : "WiFi or Weather API failed");

  cv.drawTextCentered(EPD_WIDTH / 2, 44, reason, 16, INK_BLACK);

  char retryBuf[96];
  if (isChinese) {
    std::snprintf(retryBuf, sizeof(retryBuf), "将在 %u 分钟后自动重试刷新", static_cast<unsigned>(retryMinutes));
    cv.drawTextCentered(EPD_WIDTH / 2, 74, retryBuf, 12, INK_BLACK);
    cv.drawTextCentered(EPD_WIDTH / 2, 98, "如需重新配网：5秒内双击右侧复位键", 12, INK_RED);
  } else {
    std::snprintf(retryBuf, sizeof(retryBuf), "Auto retry in %u minutes", static_cast<unsigned>(retryMinutes));
    cv.drawTextCentered(EPD_WIDTH / 2, 74, retryBuf, 12, INK_BLACK);
    cv.drawTextCentered(EPD_WIDTH / 2, 98, "Double-press Reset within 5s for WiFi AP", 12, INK_RED);
  }
}

} // namespace ui
