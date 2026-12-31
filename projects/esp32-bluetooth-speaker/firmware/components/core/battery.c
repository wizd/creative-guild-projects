// SPDX-License-Identifier: MIT
#include "battery.h"

#include <stddef.h>

// Typical 18650 discharge curve at about 0.2 C
static const struct {
    uint16_t mv;
    uint8_t pct;
} CURVE[] = {
    {3300, 0}, {3500, 7}, {3600, 15}, {3680, 30}, {3750, 45}, {3830, 60}, {3930, 75}, {4040, 90}, {4150, 100},
};
#define CURVE_LEN (sizeof(CURVE) / sizeof(CURVE[0]))

uint8_t battery_percent(uint32_t mv)
{
    if (mv <= CURVE[0].mv) {
        return 0;
    }
    for (size_t i = 1; i < CURVE_LEN; i++) {
        if (mv < CURVE[i].mv) {
            uint32_t span = CURVE[i].mv - CURVE[i - 1].mv;
            uint32_t rise = CURVE[i].pct - CURVE[i - 1].pct;
            return CURVE[i - 1].pct + (mv - CURVE[i - 1].mv) * rise / span;
        }
    }
    return 100;
}

void battery_init(battery_t *b)
{
    *b = (battery_t){.state = BATT_NORMAL};
}

battery_state_t battery_update(battery_t *b, uint32_t mv, bool vbus, bool charging, uint32_t now_ms)
{
    if (!b->seeded) {
        b->filtered_mv = mv;
        b->seeded = true;
    } else {
        // 1/8 low-pass hides the sag caused by bass peaks
        b->filtered_mv = (b->filtered_mv * 7 + mv + 4) / 8;
    }
    b->percent = battery_percent(b->filtered_mv);

    if (vbus) {
        b->below = false;
        b->state = charging ? BATT_CHARGING : BATT_FULL;
        return b->state;
    }

    if (b->filtered_mv < BATT_CRITICAL_MV) {
        if (!b->below) {
            b->below = true;
            b->below_since = now_ms;
        }
        if (now_ms - b->below_since >= BATT_CRITICAL_HOLD_MS) {
            b->state = BATT_CRITICAL;
            return b->state;
        }
    } else {
        b->below = false;
    }

    // Once critical, only USB power brings the speaker back
    if (b->state == BATT_CRITICAL) {
        return b->state;
    }
    if (b->filtered_mv < BATT_LOW_MV) {
        b->state = BATT_LOW;
    } else if (b->state != BATT_LOW || b->filtered_mv >= BATT_LOW_CLEAR_MV) {
        b->state = BATT_NORMAL;
    }
    return b->state;
}
