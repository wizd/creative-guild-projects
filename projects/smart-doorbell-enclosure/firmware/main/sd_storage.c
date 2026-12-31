#include "sd_storage.h"
#include "board_config.h"

#include "driver/sdmmc_host.h"
#include "esp_log.h"
#include "esp_vfs_fat.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "sdmmc_cmd.h"
#include "sdkconfig.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

static const char *TAG = "sd_storage";

#ifndef CONFIG_DOORBELL_SD_MAX_EVENTS
#define CONFIG_DOORBELL_SD_MAX_EVENTS 500
#endif

#ifndef CONFIG_DOORBELL_SD_MAX_MB
#define CONFIG_DOORBELL_SD_MAX_MB 256
#endif

static SemaphoreHandle_t s_sd_lock = NULL;
static sdmmc_card_t *s_card = NULL;
static bool s_mounted = false;
static visitor_record_t *s_records = NULL;
static size_t s_record_count = 0;
static size_t s_record_cap = 0;
static uint32_t s_seq_counter = 1;

static void ensure_record_capacity(size_t need)
{
    if (need <= s_record_cap) {
        return;
    }
    size_t next_cap = (s_record_cap == 0) ? 32U : (s_record_cap * 2U);
    while (next_cap < need) {
        next_cap *= 2U;
    }
    visitor_record_t *grown = (visitor_record_t *)realloc(s_records, next_cap * sizeof(visitor_record_t));
    if (grown) {
        s_records = grown;
        s_record_cap = next_cap;
    }
}

static esp_err_t rewrite_index_locked(void)
{
    const char *tmp_path = DOORBELL_EVENTS_DIR "/index.tmp";
    FILE *fp = fopen(tmp_path, "w");
    if (!fp) {
        return ESP_FAIL;
    }
    char line[512];
    for (size_t i = 0; i < s_record_count; ++i) {
        int n = visitor_record_to_json(&s_records[i], line, sizeof(line));
        if (n > 0) {
            fwrite(line, 1, (size_t)n, fp);
            fputc('\n', fp);
        }
    }
    fflush(fp);
    fsync(fileno(fp));
    fclose(fp);

    (void)unlink(DOORBELL_INDEX_PATH);
    if (rename(tmp_path, DOORBELL_INDEX_PATH) != 0) {
        ESP_LOGE(TAG, "rename(%s -> %s) failed: errno=%d", tmp_path, DOORBELL_INDEX_PATH, errno);
        return ESP_FAIL;
    }
    return ESP_OK;
}

static void load_index_locked(void)
{
    s_record_count = 0;
    FILE *fp = fopen(DOORBELL_INDEX_PATH, "r");
    if (!fp) {
        return;
    }
    char line[512];
    while (fgets(line, sizeof(line), fp)) {
        visitor_record_t rec;
        if (visitor_record_from_json(line, &rec)) {
            ensure_record_capacity(s_record_count + 1U);
            if (s_record_count < s_record_cap) {
                s_records[s_record_count++] = rec;
                s_seq_counter++;
            }
        }
    }
    fclose(fp);
    ESP_LOGI(TAG, "Loaded %u visitor records from SD card", (unsigned)s_record_count);
}

