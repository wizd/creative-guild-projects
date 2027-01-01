#ifndef NG_ENV_MONITOR_H
#define NG_ENV_MONITOR_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    NG_ENV_OK = 0,
    NG_ENV_TEMP_LOW = 1 << 0,
    NG_ENV_TEMP_HIGH = 1 << 1,
    NG_ENV_RH_LOW = 1 << 2,
    NG_ENV_RH_HIGH = 1 << 3
} ng_env_alert_flags_t;

typedef struct {
    float temp_min_c;
    float temp_max_c;
    float rh_min_pct;
    float rh_max_pct;
    float hysteresis;
    uint32_t active_flags;
} ng_env_monitor_t;

typedef enum {
    NG_IR_MODE_AUTO = 0,
    NG_IR_MODE_ON = 1,
    NG_IR_MODE_OFF = 2
} ng_ir_mode_t;

typedef struct {
    bool shutter_closed;
    bool ir_safety_jumper_closed;
    ng_ir_mode_t ir_mode;
    float ambient_lux;
    bool prev_ir_active;
} ng_privacy_input_t;

typedef struct {
    bool video_blanked;
    bool ir_active;
    uint8_t ir_pwm_duty; /* 0..255 */
    bool audio_active;   /* Independent of physical lens shutter per Phase 1 spec */
} ng_privacy_output_t;

uint8_t ng_sht40_crc8(const uint8_t *data, uint8_t len);
bool ng_sht40_decode(const uint8_t raw6[6], float *out_temp_c, float *out_rh_pct);

void ng_env_monitor_init(ng_env_monitor_t *mon);
uint32_t ng_env_monitor_update(ng_env_monitor_t *mon, float temp_c, float rh_pct);

ng_privacy_output_t ng_privacy_eval(const ng_privacy_input_t *in);

#ifdef __cplusplus
}
#endif

#endif /* NG_ENV_MONITOR_H */
