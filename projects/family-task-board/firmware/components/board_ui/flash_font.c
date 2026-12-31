// tools/make_fonts.py 生成的字库，直接从 flash 读取，不占内存，也没有加载时间。
//
//   "FBF1" | u16 字数 | u8 行高 | u8 基线（从行底量起）
//   u16 码位[字数]，升序，补齐到 4 字节
//   { u32 点阵偏移, u8 步进, u8 宽, u8 高, i8 左偏移, i8 下偏移, 3 字节空 }[字数]
//   4 位灰度点阵，高半字节在前，行间不对齐
//
// EMBED_FILES 不保证对齐，多字节字段用 memcpy 读。
#include "flash_font.h"

#include <string.h>

#define HEADER 8
#define RECORD 12

static uint16_t u16_at(const uint8_t *p)
{
    uint16_t v;
    memcpy(&v, p, sizeof v);
    return v;
}

static const uint8_t *record_at(const uint8_t *blob, uint32_t index)
{
    uint32_t count = u16_at(blob + 4);
    return blob + HEADER + ((count * 2 + 3) & ~3u) + index * RECORD;
}

static bool get_glyph(const lv_font_t *font, lv_font_glyph_dsc_t *out, uint32_t letter, uint32_t next)
{
    LV_UNUSED(next);
    const uint8_t *blob = font->dsc;
    int lo = 0, hi = u16_at(blob + 4) - 1;
    while (lo <= hi) {
        int mid = (lo + hi) / 2;
        uint16_t code = u16_at(blob + HEADER + mid * 2);
        if (code < letter) {
            lo = mid + 1;
        } else if (code > letter) {
            hi = mid - 1;
        } else {
            const uint8_t *r = record_at(blob, mid);
            out->adv_w = r[4];
            out->box_w = r[5];
            out->box_h = r[6];
            out->ofs_x = (int8_t)r[7];
            out->ofs_y = (int8_t)r[8];
            out->stride = 0;
            out->format = LV_FONT_GLYPH_FORMAT_A8;
            out->is_placeholder = false;
            out->gid.index = mid + 1;  // LVGL 把 0 当作没有字形
            return true;
        }
    }
    return false;
}

static const void *get_bitmap(lv_font_glyph_dsc_t *g, lv_draw_buf_t *draw_buf)
{
    const uint8_t *blob = g->resolved_font->dsc;
    const uint8_t *r = record_at(blob, g->gid.index - 1);
    uint32_t offset;
    memcpy(&offset, r, sizeof offset);
    const uint8_t *src = record_at(blob, u16_at(blob + 4)) + offset;

    uint32_t stride = lv_draw_buf_width_to_stride(g->box_w, LV_COLOR_FORMAT_A8);
    uint32_t n = 0;
    for (int y = 0; y < g->box_h; y++) {
        uint8_t *line = draw_buf->data + y * stride;
        for (int x = 0; x < g->box_w; x++, n++) {
            uint8_t v = n & 1 ? src[n / 2] & 15 : src[n / 2] >> 4;
            line[x] = v * 17;
        }
    }
    return draw_buf;
}

void flash_font_init(lv_font_t *font, const uint8_t *blob)
{
    LV_ASSERT(memcmp(blob, "FBF1", 4) == 0);
    *font = (lv_font_t){
        .dsc = blob,
        .get_glyph_dsc = get_glyph,
        .get_glyph_bitmap = get_bitmap,
        .line_height = blob[6],
        .base_line = blob[7],
    };
}
