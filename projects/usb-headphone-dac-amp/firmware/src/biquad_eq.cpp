#include "biquad_eq.hpp"

#include <algorithm>
#include <cmath>
#include <complex>
#include <limits>

namespace hifidesk {

namespace {
constexpr double kPi = 3.14159265358979323846;
constexpr double kDenormalFlush = 1e-18;
constexpr double kQ31Scale = 2147483648.0;  // 2^31

inline double clampDouble(double v, double lo, double hi) {
  if (!std::isfinite(v)) return 0.0;
  return std::max(lo, std::min(hi, v));
}

inline double flushDenormal(double v) {
  return (std::abs(v) < kDenormalFlush) ? 0.0 : v;
}
}  // namespace

void BiquadSection::configure(const BandConfig& cfg, double sample_rate_hz) {
  config_ = cfg;
  const double fs = clampDouble(sample_rate_hz, 8000.0, 768000.0);
  config_.freq_hz = clampDouble(cfg.freq_hz, 10.0, fs * 0.48);
  config_.gain_db = clampDouble(cfg.gain_db, -24.0, 24.0);
  config_.q = clampDouble(cfg.q, 0.1, 20.0);

  if (!config_.enabled ||
      ((config_.type == FilterType::Peaking || config_.type == FilterType::LowShelf ||
        config_.type == FilterType::HighShelf) &&
       std::abs(config_.gain_db) < 1e-6)) {
    coeffs_ = {1.0, 0.0, 0.0, 0.0, 0.0};
    return;
  }

  const double w0 = 2.0 * kPi * config_.freq_hz / fs;
  const double cos_w0 = std::cos(w0);
  const double sin_w0 = std::sin(w0);
  const double alpha = sin_w0 / (2.0 * config_.q);
  const double A = std::pow(10.0, config_.gain_db / 40.0);

  double b0 = 1.0, b1 = 0.0, b2 = 0.0;
  double a0 = 1.0, a1 = 0.0, a2 = 0.0;

  switch (config_.type) {
    case FilterType::Peaking: {
      b0 = 1.0 + alpha * A;
      b1 = -2.0 * cos_w0;
      b2 = 1.0 - alpha * A;
      a0 = 1.0 + alpha / A;
      a1 = -2.0 * cos_w0;
      a2 = 1.0 - alpha / A;
      break;
    }
    case FilterType::LowShelf: {
      const double sqrt_a = std::sqrt(A);
      const double two_sqrt_a_alpha = 2.0 * sqrt_a * alpha;
      b0 = A * ((A + 1.0) - (A - 1.0) * cos_w0 + two_sqrt_a_alpha);
      b1 = 2.0 * A * ((A - 1.0) - (A + 1.0) * cos_w0);
      b2 = A * ((A + 1.0) - (A - 1.0) * cos_w0 - two_sqrt_a_alpha);
      a0 = (A + 1.0) + (A - 1.0) * cos_w0 + two_sqrt_a_alpha;
      a1 = -2.0 * ((A - 1.0) + (A + 1.0) * cos_w0);
      a2 = (A + 1.0) + (A - 1.0) * cos_w0 - two_sqrt_a_alpha;
      break;
    }
    case FilterType::HighShelf: {
      const double sqrt_a = std::sqrt(A);
      const double two_sqrt_a_alpha = 2.0 * sqrt_a * alpha;
      b0 = A * ((A + 1.0) + (A - 1.0) * cos_w0 + two_sqrt_a_alpha);
      b1 = -2.0 * A * ((A - 1.0) + (A + 1.0) * cos_w0);
      b2 = A * ((A + 1.0) + (A - 1.0) * cos_w0 - two_sqrt_a_alpha);
      a0 = (A + 1.0) - (A - 1.0) * cos_w0 + two_sqrt_a_alpha;
      a1 = 2.0 * ((A - 1.0) - (A + 1.0) * cos_w0);
      a2 = (A + 1.0) - (A - 1.0) * cos_w0 - two_sqrt_a_alpha;
      break;
    }
    case FilterType::LowPass: {
      b0 = (1.0 - cos_w0) * 0.5;
      b1 = 1.0 - cos_w0;
      b2 = (1.0 - cos_w0) * 0.5;
      a0 = 1.0 + alpha;
      a1 = -2.0 * cos_w0;
      a2 = 1.0 - alpha;
      break;
    }
    case FilterType::HighPass: {
      b0 = (1.0 + cos_w0) * 0.5;
      b1 = -(1.0 + cos_w0);
      b2 = (1.0 + cos_w0) * 0.5;
      a0 = 1.0 + alpha;
      a1 = -2.0 * cos_w0;
      a2 = 1.0 - alpha;
      break;
    }
  }

  if (std::abs(a0) < 1e-12) {
    coeffs_ = {1.0, 0.0, 0.0, 0.0, 0.0};
    return;
  }

  coeffs_.b0 = b0 / a0;
  coeffs_.b1 = b1 / a0;
  coeffs_.b2 = b2 / a0;
  coeffs_.a1 = a1 / a0;
  coeffs_.a2 = a2 / a0;
}

void BiquadSection::reset() {
  z1_ = 0.0;
  z2_ = 0.0;
}

double BiquadSection::process(double x) {
  if (!std::isfinite(x)) {
    x = 0.0;
  }
  const double y = coeffs_.b0 * x + z1_;
  z1_ = flushDenormal(coeffs_.b1 * x - coeffs_.a1 * y + z2_);
  z2_ = flushDenormal(coeffs_.b2 * x - coeffs_.a2 * y);
  return std::isfinite(y) ? y : 0.0;
}

int32_t BiquadSection::processQ31(int32_t sample) {
  const double x = static_cast<double>(sample) / kQ31Scale;
  const double y = clampDouble(process(x), -1.0, 1.0 - (1.0 / kQ31Scale));
  const double scaled = std::round(y * kQ31Scale);
  if (scaled >= static_cast<double>(std::numeric_limits<int32_t>::max())) {
    return std::numeric_limits<int32_t>::max();
  }
  if (scaled <= static_cast<double>(std::numeric_limits<int32_t>::min())) {
    return std::numeric_limits<int32_t>::min();
  }
  return static_cast<int32_t>(scaled);
}

FreqResponsePoint BiquadSection::responseAt(double freq_hz, double sample_rate_hz) const {
  const double w = 2.0 * kPi * freq_hz / sample_rate_hz;
  const std::complex<double> z1 = std::polar(1.0, -w);
  const std::complex<double> z2 = std::polar(1.0, -2.0 * w);
  const std::complex<double> num = coeffs_.b0 + coeffs_.b1 * z1 + coeffs_.b2 * z2;
  const std::complex<double> den = 1.0 + coeffs_.a1 * z1 + coeffs_.a2 * z2;
  const std::complex<double> h = num / den;
  const double mag = std::max(std::abs(h), 1e-12);
  return {20.0 * std::log10(mag), std::arg(h)};
}

ParametricEq10::ParametricEq10(double sample_rate_hz) {
  sample_rate_hz_ = clampDouble(sample_rate_hz, 8000.0, 768000.0);
  resetFlat();
}

void ParametricEq10::setSampleRate(double sample_rate_hz) {
  sample_rate_hz_ = clampDouble(sample_rate_hz, 8000.0, 768000.0);
  for (std::size_t i = 0; i < kNumEqBands; ++i) {
    const BandConfig cfg = left_[i].config();
    left_[i].configure(cfg, sample_rate_hz_);
    right_[i].configure(cfg, sample_rate_hz_);
  }
  clearState();
}

void ParametricEq10::setPreampDb(double preamp_db) {
  preamp_db_ = clampDouble(preamp_db, -24.0, 12.0);
  preamp_linear_ = std::pow(10.0, preamp_db_ / 20.0);
}

void ParametricEq10::setBand(std::size_t index, const BandConfig& cfg) {
  if (index >= kNumEqBands) return;
  left_[index].configure(cfg, sample_rate_hz_);
  right_[index].configure(cfg, sample_rate_hz_);
}

const BandConfig& ParametricEq10::band(std::size_t index) const {
  return left_[std::min(index, kNumEqBands - 1)].config();
}

void ParametricEq10::setAllBands(const std::array<BandConfig, kNumEqBands>& bands) {
  for (std::size_t i = 0; i < kNumEqBands; ++i) {
    setBand(i, bands[i]);
  }
}

void ParametricEq10::resetFlat() {
  static constexpr std::array<double, kNumEqBands> kDefaultFreqs = {
      32.0, 64.0, 125.0, 250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0, 16000.0,
  };
  setPreampDb(0.0);
  for (std::size_t i = 0; i < kNumEqBands; ++i) {
    BandConfig cfg{};
    cfg.enabled = true;
    cfg.type = (i == 0) ? FilterType::LowShelf : (i == kNumEqBands - 1 ? FilterType::HighShelf : FilterType::Peaking);
    cfg.freq_hz = kDefaultFreqs[i];
    cfg.gain_db = 0.0;
    cfg.q = (i == 0 || i == kNumEqBands - 1) ? 0.707 : 1.414;
    setBand(i, cfg);
  }
  clearState();
  resetClipCount();
}

void ParametricEq10::clearState() {
  for (std::size_t i = 0; i < kNumEqBands; ++i) {
    left_[i].reset();
    right_[i].reset();
  }
}

double ParametricEq10::sanitizeAndLimit(double sample) {
  if (!std::isfinite(sample)) {
    ++clip_count_;
    return 0.0;
  }
  constexpr double kKnee = 0.96;
  const double a = std::abs(sample);
  if (a <= kKnee) {
    return sample;
  }
  ++clip_count_;
  // Smooth C1-continuous soft-knee limiter mapping [0.96, +inf) -> [0.96, 1.0)
  const double sign = (sample >= 0.0) ? 1.0 : -1.0;
  const double excess = (a - kKnee) / (1.0 - kKnee);
  const double limited = kKnee + (1.0 - kKnee) * std::tanh(excess);
  return clampDouble(sign * limited, -1.0, 1.0);
}

void ParametricEq10::processStereo(float& left, float& right) {
  double l = std::isfinite(left) ? static_cast<double>(left) * preamp_linear_ : 0.0;
  double r = std::isfinite(right) ? static_cast<double>(right) * preamp_linear_ : 0.0;

  for (std::size_t i = 0; i < kNumEqBands; ++i) {
    l = left_[i].process(l);
    r = right_[i].process(r);
  }

  left = static_cast<float>(sanitizeAndLimit(l));
  right = static_cast<float>(sanitizeAndLimit(r));
}

void ParametricEq10::processBlock(float* left, float* right, std::size_t num_frames) {
  if (!left || !right) return;
  for (std::size_t i = 0; i < num_frames; ++i) {
    processStereo(left[i], right[i]);
  }
}

void ParametricEq10::processStereoQ31(int32_t& left, int32_t& right) {
  float fl = static_cast<float>(static_cast<double>(left) / kQ31Scale);
  float fr = static_cast<float>(static_cast<double>(right) / kQ31Scale);
  processStereo(fl, fr);
  auto to_q31 = [](float v) -> int32_t {
    const double scaled = std::round(static_cast<double>(v) * kQ31Scale);
    if (scaled >= static_cast<double>(std::numeric_limits<int32_t>::max())) {
      return std::numeric_limits<int32_t>::max();
    }
    if (scaled <= static_cast<double>(std::numeric_limits<int32_t>::min())) {
      return std::numeric_limits<int32_t>::min();
    }
    return static_cast<int32_t>(scaled);
  };
  left = to_q31(fl);
  right = to_q31(fr);
}

FreqResponsePoint ParametricEq10::compositeResponseAt(double freq_hz) const {
  double total_db = preamp_db_;
  double total_phase = 0.0;
  for (std::size_t i = 0; i < kNumEqBands; ++i) {
    const auto p = left_[i].responseAt(freq_hz, sample_rate_hz_);
    total_db += p.magnitude_db;
    total_phase += p.phase_rad;
  }
  // Wrap phase into [-pi, pi]
  total_phase = std::remainder(total_phase, 2.0 * kPi);
  return {total_db, total_phase};
}

double ParametricEq10::recommendedPreampDb() const {
  double max_db = 0.0;
  // Sweep 200 log-spaced points from 20Hz to 20kHz (excluding current preamp)
  for (int i = 0; i <= 200; ++i) {
    const double frac = static_cast<double>(i) / 200.0;
    const double f = 20.0 * std::pow(1000.0, frac);
    double sum_db = 0.0;
    for (std::size_t b = 0; b < kNumEqBands; ++b) {
      sum_db += left_[b].responseAt(f, sample_rate_hz_).magnitude_db;
    }
    max_db = std::max(max_db, sum_db);
  }
  return (max_db > 0.05) ? -std::ceil(max_db * 10.0) / 10.0 : 0.0;
}

}  // namespace hifidesk
