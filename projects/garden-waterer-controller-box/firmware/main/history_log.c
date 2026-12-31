#include "history_log.h"

#include <string.h>

#ifdef GROW02_HOST_TEST
#include "esp_mocks.h"
#else
#include "esp_log.h"
#include "nvs.h"
#endif

#define HIST_MAGIC 0x48495331u /* "HIS1" */

#ifndef GROW02_HOST_TEST
static const char *TAG = "history_log";
#endif
static const char *NVS_NS = "grow02";
static const char *NVS_KEY_HIST = "hist_v1";

void history_log_init(history_ring_t *ring) {
    if (!ring) return;
    memset(ring, 0, sizeof(*ring));
    ring->magic = HIST_MAGIC;
}

static bool history_log_persist(const history_ring_t *ring) {
    if (!ring) return false;
#ifdef GROW02_HOST_TEST
    return mock_nvs_set_blob(NVS_NS, NVS_KEY_HIST, ring, sizeof(*ring));
#else
    nvs_handle_t h = 0;
    esp_err_t err = nvs_open(NVS_NS, NVS_READWRITE, &h);
    if (err != ESP_OK) return false;
    err = nvs_set_blob(h, NVS_KEY_HIST, ring, sizeof(*ring));
    if (err == ESP_OK) err = nvs_commit(h);
    nvs_close(h);
    if (err != ESP_OK) {
        ESP_LOGW(TAG, "Failed to persist history: %s", esp_err_to_name(err));
        return false;
    }
    return true;
#endif
}

bool history_log_load(history_ring_t *ring) {
    if (!ring) return false;
    size_t sz = sizeof(*ring);
#ifdef GROW02_HOST_TEST
    if (!mock_nvs_get_blob(NVS_NS, NVS_KEY_HIST, ring, &sz) || sz != sizeof(*ring) ||
        ring->magic != HIST_MAGIC || ring->head >= GROW02_MAX_HISTORY || ring->count > GROW02_MAX_HISTORY) {
        history_log_init(ring);
        return false;
    }
    return true;
#else
    nvs_handle_t h = 0;
    esp_err_t err = nvs_open(NVS_NS, NVS_READONLY, &h);
    if (err != ESP_OK) {
        history_log_init(ring);
        return false;
    }
    err = nvs_get_blob(h, NVS_KEY_HIST, ring, &sz);
    nvs_close(h);
    if (err != ESP_OK || sz != sizeof(*ring) ||
        ring->magic != HIST_MAGIC || ring->head >= GROW02_MAX_HISTORY || ring->count > GROW02_MAX_HISTORY) {
        history_log_init(ring);
        return false;
    }
    return true;
#endif
}

bool history_log_append(history_ring_t *ring, const history_entry_t *entry) {
    if (!ring || !entry) return false;
    if (ring->magic != HIST_MAGIC) {
        history_log_init(ring);
    }
    ring->entries[ring->head] = *entry;
    ring->head = (uint16_t)((ring->head + 1u) % GROW02_MAX_HISTORY);
    if (ring->count < GROW02_MAX_HISTORY) {
        ring->count++;
    }
    return history_log_persist(ring);
}

size_t history_log_get_recent(const history_ring_t *ring, history_entry_t *out, size_t max_items) {
    if (!ring || !out || max_items == 0 || ring->magic != HIST_MAGIC) return 0;
    size_t n = ring->count;
    if (n > max_items) n = max_items;
    for (size_t i = 0; i < n; i++) {
        size_t idx = (size_t)((ring->head + GROW02_MAX_HISTORY - 1u - i) % GROW02_MAX_HISTORY);
        out[i] = ring->entries[idx];
    }
    return n;
}

bool history_log_clear(history_ring_t *ring) {
    if (!ring) return false;
    history_log_init(ring);
    return history_log_persist(ring);
}
