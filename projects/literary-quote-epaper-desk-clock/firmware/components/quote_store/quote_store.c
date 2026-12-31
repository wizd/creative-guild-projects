#include "quote_store.h"
#include <string.h>

#define QC_HEADER_SIZE     32u
#define QC_INDEX_ENTRY_SZ  8u
#define QC_RECORD_HDR_SZ   16u
#define QC_MINUTES_PER_DAY 1440u

static uint16_t rd_u16(const uint8_t *p) {
    return (uint16_t)p[0] | ((uint16_t)p[1] << 8);
}

static uint32_t rd_u32(const uint8_t *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

uint32_t qc_crc32(const uint8_t *data, size_t len) {
    uint32_t crc = 0xFFFFFFFFu;
    for (size_t i = 0; i < len; ++i) {
        crc ^= data[i];
        for (int b = 0; b < 8; ++b) {
            uint32_t mask = -(crc & 1u);
            crc = (crc >> 1) ^ (0xEDB88320u & mask);
        }
    }
    return ~crc;
}

int qc_store_init(qc_store_t *store, const uint8_t *buf, size_t size) {
    if (!store || !buf || size < QC_HEADER_SIZE + 2u * QC_MINUTES_PER_DAY * QC_INDEX_ENTRY_SZ) {
        return -1;
    }
    if (memcmp(buf, "QCLK", 4) != 0) {
        return -2;
    }
    uint16_t version = rd_u16(buf + 4);
    if (version != 1u) {
        return -3;
    }
    uint32_t quote_count = rd_u32(buf + 8);
    uint32_t en_off = rd_u32(buf + 12);
    uint32_t zh_off = rd_u32(buf + 16);
    uint32_t data_off = rd_u32(buf + 20);
    uint32_t expected_crc = rd_u32(buf + 24);

    if (en_off < QC_HEADER_SIZE || zh_off < en_off + QC_MINUTES_PER_DAY * QC_INDEX_ENTRY_SZ ||
        data_off < zh_off + QC_MINUTES_PER_DAY * QC_INDEX_ENTRY_SZ || data_off > size) {
        return -4;
    }

    uint32_t actual_crc = qc_crc32(buf + QC_HEADER_SIZE, size - QC_HEADER_SIZE);
    if (actual_crc != expected_crc) {
        return -5;
    }

    store->buf = buf;
    store->size = size;
    store->quote_count = quote_count;
    store->en_table_offset = en_off;
    store->zh_table_offset = zh_off;
    store->data_offset = data_off;
    store->payload_crc32 = expected_crc;
    return 0;
}

int qc_store_lookup_minute(const qc_store_t *store, uint8_t lang, uint8_t hour, uint8_t minute, qc_quote_t *out) {
    if (!store || !store->buf || !out || hour >= 24u || minute >= 60u) {
        return -1;
    }
    uint32_t table_off = (lang == QC_LANG_ZH) ? store->zh_table_offset : store->en_table_offset;
    uint32_t mod = (uint32_t)hour * 60u + (uint32_t)minute;
    size_t idx_pos = (size_t)table_off + (size_t)mod * QC_INDEX_ENTRY_SZ;
    if (idx_pos + QC_INDEX_ENTRY_SZ > store->size) {
        return -2;
    }

    uint32_t rec_off = rd_u32(store->buf + idx_pos);
    uint16_t rec_len = rd_u16(store->buf + idx_pos + 4);
    uint8_t match_quality = store->buf[idx_pos + 6];

    if (rec_len < QC_RECORD_HDR_SZ || (size_t)rec_off + rec_len > store->size) {
        return -3;
    }

    const uint8_t *rec = store->buf + rec_off;
    uint8_t rh = rec[0];
    uint8_t rm = rec[1];
    uint8_t rlang = rec[2];
    uint16_t hl_start = rd_u16(rec + 4);
    uint16_t hl_len = rd_u16(rec + 6);
    uint16_t qlen = rd_u16(rec + 8);
    uint16_t tlen = rd_u16(rec + 10);
    uint16_t alen = rd_u16(rec + 12);

    if ((size_t)QC_RECORD_HDR_SZ + qlen + tlen + alen > rec_len) {
        return -4;
    }
    if (qlen >= QC_MAX_QUOTE_BYTES || tlen >= QC_MAX_TITLE_BYTES || alen >= QC_MAX_AUTHOR_BYTES) {
        return -5;
    }

    memset(out, 0, sizeof(*out));
    out->hour = rh;
    out->minute = rm;
    out->lang = rlang;
    out->match_quality = match_quality;
    out->hl_start_byte = hl_start;
    out->hl_len_byte = hl_len;

    const uint8_t *p = rec + QC_RECORD_HDR_SZ;
    memcpy(out->quote, p, qlen);
    out->quote[qlen] = '\0';
    p += qlen;
    memcpy(out->title, p, tlen);
    out->title[tlen] = '\0';
    p += tlen;
    memcpy(out->author, p, alen);
    out->author[alen] = '\0';
    return 0;
}

int qc_store_lookup_with_custom(
    const qc_store_t *store,
    const qc_quote_t *custom_quotes,
    size_t custom_count,
    uint8_t lang,
    uint8_t hour,
    uint8_t minute,
    qc_quote_t *out
) {
    if (custom_quotes && custom_count > 0 && out) {
        for (size_t i = 0; i < custom_count; ++i) {
            if (custom_quotes[i].hour == hour && custom_quotes[i].minute == minute &&
                custom_quotes[i].lang == lang) {
                *out = custom_quotes[i];
                out->match_quality = 3;
                return 0;
            }
        }
    }
    return qc_store_lookup_minute(store, lang, hour, minute, out);
}
