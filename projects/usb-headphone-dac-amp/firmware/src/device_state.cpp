#include "device_state.hpp"

namespace hifidesk {

DeviceController::DeviceController(std::uint32_t sample_rate_hz)
    : sample_rate_hz_(sample_rate_hz),
      eq_(static_cast<double>(sample_rate_hz)),
      crossfeed_(static_cast<double>(sample_rate_hz)) {}

SampleRateLed DeviceController::mapSampleRateLed(std::uint32_t sample_rate_hz) {
  if (sample_rate_hz <= 48000) return SampleRateLed::Rate48kBlue;
  if (sample_rate_hz <= 96000) return SampleRateLed::Rate96kCyan;
  if (sample_rate_hz <= 192000) return SampleRateLed::Rate192kAmber;
  return SampleRateLed::Rate384kMagenta;
}

std::string_view DeviceController::presetName(PresetSlot slot) {
  switch (slot) {
    case PresetSlot::Flat:
      return "Flat Reference";
    case PresetSlot::HarmanOverEar:
      return "Harman Over-Ear 2018";
    case PresetSlot::NeutralMonitor:
      return "Neutral Studio Monitor";
    case PresetSlot::VocalPresence:
      return "Vocal Presence Boost";
    case PresetSlot::IemBassPunch:
      return "IEM Bass Punch";
  }
  return "Unknown";
}

void DeviceController::tickMs(std::uint32_t delta_ms) {
  if (!power_good_) {
    relay_ = RelayState::FaultMute;
    power_good_elapsed_ms_ = 0;
    return;
  }
  if (relay_ == RelayState::PowerOnMute) {
    power_good_elapsed_ms_ += delta_ms;
    if (power_good_elapsed_ms_ >= kRelayDelayMs) {
      relay_ = RelayState::Active;
    }
  }
}

void DeviceController::setPowerGood(bool ok) {
  power_good_ = ok;
  if (!ok) {
    relay_ = RelayState::FaultMute;
    power_good_elapsed_ms_ = 0;
  } else if (relay_ == RelayState::FaultMute) {
    relay_ = RelayState::PowerOnMute;
    power_good_elapsed_ms_ = 0;
  }
}

void DeviceController::setSampleRate(std::uint32_t sample_rate_hz) {
  if (sample_rate_hz < 44100) sample_rate_hz = 44100;
  if (sample_rate_hz > 384000) sample_rate_hz = 384000;
  sample_rate_hz_ = sample_rate_hz;
  eq_.setSampleRate(static_cast<double>(sample_rate_hz));
  crossfeed_.setSampleRate(static_cast<double>(sample_rate_hz));
}

void DeviceController::setCrossfeed(CrossfeedMode mode) {
  crossfeed_.setMode(mode);
}

void DeviceController::resetFlat() {
  active_preset_ = PresetSlot::Flat;
  eq_.resetFlat();
}

void DeviceController::loadPreset(PresetSlot slot) {
  active_preset_ = slot;
  eq_.resetFlat();

  auto make_band = [](FilterType t, double f, double g, double q) -> BandConfig {
    return BandConfig{true, t, f, g, q};
  };

  if (slot == PresetSlot::HarmanOverEar) {
    eq_.setAllBands({
        make_band(FilterType::LowShelf, 105.0, 5.5, 0.71),
        make_band(FilterType::Peaking, 220.0, -1.8, 0.90),
        make_band(FilterType::Peaking, 600.0, 0.0, 1.20),
        make_band(FilterType::Peaking, 1400.0, 1.2, 1.10),
        make_band(FilterType::Peaking, 3000.0, 3.8, 1.35),
        make_band(FilterType::Peaking, 4800.0, 1.5, 1.80),
        make_band(FilterType::Peaking, 6500.0, -1.2, 2.50),
        make_band(FilterType::Peaking, 9000.0, -0.8, 2.00),
        make_band(FilterType::HighShelf, 11500.0, -1.5, 0.71),
        make_band(FilterType::Peaking, 16000.0, 0.0, 1.41),
    });
    eq_.setPreampDb(eq_.recommendedPreampDb());
  } else if (slot == PresetSlot::NeutralMonitor) {
    eq_.setAllBands({
        make_band(FilterType::LowShelf, 65.0, 1.2, 0.71),
        make_band(FilterType::Peaking, 160.0, -0.6, 1.00),
        make_band(FilterType::Peaking, 450.0, 0.0, 1.41),
        make_band(FilterType::Peaking, 1000.0, 0.0, 1.41),
        make_band(FilterType::Peaking, 2800.0, 0.8, 1.60),
        make_band(FilterType::Peaking, 5500.0, -0.8, 2.20),
        make_band(FilterType::Peaking, 8000.0, -1.0, 2.50),
        make_band(FilterType::Peaking, 11000.0, 0.4, 1.80),
        make_band(FilterType::HighShelf, 14000.0, 0.5, 0.71),
        make_band(FilterType::Peaking, 18000.0, 0.0, 1.41),
    });
    eq_.setPreampDb(eq_.recommendedPreampDb());
  } else if (slot == PresetSlot::VocalPresence) {
    eq_.setAllBands({
        make_band(FilterType::LowShelf, 80.0, -1.5, 0.71),
        make_band(FilterType::Peaking, 200.0, -2.0, 1.10),
        make_band(FilterType::Peaking, 500.0, 0.5, 1.20),
        make_band(FilterType::Peaking, 1200.0, 2.4, 1.15),
        make_band(FilterType::Peaking, 2600.0, 4.2, 1.25),
        make_band(FilterType::Peaking, 4200.0, 2.5, 1.60),
        make_band(FilterType::Peaking, 6800.0, -1.5, 3.00),
        make_band(FilterType::Peaking, 9500.0, 0.5, 2.00),
        make_band(FilterType::HighShelf, 12500.0, 1.2, 0.71),
        make_band(FilterType::Peaking, 16000.0, 0.0, 1.41),
    });
    eq_.setPreampDb(eq_.recommendedPreampDb());
  } else if (slot == PresetSlot::IemBassPunch) {
    eq_.setAllBands({
        make_band(FilterType::LowShelf, 85.0, 6.0, 0.75),
        make_band(FilterType::Peaking, 180.0, -2.2, 1.20),
        make_band(FilterType::Peaking, 400.0, -0.5, 1.41),
        make_band(FilterType::Peaking, 1000.0, 0.0, 1.41),
        make_band(FilterType::Peaking, 2500.0, 2.2, 1.30),
        make_band(FilterType::Peaking, 4500.0, 1.0, 1.80),
        make_band(FilterType::Peaking, 7500.0, -2.4, 3.20),
        make_band(FilterType::Peaking, 10500.0, 0.8, 2.00),
        make_band(FilterType::HighShelf, 13000.0, 1.5, 0.71),
        make_band(FilterType::Peaking, 17000.0, 0.0, 1.41),
    });
    eq_.setPreampDb(eq_.recommendedPreampDb());
  }
}

void DeviceController::processAudioBlock(float* left, float* right, std::size_t frames) {
  if (!left || !right) return;
  if (relay_ != RelayState::Active) {
    for (std::size_t i = 0; i < frames; ++i) {
      left[i] = 0.0f;
      right[i] = 0.0f;
    }
    return;
  }
  eq_.processBlock(left, right, frames);
  for (std::size_t i = 0; i < frames; ++i) {
    crossfeed_.processStereo(left[i], right[i]);
  }
}

DeviceStatus DeviceController::status() const {
  DeviceStatus st{};
  st.sample_rate_hz = sample_rate_hz_;
  st.sr_led = mapSampleRateLed(sample_rate_hz_);
  st.relay = relay_;
  st.gain = gain_;
  st.crossfeed = crossfeed_.mode();
  st.active_preset = active_preset_;
  st.preamp_db = eq_.preampDb();
  st.clip_count = eq_.clipCount();
  st.dac_soft_mute = (relay_ != RelayState::Active);
  return st;
}

}  // namespace hifidesk
