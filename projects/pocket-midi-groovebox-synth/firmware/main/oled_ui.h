#ifndef POCKETSYNTH_OLED_UI_H
#define POCKETSYNTH_OLED_UI_H

#include "dsp_engine.h"
#include "sequencer.h"
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define PS_OLED_W 128
#define PS_OLED_H 64
#define PS_OLED_FB_BYTES ((PS_OLED_W * PS_OLED_H) / 8)

typedef struct {
    uint8_t fb[PS_OLED_FB_BYTES];
} ps_oled_fb_t;

void ps_oled_clear(ps_oled_fb_t *oled);
void ps_oled_set_pixel(ps_oled_fb_t *oled, int x, int y, bool on);
void ps_oled_render_frame(ps_oled_fb_t *oled, const ps_sequencer_t *seq, const ps_dsp_t *dsp, uint8_t selected_track);

#ifdef __cplusplus
}
#endif

#endif /* POCKETSYNTH_OLED_UI_H */
