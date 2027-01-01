#pragma once

#include <cstdint>
#include <string_view>

#include "biquad_eq.hpp"
#include "crossfeed.hpp"

namespace hifidesk {

enum class SampleRateLed : std::uint8_t {
  Rate48kBlue = 0,     // 44.1 / 48 kHz
  Rate96kCyan = 1,     // 88.2 / 96 kHz
  Rate192kAmber = 2,   // 176.4 / 192 kHz
  Rate384kMagenta = 3, // 352.8 / 384 kHz
};

enum class RelayState : std::uint8_t {
  PowerOnMute = 0,
  Active = 1,
  FaultMute = 2,
};

enum class GainMode : std::uint8_t {
  Low0dB = 0,
  High10dB = 1,
};

enum class PresetSlot : std::uint8_t {
  Flat = 0,
  HarmanOverEar = 1,
  NeutralMonitor = 2,
  VocalPresence = 3,
  IemBassPunch = 4,
};

struct DeviceStatus {
  std::uint32_t sample_rate_hz = 48000;
  SampleRateLed sr_led = SampleRateLed::Rate48kBlue;
  RelayState relay = RelayState::PowerOnMute;
  GainMode gain = GainMode::Low0dB;
  CrossfeedMode crossfeed = CrossfeedMode::Off;
  PresetSlot active_preset = PresetSlot::Flat;
  double preamp_db = 0.0;
  std::uint64_t clip_count = 0;
  bool dac_soft_mute = true;
};

class DeviceController {
 public:
  static constexpr std::uint32_t kRelayDelayMs = 2500;

  explicit DeviceController(std::uint32_t sample_rate_hz = 48000);

  void tickMs(std::uint32_t delta_ms);
  void setPowerGood(bool ok);
  void setSampleRate(std::uint32_t sample_rate_hz);
  void setGainMode(GainMode mode) { gain_ = mode; }
  void setCrossfeed(CrossfeedMode mode);
  void loadPreset(PresetSlot slot);
  void resetFlat();

  void processAudioBlock(float* left, float* right, std::size_t frames);

  ParametricEq10& eq() { return eq_; }
  const ParametricEq10& eq() const { return eq_; }
  CrossfeedFilter& crossfeed() { return crossfeed_; }

  DeviceStatus status() const;
  static SampleRateLed mapSampleRateLed(std::uint32_t sample_rate_hz);
  static std::string_view presetName(PresetSlot slot);

 private:
  std::uint32_t sample_rate_hz_ = 48000;
  std::uint32_t power_good_elapsed_ms_ = 0;
  bool power_good_ = true;
  RelayState relay_ = RelayState::PowerOnMute;
  GainMode gain_ = GainMode::Low0dB;
  PresetSlot active_preset_ = PresetSlot::Flat;
  ParametricEq10 eq_;
  CrossfeedFilter crossfeed_;
};

}  // namespace hifidesk
