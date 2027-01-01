#include "channel_store.h"
#include "band_tuner.h"

#include <string.h>

#define SA_HEADER_BYTES 12U /* magic(4) + ver(2) + count(2) + crc32(4) */
#define SA_RECORD_BYTES 32U /* band(1) + rssi(1) + snr(1) + pad(1) + freq(4) + label(24) */

uint32_t sa_crc32(const uint8_t *data, size_t len) {
    uint32_t crc = 0xFFFFFFFFU;
    for (size_t i = 0; i < len; ++i) {
        crc ^= (uint32_t)data[i];
        for (int bit = 0; bit < 8; ++bit) {
            uint32_t mask = -(crc & 1U);
            crc = (crc >> 1) ^ (0xEDB88320U & mask);
        }
    }
    return ~crc;
}

static void put_u16_le(uint8_t *p, uint16_t v) {
    p[0] = (uint8_t)(v & 0xFFU);
    p[1] = (uint8_t)((v >> 8) & 0xFFU);
}

static void put_u32_le(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)(v & 0xFFU);
    p[1] = (uint8_t)((v >> 8) & 0xFFU);
    p[2] = (uint8_t)((v >> 16) & 0xFFU);
    p[3] = (uint8_t)((v >> 24) & 0xFFU);
}

static uint16_t get_u16_le(const uint8_t *p) {
    return (uint16_t)p[0] | ((uint16_t)p[1] << 8);
}

static uint32_t get_u32_le(const uint8_t *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

void sa_store_init(sa_channel_store_t *store) {
    if (!store) return;
    memset(store, 0, sizeof(*store));
}

bool sa_store_upsert(sa_channel_store_t *store, const sa_station_t *station) {
    if (!store || !station) return false;
    if (!sa_tuner_is_valid_freq(station->band, station->freq_khz)) {
        return false;
    }
    for (size_t i = 0; i < store->count; ++i) {
        if (store->entries[i].band == station->band && store->entries[i].freq_khz == station->freq_khz) {
            store->entries[i] = *station;
            store->entries[i].label[sizeof(store->entries[i].label) - 1U] = '\0';
            return true;
        }
    }
    if (store->count >= SA_MAX_PRESETS) {
        return false;
    }
    store->entries[store->count] = *station;
    store->entries[store->count].label[sizeof(store->entries[store->count].label) - 1U] = '\0';
    store->count++;
    return true;
}

bool sa_store_remove(sa_channel_store_t *store, sa_band_t band, uint32_t freq_khz) {
    if (!store) return false;
    for (size_t i = 0; i < store->count; ++i) {
        if (store->entries[i].band == band && store->entries[i].freq_khz == freq_khz) {
            for (size_t j = i + 1; j < store->count; ++j) {
                store->entries[j - 1] = store->entries[j];
            }
            store->count--;
            return true;
        }
    }
    return false;
}

const sa_station_t *sa_store_find(const sa_channel_store_t *store, sa_band_t band, uint32_t freq_khz) {
    if (!store) return NULL;
    for (size_t i = 0; i < store->count; ++i) {
        if (store->entries[i].band == band && store->entries[i].freq_khz == freq_khz) {
            return &store->entries[i];
        }
    }
    return NULL;
}

size_t sa_store_list_by_band(const sa_channel_store_t *store, sa_band_t band, sa_station_t *out, size_t max_out) {
    if (!store || !out) return 0U;
    size_t written = 0U;
    for (size_t i = 0; i < store->count && written < max_out; ++i) {
        if (store->entries[i].band == band) {
            out[written++] = store->entries[i];
        }
    }
    return written;
}

void sa_store_sort_by_rssi_desc(sa_channel_store_t *store) {
    if (!store || store->count < 2U) return;
    /* Stable insertion sort descending by RSSI, tie-break by SNR desc then freq asc */
    for (size_t i = 1; i < store->count; ++i) {
        sa_station_t key = store->entries[i];
        size_t j = i;
        while (j > 0U) {
            const sa_station_t *prev = &store->entries[j - 1];
            bool should_swap = (key.rssi_dbuv > prev->rssi_dbuv) ||
                               (key.rssi_dbuv == prev->rssi_dbuv && key.snr_db > prev->snr_db) ||
                               (key.rssi_dbuv == prev->rssi_dbuv && key.snr_db == prev->snr_db && key.freq_khz < prev->freq_khz);
            if (!should_swap) break;
            store->entries[j] = store->entries[j - 1];
            --j;
        }
        store->entries[j] = key;
    }
}

size_t sa_store_serialized_size(const sa_channel_store_t *store) {
    if (!store) return 0U;
    return SA_HEADER_BYTES + store->count * SA_RECORD_BYTES;
}

size_t sa_store_serialize(const sa_channel_store_t *store, uint8_t *buf, size_t buf_len) {
    if (!store || !buf) return 0U;
    size_t needed = sa_store_serialized_size(store);
    if (buf_len < needed) return 0U;

    put_u32_le(buf + 0, SA_STORE_MAGIC);
    put_u16_le(buf + 4, (uint16_t)SA_STORE_VERSION);
    put_u16_le(buf + 6, (uint16_t)store->count);

    uint8_t *payload = buf + SA_HEADER_BYTES;
    for (size_t i = 0; i < store->count; ++i) {
        uint8_t *rec = payload + i * SA_RECORD_BYTES;
        memset(rec, 0, SA_RECORD_BYTES);
        rec[0] = (uint8_t)store->entries[i].band;
        rec[1] = (uint8_t)store->entries[i].rssi_dbuv;
        rec[2] = (uint8_t)store->entries[i].snr_db;
        rec[3] = 0U;
        put_u32_le(rec + 4, store->entries[i].freq_khz);
        memcpy(rec + 8, store->entries[i].label, 24U);
        rec[31] = '\0';
    }
    uint32_t crc = sa_crc32(payload, store->count * SA_RECORD_BYTES);
    put_u32_le(buf + 8, crc);
    return needed;
}

bool sa_store_deserialize(sa_channel_store_t *store, const uint8_t *buf, size_t buf_len) {
    if (!store || !buf || buf_len < SA_HEADER_BYTES) return false;
    if (get_u32_le(buf + 0) != SA_STORE_MAGIC) return false;
    if (get_u16_le(buf + 4) != SA_STORE_VERSION) return false;
    uint16_t cnt = get_u16_le(buf + 6);
    if (cnt > SA_MAX_PRESETS) return false;
    size_t expected = SA_HEADER_BYTES + (size_t)cnt * SA_RECORD_BYTES;
    if (buf_len < expected) return false;

    const uint8_t *payload = buf + SA_HEADER_BYTES;
    uint32_t stored_crc = get_u32_le(buf + 8);
    if (sa_crc32(payload, (size_t)cnt * SA_RECORD_BYTES) != stored_crc) {
        return false;
    }

    sa_channel_store_t tmp;
    sa_store_init(&tmp);
    for (uint16_t i = 0; i < cnt; ++i) {
        const uint8_t *rec = payload + (size_t)i * SA_RECORD_BYTES;
        sa_station_t st;
        memset(&st, 0, sizeof(st));
        st.band = (sa_band_t)rec[0];
        st.rssi_dbuv = (int8_t)rec[1];
        st.snr_db = (int8_t)rec[2];
        st.freq_khz = get_u32_le(rec + 4);
        memcpy(st.label, rec + 8, 24U);
        st.label[23] = '\0';
        if (!sa_store_upsert(&tmp, &st)) {
            return false;
        }
    }
    *store = tmp;
    return true;
}
