#include "sos_beacon.h"

#include <string.h>

/*
 * ITU Morse SOS pattern (... --- ...) in time units (1 unit = SA_MORSE_UNIT_MS = 120 ms):
 * S: dot(1), gap(1), dot(1), gap(1), dot(1) -> 5 units
 * char gap: 3 units
 * O: dash(3), gap(1), dash(3), gap(1), dash(3) -> 11 units
 * char gap: 3 units
 * S: dot(1), gap(1), dot(1), gap(1), dot(1) -> 5 units
 * word gap: 7 units
 * Total cycle = 34 units = 4080 ms.
 */
static const uint8_t SOS_PATTERN[34] = {
    1, 0, 1, 0, 1,          /* S (...) */
    0, 0, 0,                /* inter-char gap */
    1, 1, 1, 0, 1, 1, 1, 0, 1, 1, 1, /* O (---) */
    0, 0, 0,                /* inter-char gap */
    1, 0, 1, 0, 1,          /* S (...) */
    0, 0, 0, 0, 0, 0, 0     /* word gap */
};

void sa_sos_init(sa_sos_beacon_t *b) {
    if (!b) return;
    memset(b, 0, sizeof(*b));
}

void sa_sos_set_active(sa_sos_beacon_t *b, bool active) {
    if (!b) return;
    b->sos_active = active;
    b->phase_ms = 0U;
    if (!active) {
        b->audio_siren_on = false;
        b->red_led_on = false;
        b->white_led_on = false;
    } else {
        sa_sos_tick(b, 0U);
    }
}

void sa_sos_cycle_spotlight(sa_sos_beacon_t *b) {
    if (!b) return;
    b->spotlight_mode = (sa_spotlight_mode_t)(((int)b->spotlight_mode + 1) % 4);
    sa_sos_tick(b, 0U);
}

void sa_sos_tick(sa_sos_beacon_t *b, uint32_t dt_ms) {
    if (!b) return;
    b->phase_ms += dt_ms;

    if (b->sos_active) {
        uint32_t unit = (b->phase_ms / SA_MORSE_UNIT_MS) % 34U;
        bool on = SOS_PATTERN[unit] != 0U;
        b->audio_siren_on = on;
        /* High-contrast alternating red (SOS pulse) & white (marker flash during O) */
        b->red_led_on = on;
        b->white_led_on = on && (unit >= 8U && unit <= 18U);
    } else {
        b->audio_siren_on = false;
        b->red_led_on = false;
        b->white_led_on = false;
    }

    switch (b->spotlight_mode) {
        case SA_SPOTLIGHT_OFF:
            b->spotlight_pwm_pct = 0U;
            break;
        case SA_SPOTLIGHT_LOW:
            b->spotlight_pwm_pct = 25U;
            break;
        case SA_SPOTLIGHT_HIGH:
            b->spotlight_pwm_pct = 100U;
            break;
        case SA_SPOTLIGHT_STROBE:
            b->spotlight_pwm_pct = ((b->phase_ms / 150U) % 2U == 0U) ? 100U : 0U;
            break;
        default:
            b->spotlight_pwm_pct = 0U;
            break;
    }
}
