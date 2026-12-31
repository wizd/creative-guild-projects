#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
#include <zlib.h>

#include "battery.h"
#include "board_config.h"
#include "canvas.h"
#include "config_store.h"
#include "gzip_util.h"
#include "ui_renderer.h"
#include "weather_parser.h"

namespace {

int gTestsPassed = 0;

#define CHECK(cond, msg)                                                     \
  do {                                                                       \
    if (!(cond)) {                                                           \
      std::cerr << "[FAIL] " << (msg) << " (" << __FILE__ << ":" << __LINE__ \
                << ")\n";                                                    \
      std::exit(1);                                                          \
    }                                                                        \
    ++gTestsPassed;                                                          \
  } while (0)

std::vector<uint8_t> gzipCompressForTest(const std::string& input) {
  z_stream zs{};
  // windowBits = 15 + 16 produces a genuine RFC 1952 GZIP stream
  int rc = deflateInit2(&zs, Z_DEFAULT_COMPRESSION, Z_DEFLATED, 15 + 16, 8, Z_DEFAULT_STRATEGY);
  CHECK(rc == Z_OK, "deflateInit2 gzip");

  std::vector<uint8_t> out(deflateBound(&zs, input.size()) + 32);
  zs.next_in = reinterpret_cast<Bytef*>(const_cast<char*>(input.data()));
  zs.avail_in = static_cast<uInt>(input.size());
  zs.next_out = out.data();
  zs.avail_out = static_cast<uInt>(out.size());

  rc = deflate(&zs, Z_FINISH);
  CHECK(rc == Z_STREAM_END, "deflate finish");
  out.resize(zs.total_out);
  deflateEnd(&zs);
  return out;
}

void saveCanvasAsPPM(const Canvas296x128& cv, const std::string& path) {
  std::ofstream ofs(path, std::ios::binary);
  CHECK(ofs.good(), "open PPM output");
  ofs << "P6\n" << Canvas296x128::WIDTH << " " << Canvas296x128::HEIGHT << "\n255\n";
  for (int16_t y = 0; y < Canvas296x128::HEIGHT; ++y) {
    for (int16_t x = 0; x < Canvas296x128::WIDTH; ++x) {
      InkColor c = cv.getPixel(x, y);
      uint8_t rgb[3];
      if (c == INK_BLACK) {
        rgb[0] = 22; rgb[1] = 22; rgb[2] = 24;
      } else if (c == INK_RED) {
        rgb[0] = 202; rgb[1] = 36; rgb[2] = 32;
      } else {
        // Subtle warm paper-white e-ink tone
        rgb[0] = 246; rgb[1] = 244; rgb[2] = 238;
      }
      ofs.write(reinterpret_cast<const char*>(rgb), 3);
    }
  }
}

void testBatteryCurve() {
  BatteryStatus full = batteryEvaluate(4200, false);
  CHECK(full.present && full.percent == 100 && !full.isLow && !full.isCritical, "4.20V full");

  BatteryStatus mid = batteryEvaluate(3870, false);
  CHECK(mid.present && mid.percent == 58 && !mid.isLow && !mid.isCritical, "3.87V mid");

  BatteryStatus low = batteryEvaluate(3610, false);
  CHECK(low.present && low.percent == 15 && low.isLow && !low.isCritical, "3.61V low warning");

  BatteryStatus crit = batteryEvaluate(3350, false);
  CHECK(crit.present && crit.percent == 2 && crit.isLow && crit.isCritical, "3.35V critical");

  BatteryStatus chrg = batteryEvaluate(3500, true);
  CHECK(chrg.present && chrg.charging && !chrg.isLow && !chrg.isCritical, "charging suppresses low warning");

  BatteryStatus unwired = batteryEvaluate(120, false);
  CHECK(!unwired.present && !unwired.isLow && !unwired.isCritical, "unwired divider safe fallback");
}

void testGzipDecompression() {
  const std::string qweatherSample =
      R"({"code":"200","updateTime":"2026-12-31T08:30+08:00","now":{"obsTime":"2026-12-31T08:30+08:00","temp":"23","feelsLike":"24","icon":"101","text":"多云","windScale":"3","humidity":"62"}})";

  // 1. Plaintext passthrough
  std::string out;
  CHECK(!isGzipData(reinterpret_cast<const uint8_t*>(qweatherSample.data()), qweatherSample.size()), "plain not gzip");
  CHECK(decompressIfGzip(reinterpret_cast<const uint8_t*>(qweatherSample.data()), qweatherSample.size(), out), "plain passthrough");
  CHECK(out == qweatherSample, "plain content exact match");

  // 2. Real RFC 1952 GZIP stream with UTF-8 Chinese payload
  std::vector<uint8_t> gz = gzipCompressForTest(qweatherSample);
  CHECK(isGzipData(gz.data(), gz.size()), "detect gzip magic");
  std::string inflated;
  CHECK(decompressIfGzip(gz.data(), gz.size(), inflated), "inflate real gzip");
  CHECK(inflated == qweatherSample, "inflated UTF-8 JSON exact match");

  // 3. Zip-bomb size limit rejection
  std::string smallReject;
  CHECK(!decompressIfGzip(gz.data(), gz.size(), smallReject, 32), "reject output exceeding maxOutBytes");

  // 4. Truncated/corrupt gzip rejection
  gz.resize(12);
  CHECK(!decompressIfGzip(gz.data(), gz.size(), inflated), "reject truncated gzip");
}

void testQWeatherParsing() {
  const char* nowJson =
      R"({"code":"200","updateTime":"2026-12-31T08:30+08:00","now":{"obsTime":"2026-12-31T08:30+08:00","temp":"23","feelsLike":"24","icon":"101","text":"多云","windScale":"3","humidity":"62"}})";
  const char* d3Json =
      R"({"code":"200","daily":[
        {"fxDate":"2026-12-31","tempMax":"25","tempMin":"16","iconDay":"101","textDay":"多云"},
        {"fxDate":"2027-01-01","tempMax":"22","tempMin":"14","iconDay":"100","textDay":"晴"},
        {"fxDate":"2027-01-02","tempMax":"19","tempMin":"12","iconDay":"305","textDay":"小雨"}
      ]})";

  WeatherData w{};
  std::strncpy(w.city, "上海", sizeof(w.city) - 1);
  CHECK(parseQWeatherNowJson(nowJson, std::strlen(nowJson), w, true), "QWeather now parse");
  CHECK(parseQWeather3dJson(d3Json, std::strlen(d3Json), w, true), "QWeather 3d parse");

  CHECK(w.valid && w.tempNow == 23 && w.humidity == 62 && w.windScale == 3, "QWeather now metrics");
  CHECK(w.condition == WX_PARTLY_CLOUDY, "QWeather 101 -> WX_PARTLY_CLOUDY");
  CHECK(w.currentHour == 8, "QWeather currentHour = 8");
  CHECK(std::strcmp(w.updateTime, "周四 12/31 08:30") == 0, "QWeather weekday 2026-12-31 = Thu");
  CHECK(w.todayMin == 16 && w.todayMax == 25, "QWeather today min/max");
  CHECK(w.forecastCount == 3, "QWeather 3d count");
  CHECK(w.forecast[1].condition == WX_SUNNY && w.forecast[1].tempMax == 22, "QWeather day+1 sunny");
  CHECK(w.forecast[2].condition == WX_LIGHT_RAIN && std::strcmp(w.forecast[2].label, "后天") == 0, "QWeather day+2 rain");
}

