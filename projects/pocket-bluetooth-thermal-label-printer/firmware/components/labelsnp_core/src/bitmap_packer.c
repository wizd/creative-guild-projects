#include "bitmap_packer.h"
#include <string.h>

static uint8_t popcount8(uint8_t b) {
    b = (uint8_t)(b - ((b >> 1U) & 0x55U));
    b = (uint8_t)((b & 0x33U) + ((b >> 2U) & 0x33U));
    return (uint8_t)(((b + (b >> 4U)) & 0x0FU));
}

size_t ls_pack_mono_row(const uint8_t *pixels, size_t pixel_count, uint8_t threshold,
                        uint8_t *out_bytes, size_t out_capacity) {
    if (!pixels || !out_bytes || pixel_count == 0U) {
        return 0U;
    }
    size_t needed = (pixel_count + 7U) / 8U;
    if (needed > out_capacity) {
        return 0U;
    }
    memset(out_bytes, 0, needed);
    for (size_t i = 0U; i < pixel_count; ++i) {
        if (pixels[i] < threshold) {
            out_bytes[i >> 3U] |= (uint8_t)(0x80U >> (i & 7U));
        }
    }
    return needed;
}

void ls_center_row(const uint8_t *src, size_t src_width_bytes,
                   uint8_t dst[LABELSNP_LINE_BYTES]) {
    memset(dst, 0, LABELSNP_LINE_BYTES);
    if (!src || src_width_bytes == 0U) {
        return;
    }
    if (src_width_bytes >= LABELSNP_LINE_BYTES) {
        size_t src_off = (src_width_bytes - LABELSNP_LINE_BYTES) / 2U;
        memcpy(dst, src + src_off, LABELSNP_LINE_BYTES);
        return;
    }
    size_t dst_off = (LABELSNP_LINE_BYTES - src_width_bytes) / 2U;
    memcpy(dst + dst_off, src, src_width_bytes);
}

uint16_t ls_popcount_line(const uint8_t line[LABELSNP_LINE_BYTES]) {
    uint16_t total = 0U;
    for (size_t i = 0U; i < LABELSNP_LINE_BYTES; ++i) {
        total = (uint16_t)(total + popcount8(line[i]));
    }
    return total;
}

uint16_t ls_popcount_group(const uint8_t line[LABELSNP_LINE_BYTES], uint8_t group_idx) {
    if (group_idx >= LABELSNP_STROBE_GROUPS) {
        return 0U;
    }
    uint16_t total = 0U;
    size_t base = (size_t)group_idx * LABELSNP_BYTES_PER_GROUP;
    for (size_t i = 0U; i < LABELSNP_BYTES_PER_GROUP; ++i) {
        total = (uint16_t)(total + popcount8(line[base + i]));
    }
    return total;
}

size_t ls_rle_encode(const uint8_t *src, size_t src_len, uint8_t *dst, size_t dst_cap) {
    if (!src || !dst || src_len == 0U || dst_cap == 0U) {
        return 0U;
    }
    size_t in_pos = 0U;
    size_t out_pos = 0U;

    while (in_pos < src_len) {
        /* Look ahead for a run of >= 3 identical bytes (or 2 at end) */
        size_t run = 1U;
        while (in_pos + run < src_len && run < 128U && src[in_pos + run] == src[in_pos]) {
            run++;
        }
        if (run >= 3U) {
            if (out_pos + 2U > dst_cap) {
                return 0U;
            }
            dst[out_pos++] = (uint8_t)(int8_t)(1 - (int)run);
            dst[out_pos++] = src[in_pos];
            in_pos += run;
        } else {
            size_t lit_start = in_pos;
            size_t lit_len = 0U;
            while (in_pos < src_len && lit_len < 128U) {
                /* Stop literal block if an upcoming run of >= 3 begins */
                if (in_pos + 2U < src_len &&
                    src[in_pos] == src[in_pos + 1U] &&
                    src[in_pos] == src[in_pos + 2U]) {
                    break;
                }
                in_pos++;
                lit_len++;
            }
            if (lit_len == 0U) {
                /* Edge case: run == 2 followed by run >= 3 handled safely */
                lit_len = 1U;
                in_pos++;
            }
            if (out_pos + 1U + lit_len > dst_cap) {
                return 0U;
            }
            dst[out_pos++] = (uint8_t)(lit_len - 1U);
            memcpy(dst + out_pos, src + lit_start, lit_len);
            out_pos += lit_len;
        }
    }
    return out_pos;
}

