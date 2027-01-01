#pragma once

#include "trackcam/config.hpp"

namespace trackcam {

class PidController {
public:
    explicit PidController(const PidParams& params = PidParams{});

    void setParams(const PidParams& params);
    const PidParams& params() const { return params_; }
    void reset();

    /**
     * Compute smooth velocity command from tracking error.
     * Applies continuous deadzone shaping, PT1-filtered derivative, and integral anti-windup.
     * @param error_norm Normalized tracking error (e.g. [-1, +1] FOV) scaled by fov_deg.
     * @param fov_scale_deg Degrees represented by error_norm = 1.0 (e.g. 35 deg half-FOV).
     * @param dt_s Control tick period (default 0.005 s @ 200 Hz).
     */
    float update(float error_norm, float fov_scale_deg, float dt_s = MechanicalLimits::kControlDt);

    float integral() const { return integral_; }
    float filteredDerivative() const { return filtered_deriv_; }

private:
    PidParams params_;
    float integral_ = 0.0f;
    float prev_eff_err_ = 0.0f;
    float filtered_deriv_ = 0.0f;
    bool initialized_ = false;
};

} // namespace trackcam
