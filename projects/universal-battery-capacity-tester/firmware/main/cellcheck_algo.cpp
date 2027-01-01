#include "cellcheck_algo.h"

#include <algorithm>
#include <cmath>
#include <cstring>

namespace cellcheck {

const char* chemistry_to_str(Chemistry c) {
    switch (c) {
        case Chemistry::NIMH_1V2: return "NIMH_1V2";
        case Chemistry::ALKALINE_1V5: return "ALKALINE_1V5";
        case Chemistry::LIFEPO4_3V2: return "LIFEPO4_3V2";
        case Chemistry::LIION_3V7: return "LIION_3V7";
        default: return "UNKNOWN";
    }
}

Chemistry str_to_chemistry(const char* s) {
    if (!s) return Chemistry::UNKNOWN;
    if (std::strcmp(s, "NIMH_1V2") == 0) return Chemistry::NIMH_1V2;
    if (std::strcmp(s, "ALKALINE_1V5") == 0) return Chemistry::ALKALINE_1V5;
    if (std::strcmp(s, "LIFEPO4_3V2") == 0) return Chemistry::LIFEPO4_3V2;
    if (std::strcmp(s, "LIION_3V7") == 0) return Chemistry::LIION_3V7;
    return Chemistry::UNKNOWN;
}

const char* state_to_str(ChannelState s) {
    switch (s) {
        case ChannelState::EMPTY: return "EMPTY";
        case ChannelState::REVERSE_POLARITY: return "REVERSE_POLARITY";
        case ChannelState::DETECTING: return "DETECTING";
        case ChannelState::IR_MEASURING: return "IR_MEASURING";
        case ChannelState::DISCHARGING: return "DISCHARGING";
        case ChannelState::DONE: return "DONE";
        case ChannelState::FAULT_OVERTEMP: return "FAULT_OVERTEMP";
        case ChannelState::FAULT_OVERCURRENT: return "FAULT_OVERCURRENT";
        default: return "EMPTY";
    }
}

const char* grade_to_str(HealthGrade g) {
    switch (g) {
        case HealthGrade::GRADE_A: return "A";
        case HealthGrade::GRADE_B: return "B";
        case HealthGrade::GRADE_C: return "C";
        case HealthGrade::SCRAP: return "SCRAP";
        default: return "PENDING";
    }
}

ChemistryProfile get_chemistry_profile(Chemistry c) {
    switch (c) {
        case Chemistry::NIMH_1V2:
            return {c, "NiMH 1.2V", 0.90f, 0.50f, 0.10f, 0.50f, 2000.0f, 80.0f, 150.0f, 260.0f};
        case Chemistry::ALKALINE_1V5:
            return {c, "Alkaline 1.5V", 0.90f, 0.30f, 0.10f, 0.30f, 2200.0f, 200.0f, 350.0f, 550.0f};
        case Chemistry::LIFEPO4_3V2:
            return {c, "LiFePO4 3.2V", 2.50f, 0.50f, 0.10f, 0.50f, 1500.0f, 65.0f, 120.0f, 200.0f};
        case Chemistry::LIION_3V7:
            return {c, "Li-ion 3.7V", 3.00f, 0.80f, 0.10f, 0.50f, 2600.0f, 60.0f, 110.0f, 180.0f};
        default:
            return {Chemistry::UNKNOWN, "Unknown", 0.90f, 0.30f, 0.10f, 0.30f, 1000.0f, 100.0f, 200.0f, 350.0f};
    }
}

float ntc_voltage_ratio_to_celsius(float v_ratio, float r_pullup_ohm, float r0_ohm, float beta) {
    if (v_ratio <= 0.005f) return 125.0f;   // Shorted NTC -> fail-safe high temp
    if (v_ratio >= 0.995f) return -40.0f;   // Open NTC
    const float r_ntc = r_pullup_ohm * (v_ratio / (1.0f - v_ratio));
    constexpr float kT0Kelvin = 298.15f;  // 25.0 C
    const float inv_t = (1.0f / kT0Kelvin) + (1.0f / beta) * std::log(r_ntc / r0_ohm);
    return (1.0f / inv_t) - 273.15f;
}

uint8_t compute_fan_pwm_percent(float max_temp_c) {
    if (max_temp_c < 35.0f) return 0;
    if (max_temp_c >= 55.0f) return 100;
    const float pct = 30.0f + ((max_temp_c - 35.0f) / 20.0f) * 70.0f;
    return static_cast<uint8_t>(std::round(std::clamp(pct, 30.0f, 100.0f)));
}

float clamp_current_a(float current_a) {
    return std::clamp(current_a, kMinCurrentA, kMaxCurrentA);
}

Chemistry detect_chemistry(float ocv_v, float ir_mohm) {
    if (ocv_v < kEmptyThresholdV) return Chemistry::UNKNOWN;
    if (ocv_v >= 3.55f && ocv_v <= 4.35f) return Chemistry::LIION_3V7;
    if (ocv_v >= 2.60f && ocv_v < 3.55f) return Chemistry::LIFEPO4_3V2;
    if (ocv_v >= 1.46f && ocv_v <= 1.75f) return Chemistry::ALKALINE_1V5;
    if (ocv_v >= 0.85f && ocv_v < 1.46f) {
        // Partially depleted Alkaline exhibits much higher DC-IR than NiMH
        if (ir_mohm > 200.0f) return Chemistry::ALKALINE_1V5;
        return Chemistry::NIMH_1V2;
    }
    return Chemistry::UNKNOWN;
}

float compute_two_step_dc_ir_mohm(float v_low_v, float i_low_a,
                                  float v_high_v, float i_high_a,
                                  float contact_tare_mohm) {
    const float di = i_high_a - i_low_a;
    if (di < 0.05f) return -1.0f;
    const float dv = v_low_v - v_high_v;
    if (dv < 0.0f) return -1.0f;
    const float raw_mohm = (dv / di) * 1000.0f;
    return std::max(0.0f, raw_mohm - contact_tare_mohm);
}

float median_filter(const float* samples, size_t count) {
    if (!samples || count == 0) return 0.0f;
    float buf[16];
    const size_t n = std::min<size_t>(count, 16);
    for (size_t i = 0; i < n; ++i) buf[i] = samples[i];
    std::sort(buf, buf + n);
    if (n % 2 == 1) return buf[n / 2];
    return 0.5f * (buf[n / 2 - 1] + buf[n / 2]);
}

HealthGrade evaluate_health_grade(Chemistry chem, float measured_mah,
                                  float ir_mohm, float nominal_mah_override) {
    if (chem == Chemistry::UNKNOWN) return HealthGrade::PENDING;
    const ChemistryProfile prof = get_chemistry_profile(chem);
    const float nom = (nominal_mah_override > 10.0f) ? nominal_mah_override : prof.nominal_mah;
    const float cap_ratio = measured_mah / nom;

    if (cap_ratio < 0.45f || ir_mohm > prof.ir_warn_max_mohm) return HealthGrade::SCRAP;
    if (cap_ratio >= 0.85f && ir_mohm <= prof.ir_good_max_mohm) return HealthGrade::GRADE_A;
    if (cap_ratio >= 0.65f && ir_mohm <= prof.ir_fair_max_mohm) return HealthGrade::GRADE_B;
    return HealthGrade::GRADE_C;
}

ChannelController::ChannelController(uint8_t ch_index) {
    snap_.ch = ch_index;
    reset();
}

void ChannelController::reset() {
    const uint8_t ch = snap_.ch;
    snap_ = ChannelSnapshot{};
    snap_.ch = ch;
    cfg_.chem_locked = false;
    ir_phase_ = IrSubPhase::IDLE;
    ir_timer_ms_ = 0;
    ir_sample_count_ = 0;
    ir_only_mode_ = false;
    undervolt_streak_ = 0;
    overcurrent_streak_ = 0;
    has_prev_sample_ = false;
}

void ChannelController::set_contact_tare_mohm(float tare_mohm) {
    cfg_.contact_tare_mohm = std::max(0.0f, tare_mohm);
}

void ChannelController::set_target_current(float current_a) {
    cfg_.target_current_a = clamp_current_a(current_a);
    snap_.target_current_a = cfg_.target_current_a;
}

void ChannelController::start_test(float requested_current_a, Chemistry forced_chem,
                                   float nominal_mah_override) {
    if (snap_.state == ChannelState::FAULT_OVERTEMP || snap_.state == ChannelState::REVERSE_POLARITY) {
        return;  // Must clear fault first
    }
    snap_.capacity_mah = 0.0f;
    snap_.energy_wh = 0.0f;
    snap_.elapsed_ms = 0;
    snap_.grade = HealthGrade::PENDING;
    undervolt_streak_ = 0;
    overcurrent_streak_ = 0;
    has_prev_sample_ = false;
    ir_only_mode_ = false;

    if (forced_chem != Chemistry::UNKNOWN) {
        snap_.chem = forced_chem;
        cfg_.chem_locked = true;
        const ChemistryProfile prof = get_chemistry_profile(forced_chem);
        cfg_.cutoff_v = prof.cutoff_v;
        cfg_.nominal_mah = (nominal_mah_override > 10.0f) ? nominal_mah_override : prof.nominal_mah;
        cfg_.target_current_a = (requested_current_a >= kMinCurrentA)
                                    ? clamp_current_a(requested_current_a)
                                    : prof.default_current_a;
    } else {
        cfg_.chem_locked = false;
        cfg_.nominal_mah = nominal_mah_override;
        cfg_.target_current_a = (requested_current_a >= kMinCurrentA)
                                    ? clamp_current_a(requested_current_a)
                                    : 0.0f;  // Will adopt chemistry default after detect
    }
    snap_.target_current_a = cfg_.target_current_a;
    snap_.state = ChannelState::DETECTING;
}

void ChannelController::trigger_ir_only() {
    if (snap_.state == ChannelState::FAULT_OVERTEMP || snap_.state == ChannelState::REVERSE_POLARITY) {
        return;
    }
    ir_only_mode_ = true;
    snap_.state = ChannelState::DETECTING;
}

void ChannelController::stop_test() {
    if (snap_.state == ChannelState::DISCHARGING || snap_.state == ChannelState::IR_MEASURING ||
        snap_.state == ChannelState::DETECTING) {
        if (snap_.capacity_mah > 0.0f && snap_.chem != Chemistry::UNKNOWN) {
            snap_.grade = evaluate_health_grade(snap_.chem, snap_.capacity_mah,
                                                snap_.ir_mohm, cfg_.nominal_mah);
        }
        snap_.state = ChannelState::DONE;
    }
    snap_.target_current_a = 0.0f;
    ir_phase_ = IrSubPhase::IDLE;
}

float ChannelController::step(float measured_v, float measured_i_a, float temp_c, uint32_t dt_ms) {
    snap_.voltage_v = measured_v;
    snap_.current_a = measured_i_a;
    snap_.temp_c = temp_c;

    // 1. Hardware-priority Reverse Polarity protection
    if (measured_v <= kReversePolarityThresholdV) {
        snap_.state = ChannelState::REVERSE_POLARITY;
        snap_.target_current_a = 0.0f;
        ir_phase_ = IrSubPhase::IDLE;
        return 0.0f;
    }
    if (snap_.state == ChannelState::REVERSE_POLARITY && measured_v >= 0.0f) {
        snap_.state = ChannelState::EMPTY;
    }

    // 2. Hardware-priority NTC Over-Temperature protection with hysteresis
    if (temp_c >= kOverTempTripC) {
        snap_.state = ChannelState::FAULT_OVERTEMP;
        snap_.target_current_a = 0.0f;
        ir_phase_ = IrSubPhase::IDLE;
        return 0.0f;
    }
    if (snap_.state == ChannelState::FAULT_OVERTEMP) {
        if (temp_c <= kOverTempRecoverC) {
            snap_.state = (measured_v < kEmptyThresholdV) ? ChannelState::EMPTY : ChannelState::DONE;
        }
        return 0.0f;
    }

    // 3. Cell removal detection
    if (measured_v < kEmptyThresholdV && snap_.state != ChannelState::DONE) {
        snap_.state = ChannelState::EMPTY;
        snap_.chem = Chemistry::UNKNOWN;
        snap_.target_current_a = 0.0f;
        ir_phase_ = IrSubPhase::IDLE;
        return 0.0f;
    }

    // 4. Main Finite State Machine
    switch (snap_.state) {
        case ChannelState::EMPTY:
        case ChannelState::DONE:
        case ChannelState::FAULT_OVERCURRENT:
            if (snap_.state == ChannelState::EMPTY && measured_v >= kEmptyThresholdV) {
                snap_.chem = detect_chemistry(measured_v);
            }
            return 0.0f;

        case ChannelState::DETECTING: {
            if (!cfg_.chem_locked) {
                snap_.chem = detect_chemistry(measured_v);
            }
            if (snap_.chem == Chemistry::UNKNOWN) {
                snap_.state = ChannelState::EMPTY;
                return 0.0f;
            }
            const ChemistryProfile prof = get_chemistry_profile(snap_.chem);
            cfg_.cutoff_v = prof.cutoff_v;
            if (cfg_.nominal_mah < 10.0f) cfg_.nominal_mah = prof.nominal_mah;
            if (cfg_.target_current_a < kMinCurrentA) cfg_.target_current_a = prof.default_current_a;
            snap_.target_current_a = cfg_.target_current_a;

            // Transition into two-step DC-IR pulse measurement
            snap_.state = ChannelState::IR_MEASURING;
            ir_phase_ = IrSubPhase::LOW_PULSE;
            ir_timer_ms_ = 0;
            ir_sample_count_ = 0;
            return prof.ir_pulse_low_a;
        }

        case ChannelState::IR_MEASURING: {
            const ChemistryProfile prof = get_chemistry_profile(snap_.chem);
            ir_timer_ms_ += dt_ms;
            if (ir_phase_ == IrSubPhase::LOW_PULSE) {
                if (ir_timer_ms_ >= 50 && ir_sample_count_ < 8) {
                    ir_v_low_samples_[ir_sample_count_++] = measured_v;
                }
                if (ir_timer_ms_ >= 150) {
                    ir_v_low_v_ = (ir_sample_count_ > 0)
                                      ? median_filter(ir_v_low_samples_, ir_sample_count_)
                                      : measured_v;
                    ir_i_low_a_ = (measured_i_a > 0.01f) ? measured_i_a : prof.ir_pulse_low_a;
                    ir_phase_ = IrSubPhase::HIGH_PULSE;
                    ir_timer_ms_ = 0;
                    ir_sample_count_ = 0;
                    return prof.ir_pulse_high_a;
                }
                return prof.ir_pulse_low_a;
            }
            if (ir_phase_ == IrSubPhase::HIGH_PULSE) {
                if (ir_timer_ms_ >= 50 && ir_sample_count_ < 8) {
                    ir_v_high_samples_[ir_sample_count_++] = measured_v;
                }
                if (ir_timer_ms_ >= 150) {
                    const float v_high = (ir_sample_count_ > 0)
                                             ? median_filter(ir_v_high_samples_, ir_sample_count_)
                                             : measured_v;
                    const float i_high = (measured_i_a > 0.01f) ? measured_i_a : prof.ir_pulse_high_a;
                    const float ir = compute_two_step_dc_ir_mohm(
                        ir_v_low_v_, ir_i_low_a_, v_high, i_high, cfg_.contact_tare_mohm);
                    if (ir >= 0.0f) {
                        snap_.ir_mohm = ir;
                        // Refine NiMH vs depleted Alkaline distinction using measured IR
                        if (!cfg_.chem_locked && snap_.chem == Chemistry::NIMH_1V2 && ir > 200.0f) {
                            snap_.chem = Chemistry::ALKALINE_1V5;
                            const ChemistryProfile alk = get_chemistry_profile(snap_.chem);
                            cfg_.cutoff_v = alk.cutoff_v;
                            cfg_.nominal_mah = alk.nominal_mah;
                        }
                    }
                    ir_phase_ = IrSubPhase::IDLE;
                    if (ir_only_mode_) {
                        snap_.state = ChannelState::DONE;
                        return 0.0f;
                    }
                    snap_.state = ChannelState::DISCHARGING;
                    has_prev_sample_ = false;
                    return cfg_.target_current_a;
                }
                return prof.ir_pulse_high_a;
            }
            return 0.0f;
        }

        case ChannelState::DISCHARGING: {
            // Over-current safety watchdog (> 1.25A for 3 consecutive ticks)
            if (measured_i_a > kMaxCurrentA * 1.25f) {
                if (++overcurrent_streak_ >= 3) {
                    snap_.state = ChannelState::FAULT_OVERCURRENT;
                    snap_.target_current_a = 0.0f;
                    return 0.0f;
                }
            } else {
                overcurrent_streak_ = 0;
            }

            // Trapezoidal integration of mAh and Wh
            const float dt_hr = static_cast<float>(dt_ms) / 3600000.0f;
            if (has_prev_sample_) {
                const float avg_i_ma = 0.5f * (prev_i_ + measured_i_a) * 1000.0f;
                const float avg_p_w = 0.5f * (prev_v_ * prev_i_ + measured_v * measured_i_a);
                snap_.capacity_mah += avg_i_ma * dt_hr;
                snap_.energy_wh += avg_p_w * dt_hr;
            } else {
                snap_.capacity_mah += (measured_i_a * 1000.0f) * dt_hr;
                snap_.energy_wh += (measured_v * measured_i_a) * dt_hr;
                has_prev_sample_ = true;
            }
            prev_v_ = measured_v;
            prev_i_ = measured_i_a;
            snap_.elapsed_ms += dt_ms;

            // Safe cutoff voltage check with 3-tick debounce
            if (measured_v <= cfg_.cutoff_v) {
                if (++undervolt_streak_ >= kCutoffDebounceTicks) {
                    snap_.grade = evaluate_health_grade(
                        snap_.chem, snap_.capacity_mah, snap_.ir_mohm, cfg_.nominal_mah);
                    snap_.state = ChannelState::DONE;
                    snap_.target_current_a = 0.0f;
                    return 0.0f;
                }
            } else {
                undervolt_streak_ = 0;
            }
            return cfg_.target_current_a;
        }

        default:
            return 0.0f;
    }
}

}  // namespace cellcheck
