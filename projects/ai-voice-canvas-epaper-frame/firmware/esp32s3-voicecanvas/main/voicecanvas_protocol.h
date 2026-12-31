#ifndef VOICECANVAS_PROTOCOL_H
#define VOICECANVAS_PROTOCOL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define VC_EPD_MAGIC_0       'V'
#define VC_EPD_MAGIC_1       'C'
#define VC_EPD_MAGIC_2       '6'
#define VC_EPD_MAGIC_3       'E'
#define VC_EPD_VERSION       1U
#define VC_EPD_HEADER_BYTES  16U
#define VC_EPD_WIDTH         800U
#define VC_EPD_HEIGHT        480U
#define VC_EPD_PAYLOAD_BYTES ((VC_EPD_WIDTH * VC_EPD_HEIGHT) / 2U)
#define VC_EPD_TOTAL_BYTES   (VC_EPD_HEADER_BYTES + VC_EPD_PAYLOAD_BYTES)

#define VC_WAV_HEADER_BYTES  44U

typedef struct {
    uint8_t  version;
    uint8_t  palette_id;    /* 0 = Spectra-6, 1 = ACeP-7 */
    uint16_t width;
    uint16_t height;
    uint16_t flags;         /* Bit 0: 0 = landscape, 1 = portrait */
    uint32_t payload_crc32;
    uint32_t payload_bytes;
} vc_epd6_header_t;

typedef enum {
    VC_PROTO_OK = 0,
    VC_PROTO_ERR_SHORT_BUFFER = -1,
    VC_PROTO_ERR_BAD_MAGIC = -2,
    VC_PROTO_ERR_BAD_VERSION = -3,
    VC_PROTO_ERR_BAD_DIMENSIONS = -4,
    VC_PROTO_ERR_CRC_MISMATCH = -5
} vc_proto_err_t;

/** Standard IEEE 802.3 CRC32 (matches server src/server/crc32.ts byte-for-byte). */
uint32_t vc_crc32(const uint8_t *data, size_t len);

/** Parse and validate 16-byte .epd6 header and verify payload CRC32. */
vc_proto_err_t vc_epd6_parse_and_verify(const uint8_t *buf, size_t len, vc_epd6_header_t *out_hdr);

/** Extract pixel nibble (0..15) at (x, y) from validated .epd6 buffer. */
uint8_t vc_epd6_get_pixel_nibble(const uint8_t *buf, uint16_t width, uint16_t x, uint16_t y);

/** Build a standard 44-byte RIFF/WAVE PCM header (16kHz 16-bit mono). */
void vc_wav_write_header(uint8_t out_header[VC_WAV_HEADER_BYTES], uint32_t sample_rate,
                         uint16_t num_channels, uint16_t bits_per_sample, uint32_t pcm_data_bytes);

/** Convert 1S LiPo cell voltage in mV (3000..4200) to percentage (0..100). */
uint8_t vc_lipo_mv_to_percent(uint16_t mv);

#ifdef __cplusplus
}
#endif

#endif /* VOICECANVAS_PROTOCOL_H */