size_t ls_rle_decode(const uint8_t *src, size_t src_len, uint8_t *dst, size_t dst_cap) {
    if (!src || !dst || src_len == 0U || dst_cap == 0U) {
        return 0U;
    }
    size_t in_pos = 0U;
    size_t out_pos = 0U;

    while (in_pos < src_len) {
        int8_t hdr = (int8_t)src[in_pos++];
        if (hdr >= 0) {
            size_t count = (size_t)hdr + 1U;
            if (in_pos + count > src_len || out_pos + count > dst_cap) {
                return 0U;
            }
            memcpy(dst + out_pos, src + in_pos, count);
            in_pos += count;
            out_pos += count;
        } else if (hdr != -128) {
            size_t count = (size_t)(1 - (int)hdr);
            if (in_pos >= src_len || out_pos + count > dst_cap) {
                return 0U;
            }
            uint8_t val = src[in_pos++];
            memset(dst + out_pos, val, count);
            out_pos += count;
        }
        /* hdr == -128 (0x80) is PackBits NOP */
    }
    return out_pos;
}

/* Compact 8x8 uppercase/digit/symbol bitmap scaled 2x vertically to 8x16 for ESC/POS text fallback */
static uint8_t glyph_row8(char ch, uint8_t r8) {
    if (ch >= 'a' && ch <= 'z') {
        ch = (char)(ch - 'a' + 'A');
    }
    switch (ch) {
        case ' ': return 0x00;
        case '-': { static const uint8_t g[8] = {0x00,0x00,0x00,0x7E,0x00,0x00,0x00,0x00}; return g[r8]; }
        case '/': { static const uint8_t g[8] = {0x02,0x04,0x08,0x10,0x20,0x40,0x80,0x00}; return g[r8]; }
        case ':': { static const uint8_t g[8] = {0x00,0x18,0x18,0x00,0x18,0x18,0x00,0x00}; return g[r8]; }
        case '.': { static const uint8_t g[8] = {0x00,0x00,0x00,0x00,0x00,0x18,0x18,0x00}; return g[r8]; }
        case '0': { static const uint8_t g[8] = {0x3C,0x66,0x6E,0x76,0x66,0x66,0x3C,0x00}; return g[r8]; }
        case '1': { static const uint8_t g[8] = {0x18,0x38,0x18,0x18,0x18,0x18,0x7E,0x00}; return g[r8]; }
        case '2': { static const uint8_t g[8] = {0x3C,0x66,0x06,0x1C,0x30,0x60,0x7E,0x00}; return g[r8]; }
        case '3': { static const uint8_t g[8] = {0x3C,0x66,0x06,0x1C,0x06,0x66,0x3C,0x00}; return g[r8]; }
        case '4': { static const uint8_t g[8] = {0x0C,0x1C,0x3C,0x6C,0x7E,0x0C,0x0C,0x00}; return g[r8]; }
        case '5': { static const uint8_t g[8] = {0x7E,0x60,0x7C,0x06,0x06,0x66,0x3C,0x00}; return g[r8]; }
        case '6': { static const uint8_t g[8] = {0x3C,0x60,0x7C,0x66,0x66,0x66,0x3C,0x00}; return g[r8]; }
        case '7': { static const uint8_t g[8] = {0x7E,0x06,0x0C,0x18,0x30,0x30,0x30,0x00}; return g[r8]; }
        case '8': { static const uint8_t g[8] = {0x3C,0x66,0x66,0x3C,0x66,0x66,0x3C,0x00}; return g[r8]; }
        case '9': { static const uint8_t g[8] = {0x3C,0x66,0x66,0x3E,0x06,0x0C,0x38,0x00}; return g[r8]; }
        case 'A': { static const uint8_t g[8] = {0x18,0x3C,0x66,0x7E,0x66,0x66,0x66,0x00}; return g[r8]; }
        case 'B': { static const uint8_t g[8] = {0x7C,0x66,0x66,0x7C,0x66,0x66,0x7C,0x00}; return g[r8]; }
        case 'C': { static const uint8_t g[8] = {0x3C,0x66,0x60,0x60,0x60,0x66,0x3C,0x00}; return g[r8]; }
        case 'E': { static const uint8_t g[8] = {0x7E,0x60,0x60,0x78,0x60,0x60,0x7E,0x00}; return g[r8]; }
        case 'L': { static const uint8_t g[8] = {0x60,0x60,0x60,0x60,0x60,0x60,0x7E,0x00}; return g[r8]; }
        case 'N': { static const uint8_t g[8] = {0x66,0x76,0x7E,0x7E,0x6E,0x66,0x66,0x00}; return g[r8]; }
        case 'O': { static const uint8_t g[8] = {0x3C,0x66,0x66,0x66,0x66,0x66,0x3C,0x00}; return g[r8]; }
        case 'P': { static const uint8_t g[8] = {0x7C,0x66,0x66,0x7C,0x60,0x60,0x60,0x00}; return g[r8]; }
        case 'S': { static const uint8_t g[8] = {0x3C,0x66,0x60,0x3C,0x06,0x66,0x3C,0x00}; return g[r8]; }
        case 'T': { static const uint8_t g[8] = {0x7E,0x18,0x18,0x18,0x18,0x18,0x18,0x00}; return g[r8]; }
        case 'U': { static const uint8_t g[8] = {0x66,0x66,0x66,0x66,0x66,0x66,0x3C,0x00}; return g[r8]; }
        default:  { static const uint8_t g[8] = {0x7E,0x42,0x5A,0x5A,0x5A,0x42,0x7E,0x00}; return g[r8]; }
    }
}

