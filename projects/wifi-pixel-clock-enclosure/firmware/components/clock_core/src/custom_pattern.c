#include "custom_pattern.h"
#include "pixel_font.h"

#include <ctype.h>
#include <string.h>

static const char *const s_preset_names[PATTERN_PRESET_COUNT] = {
    "guild16",
    "smiley",
    "invader",
    "rocket",
    "heart",
    "coffee"
};

const char *custom_pattern_preset_name(pattern_preset_t preset)
{
    if ((unsigned)preset >= (unsigned)PATTERN_PRESET_COUNT) {
        return s_preset_names[0];
    }
    return s_preset_names[preset];
}

static bool ascii_ieq(const char *a, const char *b)
{
    if (!a || !b) {
        return false;
    }
    while (*a && *b) {
        if (tolower((unsigned char)*a) != tolower((unsigned char)*b)) {
            return false;
        }
        ++a;
        ++b;
    }
    return *a == '\0' && *b == '\0';
}

bool custom_pattern_preset_from_name(const char *name, pattern_preset_t *out_preset)
{
    if (!name || !out_preset) {
        return false;
    }
    for (unsigned i = 0; i < (unsigned)PATTERN_PRESET_COUNT; ++i) {
        if (ascii_ieq(name, s_preset_names[i])) {
            *out_preset = (pattern_preset_t)i;
            return true;
        }
    }
    return false;
}

static void draw_16x16_mask(clock_frame_t *frame,
                            const char *rows[16],
                            clock_rgb_t (*palette)(char ch))
{
    for (int y = 0; y < 16; ++y) {
        for (int x = 0; x < 16; ++x) {
            clock_frame_set(frame, x, y, palette(rows[y][x]));
        }
    }
}

static clock_rgb_t pal_smiley(char c)
{
    switch (c) {
        case 'Y': return clock_rgb(255u, 210u, 32u);
        case 'O': return clock_rgb(220u, 150u, 16u);
        case 'K': return clock_rgb(20u, 20u, 32u);
        case 'R': return clock_rgb(255u, 96u, 112u);
        default:  return clock_rgb(0u, 0u, 0u);
    }
}

static clock_rgb_t pal_invader(char c)
{
    switch (c) {
        case 'G': return clock_rgb(48u, 255u, 128u);
        case 'C': return clock_rgb(0u, 200u, 255u);
        case 'W': return clock_rgb(255u, 255u, 255u);
        default:  return clock_rgb(4u, 0u, 16u);
    }
}

static clock_rgb_t pal_rocket(char c)
{
    switch (c) {
        case 'W': return clock_rgb(230u, 240u, 255u);
        case 'R': return clock_rgb(255u, 64u, 64u);
        case 'B': return clock_rgb(48u, 180u, 255u);
        case 'Y': return clock_rgb(255u, 210u, 32u);
        case 'O': return clock_rgb(255u, 110u, 16u);
        case 'S': return clock_rgb(90u, 110u, 160u);
        default:  return clock_rgb(4u, 8u, 24u);
    }
}

static clock_rgb_t pal_heart(char c)
{
    switch (c) {
        case 'R': return clock_rgb(255u, 32u, 72u);
        case 'P': return clock_rgb(255u, 148u, 178u);
        case 'D': return clock_rgb(150u, 12u, 36u);
        default:  return clock_rgb(8u, 0u, 12u);
    }
}

static clock_rgb_t pal_coffee(char c)
{
    switch (c) {
        case 'W': return clock_rgb(240u, 232u, 216u);
        case 'C': return clock_rgb(148u, 84u, 36u);
        case 'S': return clock_rgb(160u, 220u, 255u);
        case 'T': return clock_rgb(196u, 140u, 82u);
        default:  return clock_rgb(10u, 6u, 4u);
    }
}

