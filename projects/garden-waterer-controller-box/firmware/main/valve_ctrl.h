#pragma once

#include <stdbool.h>
#include <stdint.h>
#include "garden_types.h"

#ifdef __cplusplus
extern "C" {
#endif

bool valve_ctrl_init(bool active_high);
void valve_ctrl_set_polarity(bool active_high);
bool valve_ctrl_set(uint8_t zone_index, bool open);
bool valve_ctrl_get(uint8_t zone_index);
uint8_t valve_ctrl_open_count(void);
void valve_ctrl_emergency_stop_all(void);
void valve_ctrl_prepare_deep_sleep(void);
void valve_ctrl_set_status_led(bool on);

#ifdef __cplusplus
}
#endif
