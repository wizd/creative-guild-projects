#include "preset_manager.hpp"

#include <algorithm>
#include "minipsu_config.hpp"

namespace minipsu {

PresetManager::PresetManager()
    : slots_{{
          {"3.3V Logic", 3300, 1500},
          {"5.0V USB", 5000, 2000},
          {"9.0V QC/Audio", 9000, 2000},
          {"12.0V Bench", 12000, 3000},
          {"19.0V Laptop", 19000, 3000},
      }} {}

const PresetSlot& PresetManager::get(size_t index) const {
    return slots_[index < kPresetCount ? index : 0];
}

bool PresetManager::update_slot(size_t index, uint16_t voltage_mv, uint16_t current_ma) {
    if (index >= kPresetCount) {
        return false;
    }
    slots_[index].voltage_mv = clamp_voltage(voltage_mv);
    slots_[index].current_ma = clamp_current(current_ma);
    return true;
}

uint16_t PresetManager::clamp_voltage(uint16_t voltage_mv) {
    return std::clamp(voltage_mv, kMinVoltageMv, kMaxVoltageMv);
}

uint16_t PresetManager::clamp_current(uint16_t current_ma) {
    return std::clamp(current_ma, kMinCurrentMa, kMaxCurrentMa);
}

}  // namespace minipsu
