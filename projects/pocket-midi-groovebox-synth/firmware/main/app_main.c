#include "dsp_engine.h"
#include "hw_drivers.h"
#include "oled_ui.h"
#include "sequencer.h"
#include "sysex_patch.h"

#ifdef ESP_PLATFORM
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"

static ps_dsp_t s_dsp;
static ps_sequencer_t s_seq;
static ps_oled_fb_t s_oled;
static uint8_t s_selected_track = 0;

static void audio_task(void *arg) {
    (void)arg;
    static int16_t pcm_buf[128 * 2];
    ps_hw_amp_enable(true);
    while (1) {
        ps_seq_process_i16(&s_seq, &s_dsp, pcm_buf, 128);
        ps_hw_i2s_write(pcm_buf, 128);
    }
}

static void ui_task(void *arg) {
    (void)arg;
    uint32_t prev_keys = 0;
    while (1) {
        /* 1. Poll 20 tactile keys (16 steps + 4 function keys) */
        uint32_t keys = ps_hw_scan_keys_mask();
        uint32_t rising = keys & ~prev_keys;
        prev_keys = keys;

        for (int s = 0; s < 16; ++s) {
            if (rising & (1u << s)) {
                s_seq.pattern.steps[s_selected_track][s].active =
                    !s_seq.pattern.steps[s_selected_track][s].active;
            }
        }
        if (rising & (1u << 16)) { /* SW17: PLAY/STOP */
            if (s_seq.playing) ps_seq_stop(&s_seq); else ps_seq_start(&s_seq);
        }
        if (rising & (1u << 17)) { /* SW18: TRACK */
            s_selected_track = (uint8_t)((s_selected_track + 1u) & 3u);
        }

        /* 2. Read real-time filter cutoff & resonance pots */
        ps_adc_state_t adc;
        ps_hw_read_adc(&adc);
        ps_dsp_set_macros(&s_dsp, adc.cutoff_norm, adc.reso_norm);

        /* 3. Drive 16 step status LEDs */
        uint16_t led_mask = 0;
        for (int s = 0; s < 16; ++s) {
            if (s_seq.pattern.steps[s_selected_track][s].active) led_mask |= (uint16_t)(1u << s);
        }
        if (s_seq.playing) led_mask ^= (uint16_t)(1u << s_seq.current_step);
        ps_hw_write_step_leds(led_mask);

        /* 4. Render & flush 128x64 OLED scope & step grid */
        ps_oled_render_frame(&s_oled, &s_seq, &s_dsp, s_selected_track);
        ps_hw_oled_flush(&s_oled);

        vTaskDelay(pdMS_TO_TICKS(20));
    }
}

void app_main(void) {
    ps_hw_init_all();
    ps_dsp_init(&s_dsp, PS_SAMPLE_RATE);
    ps_seq_load_demo_pattern(&s_seq);
    ps_seq_start(&s_seq);

    /* Pin real-time DSP audio rendering to Core 1, UI/OLED/MIDI to Core 0 */
    xTaskCreatePinnedToCore(audio_task, "ps_audio", 8192, NULL, 10, NULL, 1);
    xTaskCreatePinnedToCore(ui_task, "ps_ui", 6144, NULL, 4, NULL, 0);
}
#endif
