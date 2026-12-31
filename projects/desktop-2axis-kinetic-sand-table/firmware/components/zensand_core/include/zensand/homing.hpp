#pragma once

#include <cstdint>
#include <string>

#include "zensand/config.hpp"

namespace zensand {

enum class HomingState {
    kIdle,
    kRhoSeekFast,
    kRhoBackoff,
    kRhoSeekSlow,
    kThetaSeekFast,
    kThetaBackoff,
    kThetaSeekSlow,
    kComplete,
    kFaultTimeout,
};

struct HomingCommand {
    double theta_vel_rad_s = 0.0;
    double rho_vel_mm_s = 0.0;
    bool zero_rho_counter = false;
    bool zero_theta_counter = false;
    bool finished = false;
    bool faulted = false;
};

/**
 * Deterministic finite state machine for dual Hall-effect homing.
 * Homes rho FIRST (retracting magnet to center, since Phase 1 rack has no mechanical end-stop),
 * then homes theta, using debounced edge detection, backoff release, slow re-approach,
 * and strict per-phase timeout cutoff.
 */
class HomingController {
public:
    explicit HomingController(const MachineConfig& cfg = MachineConfig{});

    void start();
    void abort();

    HomingCommand tick(double dt_s, bool hall_theta_active, bool hall_rho_active);

    HomingState state() const { return state_; }
    const std::string& fault_reason() const { return fault_reason_; }
    bool is_homed() const { return state_ == HomingState::kComplete; }

private:
    MachineConfig cfg_;
    HomingState state_ = HomingState::kIdle;
    double phase_elapsed_s_ = 0.0;
    double backoff_accum_ = 0.0;
    uint8_t debounce_active_ = 0;
    uint8_t debounce_clear_ = 0;
    std::string fault_reason_;

    void transition(HomingState next);
};

}  // namespace zensand
