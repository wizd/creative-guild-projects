// SPDX-License-Identifier: MIT
// Battery, charger and USB supervision plus deep sleep.
#pragma once

#include <stdbool.h>
#include <stdint.h>

#include "battery.h"

typedef struct {
    battery_state_t state;
    uint8_t percent;
    uint16_t mv;  // latest unfiltered cell voltage
    bool present; // a cell is connected
} power_status_t;

void power_init(void);
power_status_t power_poll(uint32_t now_ms); // call about once per second
void power_deep_sleep(void) __attribute__((noreturn)); // wakes on the PLAY key
