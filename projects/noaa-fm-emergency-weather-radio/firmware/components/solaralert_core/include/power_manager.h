#ifndef SOLARALERT_POWER_MANAGER_H
#define SOLARALERT_POWER_MANAGER_H

#include "solaralert_types.h"

#ifdef __cplusplus
extern "C" {
#endif

#define SA_VBAT_RESERVE_CUTOFF_MV 3350U
#define SA_VBAT_CRITICAL_MV 3100U
#define SA_NTC_MIN_CHG_C 0
#define SA_NTC_MAX_CHG_C 45

typedef struct {
    uint16_t vbat_mv;
    int16_t temp_c;
    bool usb_in_present;
    bool solar_mppt_active;
    bool user_activity;
    bool audio_active;
    bool noaa_watch_enabled;
    bool alert_wake_active;
} sa_power_inputs_t;

typedef struct {
    sa_power_mode_t mode;
    uint8_t soc_percent;
    bool oled_enabled;
    bool speaker_amp_enabled;
    bool powerbank_5v_allowed;
    bool charging_allowed;
    uint32_t idle_ms;
    uint32_t screen_timeout_ms;
} sa_power_state_t;

void sa_power_init(sa_power_state_t *st, uint32_t screen_timeout_ms);
uint8_t sa_power_mv_to_soc(uint16_t vbat_mv);
void sa_power_update(sa_power_state_t *st, const sa_power_inputs_t *in, uint32_t dt_ms);

#ifdef __cplusplus
}
#endif

#endif /* SOLARALERT_POWER_MANAGER_H */
