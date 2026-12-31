#ifndef AIRPROBE_TRIGGER_H
#define AIRPROBE_TRIGGER_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define APWF_MAGIC_0 'A'
#define APWF_MAGIC_1 'P'
#define APWF_MAGIC_2 'W'
#define APWF_MAGIC_3 'F'
#define APWF_VERSION 1U

#define APWF_ENC_RAW 0U
#define APWF_ENC_RLE 1U

#define APWF_FLAG_TRIGGERED  (1U << 0)
#define APWF_FLAG_SIMULATOR  (1U << 1)
#define APWF_FLAG_VREF_FAULT (1U << 2)

#define APWF_HEADER_BYTES    24U
#define APWF_CRC_BYTES       4U

typedef enum {
    AP_TRIG_NONE = 0,
    AP_TRIG_RISING_EDGE,
    AP_TRIG_FALLING_EDGE,
    AP_TRIG_ANY_EDGE,
    AP_TRIG_HIGH_LEVEL,
    AP_TRIG_LOW_LEVEL,
    AP_TRIG_PATTERN
} ap_trig_type_t;

typedef struct {
    ap_trig_type_t type;
    uint8_t channel;        /* 0..7 for single-channel modes */
    uint8_t pattern_mask;   /* Bitmask for AP_TRIG_PATTERN */
    uint8_t pattern_value;  /* Expected value under pattern_mask */
    uint8_t pre_trigger_pct;/* 0..90% of capture depth retained before trigger */
} ap_trig_cfg_t;

typedef struct {
    ap_trig_cfg_t cfg;
    uint8_t *ring_buf;
    size_t capacity;        /* Desired total captured sample count */
    size_t pre_samples;     /* Target samples kept prior to trigger */
    size_t write_idx;       /* Ring write cursor */
    size_t total_seen;      /* Samples fed since arm */
    size_t post_remaining;  /* Samples still needed after trigger fires */
    size_t trigger_pos;     /* Index in finalized output where trigger occurred */
    uint8_t prev_sample;
    bool has_prev;
    bool armed;
    bool triggered;
    bool complete;
} ap_capture_engine_t;

typedef struct {
    uint8_t version;
    uint8_t encoding;
    uint8_t channel_mask;
    uint8_t flags;
    uint32_t sample_rate_hz;
    uint32_t sample_count;
    uint32_t trigger_index;
    uint16_t vref_mv;
} apwf_meta_t;

/* Capture & Trigger Engine */
bool ap_capture_init(ap_capture_engine_t *eng, uint8_t *ring_buf, size_t capacity, const ap_trig_cfg_t *cfg);
void ap_capture_arm(ap_capture_engine_t *eng);
size_t ap_capture_feed(ap_capture_engine_t *eng, const uint8_t *samples, size_t count);
bool ap_capture_extract(const ap_capture_engine_t *eng, uint8_t *out_samples, size_t out_cap,
                        size_t *out_len, size_t *out_trigger_idx);

/* Lossless RLE Compression: pairs of [run_len (1..255), sample_byte] */
size_t ap_rle_encode(const uint8_t *raw, size_t raw_len, uint8_t *out, size_t out_cap);
size_t ap_rle_decode(const uint8_t *rle, size_t rle_len, uint8_t *out, size_t out_cap);

/* IEEE 802.3 CRC32 */
uint32_t ap_crc32(const uint8_t *data, size_t len);

/* APWF Binary Frame Packing / Unpacking (WebSocket binary stream format) */
size_t apwf_pack_frame(const apwf_meta_t *meta, const uint8_t *raw_samples, size_t raw_len,
                       bool prefer_rle, uint8_t *frame_out, size_t frame_cap);
bool apwf_unpack_frame(const uint8_t *frame, size_t frame_len, apwf_meta_t *meta_out,
                       uint8_t *samples_out, size_t samples_cap, size_t *samples_len_out);

#ifdef __cplusplus
}
#endif

#endif /* AIRPROBE_TRIGGER_H */
