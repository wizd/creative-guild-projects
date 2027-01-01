/*
 * QuadMic USB — Main Application Firmware (ESP32-S3 / ESP-IDF v5.x)
 * Real-time 48 kHz / 24-bit UAC1 Vocal DSP, Tap-to-Mute, EC11 Gain Sync, 12x RGB Ring.
 * MIT License — Copyright (c) 2026 Creative Guild Contributors
 */

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "board_pins.h"
#include "quadmic_dsp.h"
#include "quadmic_hal.h"
#include "quadmic_protocol.h"
#include "quadmic_uac.h"

#ifdef ESP_PLATFORM
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "quadmic_main";
static quadmic_dsp_t s_dsp;
static quadmic_device_ui_t s_ui;

static void audio_dsp_task(void *arg) {
    (void)arg;
    float ch0[96], ch1[96], processed[96];
    float pc_l[96], pc_r[96], mon_l[96], mon_r[96];
    bool analog_mode = quadmic_hal_is_analog_preamp_mode();

    for (;;) {
        size_t n = quadmic_hal_i2s_read_stereo_f32(ch0, ch1, 96U);
        if (n == 0U) {
            vTaskDelay(pdMS_TO_TICKS(1));
            continue;
        }

        if (analog_mode) {
            quadmic_dsp_process_mono(&s_dsp, ch0, processed, n);
        } else {
            quadmic_dsp_process_dual_capsule(&s_dsp, ch0, ch1, processed, n);
        }

        /* Submit 24-bit UAC1 audio frames to USB host */
        quadmic_uac_submit_mic_block(processed, n);

        /* Zero-latency direct monitor mix (Mic sidetone + USB PC playback -> PCM5102A -> MAX97220) */
        quadmic_uac_read_pc_return(pc_l, pc_r, n);
        float mic_mix = (float)s_ui.monitor_mix_pct / 100.0f;
        float pc_mix  = 1.0f - mic_mix;
        float hp_vol  = (float)s_ui.hp_volume_pct / 100.0f;
        for (size_t i = 0; i < n; i++) {
            mon_l[i] = (processed[i] * mic_mix + pc_l[i] * pc_mix) * hp_vol;
            mon_r[i] = (processed[i] * mic_mix + pc_r[i] * pc_mix) * hp_vol;
        }
        quadmic_hal_i2s_write_monitor_f32(mon_l, mon_r, n);
    }
}

static void ui_control_task(void *arg) {
    (void)arg;
    char rx_line[256];
    char tx_line[384];
    uint32_t tick_div = 0U;
    bool led_powered = false;

    for (;;) {
        /* 1. Gate LED ring power ON only after USB host enumeration (<100 mA pre-enum) */
        if (!led_powered && quadmic_uac_is_enumerated()) {
            quadmic_hal_set_led_power(true);
            quadmic_hal_set_hp_amp_enable(true);
            led_powered = true;
            ESP_LOGI(TAG, "USB enumerated: 12-LED RGB ring & MAX97220 monitor enabled");
        }

        /* 2. Top TTP223 tap-to-mute capacitive touch */
        if (quadmic_hal_poll_touch_mute_edge()) {
            quadmic_dsp_set_mute(&s_dsp, !s_dsp.mute.muted);
            if (quadmic_protocol_format_state(&s_dsp, &s_ui, tx_line, sizeof(tx_line)) > 0) {
                quadmic_uac_cdc_write_str(tx_line);
            }
        }

        /* 3. Bottom M06 gain rotary encoder sync */
        int32_t delta = quadmic_hal_read_encoder_delta();
        if (delta != 0) {
            quadmic_dsp_encoder_step(&s_dsp, delta);
            if (quadmic_protocol_format_state(&s_dsp, &s_ui, tx_line, sizeof(tx_line)) > 0) {
                quadmic_uac_cdc_write_str(tx_line);
            }
        }

        /* 4. Host WebSerial JSON control commands */
        if (quadmic_uac_cdc_read_line(rx_line, sizeof(rx_line)) > 0U) {
            if (quadmic_protocol_handle_line(rx_line, &s_dsp, &s_ui, tx_line, sizeof(tx_line))) {
                quadmic_uac_cdc_write_str(tx_line);
            }
        }

        /* 5. Update 12-LED RGB ring & send 20 Hz live VU telemetry */
        quadmic_hal_update_rgb_ring(s_dsp.mute.muted, &s_ui, s_dsp.meter.out_rms_dbfs);
        if ((++tick_div % 2U) == 0U) {
            if (quadmic_protocol_format_meter(&s_dsp, tx_line, sizeof(tx_line)) > 0) {
                quadmic_uac_cdc_write_str(tx_line);
            }
        }

        vTaskDelay(pdMS_TO_TICKS(25));
    }
}

void app_main(void) {
    quadmic_dsp_init(&s_dsp, QUADMIC_UAC_SAMPLE_RATE);
    quadmic_ui_init_defaults(&s_ui);
    quadmic_hal_init();
    quadmic_uac_init();

    xTaskCreatePinnedToCore(audio_dsp_task, "audio_dsp", 6144, NULL, 18, NULL, 1);
    xTaskCreatePinnedToCore(ui_control_task, "ui_ctrl", 4096, NULL, 6, NULL, 0);
    ESP_LOGI(TAG, "QuadMic USB R2.0 firmware started (48kHz/24-bit UAC1)");
}
#endif
