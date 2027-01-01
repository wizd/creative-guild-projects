#ifndef SOLARALERT_CHANNEL_STORE_H
#define SOLARALERT_CHANNEL_STORE_H

#include "solaralert_types.h"

#ifdef __cplusplus
extern "C" {
#endif

#define SA_MAX_PRESETS 64U
#define SA_STORE_MAGIC 0x52504153U /* 'SAPR' */
#define SA_STORE_VERSION 1U

typedef struct {
    sa_station_t entries[SA_MAX_PRESETS];
    size_t count;
} sa_channel_store_t;

void sa_store_init(sa_channel_store_t *store);
bool sa_store_upsert(sa_channel_store_t *store, const sa_station_t *station);
bool sa_store_remove(sa_channel_store_t *store, sa_band_t band, uint32_t freq_khz);
const sa_station_t *sa_store_find(const sa_channel_store_t *store, sa_band_t band, uint32_t freq_khz);
size_t sa_store_list_by_band(const sa_channel_store_t *store, sa_band_t band, sa_station_t *out, size_t max_out);
void sa_store_sort_by_rssi_desc(sa_channel_store_t *store);

/* Deterministic NVS-compatible binary serialization with IEEE CRC32 */
size_t sa_store_serialized_size(const sa_channel_store_t *store);
size_t sa_store_serialize(const sa_channel_store_t *store, uint8_t *buf, size_t buf_len);
bool sa_store_deserialize(sa_channel_store_t *store, const uint8_t *buf, size_t buf_len);
uint32_t sa_crc32(const uint8_t *data, size_t len);

#ifdef __cplusplus
}
#endif

#endif /* SOLARALERT_CHANNEL_STORE_H */