void testOpenWeatherParsing() {
  // 2026-12-31 08:30:00 UTC+9 (Tokyo) => 2026-12-30 23:30:00 UTC = 1798673400
  const char* curJson =
      R"({"name":"Tokyo","dt":1798673400,"timezone":32400,"main":{"temp":18.4,"feels_like":17.8,"temp_min":14.2,"temp_max":20.6,"humidity":71},"wind":{"speed":4.2},"weather":[{"id":500,"description":"Light Rain","icon":"10d"}]})";

  // 4 calendar days in forecast (today + next 3 full days)
  const char* fcJson =
      R"({"city":{"timezone":32400},"list":[
        {"dt":1798684200,"main":{"temp":19.0,"temp_min":15.0,"temp_max":20.0},"weather":[{"id":500,"description":"Rain"}]},
        {"dt":1798758000,"main":{"temp":11.0,"temp_min":9.0,"temp_max":12.0},"weather":[{"id":800,"description":"Clear"}]},
        {"dt":1798772400,"main":{"temp":17.0,"temp_min":16.0,"temp_max":18.2},"weather":[{"id":800,"description":"Clear"}]},
        {"dt":1798844400,"main":{"temp":10.0,"temp_min":8.4,"temp_max":11.0},"weather":[{"id":802,"description":"Cloudy"}]},
        {"dt":1798858800,"main":{"temp":15.6,"temp_min":14.0,"temp_max":16.1},"weather":[{"id":802,"description":"Cloudy"}]},
        {"dt":1798930800,"main":{"temp":7.0,"temp_min":6.2,"temp_max":8.0},"weather":[{"id":601,"description":"Snow"}]},
        {"dt":1798945200,"main":{"temp":10.5,"temp_min":9.0,"temp_max":11.3},"weather":[{"id":601,"description":"Snow"}]}
      ]})";

  WeatherData w{};
  CHECK(parseOpenWeatherCurrentJson(curJson, std::strlen(curJson), w, false, 9), "OWM current parse");
  CHECK(parseOpenWeatherForecastJson(fcJson, std::strlen(fcJson), w, false, 9), "OWM forecast parse");

  CHECK(w.valid && w.tempNow == 18 && w.humidity == 71 && w.windScale == 3, "OWM metrics");
  CHECK(w.condition == WX_LIGHT_RAIN, "OWM 500 -> WX_LIGHT_RAIN");
  CHECK(std::strcmp(w.city, "Tokyo") == 0, "OWM city name");
  CHECK(w.forecastCount == 3, "OWM aggregated 3 future days");
  CHECK(w.forecast[0].condition == WX_SUNNY && w.forecast[0].tempMin == 9 && w.forecast[0].tempMax == 18, "OWM day+1 Clear 9/18");
  CHECK(w.forecast[1].condition == WX_PARTLY_CLOUDY && w.forecast[1].tempMin == 8 && w.forecast[1].tempMax == 16, "OWM day+2 Cloudy 8/16");
  CHECK(w.forecast[2].condition == WX_SNOW && w.forecast[2].tempMin == 6 && w.forecast[2].tempMax == 11, "OWM day+3 Snow 6/11");
}

