#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include "minipsu_types.hpp"

namespace minipsu {

constexpr size_t kPresetCount = 5;

class PresetManager {
public:
    PresetManager();

    const PresetSlot& get(size_t index) const;
    bool update_slot(size_t index, uint16_t voltage_mv, uint16_t current_ma);
    static uint16_t clamp_voltage(uint16_t voltage_mv);
    static uint16_t clamp_current(uint16_t current_ma);

private:
    std::array<PresetSlot, kPresetCount> slots_;
};

}  // namespace minipsu
