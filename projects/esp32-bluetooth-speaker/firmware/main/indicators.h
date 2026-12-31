// SPDX-License-Identifier: MIT
// Blue LED, red LED and buzzer. Call only from the main task.
#pragma once
#include <stdint.h>

#include "pattern.h"

void indicators_init(void);
void indicators_blue(const pattern_t *p);
void indicators_red(const pattern_t *p);
void indicators_beep(const pattern_t *p);
void indicators_tick(uint32_t now_ms); // refresh the outputs, every 10-20 ms
