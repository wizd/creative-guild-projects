#pragma once

#include <cstddef>
#include <cstdint>

namespace roast {

enum class PresetId : uint8_t {
    STEAK_RARE = 0,
    STEAK_MEDIUM_RARE = 1,
    STEAK_MEDIUM = 2,
    STEAK_WELL = 3,
    PORK_SHOULDER_BBQ = 4,
    ROAST_CHICKEN = 5,
    SOUS_VIDE_STEAK = 6,
    SALMON_FILLET = 7,
    CUSTOM = 255
};

struct DonenessPreset {
    PresetId id;
    const char* key;
    const char* name_en;
    const char* name_zh;
    float target_temp_c;
    float carryover_margin_c;
    float recommended_ambient_min_c;
    float recommended_ambient_max_c;
    bool usda_minimum_met;
    const char* safety_note;
};

constexpr size_t kPresetCount = 8;

const DonenessPreset& get_preset(PresetId id);
const DonenessPreset* get_all_presets(size_t& out_count);
PresetId next_preset(PresetId current);
float clamp_custom_target(float temp_c);
float clamp_carryover_margin(float margin_c);

}  // namespace roast
