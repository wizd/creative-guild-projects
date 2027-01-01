#pragma once

#include <cstdint>

namespace pb {

// Exact 15 mechanical tactile switches from MECHANICAL_INTERFACE.json + SD_CD on TCA9555
enum Button : uint16_t {
    BTN_UP     = 1u << 0,
    BTN_DOWN   = 1u << 1,
    BTN_LEFT   = 1u << 2,
    BTN_RIGHT  = 1u << 3,
    BTN_A      = 1u << 4,
    BTN_B      = 1u << 5,
    BTN_X      = 1u << 6,
    BTN_Y      = 1u << 7,
    BTN_SELECT = 1u << 8,
    BTN_MENU   = 1u << 9,
    BTN_START  = 1u << 10,
    BTN_L1     = 1u << 11,
    BTN_L2     = 1u << 12,
    BTN_R1     = 1u << 13,
    BTN_R2     = 1u << 14,
};

constexpr int NUM_BUTTONS = 15;

struct InputState {
    uint16_t held = 0;
    uint16_t just_pressed = 0;
    uint16_t just_released = 0;
    uint16_t repeated = 0;
    int8_t volume_delta = 0;
    bool power_short_press = false;

    bool isHeld(Button b) const { return (held & b) != 0; }
    bool isJustPressed(Button b) const { return (just_pressed & b) != 0; }
    bool isJustReleased(Button b) const { return (just_released & b) != 0; }
    bool isRepeated(Button b) const { return (repeated & b) != 0; }
};

class InputDebouncer {
  public:
    explicit InputDebouncer(uint32_t debounce_ms = 15,
                            uint32_t repeat_delay_ms = 250,
                            uint32_t repeat_period_ms = 75);

    // Feed active-high raw switch bitmask and elapsed milliseconds since last update
    InputState update(uint16_t raw_mask, uint32_t dt_ms, int8_t vol_delta = 0);
    void reset();

    uint16_t stableMask() const { return stable_; }

  private:
    uint32_t debounce_ms_;
    uint32_t repeat_delay_ms_;
    uint32_t repeat_period_ms_;
    uint16_t stable_ = 0;
    uint16_t last_raw_ = 0;
    uint32_t change_timer_[NUM_BUTTONS] = {};
    uint32_t hold_timer_[NUM_BUTTONS] = {};
    bool repeat_active_[NUM_BUTTONS] = {};
};

}  // namespace pb
