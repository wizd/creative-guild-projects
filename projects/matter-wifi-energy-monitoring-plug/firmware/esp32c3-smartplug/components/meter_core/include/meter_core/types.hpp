#pragma once

#include <cstdint>
#include <string>

namespace smartplug {

constexpr int kChannelCount = 4;

enum class SwitchState : uint8_t {
  Off = 0,
  SoftStart = 1,
  On = 2,
  FaultLatched = 3,
};

enum class FaultReason : uint8_t {
  None = 0,
  OverCurrent = 1,
  OverVoltage = 2,
  UnderVoltage = 3,
  OverTemperature = 4,
  StandbyAutoCutoff = 5,
};

struct ChannelConfig {
  uint8_t id = 1;                    // 1..4 (OUT1..OUT4)
  std::string code = "PD01";         // PD01, PD02, DC03, DC04
  std::string name = "Channel 1";
  double max_current_a = 3.0;        // Per-channel OCP trip threshold (A)
  double ocp_trip_ms = 10.0;         // Max instantaneous trip latency (ms)
  double soft_start_ms = 50.0;       // Soft-start inrush blanking (ms)
  bool standby_enabled = true;       // Standby energy-saving auto-cutoff
  double standby_threshold_w = 0.5;  // Cutoff threshold (W)
  double standby_hysteresis_w = 0.1; // Hysteresis above threshold to reset timer (W)
  uint32_t standby_duration_s = 600; // 10 minutes continuous low power
  double voltage_gain = 1.0;         // Calibration multiplier
  double current_gain = 1.0;         // Calibration multiplier
  double current_offset_a = 0.0;     // Zero-current calibration offset
};

struct RawSample {
  uint64_t timestamp_ms = 0;
  double bus_voltage_v = 0.0;
  double shunt_current_a = 0.0;
  double board_temp_c = 25.0;
};

struct ChannelTelemetry {
  uint8_t id = 1;
  SwitchState state = SwitchState::Off;
  FaultReason last_event = FaultReason::None;
  double voltage_v = 0.0;
  double current_a = 0.0;
  double power_w = 0.0;
  double peak_power_w = 0.0;
  double peak_current_a = 0.0;
  double total_energy_wh = 0.0;
  double daily_energy_wh = 0.0;
  uint32_t standby_elapsed_s = 0;
};

enum class ScheduleAction : uint8_t {
  Off = 0,
  On = 1,
  Toggle = 2,
};

struct LocalScheduleRule {
  uint16_t id = 0;
  uint8_t channel_id = 1;      // 1..4
  uint8_t weekday_mask = 0x7F; // bit 0=Sun .. bit 6=Sat
  uint8_t hour = 0;            // 0..23
  uint8_t minute = 0;          // 0..59
  ScheduleAction action = ScheduleAction::Off;
  bool enabled = true;
};

struct LocalDateTime {
  uint16_t year = 2026;
  uint8_t month = 12;
  uint8_t day = 31;
  uint8_t weekday = 4; // 0=Sun .. 6=Sat
  uint8_t hour = 0;
  uint8_t minute = 0;
};

const char* fault_reason_to_string(FaultReason reason);
const char* switch_state_to_string(SwitchState state);

}  // namespace smartplug
