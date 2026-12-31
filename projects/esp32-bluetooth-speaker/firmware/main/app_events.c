// SPDX-License-Identifier: MIT
#include "app_events.h"

#include <stdlib.h>
#include <string.h>

#include "esp_check.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"

static const char *TAG = "events";
static QueueHandle_t s_queue;

void app_events_init(void)
{
    s_queue = xQueueCreate(24, sizeof(app_event_t));
    ESP_ERROR_CHECK(s_queue ? ESP_OK : ESP_ERR_NO_MEM);
}

void app_event_post(const app_event_t *evt)
{
    if (xQueueSend(s_queue, evt, pdMS_TO_TICKS(50)) != pdTRUE) {
        ESP_LOGW(TAG, "queue full, event %d dropped", evt->id);
        if (evt->id == APP_EVT_TITLE || evt->id == APP_EVT_ARTIST) {
            free(evt->text);
        }
    }
}

void app_event_post_text(app_event_id_t id, const uint8_t *text, int len)
{
    if (len < 0 || len >= SCREEN_TEXT_MAX) {
        len = len < 0 ? 0 : SCREEN_TEXT_MAX - 1;
    }
    char *copy = calloc(1, len + 1);
    if (!copy) {
        return;
    }
    memcpy(copy, text, len);
    app_event_post(&(app_event_t){.id = id, .text = copy});
}

bool app_event_wait(app_event_t *evt, uint32_t timeout_ms)
{
    return xQueueReceive(s_queue, evt, pdMS_TO_TICKS(timeout_ms)) == pdTRUE;
}

uint32_t app_now_ms(void)
{
    return (uint32_t)(esp_timer_get_time() / 1000);
}
