#include "board_hal_esp32c3.hpp"
#include "band_tuner.h"
#include "channel_store.h"
#include "goertzel_1050hz.h"
#include "power_manager.h"
#include "radio_scanner.h"
#include "sos_beacon.h"

#ifdef ESP_PLATFORM
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"
#endif

static solaralert::BoardHal g_hal;

static void on_noaa_1050hz_wake(void *ctx, float purity, float sideband_ratio) {
    (void)purity;
    (void)sideband_ratio;
    auto *hal = static_cast<solaralert::BoardHal *>(ctx);
    hal->set_oled_enabled(true);
    hal->set_speaker_enabled(true);
}

static bool hal_rf_probe_trampoline(sa_band_t band, uint32_t freq_khz, sa_signal_metrics_t *out, void *ctx) {
    auto *hal = static_cast<solaralert::BoardHal *>(ctx);
    return hal->probe_signal(band, freq_khz, out);
}

extern "C" void app_main(void) {
#ifdef ESP_PLATFORM
    nvs_flash_init();
#endif
    g_hal.init();

    sa_tuner_state_t tuner;
    sa_tuner_init(&tuner, 100U, 10U);

    sa_channel_store_t store;
    sa_store_init(&store);

    sa_goertzel_1050_t detector;
    sa_goertzel_init(&detector, 4U, on_noaa_1050hz_wake, &g_hal);

    sa_noaa_watcher_t watcher;
    sa_noaa_watcher_init(&watcher, 2000U);

    sa_power_state_t pwr;
    sa_power_init(&pwr, 15000U);

    sa_sos_beacon_t sos;
    sa_sos_init(&sos);

    /* Initial NOAA weather scan and lock onto strongest local channel */
    sa_station_t found[SA_NOAA_CHANNEL_COUNT];
    size_t n = sa_scanner_auto_scan(SA_BAND_NOAA_WB, 25U, 18, 4, hal_rf_probe_trampoline, &g_hal, found, SA_NOAA_CHANNEL_COUNT);
    for (size_t i = 0; i < n; ++i) {
        sa_store_upsert(&store, &found[i]);
    }
    if (n > 0U) {
        sa_tuner_tune(&tuner, SA_BAND_NOAA_WB, found[0].freq_khz);
        g_hal.tune_hardware(tuner.band, tuner.freq_khz);
    }

    int16_t pcm_frame[SA_ALERT_BLOCK_SAMPLES];
    while (true) {
        g_hal.read_audio_alert_frame(pcm_frame, SA_ALERT_BLOCK_SAMPLES);
        bool alert_tone = sa_goertzel_process_block(&detector, pcm_frame, SA_ALERT_BLOCK_SAMPLES);
        sa_noaa_watcher_tick(&watcher, 25U, hal_rf_probe_trampoline, &g_hal, alert_tone);

        if (g_hal.is_sos_button_pressed()) {
            sa_sos_set_active(&sos, !sos.sos_active);
        }
        sa_sos_tick(&sos, 25U);

        sa_power_inputs_t pin{};
        pin.vbat_mv = g_hal.read_vbat_mv();
        pin.temp_c = g_hal.read_ntc_temp_c();
        pin.audio_active = (tuner.band != SA_BAND_NOAA_WB) || detector.speaker_wake_latched;
        pin.noaa_watch_enabled = true;
        pin.alert_wake_active = detector.speaker_wake_latched || sos.sos_active;
        sa_power_update(&pwr, &pin, 25U);

        g_hal.set_oled_enabled(pwr.oled_enabled);
        g_hal.set_speaker_enabled(pwr.speaker_amp_enabled || sos.audio_siren_on);
        g_hal.set_sos_outputs(sos.audio_siren_on, sos.red_led_on, sos.white_led_on, sos.spotlight_pwm_pct);

#ifdef ESP_PLATFORM
        vTaskDelay(pdMS_TO_TICKS(25));
#else
        break;
#endif
    }
}
