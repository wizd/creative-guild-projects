#include "voicecanvas_protocol.h"

#include <string.h>

static uint16_t read_u16_le(const uint8_t *p) {
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t read_u32_le(const uint8_t *p) {
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

static void write_u16_le(uint8_t *p, uint16_t v) {
    p[0] = (uint8_t)(v & 0xFFU);
    p[1] = (uint8_t)((v >> 8) & 0xFFU);
}

static void write_u32_le(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)(v & 0xFFU);
    p[1] = (uint8_t)((v >> 8) & 0xFFU);
    p[2] = (uint8_t)((v >> 16) & 0xFFU);
    p[3] = (uint8_t)((v >> 24) & 0xFFU);
}

uint32_t vc_crc32(const uint8_t *data, size_t len) {
    uint32_t crc = 0xFFFFFFFFU;
    for (size_t i = 0; i < len; i++) {
        crc ^= (uint32_t)data[i];
        for (int b = 0; b < 8; b++) {
            uint32_t mask = (uint32_t)-(int32_t)(crc & 1U);
            crc = (crc >> 1) ^ (0xEDB88320U & mask);
        }
    }
    return ~crc;
}

vc_proto_err_t vc_epd6_parse_and_verify(const uint8_t *buf, size_t len, vc_epd6_header_t *out_hdr) {
    if (buf == NULL || out_hdr == NULL || len < VC_EPD_HEADER_BYTES) {
        return VC_PROTO_ERR_SHORT_BUFFER;
    }
    if (buf[0] != (uint8_t)VC_EPD_MAGIC_0 ||
        buf[1] != (uint8_t)VC_EPD_MAGIC_1 ||
        buf[2] != (uint8_t)VC_EPD_MAGIC_2 ||
        buf[3] != (uint8_t)VC_EPD_MAGIC_3) {
        return VC_PROTO_ERR_BAD_MAGIC;
    }

    uint8_t version = buf[4];
    if (version != VC_EPD_VERSION) {
        return VC_PROTO_ERR_BAD_VERSION;
    }

    uint8_t palette_id = buf[5];
    uint16_t width = read_u16_le(&buf[6]);
    uint16_t height = read_u16_le(&buf[8]);
    uint16_t flags = read_u16_le(&buf[10]);
    uint32_t expected_crc = read_u32_le(&buf[12]);

    if (width == 0U || height == 0U || ((uint32_t)width * (uint32_t)height) % 2U != 0U) {
        return VC_PROTO_ERR_BAD_DIMENSIONS;
    }
    uint32_t payload_bytes = ((uint32_t)width * (uint32_t)height) / 2U;
    if (len != VC_EPD_HEADER_BYTES + (size_t)payload_bytes) {
        return VC_PROTO_ERR_SHORT_BUFFER;
    }

    uint32_t computed_crc = vc_crc32(&buf[VC_EPD_HEADER_BYTES], payload_bytes);
    if (computed_crc != expected_crc) {
        return VC_PROTO_ERR_CRC_MISMATCH;
    }

    out_hdr->version = version;
    out_hdr->palette_id = palette_id;
    out_hdr->width = width;
    out_hdr->height = height;
    out_hdr->flags = flags;
    out_hdr->payload_crc32 = expected_crc;
    out_hdr->payload_bytes = payload_bytes;
    return VC_PROTO_OK;
}

uint8_t vc_epd6_get_pixel_nibble(const uint8_t *buf, uint16_t width, uint16_t x, uint16_t y) {
    uint32_t idx = (uint32_t)y * (uint32_t)width + (uint32_t)x;
    uint8_t packed = buf[VC_EPD_HEADER_BYTES + (idx >> 1)];
    return (idx & 1U) == 0U ? (uint8_t)((packed >> 4) & 0x0FU) : (uint8_t)(packed & 0x0FU);
}

void vc_wav_write_header(uint8_t out_header[VC_WAV_HEADER_BYTES], uint32_t sample_rate,
                         uint16_t num_channels, uint16_t bits_per_sample, uint32_t pcm_data_bytes) {
    uint16_t block_align = (uint16_t)(num_channels * (bits_per_sample / 8U));
    uint32_t byte_rate = sample_rate * (uint32_t)block_align;

    memcpy(&out_header[0], "RIFF", 4);
    write_u32_le(&out_header[4], 36U + pcm_data_bytes);
    memcpy(&out_header[8], "WAVE", 4);
    memcpy(&out_header[12], "fmt ", 4);
    write_u32_le(&out_header[16], 16U);
    write_u16_le(&out_header[20], 1U); /* PCM */
    write_u16_le(&out_header[22], num_channels);
    write_u32_le(&out_header[24], sample_rate);
    write_u32_le(&out_header[28], byte_rate);
    write_u16_le(&out_header[32], block_align);
    write_u16_le(&out_header[34], bits_per_sample);
    memcpy(&out_header[36], "data", 4);
    write_u32_le(&out_header[40], pcm_data_bytes);
}

uint8_t vc_lipo_mv_to_percent(uint16_t mv) {
    static const struct {
        uint16_t mv;
        uint8_t pct;
    } lut[] = {
        {4200, 100}, {4110, 92}, {4020, 82}, {3950, 72},
        {3870, 60},  {3800, 48}, {3740, 35}, {3680, 22},
        {3600, 12},  {3480, 5},  {3300, 0}
    };
    if (mv >= lut[0].mv) return 100;
    size_t n = sizeof(lut) / sizeof(lut[0]);
    if (mv <= lut[n - 1].mv) return 0;
    for (size_t i = 0; i + 1 < n; i++) {
        if (mv >= lut[i + 1].mv) {
            uint32_t dv = (uint32_t)(lut[i].mv - lut[i + 1].mv);
            uint32_t dp = (uint32_t)(lut[i].pct - lut[i + 1].pct);
            uint32_t pos = (uint32_t)(mv - lut[i + 1].mv);
            return (uint8_t)(lut[i + 1].pct + (pos * dp) / dv);
        }
    }
    return 0;
}
