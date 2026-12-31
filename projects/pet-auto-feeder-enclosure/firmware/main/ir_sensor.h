#ifndef IR_SENSOR_H
#define IR_SENSOR_H

#include "esp_err.h"
#include "feeder_types.h"

#ifdef __cplusplus
extern "C" {
#endif

#define IR_DEBOUNCE_SAMPLES 3U

/* Pure filter logic (host-testable) */
void ir_sensor_eval_sample(ir_status_t *state,
                           const feeder_settings_t *cfg,
                           bool raw_digital,
                           uint16_t adc_mv);

esp_err_t ir_sensor_init(int do_gpio, int ao_gpio, const feeder_settings_t *cfg);
void      ir_sensor_apply_settings(const feeder_settings_t *cfg);
void      ir_sensor_poll(void);
void      ir_sensor_get_status(ir_status_t *out);
bool      ir_sensor_is_low_food(void);

#ifdef __cplusplus
}
#endif

#endif /* IR_SENSOR_H */
