#ifndef SOLARALERT_SOS_BEACON_H
#define SOLARALERT_SOS_BEACON_H

#include "solaralert_types.h"

#ifdef __cplusplus
extern "C" {
#endif

#define SA_MORSE_UNIT_MS 120U

typedef struct {
    bool sos_active;
    sa_spotlight_mode_t spotlight_mode;
    uint32_t phase_ms;
    bool audio_siren_on;
    bool red_led_on;
    bool white_led_on;
    uint8_t spotlight_pwm_pct; /* 0..100 */
} sa_sos_beacon_t;

void sa_sos_init(sa_sos_beacon_t *b);
void sa_sos_set_active(sa_sos_beacon_t *b, bool active);
void sa_sos_cycle_spotlight(sa_sos_beacon_t *b);
void sa_sos_tick(sa_sos_beacon_t *b, uint32_t dt_ms);

#ifdef __cplusplus
}
#endif

#endif /* SOLARALERT_SOS_BEACON_H */
