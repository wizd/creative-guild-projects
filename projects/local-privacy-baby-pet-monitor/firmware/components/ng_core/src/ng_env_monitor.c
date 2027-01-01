#include "ng_env_monitor.h"

uint8_t ng_sht40_crc8(const uint8_t *data, uint8_t len) {
    uint8_t crc = 0xFFu;
    for (uint8_t i = 0; i < len; ++i) {
        crc ^= data[i];
        for (uint8_t b = 0; b < 8u; ++b) {
            if (crc & 0x80u) {
                crc = (uint8_t)((crc << 1) ^ 0x31u);
            } else {
                crc = (uint8_t)(crc << 1);
            }
        }
    }
    return crc;
}

bool ng_sht40_decode(const uint8_t raw6[6], float *out_temp_c, float *out_rh_pct) {
    if (!raw6 || !out_temp_c || !out_rh_pct) {
        return false;
    }
    if (ng_sht40_crc8(raw6, 2) != raw6[2]) {
        return false;
    }
    if (ng_sht40_crc8(raw6 + 3, 2) != raw6[5]) {
        return false;
    }
    uint16_t t_ticks = (uint16_t)(((uint16_t)raw6[0] << 8) | raw6[1]);
    uint16_t rh_ticks = (uint16_t)(((uint16_t)raw6[3] << 8) | raw6[4]);

    float temp_c = -45.0f + 175.0f * ((float)t_ticks / 65535.0f);
    float rh_pct = -6.0f + 125.0f * ((float)rh_ticks / 65535.0f);
    if (rh_pct < 0.0f) rh_pct = 0.0f;
    if (rh_pct > 100.0f) rh_pct = 100.0f;

    *out_temp_c = temp_c;
    *out_rh_pct = rh_pct;
    return true;
}

void ng_env_monitor_init(ng_env_monitor_t *mon) {
    if (!mon) {
        return;
    }
    mon->temp_min_c = 18.0f;
    mon->temp_max_c = 26.0f;
    mon->rh_min_pct = 35.0f;
    mon->rh_max_pct = 65.0f;
    mon->hysteresis = 0.5f;
    mon->active_flags = NG_ENV_OK;
}

uint32_t ng_env_monitor_update(ng_env_monitor_t *mon, float temp_c, float rh_pct) {
    if (!mon) {
        return NG_ENV_OK;
    }
    const float h = mon->hysteresis;

    if (temp_c < mon->temp_min_c) {
        mon->active_flags |= NG_ENV_TEMP_LOW;
    } else if (temp_c > mon->temp_min_c + h) {
        mon->active_flags &= ~(uint32_t)NG_ENV_TEMP_LOW;
    }

    if (temp_c > mon->temp_max_c) {
        mon->active_flags |= NG_ENV_TEMP_HIGH;
    } else if (temp_c < mon->temp_max_c - h) {
        mon->active_flags &= ~(uint32_t)NG_ENV_TEMP_HIGH;
    }

    if (rh_pct < mon->rh_min_pct) {
        mon->active_flags |= NG_ENV_RH_LOW;
    } else if (rh_pct > mon->rh_min_pct + h * 4.0f) {
        mon->active_flags &= ~(uint32_t)NG_ENV_RH_LOW;
    }

    if (rh_pct > mon->rh_max_pct) {
        mon->active_flags |= NG_ENV_RH_HIGH;
    } else if (rh_pct < mon->rh_max_pct - h * 4.0f) {
        mon->active_flags &= ~(uint32_t)NG_ENV_RH_HIGH;
    }

    return mon->active_flags;
}

ng_privacy_output_t ng_privacy_eval(const ng_privacy_input_t *in) {
    ng_privacy_output_t out;
    out.video_blanked = false;
    out.ir_active = false;
    out.ir_pwm_duty = 0;
    out.audio_active = true; /* Phase 1 contract: physical shutter covers lens only */

    if (!in) {
        return out;
    }
    if (in->shutter_closed) {
        out.video_blanked = true;
        out.ir_active = false;
        out.ir_pwm_duty = 0;
        return out;
    }

    /* 940 nm IR only allowed when hardware safety jumper JP_IR_EN is verified closed */
    if (!in->ir_safety_jumper_closed) {
        return out;
    }

    if (in->ir_mode == NG_IR_MODE_ON) {
        out.ir_active = true;
    } else if (in->ir_mode == NG_IR_MODE_AUTO) {
        /* Schmitt trigger hysteresis: turn on below 8 lux, turn off above 18 lux */
        if (in->prev_ir_active) {
            out.ir_active = (in->ambient_lux < 18.0f);
        } else {
            out.ir_active = (in->ambient_lux < 8.0f);
        }
    }

    out.ir_pwm_duty = out.ir_active ? 140u : 0u; /* ~55% PWM cap for thermal & ocular safety */
    return out;
}