void custom_pattern_load_preset(clock_frame_t *frame, pattern_preset_t preset)
{
    if (!frame) {
        return;
    }

    switch (preset) {
        case PATTERN_PRESET_SMILEY: {
            static const char *art[16] = {
                "................",
                "....OOOOOOOO....",
                "..OOYYYYYYYYOO..",
                ".OYYYYYYYYYYYYO.",
                ".OYYYYYYYYYYYYO.",
                "OYYYKKYYYYKKYYYO",
                "OYYYKKYYYYKKYYYO",
                "OYYYYYYYYYYYYYYO",
                "OYYRRYYYYYYRRYYO",
                "OYYYYYYYYYYYYYYO",
                ".OYYKYYYYYYKYYO.",
                ".OYYYKKKKKKYYYO.",
                "..OOYYYYYYYYOO..",
                "....OOOOOOOO....",
                "................",
                "................"
            };
            draw_16x16_mask(frame, art, pal_smiley);
            break;
        }

        case PATTERN_PRESET_INVADER: {
            static const char *art[16] = {
                "................",
                "................",
                "....G......G....",
                ".....G....G.....",
                "....GGGGGGGG....",
                "...GGWGGGGWGG...",
                "..GGGGGGGGGGGG..",
                "..G.GGGGGGGG.G..",
                "..G.G......G.G..",
                ".....GG..GG.....",
                "................",
                "....C......C....",
                "......C..C......",
                "................",
                "................",
                "................"
            };
            draw_16x16_mask(frame, art, pal_invader);
            break;
        }

        case PATTERN_PRESET_ROCKET: {
            static const char *art[16] = {
                "S......RR......S",
                "......RRRR......",
                ".....RWWWWR.....",
                ".....WWWWWW.....",
                "....WWBBBBWW....",
                "....WWBBBBWW....",
                "....WWWWWWWW....",
                "...RWWWWWWWWR...",
                "..RRWWWWWWWWRR..",
                "..R.WWWWWWWW.R..",
                "....RRRRRRRR....",
                ".....OYYYYO.....",
                "......OYYO......",
                "S......OO......S",
                "................",
                ".......S........"
            };
            draw_16x16_mask(frame, art, pal_rocket);
            break;
        }

        case PATTERN_PRESET_HEART: {
            static const char *art[16] = {
                "................",
                "................",
                "...RRR....RRR...",
                "..RRRRR..RRRRR..",
                ".RRPPRRRRRRRRRD.",
                ".RRPPRRRRRRRRRD.",
                ".RRRRRRRRRRRRRD.",
                "..RRRRRRRRRRRD..",
                "...RRRRRRRRRD...",
                "....RRRRRRRD....",
                ".....RRRRRD.....",
                "......RRRD......",
                ".......RD.......",
                "................",
                "................",
                "................"
            };
            draw_16x16_mask(frame, art, pal_heart);
            break;
        }

        case PATTERN_PRESET_COFFEE: {
            static const char *art[16] = {
                "................",
                ".....S...S......",
                "....S...S.......",
                ".....S...S......",
                "................",
                "...WWWWWWWW.....",
                "...WCCCCCCWWW...",
                "...WCCCCCCW..W..",
                "...WCCCCCCW..W..",
                "...WCCCCCCWWW...",
                "...WWWWWWWW.....",
                "....WWWWWW......",
                "..TTTTTTTTTT....",
                "................",
                "................",
                "................"
            };
            draw_16x16_mask(frame, art, pal_coffee);
            break;
        }

        case PATTERN_PRESET_GUILD16:
        default: {
            /* Signature GUILD 16 emblem: teal border + "G16" badge */
            clock_frame_clear(frame, clock_rgb(6u, 14u, 24u));
            clock_rgb_t rim = clock_rgb(32u, 180u, 170u);
            for (int i = 0; i < 16; ++i) {
                clock_frame_set(frame, i, 0, rim);
                clock_frame_set(frame, i, 15, rim);
                clock_frame_set(frame, 0, i, rim);
                clock_frame_set(frame, 15, i, rim);
            }
            pixel_font_draw_str_3x5(frame, 2, 3, "G16", clock_rgb(255u, 180u, 48u));
            pixel_font_draw_str_3x5(frame, 2, 9, "#23", clock_rgb(48u, 224u, 255u));
            break;
        }
    }
}

static int hex_nibble(char c)
{
    if (c >= '0' && c <= '9') {
        return c - '0';
    }
    if (c >= 'a' && c <= 'f') {
        return 10 + (c - 'a');
    }
    if (c >= 'A' && c <= 'F') {
        return 10 + (c - 'A');
    }
    return -1;
}

bool custom_pattern_encode_hex(const clock_frame_t *frame, char *out_hex, size_t out_cap)
{
    static const char lut[16] = "0123456789abcdef";
    if (!frame || !out_hex || out_cap < CLOCK_HEX_FRAME_LEN + 1u) {
        return false;
    }
    size_t pos = 0u;
    for (size_t i = 0; i < CLOCK_LED_COUNT; ++i) {
        uint8_t c[3] = {frame->pixels[i].r, frame->pixels[i].g, frame->pixels[i].b};
        for (int k = 0; k < 3; ++k) {
            out_hex[pos++] = lut[(c[k] >> 4) & 0x0Fu];
            out_hex[pos++] = lut[c[k] & 0x0Fu];
        }
    }
    out_hex[pos] = '\0';
    return true;
}

bool custom_pattern_decode_hex(const char *hex, size_t hex_len, clock_frame_t *out_frame)
{
    if (!hex || !out_frame || hex_len != CLOCK_HEX_FRAME_LEN) {
        return false;
    }
    clock_frame_t tmp;
    for (size_t i = 0; i < CLOCK_LED_COUNT; ++i) {
        size_t base = i * 6u;
        int n0 = hex_nibble(hex[base + 0u]);
        int n1 = hex_nibble(hex[base + 1u]);
        int n2 = hex_nibble(hex[base + 2u]);
        int n3 = hex_nibble(hex[base + 3u]);
        int n4 = hex_nibble(hex[base + 4u]);
        int n5 = hex_nibble(hex[base + 5u]);
        if (n0 < 0 || n1 < 0 || n2 < 0 || n3 < 0 || n4 < 0 || n5 < 0) {
            return false;
        }
        tmp.pixels[i].r = (uint8_t)((n0 << 4) | n1);
        tmp.pixels[i].g = (uint8_t)((n2 << 4) | n3);
        tmp.pixels[i].b = (uint8_t)((n4 << 4) | n5);
    }
    *out_frame = tmp;
    return true;
}

bool clock_parse_hex_color(const char *str, clock_rgb_t *out_color)
{
    if (!str || !out_color) {
        return false;
    }
    if (str[0] == '#') {
        ++str;
    }
    if (strlen(str) != 6u) {
        return false;
    }
    int n[6];
    for (int i = 0; i < 6; ++i) {
        n[i] = hex_nibble(str[i]);
        if (n[i] < 0) {
            return false;
        }
    }
    out_color->r = (uint8_t)((n[0] << 4) | n[1]);
    out_color->g = (uint8_t)((n[2] << 4) | n[3]);
    out_color->b = (uint8_t)((n[4] << 4) | n[5]);
    return true;
}
