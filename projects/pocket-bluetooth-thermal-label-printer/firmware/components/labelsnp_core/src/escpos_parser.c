#include "escpos_parser.h"
#include "bitmap_packer.h"
#include <string.h>

static void emit_line(ls_escpos_parser_t *p, const uint8_t line[LABELSNP_LINE_BYTES]) {
    p->lines_emitted++;
    if (p->cb.on_raster_line) {
        p->cb.on_raster_line(p->cb.user_ctx, line);
    }
}

void ls_escpos_reset(ls_escpos_parser_t *p) {
    p->state = LS_EP_IDLE;
    p->align = 0U;
    p->scale_x = 1U;
    p->scale_y = 1U;
    p->hdr_idx = 0U;
    p->raster_rows_remaining = 0U;
    p->raster_col_idx = 0U;
    p->rle_payload_len = 0U;
    p->rle_payload_idx = 0U;
    p->text_len = 0U;
}

void ls_escpos_init(ls_escpos_parser_t *p, const ls_escpos_callbacks_t *cb) {
    memset(p, 0, sizeof(*p));
    if (cb) {
        p->cb = *cb;
    }
    ls_escpos_reset(p);
}

void ls_escpos_flush_text(ls_escpos_parser_t *p) {
    if (p->text_len == 0U) {
        return;
    }
    uint8_t line[LABELSNP_LINE_BYTES];
    for (uint8_t r = 0U; r < 16U; ++r) {
        ls_render_ascii_scanline(p->text_buf, p->text_len, r, p->align, p->scale_x, line);
        emit_line(p, line);
        if (p->scale_y >= 2U) {
            emit_line(p, line);
        }
    }
    p->text_len = 0U;
}

static void expand_double_width(const uint8_t *src, size_t src_bytes, uint8_t dst[LABELSNP_LINE_BYTES]) {
    memset(dst, 0, LABELSNP_LINE_BYTES);
    size_t out_idx = 0U;
    for (size_t i = 0U; i < src_bytes && out_idx + 1U < LABELSNP_LINE_BYTES; ++i) {
        uint16_t doubled = 0U;
        for (int b = 7; b >= 0; --b) {
            uint16_t bit = (uint16_t)((src[i] >> b) & 1U);
            doubled = (uint16_t)((doubled << 2U) | (bit ? 0x03U : 0x00U));
        }
        dst[out_idx++] = (uint8_t)(doubled >> 8U);
        dst[out_idx++] = (uint8_t)(doubled & 0xFFU);
    }
}

static void decode_and_emit_rle_block(ls_escpos_parser_t *p) {
    if (p->rle_width_bytes == 0U || p->rle_width_bytes > LABELSNP_LINE_BYTES || p->rle_height == 0U) {
        if (p->cb.on_error) {
            p->cb.on_error(p->cb.user_ctx, -1);
        }
        return;
    }
    size_t total_raw = (size_t)p->rle_width_bytes * (size_t)p->rle_height;
    /* Stream-safe decode in bounded chunks up to 24KB */
    static uint8_t raw_buf[24576];
    if (total_raw > sizeof(raw_buf)) {
        if (p->cb.on_error) {
            p->cb.on_error(p->cb.user_ctx, -2);
        }
        return;
    }
    size_t decoded = ls_rle_decode(p->rle_payload, p->rle_payload_len, raw_buf, total_raw);
    if (decoded != total_raw) {
        if (p->cb.on_error) {
            p->cb.on_error(p->cb.user_ctx, -3);
        }
        return;
    }
    uint8_t centered[LABELSNP_LINE_BYTES];
    for (uint16_t row = 0U; row < p->rle_height; ++row) {
        ls_center_row(raw_buf + (size_t)row * p->rle_width_bytes, p->rle_width_bytes, centered);
        emit_line(p, centered);
    }
    p->rle_blocks_decoded++;
}

