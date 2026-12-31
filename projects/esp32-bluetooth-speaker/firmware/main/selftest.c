// SPDX-License-Identifier: MIT
#include "selftest.h"

#include <math.h>

#include "app_events.h"
#include "audio_out.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "indicators.h"
#include "power.h"

#define RATE 44100
#define FRAMES 441 // 10 ms

static const char *TAG = "selftest";

static void tone_task(void *arg)
{
    (void)arg;
    static int16_t pcm[FRAMES * 2];
    uint32_t n = 0;
    TickType_t wake = xTaskGetTickCount();
    while (true) {
        int phase = (n / RATE) % 4; // left, right, both, silence
        for (int i = 0; i < FRAMES; i++, n++) {
            int16_t v = (int16_t)(8000.0f * sinf(2.0f * (float)M_PI * 440.0f * (float)(n % RATE) / RATE));
            pcm[2 * i] = phase == 0 || phase == 2 ? v : 0;
            pcm[2 * i + 1] = phase == 1 || phase == 2 ? v : 0;
        }
        audio_out_write((const uint8_t *)pcm, sizeof(pcm));
        vTaskDelayUntil(&wake, pdMS_TO_TICKS(10)); // a plain delay adds the sine time and starves the buffer
    }
}

void selftest_run(void)
{
    static const char *const KEY[] = {"VOL-", "PREV", "PLAY", "NEXT", "VOL+"};
    ESP_LOGW(TAG, "self test build: tone left, right, both, pause; press every key");
    audio_out_set_active(true);
    xTaskCreate(tone_task, "tone", 3072, NULL, 5, NULL);
    indicators_blue(&PATTERN_LOW_BATTERY);
    indicators_beep(&BEEP_LOW_BATTERY);

    uint32_t next = 0;
    while (true) {
        app_event_t e;
        if (app_event_wait(&e, 10) && e.id == APP_EVT_KEY && e.action == BTN_EVT_PRESS) {
            ESP_LOGI(TAG, "key %s", KEY[e.key]);
            indicators_beep(&BEEP_ACK);
        }
        uint32_t now = app_now_ms();
        if ((int32_t)(now - next) >= 0) {
            next = now + 2000;
            power_status_t p = power_poll(now);
            ESP_LOGI(TAG, "cell %u mV, %u %%, state %d", p.mv, p.percent, p.state);
            indicators_red(p.state == BATT_CHARGING ? &PATTERN_OFF : &PATTERN_LOW_BATTERY);
        }
        indicators_tick(now);
    }
}
