#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>

#include "config_model.h"
#include "pump_controller.h"
#include "soil_sensor.h"
#include "telemetry_format.h"

using namespace sprout;

static int gPassed = 0;
static int gFailed = 0;

#define EXPECT_TRUE(cond)                                                              \
  do {                                                                                 \
    if (cond) {                                                                        \
      ++gPassed;                                                                       \
    } else {                                                                           \
      ++gFailed;                                                                       \
      std::fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);             \
    }                                                                                  \
  } while (0)

#define EXPECT_EQ(a, b)                                                                \
  do {                                                                                 \
    auto _va = (a);                                                                    \
    auto _vb = (b);                                                                    \
    if (_va == _vb) {                                                                  \
      ++gPassed;                                                                       \
    } else {                                                                           \
      ++gFailed;                                                                       \
      std::fprintf(stderr, "FAIL %s:%d: %s != %s\n", __FILE__, __LINE__, #a, #b);      \
    }                                                                                  \
  } while (0)

#define EXPECT_NEAR(a, b, eps)                                                         \
  do {                                                                                 \
    double _va = static_cast<double>(a);                                               \
    double _vb = static_cast<double>(b);                                               \
    if (std::fabs(_va - _vb) <= (eps)) {                                               \
      ++gPassed;                                                                       \
    } else {                                                                           \
      ++gFailed;                                                                       \
      std::fprintf(stderr, "FAIL %s:%d: %.3f != %.3f (eps=%.3f)\n", __FILE__, __LINE__, \
                   _va, _vb, static_cast<double>(eps));                                \
    }                                                                                  \
  } while (0)

void testConfigSanitization() {
  DeviceConfig cfg = makeDefaultConfig();
  EXPECT_EQ(cfg.sampleIntervalSec, 30);
  EXPECT_EQ(cfg.moistureThresholdPct, 35);
  EXPECT_EQ(cfg.pumpDurationSec, 8);
  EXPECT_EQ(cfg.maxContinuousRunSec, 60);
  EXPECT_TRUE(std::strcmp(cfg.mdnsHost, "plant") == 0);

  // Enforce hard 60s continuous runtime cap even if tampered.
  cfg.maxContinuousRunSec = 180;
  cfg.pumpDurationSec = 120;
  cfg.sampleIntervalSec = 1;
  cfg.adcDryMv = 1000;
  cfg.adcWetMv = 1500;
  copyStrSafe(cfg.mdnsHost, sizeof(cfg.mdnsHost), "My_Plant_#01!");
  sanitizeConfig(cfg);

  EXPECT_EQ(cfg.maxContinuousRunSec, 60);
  EXPECT_EQ(cfg.pumpDurationSec, 60);
  EXPECT_EQ(cfg.sampleIntervalSec, 5);
  EXPECT_EQ(cfg.adcDryMv, kDefaultAdcDryMv);
  EXPECT_EQ(cfg.adcWetMv, kDefaultAdcWetMv);
  EXPECT_TRUE(std::strcmp(cfg.mdnsHost, "my-plant-01") == 0);

  copyStrSafe(cfg.mdnsHost, sizeof(cfg.mdnsHost), "!!!");
  sanitizeConfig(cfg);
  EXPECT_TRUE(std::strcmp(cfg.mdnsHost, "plant") == 0);
}

void testSoilSensorAndFiltering() {
  // 16 samples with 4 extreme outliers (2 low, 2 high)
  const uint16_t samples[16] = {100, 120, 1750, 1760, 1770, 1780, 1780, 1790,
                                1790, 1800, 1800, 1810, 1820, 1830, 3290, 3300};
  const uint16_t meanMv = computeTrimmedMeanMv(samples, 16);
  EXPECT_TRUE(meanMv >= 1780 && meanMv <= 1800);

  // Linear calibration: dry=2450mV -> 0%, wet=1100mV -> 100%, midpoint 1775mV -> 50%
  SoilReading mid = evaluateSoilReading(1775, 2450, 1100);
  EXPECT_TRUE(!mid.sensorFault);
  EXPECT_NEAR(mid.moisturePct, 50.0, 0.2);

  SoilReading dry = evaluateSoilReading(2600, 2450, 1100);
  EXPECT_TRUE(!dry.sensorFault);
  EXPECT_NEAR(dry.moisturePct, 0.0, 0.01);

  SoilReading wet = evaluateSoilReading(900, 2450, 1100);
  EXPECT_TRUE(!wet.sensorFault);
  EXPECT_NEAR(wet.moisturePct, 100.0, 0.01);

  // Fault detection
  SoilReading shortGnd = evaluateSoilReading(50, 2450, 1100);
  EXPECT_TRUE(shortGnd.sensorFault);
  EXPECT_TRUE(std::strcmp(shortGnd.faultReason, "SHORT_TO_GND") == 0);

  SoilReading openCkt = evaluateSoilReading(3250, 2450, 1100);
  EXPECT_TRUE(openCkt.sensorFault);
  EXPECT_TRUE(std::strcmp(openCkt.faultReason, "OPEN_CIRCUIT") == 0);
}

void testAutoWateringAndCooldown() {
  DeviceConfig cfg = makeDefaultConfig();
  cfg.moistureThresholdPct = 35;
  cfg.pumpDurationSec = 10;
  cfg.cooldownSec = 300;
  PumpController pump(cfg);

  // Moist reading -> should not water
  SoilReading ok = evaluateSoilReading(1775, 2450, 1100);  // 50%
  EXPECT_TRUE(!pump.onSoilSample(ok, false, 1000, 1700000000));
  EXPECT_TRUE(!pump.tick(1000, 1700000000));

  // Sensor fault -> must NOT trigger watering
  SoilReading fault = evaluateSoilReading(3250, 2450, 1100);
  EXPECT_TRUE(!pump.onSoilSample(fault, false, 31000, 1700000030));
  EXPECT_TRUE(!pump.isPumpOn());

  // Dry reading (20%) -> triggers auto watering for 10s
  SoilReading dry = evaluateSoilReading(2180, 2450, 1100);  // 20%
  EXPECT_TRUE(pump.onSoilSample(dry, false, 61000, 1700000060));
  EXPECT_TRUE(pump.tick(61500, 1700000060));
  EXPECT_EQ(pump.status(65000).state, PumpState::kRunningAuto);
  EXPECT_EQ(pump.status(65000).remainingRunSec, 6u);

  // Stops cleanly at 71000ms and enters cooldown
  EXPECT_TRUE(!pump.tick(71000, 1700000070));
  EXPECT_EQ(pump.status(71000).state, PumpState::kCooldown);
  EXPECT_TRUE(pump.status(71000).hasEverWatered);
  EXPECT_EQ(pump.status(71000).totalWateringCount, 1u);

  // Still dry during cooldown (30s later) -> must NOT restart
  EXPECT_TRUE(!pump.onSoilSample(dry, false, 101000, 1700000100));
  EXPECT_TRUE(!pump.isPumpOn());

  // After cooldown (300s after 71000 = 371000) -> moist reading resets to IDLE
  EXPECT_TRUE(!pump.tick(372000, 1700000371));
  EXPECT_EQ(pump.status(372000).state, PumpState::kIdle);
}

void testHard60sDryRunProtection() {
  DeviceConfig cfg = makeDefaultConfig();
  PumpController pump(cfg);

  // Attempt manual run of 90s -> clamped to 60s, hits continuous 60s hard ceiling & locks out!
  EXPECT_TRUE(pump.startManual(90, 1000, 1700000000));
  EXPECT_TRUE(pump.tick(30000, 1700000029));
  EXPECT_TRUE(pump.tick(60999, 1700000059));
  EXPECT_TRUE(!pump.tick(61000, 1700000060));
  EXPECT_TRUE(pump.isLockedOut());
  EXPECT_EQ(pump.status(61000).lockoutReason, LockoutReason::kContinuousMax60s);

  // Cannot restart while locked out
  EXPECT_TRUE(!pump.startManual(5, 65000, 1700000064));

  // Reset lockout -> works again
  EXPECT_TRUE(pump.resetLockout(70000));
  EXPECT_TRUE(!pump.isLockedOut());

  // Back-to-back manual runs without >=5s rest cannot bypass 60s limit!
  EXPECT_TRUE(pump.startManual(35, 80000, 1700000079));
  EXPECT_TRUE(!pump.tick(115000, 1700000114));  // ran 35s, normal stop
  EXPECT_TRUE(!pump.isLockedOut());
  // Restart only 2s later (< 5s rest): remaining continuous budget is 25s
  EXPECT_TRUE(pump.startManual(35, 117000, 1700000116));
  EXPECT_TRUE(pump.tick(141999, 1700000140));
  EXPECT_TRUE(!pump.tick(142000, 1700000141));  // 35s + 25s = 60s continuous -> LOCKOUT!
  EXPECT_TRUE(pump.isLockedOut());
  EXPECT_EQ(pump.status(142000).lockoutReason, LockoutReason::kContinuousMax60s);
}

void testConsecutiveNoMoistureRiseAndFloatSwitch() {
  DeviceConfig cfg = makeDefaultConfig();
  cfg.moistureThresholdPct = 40;
  cfg.pumpDurationSec = 5;
  cfg.cooldownSec = 10;
  cfg.dryRunMaxCycles = 3;
  PumpController pump(cfg);

  SoilReading dry = evaluateSoilReading(2200, 2450, 1100);  // ~18.5%
  uint32_t t = 1000;
  for (int cycle = 0; cycle < 3; ++cycle) {
    EXPECT_TRUE(pump.onSoilSample(dry, false, t, 1700000000 + t / 1000));
    EXPECT_TRUE(!pump.tick(t + 5000, 1700000000 + (t + 5000) / 1000));
    t += 20000;  // past 10s cooldown
  }
  // 4th sample still shows zero moisture rise after 3 cycles -> dry-run lockout
  EXPECT_TRUE(!pump.onSoilSample(dry, false, t, 1700000000 + t / 1000));
  EXPECT_TRUE(pump.isLockedOut());
  EXPECT_EQ(pump.status(t).lockoutReason, LockoutReason::kNoMoistureRise);

  // Water level float switch immediate cutoff
  cfg.useWaterLevelSwitch = true;
  pump.updateConfig(cfg);
  EXPECT_TRUE(pump.resetLockout(t + 1000));
  EXPECT_TRUE(pump.startManual(10, t + 10000, 1700001000, false));
  EXPECT_TRUE(!pump.tick(t + 12000, 1700001002, true));  // float asserts empty!
  EXPECT_TRUE(pump.isLockedOut());
  EXPECT_EQ(pump.status(t + 12000).lockoutReason, LockoutReason::kWaterLevelLow);
}

void testMillisRolloverSafety() {
  DeviceConfig cfg = makeDefaultConfig();
  PumpController pump(cfg);
  const uint32_t startNearWrap = 0xFFFFFF00U;  // 256ms before 32-bit wrap
  EXPECT_TRUE(pump.startManual(5, startNearWrap, 1700000000));
  EXPECT_TRUE(pump.tick(static_cast<uint32_t>(startNearWrap + 2000U), 1700000002));  // wrapped!
  EXPECT_TRUE(!pump.tick(static_cast<uint32_t>(startNearWrap + 5000U), 1700000005));  // stops at 5s
  EXPECT_EQ(pump.status(static_cast<uint32_t>(startNearWrap + 5000U)).state, PumpState::kCooldown);
}

void testTelemetryFormatters() {
  char buf[768];
  formatLastWateredShort(false, 0, buf, sizeof(buf));
  EXPECT_TRUE(std::strcmp(buf, "Never") == 0);
  formatLastWateredShort(true, 45, buf, sizeof(buf));
  EXPECT_TRUE(std::strcmp(buf, "45s ago") == 0);
  formatLastWateredShort(true, 720, buf, sizeof(buf));
  EXPECT_TRUE(std::strcmp(buf, "12m ago") == 0);
  formatLastWateredShort(true, 7200, buf, sizeof(buf));
  EXPECT_TRUE(std::strcmp(buf, "2h ago") == 0);

  TelemetrySnapshot snap{};
  snap.deviceId = "sprout80_a1b2";
  snap.deviceName = "Sprout80";
  snap.ipAddr = "192.168.1.42";
  snap.soil = evaluateSoilReading(1775, 2450, 1100);
  snap.tempC = 24.5f;
  snap.humidityPct = 56.2f;
  snap.dhtValid = true;
  snap.pump.state = PumpState::kIdle;
  snap.pump.hasEverWatered = true;
  snap.pump.lastWateredAgoSec = 720;
  snap.uptimeSec = 3600;
  snap.wifiRssi = -58;
  snap.wifiConnected = true;

  formatStateJson(snap, buf, sizeof(buf));
  std::string js(buf);
  EXPECT_TRUE(js.find("\"soil_moisture\":50.0") != std::string::npos);
  EXPECT_TRUE(js.find("\"temperature\":24.5") != std::string::npos);
  EXPECT_TRUE(js.find("\"last_watered_text\":\"12m ago\"") != std::string::npos);

  formatInfluxLine(snap, "plant care", buf, sizeof(buf));
  std::string line(buf);
  EXPECT_TRUE(line.find("plant\\ care,device=sprout80_a1b2 ") == 0);
  EXPECT_TRUE(line.find("soil_moisture=50.0") != std::string::npos);
  EXPECT_TRUE(line.find("temperature=24.5") != std::string::npos);
  EXPECT_TRUE(line.find("pump_on=0i") != std::string::npos);

  // Invalid DHT -> JSON uses null and Influx omits temp/humidity
  snap.dhtValid = false;
  formatStateJson(snap, buf, sizeof(buf));
  EXPECT_TRUE(std::string(buf).find("\"temperature\":null") != std::string::npos);
  formatInfluxLine(snap, "plant_care", buf, sizeof(buf));
  EXPECT_TRUE(std::string(buf).find("temperature=") == std::string::npos);

  formatHaSensorDiscovery("sprout80_a1b2", "Sprout80", "sprout80", "soil_moisture",
                          "Soil Moisture", "%", "moisture", "{{ value_json.soil_moisture }}", buf,
                          sizeof(buf));
  std::string ha(buf);
  EXPECT_TRUE(ha.find("\"uniq_id\":\"sprout80_a1b2_soil_moisture\"") != std::string::npos);
  EXPECT_TRUE(ha.find("\"stat_t\":\"sprout80/state\"") != std::string::npos);
}

int main() {
  testConfigSanitization();
  testSoilSensorAndFiltering();
  testAutoWateringAndCooldown();
  testHard60sDryRunProtection();
  testConsecutiveNoMoistureRiseAndFloatSwitch();
  testMillisRolloverSafety();
  testTelemetryFormatters();

  std::printf("Unit tests complete: %d passed, %d failed\n", gPassed, gFailed);
  return gFailed == 0 ? 0 : 1;
}
