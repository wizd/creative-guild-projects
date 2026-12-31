#ifndef QUOTECLOCK_QUOTE_STORE_H
#define QUOTECLOCK_QUOTE_STORE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define QC_LANG_EN 0
#define QC_LANG_ZH 1
#define QC_HL_NONE 0xFFFFu

#define QC_MAX_QUOTE_BYTES  512
#define QC_MAX_TITLE_BYTES  128
#define QC_MAX_AUTHOR_BYTES 128

typedef struct {
    uint8_t hour;
    uint8_t minute;
    uint8_t lang;
    uint8_t match_quality; /* 0=exact, 1=within_15m, 2=hour_slot, 3=custom */
    uint16_t hl_start_byte;
    uint16_t hl_len_byte;
    char quote[QC_MAX_QUOTE_BYTES];
    char title[QC_MAX_TITLE_BYTES];
    char author[QC_MAX_AUTHOR_BYTES];
} qc_quote_t;

typedef struct {
    const uint8_t *buf;
    size_t size;
    uint32_t quote_count;
    uint32_t en_table_offset;
    uint32_t zh_table_offset;
    uint32_t data_offset;
    uint32_t payload_crc32;
} qc_store_t;

uint32_t qc_crc32(const uint8_t *data, size_t len);

/* Validate QCLK v1 binary header and CRC32 checksum. Returns 0 on success. */
int qc_store_init(qc_store_t *store, const uint8_t *buf, size_t size);

/* O(1) minute lookup from compiled .qbin image. Returns 0 on success. */
int qc_store_lookup_minute(const qc_store_t *store, uint8_t lang, uint8_t hour, uint8_t minute, qc_quote_t *out);

/* Resolve custom quote override if exact minute matches in custom table, else fallback to .qbin. */
int qc_store_lookup_with_custom(
    const qc_store_t *store,
    const qc_quote_t *custom_quotes,
    size_t custom_count,
    uint8_t lang,
    uint8_t hour,
    uint8_t minute,
    qc_quote_t *out
);

#ifdef __cplusplus
}
#endif

#endif /* QUOTECLOCK_QUOTE_STORE_H */
