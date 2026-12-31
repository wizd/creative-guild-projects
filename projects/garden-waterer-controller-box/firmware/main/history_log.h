#pragma once

#include <stdbool.h>
#include <stddef.h>
#include "garden_types.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint32_t magic;
    uint16_t head;  /* Next write index (0..GROW02_MAX_HISTORY-1) */
    uint16_t count; /* Valid entries (0..GROW02_MAX_HISTORY) */
    history_entry_t entries[GROW02_MAX_HISTORY];
} history_ring_t;

void history_log_init(history_ring_t *ring);
bool history_log_load(history_ring_t *ring);
bool history_log_append(history_ring_t *ring, const history_entry_t *entry);
size_t history_log_get_recent(const history_ring_t *ring, history_entry_t *out, size_t max_items);
bool history_log_clear(history_ring_t *ring);

#ifdef __cplusplus
}
#endif
