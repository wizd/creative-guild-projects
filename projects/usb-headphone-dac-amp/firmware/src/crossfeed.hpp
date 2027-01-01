#pragma once

#include <cstdint>

namespace hifidesk {

enum class CrossfeedMode : std::uint8_t {
  Off = 0,
  Default = 1,   // BS2B Default: 700 Hz, 4.5 dB feed
  ChuMoy = 2,    // BS2B Chu Moy: 700 Hz, 6.0 dB feed
  JanMeier = 3,  // BS2B Jan Meier: 650 Hz, 9.5 dB feed
};

// Bauer Stereophonic-to-Binaural (BS2B) DSP Crossfeed Filter for ear-fatigue reduction.
class CrossfeedFilter {
 public:
  explicit CrossfeedFilter(double sample_rate_hz = 48000.0);

  void setSampleRate(double sample_rate_hz);
  void setMode(CrossfeedMode mode);
  CrossfeedMode mode() const { return mode_; }
  void reset();

  void processStereo(float& left, float& right);

 private:
  void updateCoefficients();

  double sample_rate_hz_ = 48000.0;
  CrossfeedMode mode_ = CrossfeedMode::Off;

  // Direct high-shelf filter coefficients (a0, a1, b1)
  double a0_hi_ = 1.0;
  double a1_hi_ = 0.0;
  double b1_hi_ = 0.0;

  // Crossfeed low-pass filter coefficients (a0, b1)
  double a0_lo_ = 0.0;
  double b1_lo_ = 0.0;

  // Per-channel state
  double asis_l_ = 0.0;
  double asis_r_ = 0.0;
  double lp_l_ = 0.0;
  double lp_r_ = 0.0;
  double prev_l_ = 0.0;
  double prev_r_ = 0.0;
};

}  // namespace hifidesk