esp_err_t sd_storage_init(void)
{
    if (!s_sd_lock) {
        s_sd_lock = xSemaphoreCreateMutex();
        if (!s_sd_lock) {
            return ESP_ERR_NO_MEM;
        }
    }

    esp_vfs_fat_sdmmc_mount_config_t mount_cfg = {
        .format_if_mount_failed = false,
        .max_files              = 6,
        .allocation_unit_size   = 16 * 1024,
    };

    sdmmc_host_t host = SDMMC_HOST_DEFAULT();
    host.flags = SDMMC_HOST_FLAG_1BIT; /* Critical: 1-bit mode frees GPIO4/12/13 */

    sdmmc_slot_config_t slot_cfg = SDMMC_SLOT_CONFIG_DEFAULT();
    slot_cfg.width = 1;
#ifdef SOC_SDMMC_USE_GPIO_MATRIX
    slot_cfg.clk = SDMMC_PIN_CLK;
    slot_cfg.cmd = SDMMC_PIN_CMD;
    slot_cfg.d0  = SDMMC_PIN_D0;
#endif
    slot_cfg.flags |= SDMMC_SLOT_FLAG_INTERNAL_PULLUP;

    esp_err_t err = esp_vfs_fat_sdmmc_mount(DOORBELL_SD_MOUNT_POINT,
                                            &host,
                                            &slot_cfg,
                                            &mount_cfg,
                                            &s_card);
    if (err != ESP_OK) {
        s_mounted = false;
        ESP_LOGW(TAG, "SD card mount failed (%s) — running without local storage", esp_err_to_name(err));
        return err;
    }

    s_mounted = true;
    (void)mkdir(DOORBELL_EVENTS_DIR, 0755);

    xSemaphoreTake(s_sd_lock, portMAX_DELAY);
    load_index_locked();
    xSemaphoreGive(s_sd_lock);

    ESP_LOGI(TAG, "SD card mounted in 1-bit SDMMC mode at %s", DOORBELL_SD_MOUNT_POINT);
    return ESP_OK;
}

void sd_storage_get_stats(sd_storage_stats_t *out)
{
    if (!out) {
        return;
    }
    memset(out, 0, sizeof(*out));
    xSemaphoreTake(s_sd_lock, portMAX_DELAY);
    out->mounted     = s_mounted;
    out->event_count = s_record_count;
    if (s_mounted && s_card) {
        out->total_mb = ((uint64_t)s_card->csd.capacity * s_card->csd.sector_size) / (1024ULL * 1024ULL);
        uint64_t used_bytes = 0;
        for (size_t i = 0; i < s_record_count; ++i) {
            used_bytes += s_records[i].image_bytes;
        }
        uint64_t used_mb = used_bytes / (1024ULL * 1024ULL);
        out->free_mb = (out->total_mb > used_mb) ? (out->total_mb - used_mb) : 0ULL;
    }
    xSemaphoreGive(s_sd_lock);
}

esp_err_t sd_storage_save_event(visitor_event_type_t type,
                                const uint8_t *jpeg_buf,
                                size_t jpeg_len,
                                const char *note,
                                visitor_record_t *out_record)
{
    if (!jpeg_buf || jpeg_len == 0) {
        return ESP_ERR_INVALID_ARG;
    }

    xSemaphoreTake(s_sd_lock, portMAX_DELAY);

    visitor_record_t rec;
    memset(&rec, 0, sizeof(rec));
    time_t now = time(NULL);
    uint64_t ts = (now > 1700000000) ? (uint64_t)now : (uint64_t)(xTaskGetTickCount() / configTICK_RATE_HZ);
    uint32_t seq = s_seq_counter++;

    if (!visitor_make_id(ts, seq, rec.id, sizeof(rec.id), rec.filename, sizeof(rec.filename))) {
        xSemaphoreGive(s_sd_lock);
        return ESP_FAIL;
    }
    rec.type        = type;
    rec.timestamp_s = ts;
    rec.image_bytes = (uint32_t)jpeg_len;
    rec.notified    = false;
    if (note) {
        snprintf(rec.note, sizeof(rec.note), "%s", note);
    }

    if (!s_mounted) {
        if (out_record) *out_record = rec;
        xSemaphoreGive(s_sd_lock);
        return ESP_ERR_INVALID_STATE;
    }

    /* FIFO eviction if over record count or byte quota */
    const uint64_t max_bytes = (uint64_t)CONFIG_DOORBELL_SD_MAX_MB * 1024ULL * 1024ULL;
    size_t evict = visitor_plan_eviction(s_records,
                                         s_record_count,
                                         CONFIG_DOORBELL_SD_MAX_EVENTS,
                                         max_bytes,
                                         rec.image_bytes);
    if (evict > 0) {
        char old_path[128];
        for (size_t i = 0; i < evict; ++i) {
            snprintf(old_path, sizeof(old_path), "%s/%s", DOORBELL_EVENTS_DIR, s_records[i].filename);
            (void)unlink(old_path);
        }
        memmove(s_records, s_records + evict, (s_record_count - evict) * sizeof(visitor_record_t));
        s_record_count -= evict;
    }

    /* Write JPEG snapshot to SD card */
    char img_path[128];
    snprintf(img_path, sizeof(img_path), "%s/%s", DOORBELL_EVENTS_DIR, rec.filename);
    FILE *img_fp = fopen(img_path, "wb");
    if (!img_fp) {
        ESP_LOGE(TAG, "Failed to open %s for write", img_path);
        xSemaphoreGive(s_sd_lock);
        return ESP_FAIL;
    }
    size_t written = fwrite(jpeg_buf, 1, jpeg_len, img_fp);
    fflush(img_fp);
    fclose(img_fp);
    if (written != jpeg_len) {
        (void)unlink(img_path);
        xSemaphoreGive(s_sd_lock);
        return ESP_FAIL;
    }

    ensure_record_capacity(s_record_count + 1U);
    if (s_record_count < s_record_cap) {
        s_records[s_record_count++] = rec;
    }

    esp_err_t idx_err = rewrite_index_locked();
    if (out_record) {
        *out_record = rec;
    }
    xSemaphoreGive(s_sd_lock);
    return idx_err;
}

