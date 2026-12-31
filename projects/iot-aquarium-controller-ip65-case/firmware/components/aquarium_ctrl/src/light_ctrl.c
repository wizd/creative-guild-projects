#include "aquarium_ctrl.h"
#include <math.h>

/* Perceptual gamma (~2.2) conversion from 0..100% brightness to 12-bit LEDC duty */
static uint16_t pct_to_gamma_duty(uint8_t pct)
{
    if (pct == 0U) {
        return 0U;
    }
    if (pct >= 100U) {
        return 4095U;
    }
    float norm = (float)pct / 100.0f;
    float gamma = powf(norm, 2.2f);
    uint32_t duty = (uint32_t)(gamma * 4095.0f + 0.5f);
    if (duty == 0U) {
        duty = 1U; /* Guarantee visible dim output at 1% */
    }
    return (duty > 4095U) ? 4095U : (uint16_t)duty;
}

void aqua_light_step(aqua_light_state_t *st, const aqua_config_t *cfg,
                     uint16_t minute_of_day)
{
    if (st == NULL || cfg == NULL) {
        return;
    }

    minute_of_day %= 1440U;
    uint8_t max_pct = (cfg->light_max_pct > 100U) ? 100U : cfg->light_max_pct;

    if (cfg->light_override == AQUA_OVERRIDE_FORCE_OFF) {
        st->brightness_pct = 0U;
        st->phase = "manual";
    } else if (cfg->light_override == AQUA_OVERRIDE_FORCE_ON) {
        st->brightness_pct = (cfg->light_manual_pct > 100U) ? 100U : cfg->light_manual_pct;
        st->phase = "manual";
    } else if (!cfg->light_schedule_enabled || cfg->light_on_min == cfg->light_off_min) {
        st->brightness_pct = 0U;
        st->phase = "off";
    } else {
        uint16_t on_m = cfg->light_on_min % 1440U;
        uint16_t off_m = cfg->light_off_min % 1440U;
        uint16_t duration = (off_m > on_m) ? (uint16_t)(off_m - on_m)
                                           : (uint16_t)(1440U - on_m + off_m);
        uint16_t elapsed = (minute_of_day >= on_m) ? (uint16_t)(minute_of_day - on_m)
                                                   : (uint16_t)(1440U - on_m + minute_of_day);

        if (elapsed >= duration) {
            st->brightness_pct = 0U;
            st->phase = "off";
        } else {
            uint16_t ramp = cfg->light_ramp_min;
            if (ramp * 2U > duration) {
                ramp = (uint16_t)(duration / 2U);
            }
            if (ramp > 0U && elapsed < ramp) {
                uint32_t pct = ((uint32_t)(elapsed + 1U) * max_pct) / ramp;
                st->brightness_pct = (pct > max_pct) ? max_pct : (uint8_t)pct;
                st->phase = "sunrise";
            } else if (ramp > 0U && elapsed >= (uint16_t)(duration - ramp)) {
                uint16_t rem = (uint16_t)(duration - elapsed);
                uint32_t pct = ((uint32_t)rem * max_pct) / ramp;
                st->brightness_pct = (pct > max_pct) ? max_pct : (uint8_t)pct;
                st->phase = "sunset";
            } else {
                st->brightness_pct = max_pct;
                st->phase = "day";
            }
        }
    }

    st->pwm_duty_12bit = pct_to_gamma_duty(st->brightness_pct);
    aqua_hal_set_led_pwm(st->pwm_duty_12bit);
}
