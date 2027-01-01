#pragma once

#include <cstddef>
#include <cstdint>

#include "cellcheck_types.h"

namespace cellcheck {

constexpr float kMinCurrentA = 0.10f;
constexpr float kMaxCurrentA = 1.00f;
constexpr float kReversePolarityThresholdV = -0.05f;
constexpr float kEmptyThresholdV = 0.25f;
constexpr float kOverTempTripC = 65.0f;
constexpr float kOverTempRecoverC = 50.0f;
constexpr uint8_t kCutoffDebounceTicks = 3;

/// Convert raw NTC voltage divider reading (V_ntc / V_ref) to Celsius using Steinhart-Hart Beta equation.
/// Circuit: +3V3 -> R_pullup (10k) -> V_ntc -> NTC (10k @ 25C, Beta=3950) -> GND.
float ntc_voltage_ratio_to_celsius(float v_ratio, float r_pullup_ohm = 10000.0f,
                                   float r0_ohm = 10000.0f, float beta = 3950.0f);

/// Compute 5V cooling fan duty percentage (0..100%) from maximum channel temperature.
uint8_t compute_fan_pwm_percent(float max_temp_c);

/// Clamp discharge current setpoint to safe hardware range [0.10A, 1.00A].
float clamp_current_a(float current_a);

/// Auto-detect battery chemistry from open-circuit voltage (and optional measured DC-IR).
Chemistry detect_chemistry(float ocv_v, float ir_mohm = -1.0f);

/// Compute two-step pulse DC internal resistance in milliohms.
/// Returns negative value (-1.0f) if current delta is invalid (< 0.05A) or voltage rose.
float compute_two_step_dc_ir_mohm(float v_low_v, float i_low_a,
                                  float v_high_v, float i_high_a,
                                  float contact_tare_mohm = 0.0f);

/// Median filter for up to 16 ADC samples during pulse settling.
float median_filter(const float* samples, size_t count);

/// Evaluate battery health grade (A / B / C / SCRAP) from capacity ratio and DC-IR.
HealthGrade evaluate_health_grade(Chemistry chem, float measured_mah,
                                  float ir_mohm, float nominal_mah_override = 0.0f);

/// Per-channel deterministic state machine controlling IR pulse, CC discharge, and safety cutoffs.
class ChannelController {
public:
    explicit ChannelController(uint8_t ch_index);

    void reset();
    void start_test(float requested_current_a = 0.0f, Chemistry forced_chem = Chemistry::UNKNOWN,
                    float nominal_mah_override = 0.0f);
    void stop_test();
    void trigger_ir_only();
    void set_target_current(float current_a);
    void set_contact_tare_mohm(float tare_mohm);

    /// Advance FSM by dt_ms using real measured voltage (V), actual current (A), and NTC temperature (C).
    /// Returns the commanded constant-current load setpoint (A) to drive the MOSFET DAC/PWM.
    float step(float measured_v, float measured_i_a, float temp_c, uint32_t dt_ms);

    const ChannelSnapshot& snapshot() const { return snap_; }

private:
    enum class IrSubPhase : uint8_t {
        IDLE = 0,
        LOW_PULSE,
        HIGH_PULSE,
    };

    ChannelSnapshot snap_{};
    ChannelConfig cfg_{};
    IrSubPhase ir_phase_ = IrSubPhase::IDLE;
    uint32_t ir_timer_ms_ = 0;
    float ir_v_low_samples_[8]{};
    float ir_v_high_samples_[8]{};
    size_t ir_sample_count_ = 0;
    float ir_v_low_v_ = 0.0f;
    float ir_i_low_a_ = 0.0f;
    bool ir_only_mode_ = false;
    uint8_t undervolt_streak_ = 0;
    uint8_t overcurrent_streak_ = 0;
    float prev_v_ = 0.0f;
    float prev_i_ = 0.0f;
    bool has_prev_sample_ = false;
};

}  // namespace cellcheck
