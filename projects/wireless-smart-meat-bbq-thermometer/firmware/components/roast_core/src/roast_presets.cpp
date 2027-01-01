#include "roast_presets.hpp"

#include <algorithm>

namespace roast {

namespace {

const DonenessPreset kPresets[kPresetCount] = {
    {
        PresetId::STEAK_RARE,
        "steak_rare",
        "Beef Steak · Rare",
        "牛排 · 三分熟",
        52.0f,
        3.0f,
        190.0f,
        250.0f,
        false,
        "Culinary rare (52°C). USDA recommends 62.8°C (145°F) + 3 min rest for whole-muscle beef.",
    },
    {
        PresetId::STEAK_MEDIUM_RARE,
        "steak_medium_rare",
        "Beef Steak · Medium-Rare",
        "牛排 · 五分熟",
        57.0f,
        3.0f,
        180.0f,
        240.0f,
        false,
        "Pull at 54°C for 3°C carryover to 57°C. USDA safe whole-muscle minimum is 62.8°C + 3 min rest.",
    },
    {
        PresetId::STEAK_MEDIUM,
        "steak_medium",
        "Beef Steak · Medium (USDA)",
        "牛排 · 七分熟 (USDA安全)",
        63.0f,
        3.0f,
        175.0f,
        230.0f,
        true,
        "Meets USDA 62.8°C (145°F) whole-muscle beef/pork/lamb safe minimum with 3 min rest.",
    },
    {
        PresetId::STEAK_WELL,
        "steak_well",
        "Beef / Ground Meat · Well Done",
        "全熟牛排 / 肉饼 (USDA安全)",
        71.0f,
        3.0f,
        175.0f,
        220.0f,
        true,
        "Meets USDA 71.1°C (160°F) safe minimum for ground beef & pork.",
    },
    {
        PresetId::PORK_SHOULDER_BBQ,
        "pork_shoulder_bbq",
        "Slow-Smoked Pork Shoulder",
        "慢烤猪肩 / 手撕猪肉",
        93.0f,
        3.0f,
        110.0f,
        135.0f,
        true,
        "Low & slow collagen breakdown target (93°C / 200°F); pull at 90°C and wrap-rest.",
    },
    {
        PresetId::ROAST_CHICKEN,
        "roast_chicken",
        "Roast Chicken / Poultry (USDA)",
        "烤鸡 / 禽类 (USDA 74°C)",
        74.0f,
        3.0f,
        175.0f,
        205.0f,
        true,
        "Mandatory USDA poultry safe internal minimum: 73.9°C (165°F) in thickest breast/thigh.",
    },
    {
        PresetId::SOUS_VIDE_STEAK,
        "sous_vide_steak",
        "Sous-Vide Precision Bath",
        "低温慢煮 · 精准水浴",
        55.0f,
        0.5f,
        54.5f,
        56.5f,
        false,
        "Water bath has negligible carryover (0.5°C margin). Ensure pasteurization time per thickness.",
    },
    {
        PresetId::SALMON_FILLET,
        "salmon_fillet",
        "Roast Salmon / Fish (USDA)",
        "烤三文鱼 / 鱼类 (USDA 63°C)",
        63.0f,
        3.0f,
        175.0f,
        200.0f,
        true,
        "Meets USDA 62.8°C (145°F) finfish safe minimum.",
    },
};

const DonenessPreset kCustomFallback = {
    PresetId::CUSTOM,
    "custom",
    "Custom Target",
    "自定义熟度目标",
    63.0f,
    3.0f,
    120.0f,
    240.0f,
    true,
    "User-defined target temperature and carryover alert margin.",
};

}  // namespace

const DonenessPreset& get_preset(PresetId id) {
    const auto idx = static_cast<size_t>(id);
    if (idx < kPresetCount) {
        return kPresets[idx];
    }
    return kCustomFallback;
}

const DonenessPreset* get_all_presets(size_t& out_count) {
    out_count = kPresetCount;
    return kPresets;
}

PresetId next_preset(PresetId current) {
    const auto idx = static_cast<size_t>(current);
    if (idx >= kPresetCount) {
        return PresetId::STEAK_RARE;
    }
    return static_cast<PresetId>((idx + 1) % kPresetCount);
}

float clamp_custom_target(float temp_c) {
    return std::clamp(temp_c, 30.0f, 280.0f);
}

float clamp_carryover_margin(float margin_c) {
    return std::clamp(margin_c, 0.0f, 10.0f);
}

}  // namespace roast
