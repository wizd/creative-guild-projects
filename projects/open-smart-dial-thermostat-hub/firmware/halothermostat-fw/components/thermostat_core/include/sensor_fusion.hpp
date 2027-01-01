#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

namespace halo {

struct RoomProbeReading {
  uint8_t probe_id = 0;
  float temp_c = 21.0f;
  float humidity_rh = 45.0f;
  float weight = 1.0f;
  bool occupied = false;
  bool enabled = true;
  uint32_t last_seen_s = 0;
};

struct FusedEnvironment {
  float fused_temp_c = 21.0f;
  float fused_humidity_rh = 45.0f;
  float local_compensated_temp_c = 21.0f;
  uint8_t active_probe_count = 0;
};

class SensorFusion {
 public:
  static constexpr size_t kMaxRemoteProbes = 8;

  void set_thermal_compensation(float backlight_coeff_c, float radio_coeff_c);
  void set_probe_timeout_s(uint32_t timeout_s) { probe_timeout_s_ = timeout_s; }

  float compensate_local_sht41(float raw_temp_c, float backlight_duty_0_1, float radio_load_0_1) const;

  bool upsert_remote_probe(const RoomProbeReading& probe);
  FusedEnvironment compute(float local_raw_temp_c,
                           float local_humidity_rh,
                           float local_weight,
                           float backlight_duty_0_1,
                           float radio_load_0_1,
                           uint32_t now_s) const;

 private:
  float backlight_coeff_c_ = 0.65f;  // Max self-heating compensation at 100% IPS brightness
  float radio_coeff_c_ = 0.35f;      // Max self-heating compensation at full Wi-Fi TX load
  uint32_t probe_timeout_s_ = 300;
  std::array<RoomProbeReading, kMaxRemoteProbes> probes_{};
  size_t probe_count_ = 0;
};

}  // namespace halo
