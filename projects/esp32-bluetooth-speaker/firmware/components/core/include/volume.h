// SPDX-License-Identifier: MIT
// Volume scale shared with AVRCP (0..127) and PCM scaling. No hardware access.
#pragma once
#include <stddef.h>
#include <stdint.h>

#define VOLUME_MAX 127
#define VOLUME_STEPS 16
#define VOLUME_DEFAULT 48
#define GAIN_UNITY 65536 // Q16

typedef struct {
    int32_t current; // Q16
    int32_t target;  // Q16
} gain_ramp_t;

uint8_t volume_step(uint8_t vol, int direction); // direction +1 / -1
int32_t volume_to_gain(uint8_t vol);             // 0..GAIN_UNITY

// Convert 16-bit PCM (1 or 2 channels) to 32-bit stereo with a click-free gain ramp.
void pcm_render(gain_ramp_t *r, const int16_t *in, int channels, int32_t *out, size_t frames);
