// SPDX-License-Identifier: MIT
// QEMU has no Bluetooth radio, SAR ADC or I2S model. These fakes replace the
// three with a scripted phone and battery so that the real main.c, NVS, tasks,
// queues and audio pipeline run on the emulated chip.
#include <string.h>

#include "app_events.h"
#include "audio_out.h"
#include "bt_audio.h"
#include "driver/i2s_std.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "fake";
static const uint8_t PHONE[6] = {0x02, 0x11, 0x22, 0x33, 0x44, 0x55};
static int s_calls;
static volatile int s_cell_mv = 3700;
static volatile uint32_t s_i2s_bytes;
static volatile int32_t s_peak;

static void post_link_up(void)
{
    app_event_t e = {.id = APP_EVT_LINK_UP};
    memcpy(e.bda, PHONE, sizeof(e.bda));
    app_event_post(&e);
}

static void play(int ms)
{
    static int16_t pcm[441 * 2];
    app_event_post(&(app_event_t){.id = APP_EVT_STREAM, .flag = true});
    for (int t = 0; t < ms; t += 10) {
        for (int i = 0; i < 441; i++) {
            pcm[2 * i] = pcm[2 * i + 1] = (i / 50) & 1 ? 20000 : -20000;
        }
        audio_out_write((const uint8_t *)pcm, sizeof(pcm));
        vTaskDelay(pdMS_TO_TICKS(10));
    }
    app_event_post(&(app_event_t){.id = APP_EVT_STREAM, .flag = false});
    ESP_LOGI(TAG, "SCRIPT i2s bytes %lu peak %ld", (unsigned long)s_i2s_bytes, (long)s_peak);
}

static void script(void *arg)
{
    (void)arg;
    vTaskDelay(pdMS_TO_TICKS(2000));
    ESP_LOGI(TAG, "SCRIPT phone pairs and plays");
    post_link_up();
    app_event_post_text(APP_EVT_TITLE, (const uint8_t *)"示例曲名", strlen("示例曲名"));
    app_event_post(&(app_event_t){.id = APP_EVT_VOLUME, .value = 127});
    play(3000);
    app_event_post(&(app_event_t){.id = APP_EVT_KEY, .key = KEY_VOLDN, .action = BTN_EVT_PRESS});
    app_event_post(&(app_event_t){.id = APP_EVT_KEY, .key = KEY_PLAY, .action = BTN_EVT_CLICK});
    app_event_post(&(app_event_t){.id = APP_EVT_KEY, .key = KEY_NEXT, .action = BTN_EVT_CLICK});
    app_event_post(&(app_event_t){.id = APP_EVT_KEY, .key = KEY_PREV, .action = BTN_EVT_CLICK});
    vTaskDelay(pdMS_TO_TICKS(4000)); // long enough for the volume to reach NVS
    ESP_LOGI(TAG, "SCRIPT phone walks out of range");
    app_event_post(&(app_event_t){.id = APP_EVT_LINK_DOWN, .flag = true});
    while (s_calls < 3) {
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    vTaskDelay(pdMS_TO_TICKS(500));
    ESP_LOGI(TAG, "SCRIPT battery drops to 3450 mV");
    s_cell_mv = 3450;
    vTaskDelay(pdMS_TO_TICKS(22000));
    ESP_LOGI(TAG, "SCRIPT battery drops to 3100 mV");
    s_cell_mv = 3100;
    vTaskDelete(NULL);
}

void __wrap_bt_audio_init(const char *name, uint8_t volume)
{
    ESP_LOGI(TAG, "init name=%s volume=%u", name, volume);
    xTaskCreate(script, "script", 4096, NULL, 5, NULL);
}

void __wrap_bt_audio_set_visibility(bool connectable, bool discoverable)
{
    ESP_LOGI(TAG, "visibility connectable=%d discoverable=%d", connectable, discoverable);
}

void __wrap_bt_audio_connect(const uint8_t bda[6])
{
    s_calls++;
    ESP_LOGI(TAG, "call %d to %02x:%02x", s_calls, bda[0], bda[5]);
    if (s_calls < 3) {
        app_event_post(&(app_event_t){.id = APP_EVT_LINK_DOWN, .flag = false});
    } else {
        post_link_up();
    }
}

void __wrap_bt_audio_disconnect(const uint8_t bda[6])
{
    ESP_LOGI(TAG, "disconnect %02x", bda[0]);
}

void __wrap_bt_audio_send_key(bt_key_t key)
{
    ESP_LOGI(TAG, "key %d", key);
}

void __wrap_bt_audio_report_volume(uint8_t volume)
{
    ESP_LOGI(TAG, "volume report %u", volume);
}

esp_err_t __wrap_adc_oneshot_get_calibrated_result(adc_oneshot_unit_handle_t h, adc_cali_handle_t c, adc_channel_t ch, int *mv)
{
    (void)h, (void)c, (void)ch;
    *mv = s_cell_mv / 2;
    return ESP_OK;
}

esp_err_t __wrap_i2s_channel_write(i2s_chan_handle_t h, const void *src, size_t size, size_t *written, uint32_t timeout_ms)
{
    (void)h, (void)timeout_ms;
    const int32_t *s = src;
    for (size_t i = 0; i < size / sizeof(*s); i++) {
        if (s[i] > s_peak) {
            s_peak = s[i];
        }
    }
    s_i2s_bytes += size;
    *written = size;
    vTaskDelay(pdMS_TO_TICKS(size / 8 / 44 + 1)); // real-time pace of 44.1 kHz, 8 bytes per frame
    return ESP_OK;
}
