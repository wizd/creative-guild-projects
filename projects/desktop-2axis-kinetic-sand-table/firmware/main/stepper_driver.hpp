#pragma once

#include <cstdint>

namespace zensand_hw {

/**
 * Dual-axis stepper hardware abstraction supporting:
 *   - Default: Dual ULN2003A 8-step half-stepping for 28BYJ-48 5V motors (4096 steps/rev)
 *   - Optional: Dual TMC2209-LA STEP/DIR microstepping when ZENSAND_USE_TMC2209=1
 */
class StepperDriver {
public:
    void init();
    void step_theta(int8_t dir);
    void step_rho(int8_t dir);
    void release_coils();  // De-energize ULN2003A coils when idle to prevent overheating

    int64_t theta_steps() const { return theta_steps_; }
    int64_t rho_steps() const { return rho_steps_; }
    void set_theta_steps(int64_t v) { theta_steps_ = v; }
    void set_rho_steps(int64_t v) { rho_steps_ = v; }

private:
    int64_t theta_steps_ = 0;
    int64_t rho_steps_ = 0;
    uint8_t theta_phase_ = 0;
    uint8_t rho_phase_ = 0;

    static void apply_halfstep_phase(int p1, int p2, int p3, int p4, uint8_t phase);
};

}  // namespace zensand_hw
