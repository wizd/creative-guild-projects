#ifndef LABELSNP_ESCPOS_PARSER_H
#define LABELSNP_ESCPOS_PARSER_H

#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#include "labelsnp_config.h"

#ifdef __cplusplus
extern "C" {
#endif

#define LABELSNP_TEXT_BUF_MAX    64U
#define LABELSNP_RLE_MAX_PAYLOAD 4096U

typedef struct {
    void *user_ctx;
    void (*on_init)(void *ctx);
    void (*on_raster_line)(void *ctx, const uint8_t line[LABELSNP_LINE_BYTES]);
    void (*on_feed_dots)(void *ctx, uint16_t dots);
    void (*on_cut_advance)(void *ctx, uint8_t mode);
    void (*on_heat_config)(void *ctx, uint16_t max_dots, uint16_t heat_time_us, uint16_t heat_interval_us);
    void (*on_error)(void *ctx, int err_code);
} ls_escpos_callbacks_t;

typedef enum {
    LS_EP_IDLE = 0,
    LS_EP_ESC,
    LS_EP_GS,
    LS_EP_VENDOR_1F,
    LS_EP_ESC_D,
    LS_EP_ESC_J,
    LS_EP_ESC_A,
    LS_EP_ESC_EXCL,
    LS_EP_ESC_7,
    LS_EP_GS_V_CUT,
    LS_EP_GS_V_CUT_N,
    LS_EP_GS_RASTER_HDR,
    LS_EP_GS_RASTER_DATA,
    LS_EP_RLE_HDR,
    LS_EP_RLE_DATA
} ls_escpos_state_t;

typedef struct {
    ls_escpos_callbacks_t cb;
    ls_escpos_state_t state;
    uint8_t align;      /* 0=left, 1=center, 2=right */
    uint8_t scale_x;    /* 1 or 2 */
    uint8_t scale_y;    /* 1 or 2 */
    uint8_t hdr_buf[8];
    uint8_t hdr_idx;

    /* Active GS v 0 raster transfer */
    uint8_t raster_mode;
    uint16_t raster_width_bytes;
    uint16_t raster_rows_remaining;
    uint16_t raster_col_idx;
    uint8_t raster_row_buf[LABELSNP_LINE_BYTES];

    /* Active 0x1F 0x11 LabelSnap RLE transfer */
    uint8_t rle_width_bytes;
    uint16_t rle_height;
    uint16_t rle_payload_len;
    uint16_t rle_payload_idx;
    uint8_t rle_payload[LABELSNP_RLE_MAX_PAYLOAD];

    /* Text line accumulator */
    char text_buf[LABELSNP_TEXT_BUF_MAX];
    size_t text_len;

    /* Counters */
    uint32_t lines_emitted;
    uint32_t rle_blocks_decoded;
} ls_escpos_parser_t;

void ls_escpos_init(ls_escpos_parser_t *p, const ls_escpos_callbacks_t *cb);
void ls_escpos_reset(ls_escpos_parser_t *p);
void ls_escpos_feed(ls_escpos_parser_t *p, const uint8_t *data, size_t len);
void ls_escpos_flush_text(ls_escpos_parser_t *p);

#ifdef __cplusplus
}
#endif

#endif /* LABELSNP_ESCPOS_PARSER_H */
