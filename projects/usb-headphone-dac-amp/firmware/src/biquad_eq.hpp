#pragma once

#include <array>
#include <cstdint>

namespace hifidesk {

constexpr std::size_t kNumEqBands = 10;

enum class FilterType : std::uint8_t {
  Peaking = 0,
  LowShelf = 1,
  HighShelf = 2,
  LowPass = 3,
  HighPass = 4,
};

struct BandConfig {
  bool enabled = true;
  FilterType type = FilterType::Peaking;
  double freq_hz = 1000.0;
  double gain_db = 0.0;
  double q = 1.0;
};

struct BiquadCoeffs {
  double b0 = 1.0;
  double b1 = 0.0;
  double b2 = 0.0;
  double a1 = 0.0;
  double a2 = 0.0;
};

struct FreqResponsePoint {
  double magnitude_db = 0.0;
  double phase_rad = 0.0;
};

class BiquadSection {
 public:
  void configure(const BandConfig& cfg, double sample_rate_hz);
  void reset();

  double process(double x);
  int32_t processQ31(int32_t sample);

  const BiquadCoeffs& coeffs() const { return coeffs_; }
  const BandConfig& config() const { return config_; }
  FreqResponsePoint responseAt(double freq_hz, double sample_rate_hz) const;

 private:
  BandConfig config_{};
  BiquadCoeffs coeffs_{};
  double z1_ = 0.0;
  double z2_ = 0.0;
};

class ParametricEq10 {
 public:
  explicit ParametricEq10(double sample_rate_hz = 48000.0);

  void setSampleRate(double sample_rate_hz);
  double sampleRate() const { return sample_rate_hz_; }

  void setPreampDb(double preamp_db);
  double preampDb() const { return preamp_db_; }

  void setBand(std::size_t index, const BandConfig& cfg);
  const BandConfig& band(std::size_t index) const;
  void setAllBands(const std::array<BandConfig, kNumEqBands>& bands);
  void resetFlat();
  void clearState();

  // Stereo real-time sample processing with anti-overflow protection.
  void processStereo(float& left, float& right);
  void processBlock(float* left, float* right, std::size_t num_frames);
  void processStereoQ31(int32_t& left, int32_t& right);

  // Analytical composite frequency response H(e^jw) including preamp gain.
  FreqResponsePoint compositeResponseAt(double freq_hz) const;

  // Recommended safe preamp attenuation so peak boost never clips 0 dBFS.
  double recommendedPreampDb() const;

  std::uint64_t clipCount() const { return clip_count_; }
  void resetClipCount() { clip_count_ = 0; }

 private:
  double sanitizeAndLimit(double sample);

  double sample_rate_hz_ = 48000.0;
  double preamp_db_ = 0.0;
  double preamp_linear_ = 1.0;
  std::array<BiquadSection, kNumEqBands> left_{};
  std::array<BiquadSection, kNumEqBands> right_{};
  std::uint64_t clip_count_ = 0;
};

}  // namespace hifidesk
