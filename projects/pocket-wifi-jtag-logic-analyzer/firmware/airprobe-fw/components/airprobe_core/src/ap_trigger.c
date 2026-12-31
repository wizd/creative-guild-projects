#include "ap_trigger.h"
#include <string.h>

static bool evaluate_trigger(const ap_trig_cfg_t *cfg, uint8_t prev, uint8_t cur, bool has_prev) {
    uint8_t mask = (uint8_t)(1U << (cfg->channel & 7U));
    bool prev_hi = (prev & mask) != 0;
    bool cur_hi = (cur & mask) != 0;

    switch (cfg->type) {
        case AP_TRIG_NONE:
            return true;
        case AP_TRIG_RISING_EDGE:
            return has_prev && !prev_hi && cur_hi;
        case AP_TRIG_FALLING_EDGE:
            return has_prev && prev_hi && !cur_hi;
        case AP_TRIG_ANY_EDGE:
            return has_prev && (prev_hi != cur_hi);
        case AP_TRIG_HIGH_LEVEL:
            return cur_hi;
        case AP_TRIG_LOW_LEVEL:
            return !cur_hi;
        case AP_TRIG_PATTERN:
            return (cur & cfg->pattern_mask) == (cfg->pattern_value & cfg->pattern_mask);
        default:
            return false;
    }
}

bool ap_capture_init(ap_capture_engine_t *eng, uint8_t *ring_buf, size_t capacity, const ap_trig_cfg_t *cfg) {
    if (!eng || !ring_buf || capacity == 0 || !cfg) {
        return false;
    }
    memset(eng, 0, sizeof(*eng));
    eng->cfg = *cfg;
    if (eng->cfg.channel > 7U) {
        eng->cfg.channel = 0U;
    }
    if (eng->cfg.pre_trigger_pct > 90U) {
        eng->cfg.pre_trigger_pct = 90U;
    }
    eng->ring_buf = ring_buf;
    eng->capacity = capacity;
    eng->pre_samples = (capacity * eng->cfg.pre_trigger_pct) / 100U;
    if (eng->pre_samples >= capacity) {
        eng->pre_samples = capacity - 1U;
    }
    return true;
}

void ap_capture_arm(ap_capture_engine_t *eng) {
    if (!eng) {
        return;
    }
    eng->write_idx = 0;
    eng->total_seen = 0;
    eng->post_remaining = 0;
    eng->trigger_pos = 0;
    eng->prev_sample = 0;
    eng->has_prev = false;
    eng->armed = true;
    eng->triggered = false;
    eng->complete = false;
}

size_t ap_capture_feed(ap_capture_engine_t *eng, const uint8_t *samples, size_t count) {
    if (!eng || !samples || !eng->armed || eng->complete) {
        return 0;
    }

    size_t consumed = 0;
    for (size_t i = 0; i < count; i++) {
        uint8_t s = samples[i];
        eng->ring_buf[eng->write_idx] = s;
        eng->write_idx = (eng->write_idx + 1U) % eng->capacity;
        eng->total_seen++;
        consumed++;

        if (!eng->triggered) {
            /* Ensure pre-trigger window is filled before checking trigger condition (except NONE) */
            bool pre_ready = (eng->cfg.type == AP_TRIG_NONE) || (eng->total_seen > eng->pre_samples);
            if (pre_ready && evaluate_trigger(&eng->cfg, eng->prev_sample, s, eng->has_prev)) {
                eng->triggered = true;
                size_t kept_pre = (eng->total_seen - 1U < eng->pre_samples)
                                      ? (eng->total_seen - 1U)
                                      : eng->pre_samples;
                eng->trigger_pos = kept_pre;
                eng->post_remaining = eng->capacity - kept_pre - 1U;
                if (eng->post_remaining == 0U) {
                    eng->complete = true;
                    eng->armed = false;
                    break;
                }
            }
        } else {
            if (eng->post_remaining > 0U) {
                eng->post_remaining--;
            }
            if (eng->post_remaining == 0U) {
                eng->complete = true;
                eng->armed = false;
                break;
            }
        }

        eng->prev_sample = s;
        eng->has_prev = true;
    }
    return consumed;
}

bool ap_capture_extract(const ap_capture_engine_t *eng, uint8_t *out_samples, size_t out_cap,
                        size_t *out_len, size_t *out_trigger_idx) {
    if (!eng || !out_samples || !out_len || !out_trigger_idx || !eng->complete) {
        return false;
    }
    size_t valid = (eng->total_seen < eng->capacity) ? eng->total_seen : eng->capacity;
    if (out_cap < valid) {
        return false;
    }

    /* Oldest sample in ring when total_seen >= capacity is at write_idx; else at 0 */
    size_t start = (eng->total_seen >= eng->capacity) ? eng->write_idx : 0U;
    size_t first_chunk = eng->capacity - start;
    if (first_chunk > valid) {
        first_chunk = valid;
    }
    memcpy(out_samples, eng->ring_buf + start, first_chunk);
    if (valid > first_chunk) {
        memcpy(out_samples + first_chunk, eng->ring_buf, valid - first_chunk);
    }

    *out_len = valid;
    *out_trigger_idx = eng->trigger_pos;
    return true;
}

