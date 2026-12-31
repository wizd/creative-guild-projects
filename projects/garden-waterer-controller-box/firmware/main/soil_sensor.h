#pragma once

#include <stdbool.h>
#include <stdint.h>
#include "garden_types.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint16_t raw_mv;
    uint8_t moisture_pct;
    bool fault;
} soil_reading_t;

bool soil_sensor_init(void);
void soil_sensor_set_power(bool on);
uint8_t soil_sensor_mv_to_pct(uint16_t mv, uint16_t dry_mv, uint16_t wet_mv, bool *fault);
uint16_t soil_sensor_trimmed_mean(const uint16_t *samples, size_t count);
bool soil_sensor_read_all(const garden_config_t *cfg, soil_reading_t out[GROW02_MAX_ZONES],
                          uint16_t *vbat_mv, uint8_t *vbat_pct, bool *rain_detected);
uint8_t soil_sensor_vbat_to_pct(uint16_t vbat_mv);
void soil_sensor_deinit_for_sleep(void);

#ifdef __cplusplus
}
#endif
