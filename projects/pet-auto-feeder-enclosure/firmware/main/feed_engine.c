#include "feed_engine.h"

#include <string.h>
#include "button_led.h"
#include "esp_log.h"
#include "feed_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "ir_sensor.h"
#include "nvs_store.h"
#include "servo_gate.h"
#include "wifi_ntp.h"

static const char *TAG = "feed_engine";

static SemaphoreHandle_t s_engine_mtx = NULL;
static feeder_settings_t s_cfg;

esp_err_t feed_engine_init(const feeder_settings_t *initial_cfg)
{
    if (!initial_cfg) {
        return ESP_ERR_INVALID_ARG;
    }
    if (!s_engine_mtx) {
        s_engine_mtx = xSemaphoreCreateMutex();
        if (!s_engine_mtx) {
            return ESP_ERR_NO_MEM;
        }
    }
    s_cfg = *initial_cfg;
    nvs_store_sanitize_settings(&s_cfg);
    return ESP_OK;
}

void feed_engine_get_settings(feeder_settings_t *out)
{
    if (!out) {
        return;
    }
    if (s_engine_mtx && xSemaphoreTake(s_engine_mtx, pdMS_TO_TICKS(500)) == pdTRUE) {
        *out = s_cfg;
        xSemaphoreGive(s_engine_mtx);
    } else {
        *out = s_cfg;
    }
}

esp_err_t feed_engine_update_settings(const feeder_settings_t *new_cfg)
{
    if (!new_cfg || !s_engine_mtx) {
        return ESP_ERR_INVALID_ARG;
    }
    feeder_settings_t sanitized = *new_cfg;
    nvs_store_sanitize_settings(&sanitized);

    if (xSemaphoreTake(s_engine_mtx, pdMS_TO_TICKS(1000)) != pdTRUE) {
        return ESP_ERR_TIMEOUT;
    }
    s_cfg = sanitized;
    esp_err_t err = nvs_store_save_settings(&s_cfg);
    xSemaphoreGive(s_engine_mtx);

    if (err == ESP_OK) {
        (void)servo_gate_apply_settings(&sanitized);
        ir_sensor_apply_settings(&sanitized);
        wifi_ntp_set_timezone(sanitized.timezone);
    }
    return err;
}

feed_result_t feed_engine_dispense(uint8_t portions,
                                   feed_source_t source,
                                   uint8_t schedule_id,
                                   feed_log_entry_t *out_entry)
{
    if (!s_engine_mtx) {
        return FEED_RES_ERROR;
    }
    if (portions < FEEDER_MIN_PORTIONS) {
        portions = FEEDER_MIN_PORTIONS;
    } else if (portions > FEEDER_MAX_PORTIONS) {
        portions = FEEDER_MAX_PORTIONS;
    }

    if (xSemaphoreTake(s_engine_mtx, pdMS_TO_TICKS(100)) != pdTRUE) {
        ESP_LOGW(TAG, "Feed request rejected: feeder busy");
        return FEED_RES_BUSY;
    }

    feeder_settings_t cfg = s_cfg;
    bool low_before = ir_sensor_is_low_food();
    uint16_t open_ms = 0;

    button_led_beep(cfg.buzzer_enabled, 80);
    esp_err_t err = servo_gate_dispense(portions, &open_ms);

    /* Re-sample IR after dispensing to catch newly low hopper */
    ir_sensor_poll();
    bool low_after = ir_sensor_is_low_food();
    bool any_low = low_before || low_after;

    feed_result_t res;
    if (err == ESP_ERR_TIMEOUT) {
        res = FEED_RES_BUSY;
    } else if (err != ESP_OK) {
        res = FEED_RES_ERROR;
    } else if (any_low) {
        res = FEED_RES_LOW_FOOD_WARN;
    } else {
        res = FEED_RES_OK;
    }

    int64_t now_ts = 0;
    (void)wifi_ntp_get_local_time(NULL, &now_ts);
    uint16_t grams = (uint16_t)((uint32_t)portions * (uint32_t)cfg.grams_per_portion);

    (void)feed_log_append(now_ts, source, schedule_id, portions, grams,
                          open_ms, any_low, res, out_entry);

    ESP_LOGI(TAG, "Feed complete: src=%s portions=%u (~%ug) open=%ums low=%d res=%s",
             feed_source_to_str(source), portions, grams, open_ms,
             any_low ? 1 : 0, feed_result_to_str(res));

    xSemaphoreGive(s_engine_mtx);
    return res;
}
