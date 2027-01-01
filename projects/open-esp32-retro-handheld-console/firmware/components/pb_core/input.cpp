#include "input.hpp"

#include <cstring>

namespace pb {

InputDebouncer::InputDebouncer(uint32_t debounce_ms,
                               uint32_t repeat_delay_ms,
                               uint32_t repeat_period_ms)
    : debounce_ms_(debounce_ms),
      repeat_delay_ms_(repeat_delay_ms),
      repeat_period_ms_(repeat_period_ms) {
    reset();
}

void InputDebouncer::reset() {
    stable_ = 0;
    last_raw_ = 0;
    std::memset(change_timer_, 0, sizeof(change_timer_));
    std::memset(hold_timer_, 0, sizeof(hold_timer_));
    std::memset(repeat_active_, 0, sizeof(repeat_active_));
}

InputState InputDebouncer::update(uint16_t raw_mask, uint32_t dt_ms, int8_t vol_delta) {
    // Hardware D-pad opposite-axis guard (prevents simultaneous UP+DOWN or LEFT+RIGHT)
    if ((raw_mask & BTN_UP) && (raw_mask & BTN_DOWN)) {
        raw_mask &= static_cast<uint16_t>(~(BTN_UP | BTN_DOWN));
    }
    if ((raw_mask & BTN_LEFT) && (raw_mask & BTN_RIGHT)) {
        raw_mask &= static_cast<uint16_t>(~(BTN_LEFT | BTN_RIGHT));
    }

    const uint16_t prev_stable = stable_;
    uint16_t repeated_mask = 0;

    for (int i = 0; i < NUM_BUTTONS; ++i) {
        const uint16_t bit = static_cast<uint16_t>(1u << i);
        const bool raw_on = (raw_mask & bit) != 0;
        const bool last_on = (last_raw_ & bit) != 0;
        const bool stable_on = (stable_ & bit) != 0;

        if (raw_on != last_on) {
            change_timer_[i] = 0;
        }
        if (raw_on != stable_on) {
            change_timer_[i] += dt_ms;
            if (change_timer_[i] >= debounce_ms_) {
                if (raw_on) {
                    stable_ |= bit;
                    hold_timer_[i] = 0;
                    repeat_active_[i] = false;
                } else {
                    stable_ &= static_cast<uint16_t>(~bit);
                    hold_timer_[i] = 0;
                    repeat_active_[i] = false;
                }
                change_timer_[i] = 0;
            }
        } else {
            change_timer_[i] = 0;
            if (stable_on) {
                hold_timer_[i] += dt_ms;
                if (!repeat_active_[i]) {
                    if (hold_timer_[i] >= repeat_delay_ms_) {
                        repeat_active_[i] = true;
                        hold_timer_[i] -= repeat_delay_ms_;
                        repeated_mask |= bit;
                    }
                } else if (repeat_period_ms_ > 0 && hold_timer_[i] >= repeat_period_ms_) {
                    hold_timer_[i] -= repeat_period_ms_;
                    repeated_mask |= bit;
                }
            }
        }
    }
    last_raw_ = raw_mask;

    InputState st;
    st.held = stable_;
    st.just_pressed = static_cast<uint16_t>(stable_ & ~prev_stable);
    st.just_released = static_cast<uint16_t>(~stable_ & prev_stable);
    st.repeated = static_cast<uint16_t>(st.just_pressed | repeated_mask);
    st.volume_delta = vol_delta;
    return st;
}

}  // namespace pb
