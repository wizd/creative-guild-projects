#include "power_limiter.h"

/* Perceptual gamma ~= 2.2 LUT (nonzero inputs preserve minimum 1 so dim pixels stay visible) */
static const uint8_t s_gamma_lut[256] = {
      0,   1,   1,   1,   1,   1,   1,   1,   1,   1,   1,   1,   1,   1,   1,   1,
      1,   1,   1,   1,   1,   1,   1,   1,   1,   2,   2,   2,   2,   2,   2,   3,
      3,   3,   3,   3,   4,   4,   4,   4,   5,   5,   5,   5,   6,   6,   6,   7,
      7,   7,   8,   8,   8,   9,   9,   9,  10,  10,  11,  11,  11,  12,  12,  13,
     13,  14,  14,  15,  15,  16,  16,  17,  17,  18,  18,  19,  19,  20,  21,  21,
     22,  22,  23,  24,  24,  25,  26,  26,  27,  28,  28,  29,  30,  31,  31,  32,
     33,  34,  34,  35,  36,  37,  38,  38,  39,  40,  41,  42,  43,  44,  45,  46,
     46,  47,  48,  49,  50,  51,  52,  53,  54,  55,  56,  57,  58,  59,  61,  62,
     63,  64,  65,  66,  67,  68,  69,  71,  72,  73,  74,  75,  77,  78,  79,  80,
     82,  83,  84,  85,  87,  88,  89,  91,  92,  93,  95,  96,  97,  99, 100, 102,
    103, 105, 106, 107, 109, 110, 112, 113, 115, 116, 118, 120, 121, 123, 124, 126,
    127, 129, 131, 132, 134, 136, 137, 139, 141, 142, 144, 146, 147, 149, 151, 153,
    154, 156, 158, 160, 162, 163, 165, 167, 169, 171, 173, 175, 176, 178, 180, 182,
    184, 186, 188, 190, 192, 194, 196, 198, 200, 202, 204, 206, 208, 210, 212, 214,
    216, 218, 221, 223, 225, 227, 229, 231, 234, 236, 238, 240, 242, 245, 247, 249,
    251, 253, 254, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255
};

uint8_t power_limiter_gamma8(uint8_t value)
{
    return s_gamma_lut[value];
}

uint32_t power_limiter_estimate_ma(const clock_rgb_t *pixels, size_t count)
{
    if (!pixels || count == 0u) {
        return 0u;
    }
    uint32_t sum_channels = 0u;
    for (size_t i = 0; i < count; ++i) {
        sum_channels += (uint32_t)pixels[i].r + (uint32_t)pixels[i].g + (uint32_t)pixels[i].b;
    }
    /* Round up active channel draw for conservative safety margin */
    uint32_t active_ma = (sum_channels * WS2812_CH_MAX_MA + 254u) / 255u;
    uint32_t idle_ma = (uint32_t)count * WS2812_IDLE_MA_PER_LED;
    return idle_ma + active_ma;
}

power_budget_result_t power_limiter_apply(const clock_frame_t *in_frame,
                                          clock_frame_t *out_frame,
                                          uint8_t brightness,
                                          uint16_t max_current_ma,
                                          bool apply_gamma)
{
    power_budget_result_t res = {0u, 0u, 256u, false};
    if (!in_frame || !out_frame) {
        return res;
    }

    uint32_t sum_channels = 0u;
    for (size_t i = 0; i < CLOCK_LED_COUNT; ++i) {
        uint8_t r = in_frame->pixels[i].r;
        uint8_t g = in_frame->pixels[i].g;
        uint8_t b = in_frame->pixels[i].b;

        if (apply_gamma) {
            r = s_gamma_lut[r];
            g = s_gamma_lut[g];
            b = s_gamma_lut[b];
        }

        r = (uint8_t)(((uint16_t)r * (uint16_t)brightness + 127u) / 255u);
        g = (uint8_t)(((uint16_t)g * (uint16_t)brightness + 127u) / 255u);
        b = (uint8_t)(((uint16_t)b * (uint16_t)brightness + 127u) / 255u);

        out_frame->pixels[i].r = r;
        out_frame->pixels[i].g = g;
        out_frame->pixels[i].b = b;

        sum_channels += (uint32_t)r + (uint32_t)g + (uint32_t)b;
    }

    const uint32_t idle_ma = CLOCK_LED_COUNT * WS2812_IDLE_MA_PER_LED;
    const uint32_t raw_active_ma = (sum_channels * WS2812_CH_MAX_MA + 254u) / 255u;
    res.raw_estimated_ma = idle_ma + raw_active_ma;

    uint32_t limit_ma = max_current_ma;
    if (limit_ma < CLOCK_CURRENT_MIN_MA) {
        limit_ma = CLOCK_CURRENT_MIN_MA;
    }
    if (limit_ma > CLOCK_CURRENT_MAX_MA) {
        limit_ma = CLOCK_CURRENT_MAX_MA;
    }

    if (res.raw_estimated_ma <= limit_ma || raw_active_ma == 0u) {
        res.limited_estimated_ma = res.raw_estimated_ma;
        res.scale_q8 = 256u;
        res.capped = false;
        return res;
    }

    uint32_t allowed_active_ma = (limit_ma > idle_ma) ? (limit_ma - idle_ma) : 0u;
    /* Floor scale_q8 strictly so scaled draw never exceeds allowed_active_ma */
    uint32_t scale_q8 = (allowed_active_ma * 256u) / raw_active_ma;
    if (scale_q8 > 256u) {
        scale_q8 = 256u;
    }

    for (size_t i = 0; i < CLOCK_LED_COUNT; ++i) {
        out_frame->pixels[i].r = (uint8_t)(((uint32_t)out_frame->pixels[i].r * scale_q8) >> 8);
        out_frame->pixels[i].g = (uint8_t)(((uint32_t)out_frame->pixels[i].g * scale_q8) >> 8);
        out_frame->pixels[i].b = (uint8_t)(((uint32_t)out_frame->pixels[i].b * scale_q8) >> 8);
    }

    res.scale_q8 = (uint16_t)scale_q8;
    res.capped = true;
    res.limited_estimated_ma = power_limiter_estimate_ma(out_frame->pixels, CLOCK_LED_COUNT);
    return res;
}