void testSleepScheduler() {
  AppConfig cfg{};
  configSetDefaults(cfg);
  BatteryStatus normalBatt = batteryEvaluate(4000, false);
  BatteryStatus lowBatt = batteryEvaluate(3600, false);
  BatteryStatus critBatt = batteryEvaluate(3350, false);

  CHECK(computeNextSleepSeconds(cfg, normalBatt, 10, 0) == 1800, "default 30min sleep");
  CHECK(computeNextSleepSeconds(cfg, normalBatt, 10, 1) == 600, "first error retries in 10min");
  CHECK(computeNextSleepSeconds(cfg, normalBatt, 10, 3) == 1800, "persistent error backs off to 30min");
  CHECK(computeNextSleepSeconds(cfg, lowBatt, 10, 0) == 3600, "low battery stretches to 60min");
  CHECK(computeNextSleepSeconds(cfg, critBatt, 10, 0) == 21600, "critical battery sleeps 6h");

  cfg.nightSleepEnabled = true;
  cfg.nightStartHour = 23;
  cfg.nightEndHour = 7;
  CHECK(computeNextSleepSeconds(cfg, normalBatt, 23, 0) == 8 * 3600, "night sleep 23:00 -> 07:00 = 8h");
  CHECK(computeNextSleepSeconds(cfg, normalBatt, 2, 0) == 5 * 3600, "night sleep 02:00 -> 07:00 = 5h");
  CHECK(computeNextSleepSeconds(cfg, normalBatt, 8, 0) == 1800, "daytime 08:00 normal 30min");
}

