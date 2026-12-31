#include "feed_log.h"

#include <stdio.h>
#include <string.h>
#include <time.h>
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "nvs_store.h"

static const char *TAG = "feed_log";

static SemaphoreHandle_t s_log_mtx = NULL;
static feed_log_blob_t   s_blob;

esp_err_t feed_log_init(void)
{
    if (!s_log_mtx) {
        s_log_mtx = xSemaphoreCreateMutex();
        if (!s_log_mtx) {
            return ESP_ERR_NO_MEM;
        }
    }
    esp_err_t err = nvs_store_load_logs(&s_blob);
    ESP_LOGI(TAG, "Loaded %u historical feed log entries (next_seq=%lu)",
             s_blob.count, (unsigned long)s_blob.next_seq);
    return err;
}

esp_err_t feed_log_append(int64_t timestamp,
                          feed_source_t source,
                          uint8_t schedule_id,
                          uint8_t portions,
                          uint16_t grams_est,
                          uint16_t open_ms,
                          bool food_low,
                          feed_result_t result,
                          feed_log_entry_t *out_entry)
{
    if (!s_log_mtx) {
        return ESP_ERR_INVALID_STATE;
    }
    if (xSemaphoreTake(s_log_mtx, pdMS_TO_TICKS(1000)) != pdTRUE) {
        return ESP_ERR_TIMEOUT;
    }

    feed_log_entry_t entry;
    memset(&entry, 0, sizeof(entry));
    entry.seq = s_blob.next_seq++;
    entry.timestamp = timestamp;
    entry.source = source;
    entry.schedule_id = schedule_id;
    entry.portions = portions;
    entry.grams_est = grams_est;
    entry.open_ms = open_ms;
    entry.food_low = food_low;
    entry.result = result;

    s_blob.entries[s_blob.head] = entry;
    s_blob.head = (uint16_t)((s_blob.head + 1U) % FEEDER_MAX_LOGS);
    if (s_blob.count < FEEDER_MAX_LOGS) {
        s_blob.count++;
    }

    if (out_entry) {
        *out_entry = entry;
    }

    esp_err_t err = nvs_store_save_logs(&s_blob);
    xSemaphoreGive(s_log_mtx);
    return err;
}

size_t feed_log_list(feed_log_entry_t *out_buf, size_t max_entries)
{
    if (!out_buf || max_entries == 0 || !s_log_mtx) {
        return 0;
    }
    if (xSemaphoreTake(s_log_mtx, pdMS_TO_TICKS(1000)) != pdTRUE) {
        return 0;
    }

    size_t n = s_blob.count;
    if (n > max_entries) {
        n = max_entries;
    }

    /* head points to next write slot, so newest entry is at (head - 1) mod MAX */
    for (size_t i = 0; i < n; i++) {
        size_t idx = (s_blob.head + FEEDER_MAX_LOGS - 1U - i) % FEEDER_MAX_LOGS;
        out_buf[i] = s_blob.entries[idx];
    }

    xSemaphoreGive(s_log_mtx);
    return n;
}

static int64_t local_midnight_epoch(int64_t unix_ts)
{
    time_t t = (time_t)unix_ts;
    struct tm lt;
    memset(&lt, 0, sizeof(lt));
    localtime_r(&t, &lt);
    lt.tm_hour = 0;
    lt.tm_min = 0;
    lt.tm_sec = 0;
    return (int64_t)mktime(&lt);
}

void feed_log_compute_stats(int64_t now_unix, feed_stats_t *out)
{
    if (!out) {
        return;
    }
    memset(out, 0, sizeof(*out));
    if (!s_log_mtx || xSemaphoreTake(s_log_mtx, pdMS_TO_TICKS(1000)) != pdTRUE) {
        return;
    }

    out->total_feeds = s_blob.count;
    int64_t today_start = (now_unix > 1700000000LL) ? local_midnight_epoch(now_unix) : 0;

    for (size_t i = 0; i < s_blob.count; i++) {
        size_t idx = (s_blob.head + FEEDER_MAX_LOGS - 1U - i) % FEEDER_MAX_LOGS;
        const feed_log_entry_t *e = &s_blob.entries[idx];
        if (e->result != FEED_RES_OK && e->result != FEED_RES_LOW_FOOD_WARN) {
            continue;
        }
        if (today_start > 0 && e->timestamp > 1700000000LL) {
            int64_t diff_days = (e->timestamp >= today_start)
                                    ? 0
                                    : -(((today_start - e->timestamp) + 86399LL) / 86400LL);
            if (diff_days == 0) {
                out->today_feeds++;
                out->today_portions += e->portions;
                out->today_grams += e->grams_est;
                out->daily_grams_7d[6] += e->grams_est;
            } else if (diff_days < 0 && diff_days >= -6) {
                out->daily_grams_7d[6 + diff_days] += e->grams_est;
            }
        }
    }

    xSemaphoreGive(s_log_mtx);
}

esp_err_t feed_log_clear(void)
{
    if (!s_log_mtx) {
        return ESP_ERR_INVALID_STATE;
    }
    if (xSemaphoreTake(s_log_mtx, pdMS_TO_TICKS(1000)) != pdTRUE) {
        return ESP_ERR_TIMEOUT;
    }
    s_blob.count = 0;
    s_blob.head = 0;
    memset(s_blob.entries, 0, sizeof(s_blob.entries));
    esp_err_t err = nvs_store_clear_logs();
    xSemaphoreGive(s_log_mtx);
    return err;
}

size_t feed_log_format_csv(char *buf, size_t buf_size, size_t max_entries)
{
    if (!buf || buf_size < 64) {
        return 0;
    }
    feed_log_entry_t list[FEEDER_MAX_LOGS];
    if (max_entries > FEEDER_MAX_LOGS) {
        max_entries = FEEDER_MAX_LOGS;
    }
    size_t count = feed_log_list(list, max_entries);

    size_t pos = 0;
    int w = snprintf(buf, buf_size,
                     "seq,timestamp,iso_time,source,schedule_id,portions,grams_est,open_ms,food_low,result\n");
    if (w < 0 || (size_t)w >= buf_size) {
        return 0;
    }
    pos = (size_t)w;

    for (size_t i = 0; i < count; i++) {
        const feed_log_entry_t *e = &list[i];
        char iso[32] = "unsynced";
        if (e->timestamp > 1700000000LL) {
            time_t t = (time_t)e->timestamp;
            struct tm lt;
            localtime_r(&t, &lt);
            strftime(iso, sizeof(iso), "%Y-%m-%d %H:%M:%S", &lt);
        }
        w = snprintf(buf + pos, buf_size - pos,
                     "%lu,%lld,%s,%s,%u,%u,%u,%u,%s,%s\n",
                     (unsigned long)e->seq,
                     (long long)e->timestamp,
                     iso,
                     feed_source_to_str(e->source),
                     (unsigned)e->schedule_id,
                     (unsigned)e->portions,
                     (unsigned)e->grams_est,
                     (unsigned)e->open_ms,
                     e->food_low ? "true" : "false",
                     feed_result_to_str(e->result));
        if (w < 0 || pos + (size_t)w >= buf_size) {
            break;
        }
        pos += (size_t)w;
    }
    return pos;
}
