// SPDX-License-Identifier: MIT
// Values kept in NVS across power cycles.
#pragma once
#include <stdbool.h>
#include <stdint.h>

void settings_init(void);
bool settings_get_peer(uint8_t bda[6]); // last connected phone
void settings_set_peer(const uint8_t bda[6]);
uint8_t settings_get_volume(void);
void settings_set_volume(uint8_t volume);
