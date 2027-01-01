#pragma once

#include <cstdint>

namespace halo {

enum class HvacMode : uint8_t {
  OFF = 0,
  HEAT = 1,
  COOL = 2,
  AUTO = 3,
  FAN_ONLY = 4,
};

enum class HvacAction : uint8_t {
  IDLE = 0,
  HEATING = 1,
  COOLING = 2,
  FAN = 3,
  LOCKED_OUT = 4,  // Compressor/equipment short-cycle protection active
};

enum class PresetMode : uint8_t {
  SCHEDULE = 0,
  HOLD = 1,
  ECO_AWAY = 2,
};

struct RelayState {
  bool w_heat = false;
  bool y_cool = false;
  bool g_fan = false;
  bool ob_reversing = false;

  uint8_t to_bitmask() const {
    uint8_t mask = 0;
    if (w_heat) mask |= 0x01;
    if (y_cool) mask |= 0x02;
    if (g_fan) mask |= 0x04;
    if (ob_reversing) mask |= 0x08;
    return mask;
  }

  static RelayState from_bitmask(uint8_t mask) {
    RelayState s;
    s.w_heat = (mask & 0x01) != 0;
    s.y_cool = (mask & 0x02) != 0;
    s.g_fan = (mask & 0x04) != 0;
    s.ob_reversing = (mask & 0x08) != 0;
    return s;
  }

  bool operator==(const RelayState& other) const {
    return w_heat == other.w_heat && y_cool == other.y_cool &&
           g_fan == other.g_fan && ob_reversing == other.ob_reversing;
  }
};

struct HvacConfig {
  float hysteresis_c = 0.4f;           // +/- deadband around setpoint
  float auto_deadband_c = 1.5f;        // Min separation between heat & cool targets in AUTO
  uint32_t min_compressor_off_s = 300; // 5-minute compressor short-cycle guard
  uint32_t min_compressor_on_s = 180;  // 3-minute minimum compressor run time
  uint32_t min_heat_off_s = 120;       // 2-minute heat off guard
  uint32_t min_heat_on_s = 120;        // 2-minute minimum heat run time
  uint32_t fan_post_purge_s = 60;      // 60-second blower overrun after heat/cool stops
  float kp = 0.55f;
  float ki = 0.0008f;
  float kd = 6.0f;
  float min_setpoint_c = 10.0f;
  float max_setpoint_c = 32.0f;
};

struct HvacStatus {
  HvacMode mode = HvacMode::HEAT;
  HvacAction action = HvacAction::IDLE;
  RelayState relays{};
  float pid_demand = 0.0f;             // [-1.0 cooling .. +1.0 heating]
  uint32_t lockout_remaining_s = 0;    // Non-zero when compressor/heat guard blocks startup
  uint32_t heat_runtime_s = 0;
  uint32_t cool_runtime_s = 0;
  uint32_t fan_runtime_s = 0;
};

}  // namespace halo
