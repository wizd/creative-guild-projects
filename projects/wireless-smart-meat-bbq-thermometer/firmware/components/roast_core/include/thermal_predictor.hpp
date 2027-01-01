#pragma once

#include <cstdint>
#include "roast_presets.hpp"
#include "sensor_frontend.hpp"

namespace roast {

enum class CookState : uint8_t {
    IDLE = 0,
    PREHEATING = 1,
    COOKING = 2,
    CARRYOVER_ALERT = 3,
    TARGET_REACHED = 4,
    FAULT = 5
};

struct PredictorConfig {
    float target_temp_c = 57.0f;
    float carryover_margin_c = 3.0f;    // Pull from heat 3.0°C before final target
    float alert_hysteresis_c = 0.5f;    // Prevents buzzer chattering near threshold
    float ema_alpha = 0.25f;            // Smoothing factor for core temperature
    uint16_t slope_window_samples = 60; // Rolling OLS regression window
    float min_valid_slope_c_per_min = 0.05f;
    int32_t max_eta_seconds = 43200;    // 12 hours upper bound
};

struct PredictorOutput {
    float core_filtered_c = 0.0f;
    float ambient_filtered_c = 0.0f;
    float target_temp_c = 57.0f;
    float carryover_pull_temp_c = 54.0f;
    float slope_c_per_min = 0.0f;
    int32_t eta_seconds = -1;           // -1 = unavailable/stalled, 0 = pull now/done
    CookState state = CookState::IDLE;
    bool stall_detected = false;
    bool buzzer_active = false;
    bool probe_b_warning = false;
    ProbeFault probe_a_fault = ProbeFault::OK;
    ProbeFault probe_b_fault = ProbeFault::OK;
};

class ThermalPredictor {
public:
    static constexpr uint16_t kMaxWindow = 120;

    explicit ThermalPredictor(const PredictorConfig& cfg = PredictorConfig{});

    void reset();
    void set_config(const PredictorConfig& cfg);
    void apply_preset(PresetId id);
    void set_target_temp(float target_temp_c);
    void set_carryover_margin(float margin_c);
    void set_muted(bool muted);
    bool is_muted() const { return muted_; }
    const PredictorConfig& config() const { return cfg_; }
    const PredictorOutput& last_output() const { return last_out_; }

    /// Ingest a dual-probe sample at timestamp `elapsed_sec` (monotonic cook clock).
    PredictorOutput update(double elapsed_sec, const ProbeSample& probe_a_core, const ProbeSample& probe_b_ambient);

private:
    struct SamplePoint {
        double t_sec;
        float temp_c;
    };

    float compute_ols_slope_c_per_sec() const;

    PredictorConfig cfg_;
    PredictorOutput last_out_;
    SamplePoint ring_[kMaxWindow]{};
    uint16_t count_ = 0;
    uint16_t head_ = 0;
    bool initialized_a_ = false;
    bool initialized_b_ = false;
    float ema_core_c_ = 0.0f;
    float ema_ambient_c_ = 0.0f;
    float smoothed_eta_sec_ = -1.0f;
    bool carryover_latched_ = false;
    bool target_latched_ = false;
    bool muted_ = false;
};

}  // namespace roast
