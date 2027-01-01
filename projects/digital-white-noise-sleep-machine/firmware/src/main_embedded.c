/*
 * SoundCalm Mini — Embedded Main Entry (RP2040 Pico SDK / ESP-IDF compatible)
 * Guarded by SOUNDCALM_EMBEDDED so host-side DSP unit/WAV tests link cleanly.
 */

#ifdef SOUNDCALM_EMBEDDED
#include "soundcalm_dsp.h"
#include "pico/stdlib.h"
#include "hardware/pio.h"

#define AUDIO_BLOCK_FRAMES 256u

int main(void) {
    stdio_init_all();

    soundcalm_dsp_t dsp;
    /* Seed from RP2040 ROSC / unique flash ID on real hardware */
    soundcalm_dsp_init(&dsp, SOUNDCALM_SAMPLE_RATE, 0x20261231u);

    int16_t pcm_block[AUDIO_BLOCK_FRAMES];
    while (true) {
        soundcalm_dsp_render_i16(&dsp, pcm_block, AUDIO_BLOCK_FRAMES);
        /* DMA ping-pong buffer feeds PIO I2S -> MAX98357A (BCLK/LRCLK/DIN) */
        tight_loop_contents();
    }
    return 0;
}
#endif
