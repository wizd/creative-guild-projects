#ifndef POCKETSYNTH_HW_DRIVERS_H
#define POCKETSYNTH_HW_DRIVERS_H

#include "oled_ui.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    float cutoff_norm;
    float reso_norm;
    float battery_volts;
} ps_adc_state_t;

void     ps_hw_init_all(void);
void     ps_hw_amp_enable(bool enable);
size_t   ps_hw_i2s_write(const int16_t *samples, size_t num_frames);
void     ps_hw_oled_flush(const ps_oled_fb_t *oled);
uint32_t ps_hw_scan_keys_mask(void);
void     ps_hw_write_step_leds(uint16_t led_mask);
void     ps_hw_read_adc(ps_adc_state_t *out);

#ifdef __cplusplus
}
#endif

#endif /* POCKETSYNTH_HW_DRIVERS_H */
