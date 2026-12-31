// SPDX-License-Identifier: MIT
// I2S output shared by the PCM5102A line DAC and the two MAX98357A amplifiers.
#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

void audio_out_init(uint8_t volume);
void audio_out_set_format(int sample_rate, int channels);
void audio_out_set_volume(uint8_t volume);
void audio_out_set_speaker(bool on); // false: line output only
void audio_out_set_active(bool on);  // unmute while a stream is running
void audio_out_write(const uint8_t *pcm, size_t len); // 16-bit little endian, never blocks
void audio_out_shutdown(void);       // mute everything before deep sleep
