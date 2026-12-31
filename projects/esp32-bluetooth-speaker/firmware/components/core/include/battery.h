// SPDX-License-Identifier: MIT
// Single Li-ion cell state estimation. No hardware access.
#pragma once
#include <stdbool.h>
#include <stdint.h>

#define BATT_LOW_MV 3500          // start warning
#define BATT_LOW_CLEAR_MV 3600    // stop warning (hysteresis)
#define BATT_CRITICAL_MV 3300     // shut down
#define BATT_CRITICAL_HOLD_MS 5000 // must stay below for this long
#define BATT_PRESENT_MV 2500      // below this the divider reads "no cell"

typedef enum {
    BATT_NORMAL = 0,
    BATT_LOW,
    BATT_CRITICAL,
    BATT_CHARGING,
    BATT_FULL, // on USB power, charger finished
} battery_state_t;

typedef struct {
    battery_state_t state;
    uint32_t filtered_mv;
    uint8_t percent;
    bool seeded;
    bool below;
    uint32_t below_since;
} battery_t;

uint8_t battery_percent(uint32_t mv);
void battery_init(battery_t *b);
// vbus: USB power present; charging: charger reports an active cycle
battery_state_t battery_update(battery_t *b, uint32_t mv, bool vbus, bool charging, uint32_t now_ms);