void testCanvasAndRenderScenarios(const std::string& outDir) {
  Canvas296x128 cv;

  // Out-of-bounds safety test
  cv.setPixel(-5, -5, INK_RED);
  cv.setPixel(400, 200, INK_BLACK);
  CHECK(cv.getPixel(-1, 0) == INK_WHITE && cv.getPixel(296, 128) == INK_WHITE, "canvas bounds safe");
  CHECK(cv.measureText("上海 12/31", 16) == 16 * 2 + 8 * 6, "UTF-8 mixed text width measurement");

  // Scenario 1: Primary Chinese Dashboard (Shanghai 23°, Partly Cloudy, 86% battery)
  WeatherData w1 = buildDemoWeatherData(true, "上海");
  BatteryStatus b1 = batteryEvaluate(4070, false); // ~86%
  ui::renderWeatherScreen(cv, w1, b1, true);
  saveCanvasAsPPM(cv, outDir + "/01_weather_zh_shanghai.ppm");

  // Scenario 2: Low Battery Warning + Sub-zero Winter Weather (Beijing -6°, Snow, 14% RED battery)
  WeatherData w2 = buildDemoWeatherData(true, "北京");
  w2.tempNow = -6;
  w2.todayMin = -11;
  w2.todayMax = -2;
  w2.humidity = 38;
  w2.windScale = 4;
  w2.condition = WX_SNOW;
  std::strncpy(w2.currentDesc, "小雪", sizeof(w2.currentDesc) - 1);
  w2.forecast[0].tempMin = -10; w2.forecast[0].tempMax = -1; w2.forecast[0].condition = WX_WIND;
  std::strncpy(w2.forecast[0].desc, "大风", sizeof(w2.forecast[0].desc) - 1);
  w2.forecast[1].tempMin = -8; w2.forecast[1].tempMax = 2; w2.forecast[1].condition = WX_SUNNY;
  std::strncpy(w2.forecast[1].desc, "晴", sizeof(w2.forecast[1].desc) - 1);
  w2.forecast[2].tempMin = -7; w2.forecast[2].tempMax = 3; w2.forecast[2].condition = WX_CLOUDY;
  std::strncpy(w2.forecast[2].desc, "阴", sizeof(w2.forecast[2].desc) - 1);
  BatteryStatus b2 = batteryEvaluate(3600, false); // ~14% -> low battery RED icon + banner
  ui::renderWeatherScreen(cv, w2, b2, true);
  saveCanvasAsPPM(cv, outDir + "/02_weather_zh_low_batt.ppm");

  // Scenario 3: English OpenWeatherMap Mode + Charging Icon (Tokyo 18°, Rain)
  WeatherData w3 = buildDemoWeatherData(false, "Tokyo");
  w3.tempNow = 18;
  w3.todayMin = 14;
  w3.todayMax = 21;
  w3.humidity = 78;
  w3.windScale = 2;
  w3.condition = WX_HEAVY_RAIN;
  std::strncpy(w3.currentDesc, "Heavy Rain", sizeof(w3.currentDesc) - 1);
  BatteryStatus b3 = batteryEvaluate(3920, true);
  ui::renderWeatherScreen(cv, w3, b3, false);
  saveCanvasAsPPM(cv, outDir + "/03_weather_en_owm.ppm");

  // Scenario 4: Offline Cached Weather + High Temp Red Alert (Hangzhou 36°)
  WeatherData w4 = buildDemoWeatherData(true, "杭州");
  w4.tempNow = 36;
  w4.todayMin = 26;
  w4.todayMax = 37;
  w4.condition = WX_SUNNY;
  std::strncpy(w4.currentDesc, "晴热", sizeof(w4.currentDesc) - 1);
  w4.isOfflineCache = true;
  BatteryStatus b4 = batteryEvaluate(3800, false);
  ui::renderWeatherScreen(cv, w4, b4, true);
  saveCanvasAsPPM(cv, outDir + "/04_weather_offline_cache.ppm");

  // Scenario 5: Critical Battery Protection Full-Screen Prompt
  BatteryStatus b5 = batteryEvaluate(3360, false);
  ui::renderLowBatteryScreen(cv, b5, true);
  saveCanvasAsPPM(cv, outDir + "/05_critical_low_battery.ppm");

  // Scenario 6: First-Time WiFi Captive Portal Instruction Screen
  ui::renderPortalScreen(cv, "Daybreak-296-A3F2", "192.168.4.1", true);
  saveCanvasAsPPM(cv, outDir + "/06_captive_portal_setup.ppm");

  // Scenario 7: Phase 1 Enclosure Assembly 4-Edge Alignment Pattern
  ui::renderAlignmentScreen(cv);
  saveCanvasAsPPM(cv, outDir + "/07_phase1_alignment.ppm");
}

} // namespace

int main(int argc, char** argv) {
  std::string outDir = (argc > 1) ? argv[1] : "/tmp/daybreak_sim";

  testBatteryCurve();
  testGzipDecompression();
  testQWeatherParsing();
  testOpenWeatherParsing();
  testSleepScheduler();
  testCanvasAndRenderScenarios(outDir);

  std::cout << "[PASS] All " << gTestsPassed << " native firmware assertions succeeded! Simulated 7 screens in " << outDir << "\n";
  return 0;
}
