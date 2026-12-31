#include "zensand/homing.hpp"

#include <cmath>

namespace zensand {

HomingController::HomingController(const MachineConfig& cfg) : cfg_(cfg) {}

void HomingController::transition(HomingState next) {
    state_ = next;
    phase_elapsed_s_ = 0.0;
    backoff_accum_ = 0.0;
    debounce_active_ = 0;
    debounce_clear_ = 0;
}

void HomingController::start() {
    fault_reason_.clear();
    transition(HomingState::kRhoSeekFast);
}

void HomingController::abort() {
    fault_reason_ = "Homing aborted by user or E-Stop";
    transition(HomingState::kIdle);
}

HomingCommand HomingController::tick(double dt_s, bool hall_theta_active, bool hall_rho_active) {
    HomingCommand cmd{};
    if (dt_s < 0.0) {
        return cmd;
    }

    phase_elapsed_s_ += dt_s;
    const uint8_t req_samples = std::max<uint8_t>(1, cfg_.hall_debounce_samples);

    auto update_debounce = [&](bool active) {
        if (active) {
            if (debounce_active_ < 255) ++debounce_active_;
            debounce_clear_ = 0;
        } else {
            if (debounce_clear_ < 255) ++debounce_clear_;
            debounce_active_ = 0;
        }
    };

    switch (state_) {
        case HomingState::kIdle:
            return cmd;

        case HomingState::kComplete:
            cmd.finished = true;
            return cmd;

        case HomingState::kFaultTimeout:
            cmd.faulted = true;
            return cmd;

        case HomingState::kRhoSeekFast:
            update_debounce(hall_rho_active);
            if (debounce_active_ >= req_samples) {
                transition(HomingState::kRhoBackoff);
                return cmd;
            }
            if (phase_elapsed_s_ > cfg_.home_rho_timeout_s) {
                fault_reason_ = "Rho Hall sensor timeout during fast retract (no mechanical end-stop protection)";
                transition(HomingState::kFaultTimeout);
                cmd.faulted = true;
                return cmd;
            }
            cmd.rho_vel_mm_s = -cfg_.home_fast_speed_mm_s;
            return cmd;

        case HomingState::kRhoBackoff:
            update_debounce(hall_rho_active);
            backoff_accum_ += cfg_.home_fast_speed_mm_s * dt_s;
            if (backoff_accum_ >= cfg_.home_backoff_mm && debounce_clear_ >= req_samples) {
                transition(HomingState::kRhoSeekSlow);
                return cmd;
            }
            if (phase_elapsed_s_ > cfg_.home_rho_timeout_s * 0.5) {
                fault_reason_ = "Rho Hall sensor stuck active during backoff release";
                transition(HomingState::kFaultTimeout);
                cmd.faulted = true;
                return cmd;
            }
            cmd.rho_vel_mm_s = +cfg_.home_fast_speed_mm_s;
            return cmd;

        case HomingState::kRhoSeekSlow:
            update_debounce(hall_rho_active);
            if (debounce_active_ >= req_samples) {
                cmd.zero_rho_counter = true;
                transition(HomingState::kThetaSeekFast);
                return cmd;
            }
            if (phase_elapsed_s_ > cfg_.home_rho_timeout_s * 0.5) {
                fault_reason_ = "Rho Hall sensor timeout during fine slow approach";
                transition(HomingState::kFaultTimeout);
                cmd.faulted = true;
                return cmd;
            }
            cmd.rho_vel_mm_s = -cfg_.home_slow_speed_mm_s;
            return cmd;

        case HomingState::kThetaSeekFast: {
            update_debounce(hall_theta_active);
            if (debounce_active_ >= req_samples) {
                transition(HomingState::kThetaBackoff);
                return cmd;
            }
            if (phase_elapsed_s_ > cfg_.home_theta_timeout_s) {
                fault_reason_ = "Theta Hall sensor timeout during full-rotation search";
                transition(HomingState::kFaultTimeout);
                cmd.faulted = true;
                return cmd;
            }
            cmd.theta_vel_rad_s = +cfg_.home_theta_fast_rad_s;
            return cmd;
        }

        case HomingState::kThetaBackoff: {
            update_debounce(hall_theta_active);
            backoff_accum_ += cfg_.home_theta_fast_rad_s * dt_s;
            if (backoff_accum_ >= cfg_.home_backoff_rad && debounce_clear_ >= req_samples) {
                transition(HomingState::kThetaSeekSlow);
                return cmd;
            }
            if (phase_elapsed_s_ > cfg_.home_theta_timeout_s * 0.3) {
                fault_reason_ = "Theta Hall sensor stuck active during backoff release";
                transition(HomingState::kFaultTimeout);
                cmd.faulted = true;
                return cmd;
            }
            cmd.theta_vel_rad_s = -cfg_.home_theta_fast_rad_s;
            return cmd;
        }

        case HomingState::kThetaSeekSlow: {
            update_debounce(hall_theta_active);
            if (debounce_active_ >= req_samples) {
                cmd.zero_theta_counter = true;
                cmd.finished = true;
                transition(HomingState::kComplete);
                return cmd;
            }
            if (phase_elapsed_s_ > cfg_.home_theta_timeout_s * 0.3) {
                fault_reason_ = "Theta Hall sensor timeout during fine slow approach";
                transition(HomingState::kFaultTimeout);
                cmd.faulted = true;
                return cmd;
            }
            cmd.theta_vel_rad_s = +cfg_.home_theta_slow_rad_s;
            return cmd;
        }
    }
    return cmd;
}

}  // namespace zensand
