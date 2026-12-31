#include "scheduler.h"

#include <string.h>
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "nvs_store.h"

static const char *TAG = "scheduler";

static SemaphoreHandle_t      s_sched_mtx = NULL;
static feed_schedule_t        s_schedules[FEEDER_MAX_SCHEDULES];
static size_t                 s_count = 0;
static scheduler_trigger_cb_t s_cb = NULL;

/* Per-slot deduplication key: (year*1000000 + yday*1440 + hour*60 + min) */
static int64_t s_last_fired_key[FEEDER_MAX_SCHEDULES];

static bool validate_schedule(const feed_schedule_t *s)
{
    if (!s) {
        return false;
    }
    if (s->hour > 23 || s->minute > 59) {
        return false;
    }
    if (s->portions < FEEDER_MIN_PORTIONS || s->portions > FEEDER_MAX_PORTIONS) {
        return false;
    }
    if ((s->days_mask & FEEDER_DAY_ALL) == 0) {
        return false;
    }
    return true;
}

static uint8_t allocate_next_id(void)
{
    for (uint8_t candidate = 1; candidate <= FEEDER_MAX_SCHEDULES; candidate++) {
        bool used = false;
        for (size_t i = 0; i < s_count; i++) {
            if (s_schedules[i].id == candidate) {
                used = true;
                break;
            }
        }
        if (!used) {
            return candidate;
        }
    }
    return 0;
}

esp_err_t scheduler_init(scheduler_trigger_cb_t cb)
{
    s_cb = cb;
    memset(s_last_fired_key, 0, sizeof(s_last_fired_key));
    if (!s_sched_mtx) {
        s_sched_mtx = xSemaphoreCreateMutex();
        if (!s_sched_mtx) {
            return ESP_ERR_NO_MEM;
        }
    }

    esp_err_t err = nvs_store_load_schedules(s_schedules, &s_count);
    /* Seed two sensible default schedules on brand-new device (disabled until user confirms or enabled) */
    if (err == ESP_OK && s_count == 0) {
        s_schedules[0].id = 1;
        s_schedules[0].enabled = true;
        s_schedules[0].hour = 8;
        s_schedules[0].minute = 0;
        s_schedules[0].days_mask = FEEDER_DAY_ALL;
        s_schedules[0].portions = 2;
        strncpy(s_schedules[0].label, "早餐", FEEDER_LABEL_LEN - 1);

        s_schedules[1].id = 2;
        s_schedules[1].enabled = true;
        s_schedules[1].hour = 18;
        s_schedules[1].minute = 30;
        s_schedules[1].days_mask = FEEDER_DAY_ALL;
        s_schedules[1].portions = 2;
        strncpy(s_schedules[1].label, "晚餐", FEEDER_LABEL_LEN - 1);

        s_count = 2;
        (void)nvs_store_save_schedules(s_schedules, s_count);
    }

    ESP_LOGI(TAG, "Scheduler ready with %u plan(s)", (unsigned)s_count);
    return err;
}

size_t scheduler_list(feed_schedule_t out[FEEDER_MAX_SCHEDULES])
{
    if (!out || !s_sched_mtx) {
        return 0;
    }
    if (xSemaphoreTake(s_sched_mtx, pdMS_TO_TICKS(1000)) != pdTRUE) {
        return 0;
    }
    size_t n = s_count;
    if (n > 0) {
        memcpy(out, s_schedules, sizeof(feed_schedule_t) * n);
    }
    xSemaphoreGive(s_sched_mtx);
    return n;
}

esp_err_t scheduler_upsert(const feed_schedule_t *sched, uint8_t *out_id)
{
    if (!validate_schedule(sched) || !s_sched_mtx) {
        return ESP_ERR_INVALID_ARG;
    }
    if (xSemaphoreTake(s_sched_mtx, pdMS_TO_TICKS(1000)) != pdTRUE) {
        return ESP_ERR_TIMEOUT;
    }

    feed_schedule_t item = *sched;
    item.days_mask &= FEEDER_DAY_ALL;
    item.label[FEEDER_LABEL_LEN - 1] = '\0';

    int existing_idx = -1;
    if (item.id > 0) {
        for (size_t i = 0; i < s_count; i++) {
            if (s_schedules[i].id == item.id) {
                existing_idx = (int)i;
                break;
            }
        }
    }

    if (existing_idx >= 0) {
        s_schedules[existing_idx] = item;
        s_last_fired_key[existing_idx] = 0;
    } else {
        if (s_count >= FEEDER_MAX_SCHEDULES) {
            xSemaphoreGive(s_sched_mtx);
            return ESP_ERR_NO_MEM;
        }
        if (item.id == 0) {
            item.id = allocate_next_id();
        }
        s_schedules[s_count] = item;
        s_last_fired_key[s_count] = 0;
        s_count++;
    }

    if (out_id) {
        *out_id = item.id;
    }

    esp_err_t err = nvs_store_save_schedules(s_schedules, s_count);
    xSemaphoreGive(s_sched_mtx);
    return err;
}

