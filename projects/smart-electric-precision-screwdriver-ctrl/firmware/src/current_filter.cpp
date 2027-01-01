#include "current_filter.hpp"

#include <algorithm>
#include <cmath>

#include "spindrive_config.hpp"

namespace spindrive {

CurrentFilter::CurrentFilter(float ema_alpha)
    : alpha_(std::clamp(ema_alpha, 0.01f, 1.0f)),
      window_{0.0f, 0.0f, 0.0f},
      window_idx_(0U),
      seeded_(false),
      last_raw_ma_(0.0f),
      filtered_ma_(0.0f) {}

void CurrentFilter::reset(float initial_ma) {
  float clamped = std::max(0.0f, initial_ma);
  window_[0] = clamped;
  window_[1] = clamped;
  window_[2] = clamped;
  window_idx_ = 0U;
  seeded_ = false;
  last_raw_ma_ = clamped;
  filtered_ma_ = clamped;
}

float CurrentFilter::update(float raw_ma) {
  float sample = std::max(0.0f, raw_ma);
  last_raw_ma_ = sample;

  if (!seeded_) {
    window_[0] = sample;
    window_[1] = sample;
    window_[2] = sample;
    window_idx_ = 1U;
    filtered_ma_ = sample;
    seeded_ = true;
    return filtered_ma_;
  }

  window_[window_idx_] = sample;
  window_idx_ = static_cast<uint8_t>((window_idx_ + 1U) % 3U);

  // Stage 1: Median-of-3 rejects isolated commutator brush arcing spikes
  float a = window_[0];
  float b = window_[1];
  float c = window_[2];
  float median = std::max(std::min(a, b), std::min(std::max(a, b), c));

  // Stage 2: IIR Exponential Moving Average
  filtered_ma_ = alpha_ * median + (1.0f - alpha_) * filtered_ma_;
  return filtered_ma_;
}

float CurrentFilter::adcToMilliamps(uint16_t adc_raw) {
  uint16_t clamped = std::min<uint16_t>(adc_raw, static_cast<uint16_t>(kAdcMaxCount));
  float mv = (static_cast<float>(clamped) * static_cast<float>(kAdcVrefMv)) /
             static_cast<float>(kAdcMaxCount);
  // INA180A1 (20V/V) across 0.10 Ohm -> 2.00 mV per mA
  return mv / kVoltsPerAmp;
}

float CurrentFilter::milliampsToTorqueMnm(float current_ma) {
  if (current_ma <= kNoLoadCurrentMa) {
    return 0.0f;
  }
  return (current_ma - kNoLoadCurrentMa) / kKtMaPerMnm;
}

uint16_t CurrentFilter::torqueMnmToMilliamps(float torque_mnm) {
  if (torque_mnm <= 0.0f) {
    return static_cast<uint16_t>(kNoLoadCurrentMa);
  }
  float ma = kNoLoadCurrentMa + torque_mnm * kKtMaPerMnm;
  return static_cast<uint16_t>(std::lround(std::clamp(ma, 0.0f, 3000.0f)));
}

}  // namespace spindrive
