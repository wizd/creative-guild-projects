/*
 * QuadMic USB — USB CDC JSON Control Protocol
 * Shared 1:1 with browser WebSerial mixer (software/quadmic-mixer).
 * MIT License — Copyright (c) 2026 Creative Guild Contributors
 */

#ifndef QUADMIC_PROTOCOL_H
#define QUADMIC_PROTOCOL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "quadmic_dsp.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    QUADMIC_MUTE_LED_OFF = 0,
    QUADMIC_MUTE_LED_RED = 1,
    QUADMIC_MUTE_LED_AMBER = 2,
} quadmic_mute_led_mode_t;

typedef struct {
    uint8_t                 rgb_r;
    uint8_t                 rgb_g;
    uint8_t                 rgb_b;
    uint8_t                 brightness_pct; /* 0..100 */
    quadmic_mute_led_mode_t mute_led_mode;
    uint8_t                 monitor_mix_pct; /* 0=PC, 100=Direct Mic */
    uint8_t                 hp_volume_pct;
} quadmic_device_ui_t;

void quadmic_ui_init_defaults(quadmic_device_ui_t *ui);

/* Parse a single line-delimited JSON command and apply to DSP + UI state.
 * Returns true if the line was a valid recognized command. */
bool quadmic_protocol_handle_line(
    const char *line,
    quadmic_dsp_t *dsp,
    quadmic_device_ui_t *ui,
    char *resp_buf,
    size_t resp_size
);

/* Format full state JSON line */
int quadmic_protocol_format_state(
    const quadmic_dsp_t *dsp,
    const quadmic_device_ui_t *ui,
    char *out_buf,
    size_t out_size
);

/* Format compact 20Hz live meter JSON line */
int quadmic_protocol_format_meter(
    const quadmic_dsp_t *dsp,
    char *out_buf,
    size_t out_size
);

#ifdef __cplusplus
}
#endif

#endif /* QUADMIC_PROTOCOL_H */