size_t ap_rle_encode(const uint8_t *raw, size_t raw_len, uint8_t *out, size_t out_cap) {
    if (!raw || !out) {
        return 0;
    }
    size_t i = 0;
    size_t o = 0;
    while (i < raw_len) {
        uint8_t val = raw[i];
        uint8_t run = 1;
        while (i + run < raw_len && raw[i + run] == val && run < 255U) {
            run++;
        }
        if (o + 2U > out_cap) {
            return 0; /* Overflow */
        }
        out[o++] = run;
        out[o++] = val;
        i += run;
    }
    return o;
}

size_t ap_rle_decode(const uint8_t *rle, size_t rle_len, uint8_t *out, size_t out_cap) {
    if (!rle || !out || (rle_len & 1U) != 0U) {
        return 0;
    }
    size_t o = 0;
    for (size_t i = 0; i < rle_len; i += 2U) {
        uint8_t run = rle[i];
        uint8_t val = rle[i + 1U];
        if (run == 0U || o + run > out_cap) {
            return 0;
        }
        memset(out + o, val, run);
        o += run;
    }
    return o;
}

uint32_t ap_crc32(const uint8_t *data, size_t len) {
    uint32_t crc = 0xFFFFFFFFU;
    for (size_t i = 0; i < len; i++) {
        crc ^= data[i];
        for (int b = 0; b < 8; b++) {
            uint32_t mask = (uint32_t)-(int32_t)(crc & 1U);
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
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t get_u32_le(const uint8_t *p) {
    return ((uint32_t)p[0]) |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

size_t apwf_pack_frame(const apwf_meta_t *meta, const uint8_t *raw_samples, size_t raw_len,
                       bool prefer_rle, uint8_t *frame_out, size_t frame_cap) {
    if (!meta || !raw_samples || !frame_out || frame_cap < APWF_HEADER_BYTES + APWF_CRC_BYTES) {
        return 0;
    }

    uint8_t encoding = APWF_ENC_RAW;
    size_t payload_cap = frame_cap - APWF_HEADER_BYTES - APWF_CRC_BYTES;
    size_t payload_len = 0;

    if (prefer_rle) {
        size_t rle_len = ap_rle_encode(raw_samples, raw_len, frame_out + APWF_HEADER_BYTES, payload_cap);
        if (rle_len > 0 && rle_len < raw_len) {
            encoding = APWF_ENC_RLE;
            payload_len = rle_len;
        }
    }

    if (encoding == APWF_ENC_RAW) {
        if (raw_len > payload_cap) {
            return 0;
        }
        memcpy(frame_out + APWF_HEADER_BYTES, raw_samples, raw_len);
        payload_len = raw_len;
    }

    frame_out[0] = APWF_MAGIC_0;
    frame_out[1] = APWF_MAGIC_1;
    frame_out[2] = APWF_MAGIC_2;
    frame_out[3] = APWF_MAGIC_3;
    frame_out[4] = APWF_VERSION;
    frame_out[5] = encoding;
    frame_out[6] = meta->channel_mask;
    frame_out[7] = meta->flags;
    put_u32_le(frame_out + 8, meta->sample_rate_hz);
    put_u32_le(frame_out + 12, (uint32_t)raw_len);
    put_u32_le(frame_out + 16, meta->trigger_index);
    put_u16_le(frame_out + 20, meta->vref_mv);
    put_u16_le(frame_out + 22, 0U);

    size_t body_len = APWF_HEADER_BYTES + payload_len;
    uint32_t crc = ap_crc32(frame_out, body_len);
    put_u32_le(frame_out + body_len, crc);
    return body_len + APWF_CRC_BYTES;
}

bool apwf_unpack_frame(const uint8_t *frame, size_t frame_len, apwf_meta_t *meta_out,
                       uint8_t *samples_out, size_t samples_cap, size_t *samples_len_out) {
    if (!frame || !meta_out || !samples_out || !samples_len_out) {
        return false;
    }
    if (frame_len < APWF_HEADER_BYTES + APWF_CRC_BYTES) {
        return false;
    }
    if (frame[0] != APWF_MAGIC_0 || frame[1] != APWF_MAGIC_1 ||
        frame[2] != APWF_MAGIC_2 || frame[3] != APWF_MAGIC_3) {
        return false;
    }
    if (frame[4] != APWF_VERSION) {
        return false;
    }

    size_t body_len = frame_len - APWF_CRC_BYTES;
    uint32_t expected_crc = get_u32_le(frame + body_len);
    if (ap_crc32(frame, body_len) != expected_crc) {
        return false;
    }

    meta_out->version = frame[4];
    meta_out->encoding = frame[5];
    meta_out->channel_mask = frame[6];
    meta_out->flags = frame[7];
    meta_out->sample_rate_hz = get_u32_le(frame + 8);
    meta_out->sample_count = get_u32_le(frame + 12);
    meta_out->trigger_index = get_u32_le(frame + 16);
    meta_out->vref_mv = get_u16_le(frame + 20);

    size_t payload_len = body_len - APWF_HEADER_BYTES;
    const uint8_t *payload = frame + APWF_HEADER_BYTES;

    if (meta_out->sample_count > samples_cap) {
        return false;
    }

    if (meta_out->encoding == APWF_ENC_RAW) {
        if (payload_len != meta_out->sample_count) {
            return false;
        }
        memcpy(samples_out, payload, payload_len);
        *samples_len_out = payload_len;
        return true;
    }
    if (meta_out->encoding == APWF_ENC_RLE) {
        size_t dec = ap_rle_decode(payload, payload_len, samples_out, samples_cap);
        if (dec != meta_out->sample_count) {
            return false;
        }
        *samples_len_out = dec;
        return true;
    }
    return false;
}
