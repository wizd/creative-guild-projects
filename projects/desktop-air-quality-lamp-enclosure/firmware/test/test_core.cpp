#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "aqi_calculator.h"
#include "history_buffer.h"
#include "led_mapper.h"
#include "pms5003_parser.h"

using namespace airlight;

namespace {

int g_tests_passed = 0;

void buildValidPmsFrame(
    uint8_t out[32],
    uint16_t pm1_cf1,
    uint16_t pm25_cf1,
    uint16_t pm10_cf1,
    uint16_t pm1_atm,
    uint16_t pm25_atm,
    uint16_t pm10_atm) {
  memset(out, 0, 32);
  out[0] = 0x42;
  out[1] = 0x4D;
  out[2] = 0x00;
  out[3] = 0x1C;  // length = 28

  auto put16 = [&](size_t off, uint16_t v) {
    out[off] = static_cast<uint8_t>((v >> 8) & 0xFF);
    out[off + 1] = static_cast<uint8_t>(v & 0xFF);
  };

  put16(4, pm1_cf1);
  put16(6, pm25_cf1);
  put16(8, pm10_cf1);
  put16(10, pm1_atm);
  put16(12, pm25_atm);
  put16(14, pm10_atm);
  put16(16, 1200);
  put16(18, 340);
  put16(20, 88);
  put16(22, 12);
  put16(24, 3);
  put16(26, 1);

  uint16_t sum = 0;
  for (size_t i = 0; i < 30; ++i) {
    sum = static_cast<uint16_t>(sum + out[i]);
  }
  put16(30, sum);
}

void testPms5003ParserValidAndNoisy() {
  Pms5003Parser parser;
  PmsReading reading;
  uint8_t frame[32];
  buildValidPmsFrame(frame, 10, 22, 35, 9, 18, 29);

  // Feed random leading noise including duplicate 0x42 before valid header.
  const uint8_t noise[] = {0x00, 0xFF, 0x42, 0x42};
  for (uint8_t b : noise) {
    assert(!parser.feed(b, reading));
  }
  // Feed rest of frame starting from 0x4D (since last noise byte was 0x42).
  bool got = false;
  for (size_t i = 1; i < 32; ++i) {
    got = parser.feed(frame[i], reading);
    if (i < 31) assert(!got);
  }
  assert(got);
  assert(reading.pm1_0_atm == 9);
  assert(reading.pm2_5_atm == 18);
  assert(reading.pm10_atm == 29);
  assert(reading.particles_03 == 1200);
  assert(parser.validFrames() == 1);
  assert(parser.errorFrames() == 0);

  // Corrupt checksum byte and ensure rejection.
  frame[31] ^= 0x01;
  for (size_t i = 0; i < 32; ++i) {
    assert(!parser.feed(frame[i], reading));
  }
  assert(parser.validFrames() == 1);
  assert(parser.errorFrames() == 1);

  // Bad payload length should also count as error and recover on next good frame.
  uint8_t bad_len[4] = {0x42, 0x4D, 0x00, 0x10};
  for (uint8_t b : bad_len) {
    assert(!parser.feed(b, reading));
  }
  assert(parser.errorFrames() == 2);

  buildValidPmsFrame(frame, 55, 112, 160, 48, 95, 140);
  got = false;
  for (size_t i = 0; i < 32; ++i) {
    got = parser.feed(frame[i], reading);
  }
  assert(got);
  assert(reading.pm2_5_atm == 95);
  assert(reading.pm10_atm == 140);
  assert(parser.validFrames() == 2);

  // Check Plantower command checksums.
  uint8_t cmd[7];
  Pms5003Parser::buildActiveModeCmd(cmd);
  assert(cmd[0] == 0x42 && cmd[1] == 0x4D && cmd[2] == 0xE1 && cmd[4] == 0x01);
  uint16_t cmd_sum = static_cast<uint16_t>(cmd[0] + cmd[1] + cmd[2] + cmd[3] + cmd[4]);
  assert(((static_cast<uint16_t>(cmd[5]) << 8) | cmd[6]) == cmd_sum);

  ++g_tests_passed;
}

void testAqiChinaHj633() {
  // Exact boundary points in HJ 633-2012
  assert(calcIaqiPm25Cn(0.0f) == 0);
  assert(calcIaqiPm25Cn(35.0f) == 50);
  assert(calcIaqiPm25Cn(75.0f) == 100);
  assert(calcIaqiPm25Cn(115.0f) == 150);
  assert(calcIaqiPm25Cn(150.0f) == 200);
  assert(calcIaqiPm25Cn(250.0f) == 300);
  assert(calcIaqiPm25Cn(500.0f) == 500);
  assert(calcIaqiPm25Cn(800.0f) == 500);

  assert(calcIaqiPm10Cn(50.0f) == 50);
  assert(calcIaqiPm10Cn(150.0f) == 100);
  assert(calcIaqiPm10Cn(250.0f) == 150);
  assert(calcIaqiPm10Cn(350.0f) == 200);

  // Midpoint & primary pollutant selection
  AqiResult r1 = calculateAqi(20.0f, 30.0f, AqiStandard::CN_HJ633);
  assert(r1.aqi == 30);
  assert(r1.band == AqiBand::Good);
  assert(r1.primary == PrimaryPollutant::None);

  AqiResult r2 = calculateAqi(55.0f, 60.0f, AqiStandard::CN_HJ633);
  assert(r2.aqi == 75);
  assert(r2.band == AqiBand::Moderate);
  assert(r2.primary == PrimaryPollutant::PM25);

  AqiResult r3 = calculateAqi(40.0f, 200.0f, AqiStandard::CN_HJ633);
  assert(r3.aqi == 125);
  assert(r3.band == AqiBand::Light);
  assert(r3.primary == PrimaryPollutant::PM10);

  AqiResult r4 = calculateAqi(135.0f, 150.0f, AqiStandard::CN_HJ633);
  assert(r4.band == AqiBand::Medium);

  AqiResult r5 = calculateAqi(210.0f, 240.0f, AqiStandard::CN_HJ633);
  assert(r5.aqi > 200);
  assert(r5.band == AqiBand::Heavy);

  ++g_tests_passed;
}

void testAqiUsEpa2024() {
  // US EPA 2024 revised PM2.5 breakpoints
  assert(calcIaqiPm25Us(0.0f) == 0);
  assert(calcIaqiPm25Us(9.0f) == 50);
  assert(calcIaqiPm25Us(9.1f) == 51);
  assert(calcIaqiPm25Us(35.4f) == 100);
  assert(calcIaqiPm25Us(35.5f) == 101);
  assert(calcIaqiPm25Us(55.4f) == 150);
  assert(calcIaqiPm25Us(125.4f) == 200);
  assert(calcIaqiPm25Us(225.4f) == 300);
  assert(calcIaqiPm25Us(325.4f) == 500);
  assert(calcIaqiPm25Us(500.0f) == 500);

  // PM2.5=25 ug/m3 is Good in CN (36), Moderate in US EPA (~81)
  AqiResult cn = calculateAqi(25.0f, 30.0f, AqiStandard::CN_HJ633);
  AqiResult us = calculateAqi(25.0f, 30.0f, AqiStandard::US_EPA);
  assert(cn.band == AqiBand::Good);
  assert(us.band == AqiBand::Moderate);
  assert(us.aqi >= 78 && us.aqi <= 84);

  ++g_tests_passed;
}

void testLedMapperEffectsAndPowerCap() {
  // 1. Good (0-50): green breathing (varies across 4s cycle)
  LedFrame good_low = renderLedFrame(LedSystemState::NormalAqi, AqiBand::Good, 0, 128);
  LedFrame good_high = renderLedFrame(LedSystemState::NormalAqi, AqiBand::Good, 2000, 128);
  assert(strcmp(good_low.effect, "breathing") == 0);
  assert(good_high.pixels[0].g > good_low.pixels[0].g);
  assert(good_high.pixels[0].r == 0);

  // 2. Moderate (51-100): yellow solid (time invariant)
  LedFrame mod_a = renderLedFrame(LedSystemState::NormalAqi, AqiBand::Moderate, 100, 128);
  LedFrame mod_b = renderLedFrame(LedSystemState::NormalAqi, AqiBand::Moderate, 2500, 128);
  assert(strcmp(mod_a.effect, "solid") == 0);
  assert(mod_a.pixels[0].r == mod_b.pixels[0].r);
  assert(mod_a.pixels[0].g == mod_b.pixels[0].g);
  assert(mod_a.pixels[0].b == 0);
  assert(mod_a.pixels[0].r > 0 && mod_a.pixels[0].g > 0);

  // 3. Light (101-150): orange solid
  LedFrame light = renderLedFrame(LedSystemState::NormalAqi, AqiBand::Light, 500, 128);
  assert(strcmp(light.effect, "solid") == 0);
  assert(light.pixels[0].r > light.pixels[0].g && light.pixels[0].g > 0 && light.pixels[0].b == 0);

  // 4. Medium (151-200): red solid
  LedFrame med = renderLedFrame(LedSystemState::NormalAqi, AqiBand::Medium, 500, 128);
  assert(strcmp(med.effect, "solid") == 0);
  assert(med.pixels[0].r > med.pixels[0].g * 5);

  // 5. Heavy (>200): purple blinking (high at 250ms, dim at 750ms)
  LedFrame heavy_on = renderLedFrame(LedSystemState::NormalAqi, AqiBand::Heavy, 250, 140);
  LedFrame heavy_off = renderLedFrame(LedSystemState::NormalAqi, AqiBand::Heavy, 750, 140);
  assert(strcmp(heavy_on.effect, "blinking") == 0);
  assert(heavy_on.pixels[0].b > heavy_off.pixels[0].b * 4);
  assert(heavy_on.pixels[0].r > 0 && heavy_on.pixels[0].g == 0);

  // 6. Power budget limiter protects USB-C 5V rail even at max brightness 255
  LedFrame capped = renderLedFrame(LedSystemState::NormalAqi, AqiBand::Moderate, 0, 255, 250);
  assert(capped.est_current_ma <= 250);

  // 7. Off state turns all LEDs off
  LedFrame off = renderLedFrame(LedSystemState::Off, AqiBand::Heavy, 250, 255);
  assert(off.pixels[0].r == 0 && off.pixels[0].g == 0 && off.pixels[0].b == 0);

  ++g_tests_passed;
}

void testHistoryBufferRolloverAndRebase() {
  HistoryBuffer hist(300);  // 5-minute buckets

  // Add 3 samples in first bucket (uptime t = 10, 15, 20)
  hist.addSample(10, 8, 12, 20);
  hist.addSample(15, 10, 18, 24);
  hist.addSample(20, 12, 24, 28);
  assert(hist.committedCount() == 0);
  assert(hist.hasActive());
  HistoryBucket act = hist.activeBucket();
  assert(act.pm1_0 == 10 && act.pm2_5 == 18 && act.pm10 == 24);
  assert(act.samples == 3);

  // Advance past bucket boundary (t = 315)
  hist.addSample(315, 20, 40, 60);
  assert(hist.committedCount() == 1);
  assert(hist.committedAt(0).timestamp_s == 10);
  assert(hist.committedAt(0).pm2_5 == 18);

  // Rebase timestamps when NTP arrives at uptime=320s -> epoch=1767148800
  hist.rebaseTimestamps(320, 1767148800U);
  assert(hist.committedAt(0).timestamp_s == 1767148800U - 310U);
  assert(hist.activeBucket().timestamp_s == 1767148800U - 5U);

  // Push >288 buckets to test ring buffer rollover (300 buckets total)
  hist.clear();
  for (uint32_t i = 0; i < 305; ++i) {
    hist.addSample(1767000000U + i * 300U, 5, static_cast<uint16_t>(10 + (i % 100)), 30);
  }
  // 304 committed -> capped at 288; 1 active
  assert(hist.committedCount() == HistoryBuffer::kCapacity);
  assert(hist.hasActive());

  // Query last 1 hour (3600s -> ~13 points including active)
  HistoryBucket out[300];
  size_t n1h = hist.queryRange(3600, out, 300);
  assert(n1h >= 12 && n1h <= 14);
  // Ensure strictly chronological
  for (size_t i = 1; i < n1h; ++i) {
    assert(out[i].timestamp_s > out[i - 1].timestamp_s);
  }

  // Query full 24h (86400s)
  size_t n24h = hist.queryRange(86400, out, 300);
  assert(n24h >= 288 && n24h <= 289);

  ++g_tests_passed;
}

}  // namespace

int main() {
  testPms5003ParserValidAndNoisy();
  testAqiChinaHj633();
  testAqiUsEpa2024();
  testLedMapperEffectsAndPowerCap();
  testHistoryBufferRolloverAndRebase();
  printf("ALL %d CORE TEST SUITES PASSED!\n", g_tests_passed);
  return 0;
}
