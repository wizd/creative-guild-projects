#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "voicecanvas_protocol.h"

static void test_crc32_standard_vector(void) {
    const uint8_t msg[] = "123456789";
    uint32_t c = vc_crc32(msg, 9);
    assert(c == 0xCBF43926U);
    printf("  [PASS] IEEE 802.3 CRC32 standard vector == 0x%08x\n", c);
}

static void test_wav_header_builder(void) {
    uint8_t hdr[VC_WAV_HEADER_BYTES];
    uint32_t pcm_bytes = 16000U * 2U * 3U; /* 3 seconds @ 16kHz 16-bit mono */
    vc_wav_write_header(hdr, 16000U, 1U, 16U, pcm_bytes);
    assert(memcmp(&hdr[0], "RIFF", 4) == 0);
    assert(memcmp(&hdr[8], "WAVE", 4) == 0);
    assert(memcmp(&hdr[12], "fmt ", 4) == 0);
    assert(memcmp(&hdr[36], "data", 4) == 0);
    uint32_t data_len = (uint32_t)hdr[40] | ((uint32_t)hdr[41] << 8) |
                        ((uint32_t)hdr[42] << 16) | ((uint32_t)hdr[43] << 24);
    assert(data_len == pcm_bytes);
    printf("  [PASS] 44-byte RIFF/WAVE 16kHz mono header verified (%u PCM bytes)\n", data_len);
}

static void test_lipo_soc_curve(void) {
    assert(vc_lipo_mv_to_percent(4250) == 100);
    assert(vc_lipo_mv_to_percent(4200) == 100);
    assert(vc_lipo_mv_to_percent(3800) == 48);
    assert(vc_lipo_mv_to_percent(3300) == 0);
    assert(vc_lipo_mv_to_percent(3100) == 0);
    assert(vc_lipo_mv_to_percent(4000) > vc_lipo_mv_to_percent(3700));
    printf("  [PASS] 1S LiPo voltage-to-SoC lookup curve verified\n");
}

static void test_epd6_corruption_rejection(void) {
    uint8_t tiny[VC_EPD_HEADER_BYTES + 8];
    memset(tiny, 0, sizeof(tiny));
    tiny[0] = 'V'; tiny[1] = 'C'; tiny[2] = '6'; tiny[3] = 'E';
    tiny[4] = 1; tiny[5] = 0;
    tiny[6] = 4; tiny[7] = 0; /* width=4 */
    tiny[8] = 4; tiny[9] = 0; /* height=4 -> 8 bytes payload */
    for (int i = 0; i < 8; i++) tiny[VC_EPD_HEADER_BYTES + i] = 0x13;
    uint32_t crc = vc_crc32(&tiny[VC_EPD_HEADER_BYTES], 8);
    tiny[12] = (uint8_t)(crc & 0xFFU);
    tiny[13] = (uint8_t)((crc >> 8) & 0xFFU);
    tiny[14] = (uint8_t)((crc >> 16) & 0xFFU);
    tiny[15] = (uint8_t)((crc >> 24) & 0xFFU);

    vc_epd6_header_t hdr;
    assert(vc_epd6_parse_and_verify(tiny, sizeof(tiny), &hdr) == VC_PROTO_OK);
    assert(vc_epd6_get_pixel_nibble(tiny, 4, 0, 0) == 0x1);
    assert(vc_epd6_get_pixel_nibble(tiny, 4, 1, 0) == 0x3);

    /* Flip 1 bit and confirm CRC rejection */
    tiny[VC_EPD_HEADER_BYTES + 3] ^= 0x01;
    assert(vc_epd6_parse_and_verify(tiny, sizeof(tiny), &hdr) == VC_PROTO_ERR_CRC_MISMATCH);
    printf("  [PASS] .epd6 nibble unpack & 1-bit CRC32 tamper detection verified\n");
}

static void test_server_generated_epd6(const char *path) {
    FILE *fp = fopen(path, "rb");
    assert(fp != NULL);
    fseek(fp, 0, SEEK_END);
    long sz = ftell(fp);
    rewind(fp);
    assert(sz == (long)VC_EPD_TOTAL_BYTES);

    uint8_t *buf = (uint8_t *)malloc((size_t)sz);
    assert(buf != NULL);
    size_t nread = fread(buf, 1, (size_t)sz, fp);
    fclose(fp);
    assert(nread == (size_t)sz);

    vc_epd6_header_t hdr;
    vc_proto_err_t err = vc_epd6_parse_and_verify(buf, nread, &hdr);
    assert(err == VC_PROTO_OK);
    assert(hdr.width == 800 && hdr.height == 480 && hdr.palette_id == 0);

    /* Verify every single nibble is a valid Spectra 6 hardware code (0,1,2,3,5,6) */
    uint32_t valid_count = 0;
    for (uint16_t y = 0; y < hdr.height; y++) {
        for (uint16_t x = 0; x < hdr.width; x++) {
            uint8_t n = vc_epd6_get_pixel_nibble(buf, hdr.width, x, y);
            assert(n == 0 || n == 1 || n == 2 || n == 3 || n == 5 || n == 6);
            valid_count++;
        }
    }
    assert(valid_count == 800U * 480U);
    printf("  [PASS] Cross-verified server-generated %s (%u bytes, CRC32=0x%08x, 384000 valid Spectra-6 pixels)\n",
           path, (unsigned)nread, hdr.payload_crc32);
    free(buf);
}

int main(int argc, char **argv) {
    printf("Running VoiceCanvas ESP32-S3 Firmware C11 Host Tests...\n");
    test_crc32_standard_vector();
    test_wav_header_builder();
    test_lipo_soc_curve();
    test_epd6_corruption_rejection();
    if (argc > 1 && argv[1][0] != '\0') {
        test_server_generated_epd6(argv[1]);
    }
    printf("ALL FIRMWARE HOST TESTS PASSED.\n");
    return 0;
}