void ls_render_ascii_scanline(const char *text, size_t text_len, uint8_t row_in_glyph,
                              uint8_t align, uint8_t scale_x,
                              uint8_t out_line[LABELSNP_LINE_BYTES]) {
    memset(out_line, 0, LABELSNP_LINE_BYTES);
    if (!text || text_len == 0U || row_in_glyph >= 16U) {
        return;
    }
    uint8_t sx = (scale_x >= 2U) ? 2U : 1U;
    size_t max_chars = LABELSNP_LINE_BYTES / sx;
    if (text_len > max_chars) {
        text_len = max_chars;
    }
    size_t used_bytes = text_len * sx;
    size_t start_byte = 0U;
    if (align == 1U) {
        start_byte = (LABELSNP_LINE_BYTES - used_bytes) / 2U;
    } else if (align == 2U) {
        start_byte = LABELSNP_LINE_BYTES - used_bytes;
    }

    uint8_t r8 = (uint8_t)(row_in_glyph >> 1U);
    for (size_t i = 0U; i < text_len; ++i) {
        uint8_t bits = glyph_row8(text[i], r8);
        if (sx == 1U) {
            out_line[start_byte + i] = bits;
        } else {
            uint16_t doubled = 0U;
            for (int b = 7; b >= 0; --b) {
                uint16_t bit = (uint16_t)((bits >> b) & 1U);
                doubled = (uint16_t)((doubled << 2U) | (bit ? 0x03U : 0x00U));
            }
            out_line[start_byte + i * 2U] = (uint8_t)(doubled >> 8U);
            out_line[start_byte + i * 2U + 1U] = (uint8_t)(doubled & 0xFFU);
        }
    }
}
