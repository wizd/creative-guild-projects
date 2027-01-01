#include "crossfeed.hpp"

#include <algorithm>
#include <cmath>

namespace hifidesk {

namespace {
constexpr double kPi = 3.14159265358979323846;
constexpr double kDenormal = 1e-18;

inline double flushZero(double v) {
  return (std::abs(v) < kDenormal) ? 0.0 : v;
}
}  // namespace

CrossfeedFilter::CrossfeedFilter(double sample_rate_hz) : sample_rate_hz_(sample_rate_hz) {
  updateCoefficients();
}

void CrossfeedFilter::setSampleRate(double sample_rate_hz) {
  sample_rate_hz_ = std::max(8000.0, std::min(768000.0, sample_rate_hz));
  updateCoefficients();
  reset();
}

void CrossfeedFilter::setMode(CrossfeedMode mode) {
  mode_ = mode;
  updateCoefficients();
}

void CrossfeedFilter::reset() {
  asis_l_ = asis_r_ = 0.0;
  lp_l_ = lp_r_ = 0.0;
  prev_l_ = prev_r_ = 0.0;
}

void CrossfeedFilter::updateCoefficients() {
  if (mode_ == CrossfeedMode::Off) {
    a0_hi_ = 1.0;
    a1_hi_ = 0.0;
    b1_hi_ = 0.0;
    a0_lo_ = 0.0;
    b1_lo_ = 0.0;
    return;
  }

  double fcut = 700.0;
  double feed_db = 4.5;
  switch (mode_) {
    case CrossfeedMode::Default:
      fcut = 700.0;
      feed_db = 4.5;
      break;
    case CrossfeedMode::ChuMoy:
      fcut = 700.0;
      feed_db = 6.0;
      break;
    case CrossfeedMode::JanMeier:
      fcut = 650.0;
      feed_db = 9.5;
      break;
    case CrossfeedMode::Off:
      break;
  }

  // Standard BS2B single-pole low-pass + compensating high-shelf design
  const double g_lo = std::pow(10.0, -feed_db / 20.0);
  const double g_hi = 1.0 / (1.0 + g_lo);  // Unity DC mono-summed gain preservation

  const double x_lo = std::exp(-2.0 * kPi * fcut / sample_rate_hz_);
  b1_lo_ = x_lo;
  a0_lo_ = g_lo * g_hi * (1.0 - x_lo);

  // High-shelf lifts treble on direct path back to 0 dB while bass aligns with g_hi
  const double fc_hi = fcut * std::pow(2.0, (feed_db - 3.0) / 6.0);
  const double x_hi = std::exp(-2.0 * kPi * fc_hi / sample_rate_hz_);
  b1_hi_ = x_hi;
  a0_hi_ = 1.0;
  a1_hi_ = -(x_hi + (1.0 - g_hi) * (1.0 - x_hi));
}

void CrossfeedFilter::processStereo(float& left, float& right) {
  if (mode_ == CrossfeedMode::Off) return;

  const double in_l = std::isfinite(left) ? static_cast<double>(left) : 0.0;
  const double in_r = std::isfinite(right) ? static_cast<double>(right) : 0.0;

  // Direct high-shelf path
  asis_l_ = flushZero(a0_hi_ * in_l + a1_hi_ * prev_l_ + b1_hi_ * asis_l_);
  asis_r_ = flushZero(a0_hi_ * in_r + a1_hi_ * prev_r_ + b1_hi_ * asis_r_);
  prev_l_ = in_l;
  prev_r_ = in_r;

  // Cross-bleed low-pass path
  lp_l_ = flushZero(a0_lo_ * in_l + b1_lo_ * lp_l_);
  lp_r_ = flushZero(a0_lo_ * in_r + b1_lo_ * lp_r_);

  const double out_l = std::max(-1.0, std::min(1.0, asis_l_ + lp_r_));
  const double out_r = std::max(-1.0, std::min(1.0, asis_r_ + lp_l_));

  left = static_cast<float>(out_l);
  right = static_cast<float>(out_r);
}

}  // namespace hifidesk
