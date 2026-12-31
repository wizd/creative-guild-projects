// SPDX-License-Identifier: MIT
#include "volume.h"

#include <math.h>

#define RANGE_DB 50.0f
#define RAMP_STEP 64 // full scale in 1024 frames, about 23 ms at 44.1 kHz

uint8_t volume_step(uint8_t vol, int direction)
{
    // Snap to the 0..VOLUME_STEPS grid so phone-set values do not drift
    int pos = (vol * VOLUME_STEPS + VOLUME_MAX / 2) / VOLUME_MAX + direction;
    if (pos < 0) {
        pos = 0;
    } else if (pos > VOLUME_STEPS) {
        pos = VOLUME_STEPS;
    }
    return (pos * VOLUME_MAX + VOLUME_STEPS / 2) / VOLUME_STEPS;
}

int32_t volume_to_gain(uint8_t vol)
{
    if (vol == 0) {
        return 0;
    }
    if (vol >= VOLUME_MAX) {
        return GAIN_UNITY;
    }
    float db = -RANGE_DB * (VOLUME_MAX - vol) / VOLUME_MAX;
    return (int32_t)(GAIN_UNITY * powf(10.0f, db / 20.0f));
}

void pcm_render(gain_ramp_t *r, const int16_t *in, int channels, int32_t *out, size_t frames)
{
    int32_t g = r->current;
    for (size_t i = 0; i < frames; i++) {
        if (g < r->target) {
            g = (r->target - g > RAMP_STEP) ? g + RAMP_STEP : r->target;
        } else if (g > r->target) {
            g = (g - r->target > RAMP_STEP) ? g - RAMP_STEP : r->target;
        }
        int32_t left = in[0];
        int32_t right = in[channels - 1];
        in += channels;
        // s16 * Q16 fits exactly into s32: -32768 * 65536 == INT32_MIN
        *out++ = left * g;
        *out++ = right * g;
    }
    r->current = g;
}