esp_err_t scheduler_delete(uint8_t id)
{
    if (id == 0 || !s_sched_mtx) {
        return ESP_ERR_INVALID_ARG;
    }
    if (xSemaphoreTake(s_sched_mtx, pdMS_TO_TICKS(1000)) != pdTRUE) {
        return ESP_ERR_TIMEOUT;
    }

    int idx = -1;
    for (size_t i = 0; i < s_count; i++) {
        if (s_schedules[i].id == id) {
            idx = (int)i;
            break;
        }
    }
    if (idx < 0) {
        xSemaphoreGive(s_sched_mtx);
        return ESP_ERR_NOT_FOUND;
    }

    for (size_t i = (size_t)idx; i + 1 < s_count; i++) {
        s_schedules[i] = s_schedules[i + 1];
        s_last_fired_key[i] = s_last_fired_key[i + 1];
    }
    s_count--;
    memset(&s_schedules[s_count], 0, sizeof(feed_schedule_t));
    s_last_fired_key[s_count] = 0;

    esp_err_t err = nvs_store_save_schedules(s_schedules, s_count);
    xSemaphoreGive(s_sched_mtx);
    return err;
}

uint8_t scheduler_tick(const struct tm *now_tm)
{
    if (!now_tm || !s_sched_mtx) {
        return 0;
    }
    /* Guard against unsynced RTC (year < 2024 => tm_year < 124) */
    if (now_tm->tm_year < 124) {
        return 0;
    }
    if (xSemaphoreTake(s_sched_mtx, pdMS_TO_TICKS(200)) != pdTRUE) {
        return 0;
    }

    uint8_t fired_id = 0;
    uint8_t fired_portions = 0;
    uint8_t today_bit = (uint8_t)(1U << (now_tm->tm_wday & 7));
    int64_t minute_key = ((int64_t)now_tm->tm_year * 1000000LL) +
                         ((int64_t)now_tm->tm_yday * 1440LL) +
                         ((int64_t)now_tm->tm_hour * 60LL) +
                         (int64_t)now_tm->tm_min;

    for (size_t i = 0; i < s_count; i++) {
        const feed_schedule_t *s = &s_schedules[i];
        if (!s->enabled) {
            continue;
        }
        if ((s->days_mask & today_bit) == 0) {
            continue;
        }
        if (s->hour == (uint8_t)now_tm->tm_hour && s->minute == (uint8_t)now_tm->tm_min) {
            if (s_last_fired_key[i] != minute_key) {
                s_last_fired_key[i] = minute_key;
                fired_id = s->id;
                fired_portions = s->portions;
                break;
            }
        }
    }

    xSemaphoreGive(s_sched_mtx);

    if (fired_id != 0) {
        ESP_LOGI(TAG, "Schedule #%u triggered (%u portion(s)) at %02d:%02d",
                 fired_id, fired_portions, now_tm->tm_hour, now_tm->tm_min);
        if (s_cb) {
            s_cb(fired_id, fired_portions);
        }
    }
    return fired_id;
}

void scheduler_get_next(const struct tm *now_tm, next_schedule_info_t *out)
{
    if (!out) {
        return;
    }
    memset(out, 0, sizeof(*out));
    if (!now_tm || now_tm->tm_year < 124 || !s_sched_mtx) {
        return;
    }
    if (xSemaphoreTake(s_sched_mtx, pdMS_TO_TICKS(500)) != pdTRUE) {
        return;
    }

    int32_t now_min = now_tm->tm_hour * 60 + now_tm->tm_min;
    int32_t best_delta = 8 * 1440;

    for (size_t i = 0; i < s_count; i++) {
        const feed_schedule_t *s = &s_schedules[i];
        if (!s->enabled || (s->days_mask & FEEDER_DAY_ALL) == 0) {
            continue;
        }
        int32_t sched_min = (int32_t)s->hour * 60 + (int32_t)s->minute;
        for (int day_off = 0; day_off <= 7; day_off++) {
            int wday = (now_tm->tm_wday + day_off) % 7;
            if ((s->days_mask & (1U << wday)) == 0) {
                continue;
            }
            int32_t delta = day_off * 1440 + (sched_min - now_min);
            if (delta <= 0) {
                continue;
            }
            if (delta < best_delta) {
                best_delta = delta;
                out->has_next = true;
                out->schedule_id = s->id;
                out->hour = s->hour;
                out->minute = s->minute;
                out->portions = s->portions;
                out->minutes_until = delta;
                strncpy(out->label, s->label, FEEDER_LABEL_LEN - 1);
                out->label[FEEDER_LABEL_LEN - 1] = '\0';
            }
            break;
        }
    }

    xSemaphoreGive(s_sched_mtx);
}
