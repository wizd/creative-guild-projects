#include "stepper_driver.hpp"

#include "board_pins.h"
#include "driver/gpio.h"
#include "esp_rom_sys.h"

namespace zensand_hw {

namespace {
// 8-step half-step coil sequence for 28BYJ-48 via ULN2003A
constexpr uint8_t kHalfStepSeq[8][4] = {
    {1, 0, 0, 0},
    {1, 1, 0, 0},
    {0, 1, 0, 0},
    {0, 1, 1, 0},
    {0, 0, 1, 0},
    {0, 0, 1, 1},
    {0, 0, 0, 1},
    {1, 0, 0, 1},
};

void config_output(int pin) {
    gpio_config_t cfg{};
    cfg.pin_bit_mask = (1ULL << pin);
    cfg.mode = GPIO_MODE_OUTPUT;
    cfg.pull_up_en = GPIO_PULLUP_DISABLE;
    cfg.pull_down_en = GPIO_PULLDOWN_DISABLE;
    cfg.intr_type = GPIO_INTR_DISABLE;
    gpio_config(&cfg);
    gpio_set_level(static_cast<gpio_num_t>(pin), 0);
}
}  // namespace

void StepperDriver::init() {
    config_output(PIN_THETA_IN1);
    config_output(PIN_THETA_IN2);
    config_output(PIN_THETA_IN3);
    config_output(PIN_THETA_IN4);
    config_output(PIN_RHO_IN1);
    config_output(PIN_RHO_IN2);
    config_output(PIN_RHO_IN3);
    config_output(PIN_RHO_IN4);
    release_coils();
}

void StepperDriver::apply_halfstep_phase(int p1, int p2, int p3, int p4, uint8_t phase) {
    const uint8_t idx = phase & 0x07;
    gpio_set_level(static_cast<gpio_num_t>(p1), kHalfStepSeq[idx][0]);
    gpio_set_level(static_cast<gpio_num_t>(p2), kHalfStepSeq[idx][1]);
    gpio_set_level(static_cast<gpio_num_t>(p3), kHalfStepSeq[idx][2]);
    gpio_set_level(static_cast<gpio_num_t>(p4), kHalfStepSeq[idx][3]);
}

void StepperDriver::step_theta(int8_t dir) {
    if (dir == 0) return;
#if ZENSAND_USE_TMC2209
    gpio_set_level(static_cast<gpio_num_t>(PIN_THETA_IN2), dir > 0 ? 1 : 0);
    gpio_set_level(static_cast<gpio_num_t>(PIN_THETA_IN1), 1);
    esp_rom_delay_us(3);
    gpio_set_level(static_cast<gpio_num_t>(PIN_THETA_IN1), 0);
#else
    theta_phase_ = static_cast<uint8_t>((theta_phase_ + (dir > 0 ? 1 : 7)) & 0x07);
    apply_halfstep_phase(PIN_THETA_IN1, PIN_THETA_IN2, PIN_THETA_IN3, PIN_THETA_IN4, theta_phase_);
#endif
    theta_steps_ += (dir > 0 ? 1 : -1);
}

void StepperDriver::step_rho(int8_t dir) {
    if (dir == 0) return;
#if ZENSAND_USE_TMC2209
    gpio_set_level(static_cast<gpio_num_t>(PIN_RHO_IN2), dir > 0 ? 1 : 0);
    gpio_set_level(static_cast<gpio_num_t>(PIN_RHO_IN1), 1);
    esp_rom_delay_us(3);
    gpio_set_level(static_cast<gpio_num_t>(PIN_RHO_IN1), 0);
#else
    rho_phase_ = static_cast<uint8_t>((rho_phase_ + (dir > 0 ? 1 : 7)) & 0x07);
    apply_halfstep_phase(PIN_RHO_IN1, PIN_RHO_IN2, PIN_RHO_IN3, PIN_RHO_IN4, rho_phase_);
#endif
    rho_steps_ += (dir > 0 ? 1 : -1);
}

void StepperDriver::release_coils() {
#if !ZENSAND_USE_TMC2209
    const int pins[] = {
        PIN_THETA_IN1, PIN_THETA_IN2, PIN_THETA_IN3, PIN_THETA_IN4,
        PIN_RHO_IN1, PIN_RHO_IN2, PIN_RHO_IN3, PIN_RHO_IN4,
    };
    for (int pin : pins) {
        gpio_set_level(static_cast<gpio_num_t>(pin), 0);
    }
#endif
}

}  // namespace zensand_hw