static void feed_byte(ls_escpos_parser_t *p, uint8_t b) {
    switch (p->state) {
        case LS_EP_IDLE:
            if (b == 0x1BU) {
                p->state = LS_EP_ESC;
            } else if (b == 0x1DU) {
                p->state = LS_EP_GS;
            } else if (b == 0x1FU) {
                p->state = LS_EP_VENDOR_1F;
            } else if (b == '\n') {
                if (p->text_len > 0U) {
                    ls_escpos_flush_text(p);
                } else if (p->cb.on_feed_dots) {
                    p->cb.on_feed_dots(p->cb.user_ctx, 16U);
                }
            } else if (b == '\r') {
                /* ignore CR */
            } else if (b >= 0x20U && b <= 0x7EU) {
                if (p->text_len < LABELSNP_TEXT_BUF_MAX) {
                    p->text_buf[p->text_len++] = (char)b;
                }
            }
            break;

        case LS_EP_ESC:
            if (b == '@') {
                ls_escpos_reset(p);
                if (p->cb.on_init) {
                    p->cb.on_init(p->cb.user_ctx);
                }
            } else if (b == 'd') {
                ls_escpos_flush_text(p);
                p->state = LS_EP_ESC_D;
            } else if (b == 'J') {
                ls_escpos_flush_text(p);
                p->state = LS_EP_ESC_J;
            } else if (b == 'a') {
                p->state = LS_EP_ESC_A;
            } else if (b == '!') {
                p->state = LS_EP_ESC_EXCL;
            } else if (b == '7') {
                p->hdr_idx = 0U;
                p->state = LS_EP_ESC_7;
            } else {
                p->state = LS_EP_IDLE;
            }
            break;

        case LS_EP_ESC_D:
            if (p->cb.on_feed_dots) {
                p->cb.on_feed_dots(p->cb.user_ctx, (uint16_t)b * 24U);
            }
            p->state = LS_EP_IDLE;
            break;

        case LS_EP_ESC_J:
            if (p->cb.on_feed_dots) {
                p->cb.on_feed_dots(p->cb.user_ctx, (uint16_t)b);
            }
            p->state = LS_EP_IDLE;
            break;

        case LS_EP_ESC_A:
            p->align = (b <= 2U) ? b : 0U;
            p->state = LS_EP_IDLE;
            break;

        case LS_EP_ESC_EXCL:
            p->scale_y = (b & 0x10U) ? 2U : 1U;
            p->scale_x = (b & 0x20U) ? 2U : 1U;
            p->state = LS_EP_IDLE;
            break;

        case LS_EP_ESC_7:
            p->hdr_buf[p->hdr_idx++] = b;
            if (p->hdr_idx >= 3U) {
                uint16_t max_dots = (uint16_t)(((uint16_t)p->hdr_buf[0] + 1U) * 8U);
                uint16_t heat_us = (uint16_t)((uint16_t)p->hdr_buf[1] * 10U);
                uint16_t int_us = (uint16_t)((uint16_t)p->hdr_buf[2] * 10U);
                if (p->cb.on_heat_config) {
                    p->cb.on_heat_config(p->cb.user_ctx, max_dots, heat_us, int_us);
                }
                p->state = LS_EP_IDLE;
            }
            break;

        case LS_EP_GS:
            if (b == 'v') {
                ls_escpos_flush_text(p);
                p->hdr_idx = 0U;
                p->state = LS_EP_GS_RASTER_HDR;
            } else if (b == 'V') {
                ls_escpos_flush_text(p);
                p->state = LS_EP_GS_V_CUT;
            } else {
                p->state = LS_EP_IDLE;
            }
            break;

        case LS_EP_GS_V_CUT:
            if (b == 65U || b == 66U) {
                p->hdr_buf[0] = b;
                p->state = LS_EP_GS_V_CUT_N;
            } else {
                if (p->cb.on_cut_advance) {
                    p->cb.on_cut_advance(p->cb.user_ctx, b);
                }
                p->state = LS_EP_IDLE;
            }
            break;

        case LS_EP_GS_V_CUT_N:
            if (p->cb.on_feed_dots && b > 0U) {
                p->cb.on_feed_dots(p->cb.user_ctx, (uint16_t)b);
            }
            if (p->cb.on_cut_advance) {
                p->cb.on_cut_advance(p->cb.user_ctx, p->hdr_buf[0]);
            }
            p->state = LS_EP_IDLE;
            break;

        case LS_EP_GS_RASTER_HDR:
            /* Expect: '0' (0x30), m, xL, xH, yL, yH (6 bytes) */
            p->hdr_buf[p->hdr_idx++] = b;
            if (p->hdr_idx == 1U && b != '0') {
                p->state = LS_EP_IDLE;
                break;
            }
            if (p->hdr_idx >= 6U) {
                p->raster_mode = p->hdr_buf[1] & 0x03U;
                p->raster_width_bytes = (uint16_t)((uint16_t)p->hdr_buf[2] | ((uint16_t)p->hdr_buf[3] << 8U));
                p->raster_rows_remaining = (uint16_t)((uint16_t)p->hdr_buf[4] | ((uint16_t)p->hdr_buf[5] << 8U));
                p->raster_col_idx = 0U;
                memset(p->raster_row_buf, 0, sizeof(p->raster_row_buf));
                if (p->raster_width_bytes == 0U || p->raster_rows_remaining == 0U) {
                    p->state = LS_EP_IDLE;
                } else {
                    p->state = LS_EP_GS_RASTER_DATA;
                }
            }
            break;

        case LS_EP_GS_RASTER_DATA:
            if (p->raster_col_idx < LABELSNP_LINE_BYTES) {
                p->raster_row_buf[p->raster_col_idx] = b;
            }
            p->raster_col_idx++;
            if (p->raster_col_idx >= p->raster_width_bytes) {
                uint8_t out_line[LABELSNP_LINE_BYTES];
                size_t valid_w = (p->raster_width_bytes < LABELSNP_LINE_BYTES) ? p->raster_width_bytes : LABELSNP_LINE_BYTES;
                if (p->raster_mode == 1U || p->raster_mode == 3U) {
                    expand_double_width(p->raster_row_buf, valid_w, out_line);
                } else {
                    ls_center_row(p->raster_row_buf, valid_w, out_line);
                }
                emit_line(p, out_line);
                if (p->raster_mode == 2U || p->raster_mode == 3U) {
                    emit_line(p, out_line);
                }
                p->raster_col_idx = 0U;
                memset(p->raster_row_buf, 0, sizeof(p->raster_row_buf));
                p->raster_rows_remaining--;
                if (p->raster_rows_remaining == 0U) {
                    p->state = LS_EP_IDLE;
                }
            }
            break;

        case LS_EP_VENDOR_1F:
            if (b == 0x11U) {
                ls_escpos_flush_text(p);
                p->hdr_idx = 0U;
                p->state = LS_EP_RLE_HDR;
            } else {
                p->state = LS_EP_IDLE;
            }
            break;

        case LS_EP_RLE_HDR:
            /* 5 bytes: width_bytes(u8), height_lo, height_hi, len_lo, len_hi */
            p->hdr_buf[p->hdr_idx++] = b;
            if (p->hdr_idx >= 5U) {
                p->rle_width_bytes = p->hdr_buf[0];
                p->rle_height = (uint16_t)((uint16_t)p->hdr_buf[1] | ((uint16_t)p->hdr_buf[2] << 8U));
                p->rle_payload_len = (uint16_t)((uint16_t)p->hdr_buf[3] | ((uint16_t)p->hdr_buf[4] << 8U));
                p->rle_payload_idx = 0U;
                if (p->rle_payload_len == 0U || p->rle_payload_len > LABELSNP_RLE_MAX_PAYLOAD) {
                    if (p->cb.on_error) {
                        p->cb.on_error(p->cb.user_ctx, -4);
                    }
                    p->state = LS_EP_IDLE;
                } else {
                    p->state = LS_EP_RLE_DATA;
                }
            }
            break;

        case LS_EP_RLE_DATA:
            p->rle_payload[p->rle_payload_idx++] = b;
            if (p->rle_payload_idx >= p->rle_payload_len) {
                decode_and_emit_rle_block(p);
                p->state = LS_EP_IDLE;
            }
            break;
    }
}

void ls_escpos_feed(ls_escpos_parser_t *p, const uint8_t *data, size_t len) {
    if (!p || !data) {
        return;
    }
    for (size_t i = 0U; i < len; ++i) {
        feed_byte(p, data[i]);
    }
}
