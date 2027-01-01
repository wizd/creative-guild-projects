#ifndef CLEANTIMER_OLED_UI_H
#define CLEANTIMER_OLED_UI_H

#include "controller_fsm.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    char line0[24];   /* Recipe name & state badge */
    char line1[24];   /* Big countdown MM:SS & Degas pulse */
    char line2[24];   /* Tank temp vs target temp */
    char line3[24];   /* Interlock / SSR status footer */
    uint8_t progress_pct;
} ct_oled_frame_t;

void ct_oled_format_frame(const ct_controller_t *ctrl, ct_oled_frame_t *frame);

#ifdef __cplusplus
}
#endif

#endif /* CLEANTIMER_OLED_UI_H */