esp_err_t sd_storage_mark_notified(const char *event_id)
{
    if (!s_mounted || !visitor_id_is_safe(event_id)) {
        return ESP_ERR_INVALID_ARG;
    }
    xSemaphoreTake(s_sd_lock, portMAX_DELAY);
    bool found = false;
    for (size_t i = 0; i < s_record_count; ++i) {
        if (strcmp(s_records[i].id, event_id) == 0) {
            s_records[i].notified = true;
            found = true;
            break;
        }
    }
    esp_err_t err = found ? rewrite_index_locked() : ESP_ERR_NOT_FOUND;
    xSemaphoreGive(s_sd_lock);
    return err;
}

size_t sd_storage_list_events(visitor_record_t *out_records, size_t offset, size_t limit)
{
    if (!out_records || limit == 0) {
        return 0;
    }
    xSemaphoreTake(s_sd_lock, portMAX_DELAY);
    size_t copied = 0;
    if (offset < s_record_count) {
        /* Return newest first */
        size_t avail = s_record_count - offset;
        size_t count = avail < limit ? avail : limit;
        for (size_t i = 0; i < count; ++i) {
            size_t src_idx = (s_record_count - 1U) - offset - i;
            out_records[copied++] = s_records[src_idx];
        }
    }
    xSemaphoreGive(s_sd_lock);
    return copied;
}

esp_err_t sd_storage_get_photo_path(const char *event_id, char *path_out, size_t path_cap)
{
    if (!s_mounted || !visitor_id_is_safe(event_id) || !path_out || path_cap < 32U) {
        return ESP_ERR_INVALID_ARG;
    }
    int n = snprintf(path_out, path_cap, "%s/evt_%s.jpg", DOORBELL_EVENTS_DIR, event_id);
    if (n < 0 || (size_t)n >= path_cap) {
        return ESP_ERR_INVALID_SIZE;
    }
    struct stat st;
    if (stat(path_out, &st) != 0) {
        return ESP_ERR_NOT_FOUND;
    }
    return ESP_OK;
}

esp_err_t sd_storage_delete_event(const char *event_id)
{
    if (!s_mounted || !visitor_id_is_safe(event_id)) {
        return ESP_ERR_INVALID_ARG;
    }
    xSemaphoreTake(s_sd_lock, portMAX_DELAY);
    bool found = false;
    for (size_t i = 0; i < s_record_count; ++i) {
        if (strcmp(s_records[i].id, event_id) == 0) {
            char img_path[128];
            snprintf(img_path, sizeof(img_path), "%s/%s", DOORBELL_EVENTS_DIR, s_records[i].filename);
            (void)unlink(img_path);
            if (i + 1U < s_record_count) {
                memmove(&s_records[i], &s_records[i + 1U], (s_record_count - i - 1U) * sizeof(visitor_record_t));
            }
            s_record_count--;
            found = true;
            break;
        }
    }
    esp_err_t err = found ? rewrite_index_locked() : ESP_ERR_NOT_FOUND;
    xSemaphoreGive(s_sd_lock);
    return err;
}
