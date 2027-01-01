#include "trackcam/pid_controller.hpp"
#include <algorithm>
#include <cmath>

namespace trackcam {

PidController::PidController(const PidParams& params) : params_(params) {}

void PidController::setParams(const PidParams& params) {
    params_ = params;
    params_.deadzone = std::clamp(params_.deadzone, 0.0f, 0.25f);
    params_.deriv_alpha = std::clamp(params_.deriv_alpha, 0.02f, 1.0f);
    params_.integral_limit = std::max(0.0f, params_.integral_limit);
    params_.output_limit = std::max(1.0f, params_.output_limit);
}

void PidController::reset() {
    integral_ = 0.0f;
    prev_eff_err_ = 0.0f;
    filtered_deriv_ = 0.0f;
    initialized_ = false;
}

float PidController::update(float error_norm, float fov_scale_deg, float dt_s) {
    if (!std::isfinite(error_norm) || !std::isfinite(fov_scale_deg) || dt_s <= 0.0f) {
        return 0.0f;
    }

    const float clamped_norm = std::clamp(error_norm, -1.5f, 1.5f);
    const float abs_norm = std::fabs(clamped_norm);

    // Continuous deadzone shaping: zero command inside deadzone, smooth ramp outside
    float eff_norm = 0.0f;
    if (abs_norm > params_.deadzone) {
        eff_norm = (clamped_norm > 0.0f) ? (clamped_norm - params_.deadzone)
                                         : (clamped_norm + params_.deadzone);
    }

    const float eff_deg = eff_norm * fov_scale_deg;

    // Integral with anti-windup and gentle decay inside deadzone to prevent steady-state creep
    if (eff_deg == 0.0f) {
        integral_ *= std::max(0.0f, 1.0f - 4.0f * dt_s);
        if (std::fabs(integral_) < 1e-4f) {
            integral_ = 0.0f;
        }
    } else {
        integral_ += eff_deg * dt_s;
        integral_ = std::clamp(integral_, -params_.integral_limit, params_.integral_limit);
    }

    // PT1 low-pass filtered derivative (suppresses single-frame vision jitter)
    float raw_deriv = 0.0f;
    if (initialized_) {
        raw_deriv = (eff_deg - prev_eff_err_) / dt_s;
    } else {
        initialized_ = true;
    }
    filtered_deriv_ += params_.deriv_alpha * (raw_deriv - filtered_deriv_);
    prev_eff_err_ = eff_deg;

    const float cmd = params_.kp * eff_deg + params_.ki * integral_ + params_.kd * filtered_deriv_;
    return std::clamp(cmd, -params_.output_limit, params_.output_limit);
}

} // namespace trackcam
