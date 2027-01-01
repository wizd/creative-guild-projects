#include "thermal_predictor.hpp"

#include <algorithm>
#include <cmath>

namespace roast {

ThermalPredictor::ThermalPredictor(const PredictorConfig& cfg) : cfg_(cfg) {
    reset();
}

void ThermalPredictor::reset() {
    count_ = 0;
    head_ = 0;
    initialized_a_ = false;
    initialized_b_ = false;
    ema_core_c_ = 0.0f;
    ema_ambient_c_ = 0.0f;
    smoothed_eta_sec_ = -1.0f;
    carryover_latched_ = false;
    target_latched_ = false;
    last_out_ = PredictorOutput{};
    last_out_.target_temp_c = cfg_.target_temp_c;
    last_out_.carryover_pull_temp_c = cfg_.target_temp_c - cfg_.carryover_margin_c;
}

void ThermalPredictor::set_config(const PredictorConfig& cfg) {
    cfg_ = cfg;
    cfg_.target_temp_c = clamp_custom_target(cfg_.target_temp_c);
    cfg_.carryover_margin_c = clamp_carryover_margin(cfg_.carryover_margin_c);
    cfg_.slope_window_samples = std::clamp<uint16_t>(cfg_.slope_window_samples, 5, kMaxWindow);
    // Re-evaluate latch states when user adjusts target upward
    const float pull_temp = cfg_.target_temp_c - cfg_.carryover_margin_c;
    if (initialized_a_ && ema_core_c_ < pull_temp - cfg_.alert_hysteresis_c) {
        carryover_latched_ = false;
        target_latched_ = false;
    } else if (initialized_a_ && ema_core_c_ < cfg_.target_temp_c - cfg_.alert_hysteresis_c) {
        target_latched_ = false;
    }
}

void ThermalPredictor::apply_preset(PresetId id) {
    const auto& p = get_preset(id);
    cfg_.target_temp_c = p.target_temp_c;
    cfg_.carryover_margin_c = p.carryover_margin_c;
    set_config(cfg_);
}

void ThermalPredictor::set_target_temp(float target_temp_c) {
    cfg_.target_temp_c = clamp_custom_target(target_temp_c);
    set_config(cfg_);
}

void ThermalPredictor::set_carryover_margin(float margin_c) {
    cfg_.carryover_margin_c = clamp_carryover_margin(margin_c);
    set_config(cfg_);
}

void ThermalPredictor::set_muted(bool muted) {
    muted_ = muted;
}

float ThermalPredictor::compute_ols_slope_c_per_sec() const {
    const uint16_t win = std::min<uint16_t>(count_, cfg_.slope_window_samples);
    if (win < 4) {
        return 0.0f;
    }

    // Read the most recent `win` points from ring buffer
    double sum_t = 0.0;
    double sum_y = 0.0;
    const uint16_t start = (head_ + kMaxWindow - win) % kMaxWindow;
    const double t0 = ring_[start].t_sec;

    for (uint16_t i = 0; i < win; ++i) {
        const auto& pt = ring_[(start + i) % kMaxWindow];
        const double dt = pt.t_sec - t0;
        sum_t += dt;
        sum_y += static_cast<double>(pt.temp_c);
    }

    const double mean_t = sum_t / static_cast<double>(win);
    const double mean_y = sum_y / static_cast<double>(win);

    double num = 0.0;
    double den = 0.0;
    for (uint16_t i = 0; i < win; ++i) {
        const auto& pt = ring_[(start + i) % kMaxWindow];
        const double dt = (pt.t_sec - t0) - mean_t;
        const double dy = static_cast<double>(pt.temp_c) - mean_y;
        num += dt * dy;
        den += dt * dt;
    }

    if (den < 1e-6) {
        return 0.0f;
    }
    return static_cast<float>(num / den);
}

PredictorOutput ThermalPredictor::update(
    double elapsed_sec,
    const ProbeSample& probe_a_core,
    const ProbeSample& probe_b_ambient) {

    PredictorOutput out{};
    out.target_temp_c = cfg_.target_temp_c;
    out.carryover_pull_temp_c = cfg_.target_temp_c - cfg_.carryover_margin_c;
    out.probe_a_fault = probe_a_core.fault;
    out.probe_b_fault = probe_b_ambient.fault;
    out.probe_b_warning = !probe_b_ambient.valid();

    // Update ambient filter if Probe B is healthy
    if (probe_b_ambient.valid()) {
        if (!initialized_b_) {
            ema_ambient_c_ = probe_b_ambient.temp_c;
            initialized_b_ = true;
        } else {
            ema_ambient_c_ = cfg_.ema_alpha * probe_b_ambient.temp_c + (1.0f - cfg_.ema_alpha) * ema_ambient_c_;
        }
    }
    out.ambient_filtered_c = ema_ambient_c_;

    // Probe A (Core) fault immediately puts FSM in FAULT state and triggers fault buzzer
    if (!probe_a_core.valid()) {
        out.core_filtered_c = ema_core_c_;
        out.state = CookState::FAULT;
        out.eta_seconds = -1;
        out.buzzer_active = !muted_;
        last_out_ = out;
        return out;
    }

    // Update EMA core temperature
    if (!initialized_a_) {
        ema_core_c_ = probe_a_core.temp_c;
        initialized_a_ = true;
    } else {
        ema_core_c_ = cfg_.ema_alpha * probe_a_core.temp_c + (1.0f - cfg_.ema_alpha) * ema_core_c_;
    }
    out.core_filtered_c = ema_core_c_;

    // Push into sliding OLS ring buffer
    ring_[head_] = SamplePoint{elapsed_sec, ema_core_c_};
    head_ = (head_ + 1) % kMaxWindow;
    if (count_ < kMaxWindow) {
        ++count_;
    }

    const float slope_per_sec = compute_ols_slope_c_per_sec();
    const float slope_per_min = slope_per_sec * 60.0f;
    out.slope_c_per_min = slope_per_min;

    const float pull_temp = out.carryover_pull_temp_c;

    // Carryover Cooking early-warning & final-target state machine with 0.5°C hysteresis
    if (ema_core_c_ >= cfg_.target_temp_c) {
        target_latched_ = true;
        carryover_latched_ = true;
    } else if (target_latched_ && ema_core_c_ < cfg_.target_temp_c - cfg_.alert_hysteresis_c) {
        target_latched_ = false;
    }

    if (ema_core_c_ >= pull_temp) {
        carryover_latched_ = true;
    } else if (carryover_latched_ && ema_core_c_ < pull_temp - cfg_.alert_hysteresis_c) {
        carryover_latched_ = false;
    }

    // Detect BBQ evaporative stall (core 62-76°C, oven/smoker >= 95°C, near-zero slope)
    const bool ambient_hot = initialized_b_ && probe_b_ambient.valid() && ema_ambient_c_ >= 95.0f;
    if (count_ >= 10 && ambient_hot && ema_core_c_ >= 62.0f && ema_core_c_ <= 76.0f &&
        slope_per_min < cfg_.min_valid_slope_c_per_min) {
        out.stall_detected = true;
    }

    // Determine cook state and ETA to pull_temp (carryover pull-from-heat point)
    if (target_latched_) {
        out.state = CookState::TARGET_REACHED;
        out.eta_seconds = 0;
        out.buzzer_active = !muted_;
    } else if (carryover_latched_) {
        out.state = CookState::CARRYOVER_ALERT;
        out.eta_seconds = 0;
        out.buzzer_active = !muted_;
    } else {
        const float remaining_c = std::max(0.0f, pull_temp - ema_core_c_);
        if (count_ < 5 || slope_per_min < cfg_.min_valid_slope_c_per_min) {
            out.state = (initialized_b_ && ema_ambient_c_ > ema_core_c_ + 10.0f)
                            ? CookState::COOKING
                            : CookState::PREHEATING;
            out.eta_seconds = -1;
        } else {
            out.state = CookState::COOKING;
            const double eta_linear = static_cast<double>(remaining_c) / static_cast<double>(slope_per_sec);
            double eta_est = eta_linear;

            // Blend Newton asymptotic heat-conduction damping when ambient is solidly above pull temp
            if (initialized_b_ && probe_b_ambient.valid() &&
                ema_ambient_c_ > ema_core_c_ + 5.0f &&
                ema_ambient_c_ > pull_temp + 2.0f) {
                const double head_now = static_cast<double>(ema_ambient_c_ - ema_core_c_);
                const double head_pull = static_cast<double>(ema_ambient_c_ - pull_temp);
                const double tau = head_now / static_cast<double>(slope_per_sec);
                const double eta_newton = tau * std::log(head_now / head_pull);
                if (std::isfinite(eta_newton) && eta_newton > 0.0) {
                    eta_est = 0.65 * eta_newton + 0.35 * eta_linear;
                }
            }

            eta_est = std::clamp(eta_est, 1.0, static_cast<double>(cfg_.max_eta_seconds));
            if (smoothed_eta_sec_ < 0.0f) {
                smoothed_eta_sec_ = static_cast<float>(eta_est);
            } else {
                smoothed_eta_sec_ = 0.30f * static_cast<float>(eta_est) + 0.70f * smoothed_eta_sec_;
            }
            out.eta_seconds = static_cast<int32_t>(std::lround(smoothed_eta_sec_));
        }
        out.buzzer_active = false;
    }

    last_out_ = out;
    return out;
}

}  // namespace roast
