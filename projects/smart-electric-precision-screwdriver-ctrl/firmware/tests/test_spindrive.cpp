#include <cmath>
#include <cstdio>
#include <cstring>
#include <string>

#include "cdc_protocol.hpp"
#include "current_filter.hpp"
#include "nvm_store.hpp"
#include "spindrive_config.hpp"
#include "torque_fsm.hpp"

namespace {

int g_tests_run = 0;
int g_tests_failed = 0;

#define EXPECT_TRUE(cond)                                                              \
  do {                                                                                 \
    ++g_tests_run;                                                                     \
    if (!(cond)) {                                                                     \
      ++g_tests_failed;                                                                \
      std::fprintf(stderr, "FAIL [%s:%d]: %s\n", __FILE__, __LINE__, #cond);           \
    }                                                                                  \
  } while (0)

#define EXPECT_EQ(a, b)                                                                \
  do {                                                                                 \
    ++g_tests_run;                                                                     \
    if (!((a) == (b))) {                                                               \
      ++g_tests_failed;                                                                \
      std::fprintf(stderr, "FAIL [%s:%d]: %s != %s\n", __FILE__, __LINE__, #a, #b);    \
    }                                                                                  \
  } while (0)

#define EXPECT_NEAR(a, b, eps)                                                         \
  do {                                                                                 \
    ++g_tests_run;                                                                     \
    if (std::fabs((a) - (b)) > (eps)) {                                                \
      ++g_tests_failed;                                                                \
      std::fprintf(stderr, "FAIL [%s:%d]: |%.3f - %.3f| > %.3f\n", __FILE__, __LINE__, \
                   static_cast<double>(a), static_cast<double>(b),                     \
                   static_cast<double>(eps));                                          \
    }                                                                                  \
  } while (0)

using namespace spindrive;

void test_adc_and_torque_math() {
  // 0.10 Ohm shunt * 20 V/V INA180A1 -> 2.0 V/A; full scale 3.3V (4095) = 1650 mA
  EXPECT_NEAR(CurrentFilter::adcToMilliamps(0U), 0.0f, 0.1f);
  EXPECT_NEAR(CurrentFilter::adcToMilliamps(4095U), 1650.0f, 0.5f);
  // 0.50V (ADC=620) -> 250 mA
  EXPECT_NEAR(CurrentFilter::adcToMilliamps(620U), 249.8f, 1.0f);

  // Torque calibration: 80mA no-load, 3.85 mA/mN·m
  EXPECT_NEAR(CurrentFilter::milliampsToTorqueMnm(80.0f), 0.0f, 0.01f);
  EXPECT_NEAR(CurrentFilter::milliampsToTorqueMnm(272.5f), 50.0f, 0.5f);
  EXPECT_NEAR(CurrentFilter::milliampsToTorqueMnm(657.5f), 150.0f, 0.5f);
  EXPECT_NEAR(CurrentFilter::milliampsToTorqueMnm(1235.0f), 300.0f, 0.5f);
  EXPECT_EQ(CurrentFilter::torqueMnmToMilliamps(150.0f), 658U);
}

void test_current_filter_spike_rejection() {
  CurrentFilter f(0.25f);
  f.reset(100.0f);
  // Feed steady 120 mA, then inject a single 1400 mA brush arcing spike
  for (int i = 0; i < 20; ++i) {
    f.update(120.0f);
  }
  EXPECT_NEAR(f.filtered(), 120.0f, 1.0f);
  float after_spike = f.update(1400.0f);
  // Median-of-3 completely rejects an isolated single-sample spike!
  EXPECT_NEAR(after_spike, 120.0f, 1.5f);
  float after_recover = f.update(120.0f);
  EXPECT_NEAR(after_recover, 120.0f, 1.5f);
}

void test_soft_start_ramp_and_inrush_blanking() {
  RamNvmBackend ram;
  NvmStore store(ram);
  TorqueController ctrl(store);
  ctrl.init();

  ControlInputs in{};
  in.sw_fwd = true;
  in.motor_current_ma = 500.0f;  // Well above Tier 1 (250mA), simulating startup inrush

  ctrl.tick1ms(in);
  EXPECT_EQ(ctrl.state(), DriveState::SOFT_START);
  EXPECT_EQ(ctrl.motorOutput().dir, DriveDir::FWD);
  EXPECT_TRUE(ctrl.motorOutput().nsleep_high);
  uint8_t first_pwm = ctrl.motorOutput().in1_pwm_pct;
  EXPECT_TRUE(first_pwm >= kSoftStartMinPwmPct && first_pwm <= 30U);
  EXPECT_EQ(ctrl.motorOutput().in2_pwm_pct, 0U);
  EXPECT_EQ(ctrl.ledOutput().ring_pwm_pct, 100U);

  // During first 55 ms (inside soft-start & inrush blanking), high inrush must NOT falsely stall-trip
  for (int t = 0; t < 55; ++t) {
    ctrl.tick1ms(in);
  }
  EXPECT_EQ(ctrl.state(), DriveState::SOFT_START);
  EXPECT_TRUE(ctrl.motorOutput().in1_pwm_pct > first_pwm);

  // Drop current to normal free-spin 110 mA and finish soft-start ramp (80ms)
  in.motor_current_ma = 110.0f;
  for (int t = 0; t < 30; ++t) {
    ctrl.tick1ms(in);
  }
  EXPECT_EQ(ctrl.state(), DriveState::RUNNING);
  EXPECT_EQ(ctrl.motorOutput().in1_pwm_pct, 100U);
}

void test_three_tier_stall_brake_relief_and_counter() {
  RamNvmBackend ram;
  NvmStore store(ram);
  TorqueController ctrl(store);
  ctrl.init();

  const uint16_t test_currents[3] = {280U, 700U, 1320U};
  for (uint8_t tier = 1U; tier <= 3U; ++tier) {
    EXPECT_TRUE(ctrl.setTorqueLevel(tier));

    // Free-spin past soft-start (85 ms) at 110 mA
    ControlInputs in{};
    in.sw_fwd = true;
    in.motor_current_ma = 110.0f;
    for (int t = 0; t < 85; ++t) {
      ctrl.tick1ms(in);
    }
    EXPECT_EQ(ctrl.state(), DriveState::RUNNING);

    // Apply current below active tier threshold (for tiers 2 & 3, confirm lower tier current doesn't trip)
    if (tier > 1U) {
      in.motor_current_ma = static_cast<float>(ctrl.config().thresh_ma[tier - 2U] + 20U);
      for (int t = 0; t < 50; ++t) {
        ctrl.tick1ms(in);
      }
      EXPECT_EQ(ctrl.state(), DriveState::RUNNING);
    }

    // Exceed current tier threshold -> must enter BRAKING
    in.motor_current_ma = static_cast<float>(test_currents[tier - 1U]);
    bool saw_brake = false;
    bool saw_relief = false;
    bool saw_lock = false;

    for (int t = 0; t < 160; ++t) {
      ctrl.tick1ms(in);
      if (ctrl.state() == DriveState::BRAKING) {
        saw_brake = true;
        EXPECT_TRUE(ctrl.motorOutput().brake_active);
        EXPECT_EQ(ctrl.motorOutput().in1_pwm_pct, 100U);
        EXPECT_EQ(ctrl.motorOutput().in2_pwm_pct, 100U);
      } else if (ctrl.state() == DriveState::RELIEF_PULSE) {
        saw_relief = true;
        // Opposite to FWD must drive REV at relief PWM
        EXPECT_EQ(ctrl.motorOutput().dir, DriveDir::REV);
        EXPECT_EQ(ctrl.motorOutput().in2_pwm_pct, kReliefPulsePwmPct);
        EXPECT_EQ(ctrl.motorOutput().in1_pwm_pct, 0U);
      } else if (ctrl.state() == DriveState::STALL_LOCKED) {
        saw_lock = true;
        EXPECT_TRUE(!ctrl.motorOutput().nsleep_high);
      }
    }

    EXPECT_TRUE(saw_brake);
    EXPECT_TRUE(saw_relief);
    EXPECT_TRUE(saw_lock);
    EXPECT_EQ(ctrl.config().total_screws, static_cast<uint32_t>(tier));
    EXPECT_EQ(ctrl.config().tier_screws[tier - 1U], 1U);

    // Must remain locked while trigger stays held
    ctrl.tick1ms(in);
    EXPECT_EQ(ctrl.state(), DriveState::STALL_LOCKED);

    // Release trigger -> returns cleanly to IDLE
    in.sw_fwd = false;
    in.motor_current_ma = 0.0f;
    ctrl.tick1ms(in);
    EXPECT_EQ(ctrl.state(), DriveState::IDLE);
  }
}

void test_reverse_stall_relief_and_no_screw_count() {
  RamNvmBackend ram;
  NvmStore store(ram);
  TorqueController ctrl(store);
  ctrl.init();

  ControlInputs in{};
  in.sw_rev = true;
  in.motor_current_ma = 110.0f;
  for (int t = 0; t < 85; ++t) {
    ctrl.tick1ms(in);
  }
  EXPECT_EQ(ctrl.state(), DriveState::RUNNING);
  EXPECT_EQ(ctrl.motorOutput().dir, DriveDir::REV);

  // Stall during REV -> relief pulse must pulse FWD, and screw counter must stay 0
  in.motor_current_ma = 320.0f;
  bool saw_fwd_relief = false;
  for (int t = 0; t < 140; ++t) {
    ctrl.tick1ms(in);
    if (ctrl.state() == DriveState::RELIEF_PULSE && ctrl.motorOutput().dir == DriveDir::FWD) {
      saw_fwd_relief = true;
    }
  }
  EXPECT_TRUE(saw_fwd_relief);
  EXPECT_EQ(ctrl.state(), DriveState::STALL_LOCKED);
  EXPECT_EQ(ctrl.config().total_screws, 0U);
  EXPECT_EQ(ctrl.config().stall_trips, 1U);
}

void test_hard_overcurrent_bypasses_blanking() {
  RamNvmBackend ram;
  NvmStore store(ram);
  TorqueController ctrl(store);
  ctrl.init();

  ControlInputs in{};
  in.sw_fwd = true;
  in.motor_current_ma = 1750.0f;  // Dead-short motor current during tick 1..3 (inside blanking)
  ctrl.tick1ms(in);               // IDLE -> SOFT_START
  ctrl.tick1ms(in);               // oc_accum = 1
  ctrl.tick1ms(in);               // oc_accum = 2 -> FAULT_OVERCURRENT
  EXPECT_EQ(ctrl.state(), DriveState::FAULT_OVERCURRENT);
  EXPECT_TRUE(!ctrl.motorOutput().nsleep_high);
  EXPECT_EQ(ctrl.config().oc_faults, 1U);

  // Release trigger to clear fault
  in.sw_fwd = false;
  in.motor_current_ma = 0.0f;
  ctrl.tick1ms(in);
  EXPECT_EQ(ctrl.state(), DriveState::IDLE);
}

void test_simultaneous_fwd_rev_safety_interlock() {
  RamNvmBackend ram;
  NvmStore store(ram);
  TorqueController ctrl(store);
  ctrl.init();

  ControlInputs in{};
  in.sw_fwd = true;
  in.motor_current_ma = 100.0f;
  for (int t = 0; t < 10; ++t) {
    ctrl.tick1ms(in);
  }
  EXPECT_EQ(ctrl.state(), DriveState::SOFT_START);

  // Pressing both FWD and REV simultaneously must immediately cut motor power
  in.sw_rev = true;
  ctrl.tick1ms(in);
  EXPECT_EQ(ctrl.state(), DriveState::IDLE);
  EXPECT_TRUE(!ctrl.motorOutput().nsleep_high);
}

void test_battery_lvc_and_hysteresis_and_mode_button() {
  RamNvmBackend ram;
  NvmStore store(ram);
  TorqueController ctrl(store);
  ctrl.init();

  // Short-press mode button while IDLE cycles Tier 1 -> 2 -> 3 -> 1
  ControlInputs in{};
  in.vbat_mv = 3900U;
  in.sw_mode = true;
  for (int t = 0; t < 40; ++t) {
    ctrl.tick1ms(in);
  }
  in.sw_mode = false;
  ctrl.tick1ms(in);
  EXPECT_EQ(ctrl.config().active_level, 2U);
  EXPECT_TRUE(ctrl.ledOutput().tier_led[0] && ctrl.ledOutput().tier_led[1] &&
              !ctrl.ledOutput().tier_led[2]);

  // Long-press mode button (>=600ms) toggles front ring LED manual override
  in.sw_mode = true;
  for (int t = 0; t < 620; ++t) {
    ctrl.tick1ms(in);
  }
  in.sw_mode = false;
  ctrl.tick1ms(in);
  EXPECT_EQ(ctrl.ledOutput().ring_pwm_pct, 100U);
  EXPECT_EQ(ctrl.config().active_level, 2U);  // Long press must NOT also change torque tier

  // Battery drops below 3150 mV -> FAULT_LOW_BATTERY
  in.vbat_mv = 3100U;
  in.sw_fwd = true;
  ctrl.tick1ms(in);
  EXPECT_EQ(ctrl.state(), DriveState::FAULT_LOW_BATTERY);
  EXPECT_TRUE(ctrl.ledOutput().low_bat_warning);
  EXPECT_TRUE(!ctrl.motorOutput().nsleep_high);

  // Voltage rises to 3250 mV (still below 3350 mV hysteresis) -> stays in LVC
  in.vbat_mv = 3250U;
  in.sw_fwd = false;
  ctrl.tick1ms(in);
  EXPECT_EQ(ctrl.state(), DriveState::FAULT_LOW_BATTERY);

  // Voltage recovers to 3400 mV -> returns to IDLE
  in.vbat_mv = 3400U;
  ctrl.tick1ms(in);
  EXPECT_EQ(ctrl.state(), DriveState::IDLE);
}

void test_nvm_persistence_and_crc_recovery() {
  RamNvmBackend ram;
  NvmStore store(ram);
  {
    TorqueController ctrl(store);
    ctrl.init();
    EXPECT_TRUE(ctrl.setTorqueLevel(3U));
    EXPECT_TRUE(ctrl.setThresholdsMa(220U, 620U, 1300U));
    EXPECT_TRUE(ctrl.setTimingParams(100U, 30U, 18U));
  }

  // Reload into fresh controller instance -> must preserve calibrated values
  {
    TorqueController ctrl2(store);
    ctrl2.init();
    EXPECT_EQ(ctrl2.config().active_level, 3U);
    EXPECT_EQ(ctrl2.config().thresh_ma[0], 220U);
    EXPECT_EQ(ctrl2.config().thresh_ma[1], 620U);
    EXPECT_EQ(ctrl2.config().thresh_ma[2], 1300U);
    EXPECT_EQ(ctrl2.config().soft_start_ms, 100U);
    EXPECT_EQ(ctrl2.config().relief_ms, 18U);
  }

  // Corrupt a byte in NVM -> must detect CRC mismatch and cleanly fall back to safe defaults
  ram.corruptByte(10U);
  {
    TorqueController ctrl3(store);
    ctrl3.init();
    EXPECT_EQ(ctrl3.config().active_level, 1U);
    EXPECT_EQ(ctrl3.config().thresh_ma[0], kDefaultThreshMa[0]);
    EXPECT_EQ(ctrl3.config().thresh_ma[1], kDefaultThreshMa[1]);
    EXPECT_EQ(ctrl3.config().thresh_ma[2], kDefaultThreshMa[2]);
  }
}

void test_cdc_protocol_roundtrip() {
  RamNvmBackend ram;
  NvmStore store(ram);
  TorqueController ctrl(store);
  ctrl.init();
  CdcProtocol cdc(ctrl);

  char buf[256];
  cdc.handleCommand("PING", buf, sizeof(buf));
  EXPECT_TRUE(std::string(buf).find("\"type\":\"pong\"") != std::string::npos);

  cdc.handleCommand("SET_THRESH 210 640 1280", buf, sizeof(buf));
  EXPECT_TRUE(std::string(buf).find("[210,640,1280]") != std::string::npos);

  // Reject non-monotonic thresholds
  cdc.handleCommand("SET_THRESH 700 600 1200", buf, sizeof(buf));
  EXPECT_TRUE(std::string(buf).find("INVALID_THRESHOLDS") != std::string::npos);

  cdc.handleCommand("SET_LEVEL 2", buf, sizeof(buf));
  EXPECT_TRUE(std::string(buf).find("\"level\":2") != std::string::npos);

  cdc.handleCommand("STREAM ON", buf, sizeof(buf));
  EXPECT_TRUE(cdc.streamingEnabled());

  cdc.formatTelemetry(ctrl.telemetry(), buf, sizeof(buf));
  EXPECT_TRUE(std::string(buf).find("\"type\":\"tel\"") != std::string::npos);

  cdc.handleCommand("RESET_STATS", buf, sizeof(buf));
  EXPECT_TRUE(std::string(buf).find("\"total_screws\":0") != std::string::npos);
}

}  // namespace

int main() {
  test_adc_and_torque_math();
  test_current_filter_spike_rejection();
  test_soft_start_ramp_and_inrush_blanking();
  test_three_tier_stall_brake_relief_and_counter();
  test_reverse_stall_relief_and_no_screw_count();
  test_hard_overcurrent_bypasses_blanking();
  test_simultaneous_fwd_rev_safety_interlock();
  test_battery_lvc_and_hysteresis_and_mode_button();
  test_nvm_persistence_and_crc_recovery();
  test_cdc_protocol_roundtrip();

  std::printf("SpinDrive Firmware Unit Tests: %d assertions executed, %d failed.\n",
              g_tests_run, g_tests_failed);
  return (g_tests_failed == 0) ? 0 : 1;
}
