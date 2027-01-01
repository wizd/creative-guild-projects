#include "sensor_fusion.hpp"

#include <algorithm>

namespace halo {

void SensorFusion::set_thermal_compensation(float backlight_coeff_c, float radio_coeff_c) {
  backlight_coeff_c_ = backlight_coeff_c;
  radio_coeff_c_ = radio_coeff_c;
}

float SensorFusion::compensate_local_sht41(float raw_temp_c,
                                           float backlight_duty_0_1,
                                           float radio_load_0_1) const {
  const float bl = std::clamp(backlight_duty_0_1, 0.0f, 1.0f);
  const float rf = std::clamp(radio_load_0_1, 0.0f, 1.0f);
  return raw_temp_c - (backlight_coeff_c_ * bl + radio_coeff_c_ * rf);
}

bool SensorFusion::upsert_remote_probe(const RoomProbeReading& probe) {
  for (size_t i = 0; i < probe_count_; ++i) {
    if (probes_[i].probe_id == probe.probe_id) {
      probes_[i] = probe;
      return true;
    }
  }
  if (probe_count_ >= kMaxRemoteProbes) return false;
  probes_[probe_count_++] = probe;
  return true;
}

FusedEnvironment SensorFusion::compute(float local_raw_temp_c,
                                       float local_humidity_rh,
                                       float local_weight,
                                       float backlight_duty_0_1,
                                       float radio_load_0_1,
                                       uint32_t now_s) const {
  FusedEnvironment out;
  out.local_compensated_temp_c =
      compensate_local_sht41(local_raw_temp_c, backlight_duty_0_1, radio_load_0_1);

  float w_sum = std::max(0.0f, local_weight);
  float t_acc = out.local_compensated_temp_c * w_sum;
  float h_acc = std::clamp(local_humidity_rh, 0.0f, 100.0f) * w_sum;
  uint8_t active = (w_sum > 0.0f) ? 1 : 0;

  for (size_t i = 0; i < probe_count_; ++i) {
    const auto& p = probes_[i];
    if (!p.enabled || p.weight <= 0.0f) continue;
    if (now_s >= p.last_seen_s && (now_s - p.last_seen_s) > probe_timeout_s_) continue;
    const float eff_weight = p.weight * (p.occupied ? 1.5f : 1.0f);
    t_acc += p.temp_c * eff_weight;
    h_acc += std::clamp(p.humidity_rh, 0.0f, 100.0f) * eff_weight;
    w_sum += eff_weight;
    ++active;
  }

  if (w_sum <= 0.0f) {
    out.fused_temp_c = out.local_compensated_temp_c;
    out.fused_humidity_rh = std::clamp(local_humidity_rh, 0.0f, 100.0f);
    out.active_probe_count = 1;
  } else {
    out.fused_temp_c = t_acc / w_sum;
    out.fused_humidity_rh = h_acc / w_sum;
    out.active_probe_count = active;
  }
  return out;
}

}  // namespace halo
