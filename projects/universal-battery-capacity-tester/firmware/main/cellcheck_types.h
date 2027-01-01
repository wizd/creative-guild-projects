#pragma once

#include <cstdint>

namespace cellcheck {

constexpr int kNumChannels = 4;

enum class Chemistry : uint8_t {
    UNKNOWN = 0,
    NIMH_1V2,
    ALKALINE_1V5,
    LIFEPO4_3V2,
    LIION_3V7,
};

enum class ChannelState : uint8_t {
    EMPTY = 0,
    REVERSE_POLARITY,
    DETECTING,
    IR_MEASURING,
    DISCHARGING,
    DONE,
    FAULT_OVERTEMP,
    FAULT_OVERCURRENT,
};

enum class HealthGrade : uint8_t {
    PENDING = 0,
    GRADE_A,
    GRADE_B,
    GRADE_C,
    SCRAP,
};

struct ChemistryProfile {
    Chemistry chem;
    const char* name;
    float cutoff_v;
    float default_current_a;
    float ir_pulse_low_a;
    float ir_pulse_high_a;
    float nominal_mah;
    float ir_good_max_mohm;
    float ir_fair_max_mohm;
    float ir_warn_max_mohm;
};

struct ChannelConfig {
    float target_current_a = 0.50f;
    float cutoff_v = 0.90f;
    float nominal_mah = 2000.0f;
    float contact_tare_mohm = 12.0f;  // Calibrated sled + MOSFET Rds(on) tare
    bool chem_locked = false;
};

struct ChannelSnapshot {
    uint8_t ch = 1;  // 1..4
    ChannelState state = ChannelState::EMPTY;
    Chemistry chem = Chemistry::UNKNOWN;
    HealthGrade grade = HealthGrade::PENDING;
    float voltage_v = 0.0f;
    float current_a = 0.0f;
    float target_current_a = 0.0f;
    float ir_mohm = 0.0f;
    float capacity_mah = 0.0f;
    float energy_wh = 0.0f;
    float temp_c = 25.0f;
    uint32_t elapsed_ms = 0;
};

const char* chemistry_to_str(Chemistry c);
Chemistry str_to_chemistry(const char* s);
const char* state_to_str(ChannelState s);
const char* grade_to_str(HealthGrade g);
ChemistryProfile get_chemistry_profile(Chemistry c);

}  // namespace cellcheck
