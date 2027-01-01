#include <cmath>
#include <iomanip>
#include <iostream>
#include <string>

#include "device_state.hpp"
#include "protocol.hpp"

int main(int argc, char** argv) {
  std::string preset = "harman";
  std::uint32_t sample_rate = 192000;

  for (int i = 1; i < argc; ++i) {
    std::string arg = argv[i];
    if (arg == "--preset" && i + 1 < argc) {
      preset = argv[++i];
    } else if (arg == "--rate" && i + 1 < argc) {
      sample_rate = static_cast<std::uint32_t>(std::stoul(argv[++i]));
    }
  }

  hifidesk::DeviceController dev(sample_rate);
  dev.tickMs(hifidesk::DeviceController::kRelayDelayMs);

  if (preset == "harman") {
    dev.loadPreset(hifidesk::PresetSlot::HarmanOverEar);
  } else if (preset == "neutral") {
    dev.loadPreset(hifidesk::PresetSlot::NeutralMonitor);
  } else if (preset == "vocal") {
    dev.loadPreset(hifidesk::PresetSlot::VocalPresence);
  } else if (preset == "iem") {
    dev.loadPreset(hifidesk::PresetSlot::IemBassPunch);
  } else {
    dev.resetFlat();
  }

  const auto st = dev.status();
  std::cout << std::fixed << std::setprecision(3);
  std::cout << "{\n";
  std::cout << "  \"device\": \"HiFiDesk DAC\",\n";
  std::cout << "  \"sample_rate_hz\": " << st.sample_rate_hz << ",\n";
  std::cout << "  \"preset\": \"" << hifidesk::DeviceController::presetName(st.active_preset) << "\",\n";
  std::cout << "  \"preamp_db\": " << st.preamp_db << ",\n";
  std::cout << "  \"relay_active\": " << (st.relay == hifidesk::RelayState::Active ? "true" : "false") << ",\n";
  std::cout << "  \"curve_points\": [\n";
  constexpr int kPoints = 32;
  for (int i = 0; i < kPoints; ++i) {
    const double frac = static_cast<double>(i) / static_cast<double>(kPoints - 1);
    const double f = 20.0 * std::pow(1000.0, frac);
    const auto resp = dev.eq().compositeResponseAt(f);
    std::cout << "    {\"freq_hz\": " << f << ", \"mag_db\": " << resp.magnitude_db
              << ", \"phase_rad\": " << resp.phase_rad << "}" << (i + 1 < kPoints ? "," : "") << "\n";
  }
  std::cout << "  ]\n}\n";
  return 0;
}
