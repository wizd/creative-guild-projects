#ifndef LABELSNP_BITMAP_PACKER_H
#define LABELSNP_BITMAP_PACKER_H

#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#include "labelsnp_config.h"

#ifdef __cplusplus
extern "C" {
#endif

/**
 * Pack 1-byte-per-pixel grayscale/binary row into MSB-first 1-bit raster line.
 * Pixels with value < threshold (dark) become bit 1 (heated black dot).
 * Returns number of output bytes written (ceil(pixel_count / 8)).
 */
size_t ls_pack_mono_row(const uint8_t *pixels, size_t pixel_count, uint8_t threshold,
                        uint8_t *out_bytes, size_t out_capacity);

/**
 * Center a source 1-bit raster line (src_width_bytes <= 48) into a 48-byte (384-dot)
 * thermal printhead line buffer. Out-of-bounds areas are zero-filled (white).
 */
void ls_center_row(const uint8_t *src, size_t src_width_bytes,
                   uint8_t dst[LABELSNP_LINE_BYTES]);

/** Count total heated dots (set bits) across a full 48-byte (384-dot) line. */
uint16_t ls_popcount_line(const uint8_t line[LABELSNP_LINE_BYTES]);

/** Count heated dots within one of the 6 strobe groups (group_idx in 0..5). */
uint16_t ls_popcount_group(const uint8_t line[LABELSNP_LINE_BYTES], uint8_t group_idx);

/**
 * PackBits RLE encoder (shared wire format with Web Studio escposEncoder.ts).
 * Header h (int8):
 *   0..127   -> copy (h + 1) literal bytes
 *  -127..-1  -> repeat next byte (1 - h) times
 *  -128      -> no-op
 * Returns encoded byte count, or 0 on output buffer overflow / invalid args.
 */
size_t ls_rle_encode(const uint8_t *src, size_t src_len, uint8_t *dst, size_t dst_cap);

/**
 * PackBits RLE decoder with strict bounds checking against malformed BLE packets.
 * Returns decoded byte count, or 0 on truncated/corrupt input or overflow.
 */
size_t ls_rle_decode(const uint8_t *src, size_t src_len, uint8_t *dst, size_t dst_cap);

/**
 * Render one scanline (row_in_glyph in 0..15) of an ASCII text string using the
 * built-in 8x16 bitmap font into a 48-byte thermal line buffer.
 * align: 0 = left, 1 = center, 2 = right; scale_x: 1 or 2.
 */
void ls_render_ascii_scanline(const char *text, size_t text_len, uint8_t row_in_glyph,
                              uint8_t align, uint8_t scale_x,
                              uint8_t out_line[LABELSNP_LINE_BYTES]);

#ifdef __cplusplus
}
#endif

#endif /* LABELSNP_BITMAP_PACKER_H */
