#include "pixel_anim.h"

#include <string.h>

/* 64-entry quarter-to-full sine LUT mapped to 0..255 (period = 256) */
static uint8_t fast_sin8(uint8_t x)
{
    static const uint8_t q[65] = {
        128, 131, 134, 137, 140, 143, 146, 149, 152, 155, 158, 162, 165, 167, 170, 173,
        176, 179, 182, 185, 188, 190, 193, 196, 198, 201, 203, 206, 208, 211, 213, 215,
        218, 220, 222, 224, 226, 228, 230, 232, 234, 235, 237, 239, 240, 241, 243, 244,
        245, 246, 248, 249, 250, 250, 251, 252, 253, 253, 254, 254, 254, 255, 255, 255,
        255
    };
    uint8_t quadrant = x >> 6;
    uint8_t idx = x & 63u;
    switch (quadrant) {
        case 0u: return q[idx];
        case 1u: return q[64u - idx];
        case 2u: return (uint8_t)(255u - q[idx]);
        default: return (uint8_t)(255u - q[64u - idx]);
    }
}

static uint32_t next_rng(pixel_anim_state_t *st)
{
    uint32_t x = st->rng_state;
    if (x == 0u) {
        x = 0xA5A55A5Au;
    }
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    st->rng_state = x;
    return x;
}

clock_rgb_t pixel_hsv_to_rgb(uint8_t h, uint8_t s, uint8_t v)
{
    if (s == 0u) {
        return clock_rgb(v, v, v);
    }
    uint8_t region = (uint8_t)(h / 43u);
    uint8_t rem = (uint8_t)((h - (region * 43u)) * 6u);

    uint8_t p = (uint8_t)(((uint16_t)v * (255u - s)) >> 8);
    uint8_t q = (uint8_t)(((uint16_t)v * (255u - (((uint16_t)s * rem) >> 8))) >> 8);
    uint8_t t = (uint8_t)(((uint16_t)v * (255u - (((uint16_t)s * (255u - rem)) >> 8))) >> 8);

    switch (region) {
        case 0u: return clock_rgb(v, t, p);
        case 1u: return clock_rgb(q, v, p);
        case 2u: return clock_rgb(p, v, t);
        case 3u: return clock_rgb(p, q, v);
        case 4u: return clock_rgb(t, p, v);
        default: return clock_rgb(v, p, q);
    }
}

void pixel_anim_init(pixel_anim_state_t *state, uint32_t seed)
{
    if (!state) {
        return;
    }
    memset(state, 0, sizeof(*state));
    state->rng_state = (seed != 0u) ? seed : 0x16162026u;
    for (uint8_t x = 0; x < CLOCK_MATRIX_W; ++x) {
        state->rain_pos[x] = (uint8_t)(next_rng(state) % 24u);
        state->rain_speed[x] = (uint8_t)(1u + (next_rng(state) % 3u));
        state->rain_len[x] = (uint8_t)(4u + (next_rng(state) % 7u));
    }
    state->initialized = true;
}

static clock_rgb_t fire_palette(uint8_t heat)
{
    if (heat < 85u) {
        return clock_rgb((uint8_t)(heat * 3u), 0u, 0u);
    }
    if (heat < 170u) {
        return clock_rgb(255u, (uint8_t)((heat - 85u) * 3u), 0u);
    }
    return clock_rgb(255u, 255u, (uint8_t)((heat - 170u) * 3u));
}

void pixel_anim_render(clock_frame_t *frame,
                       pixel_anim_state_t *state,
                       const clock_config_t *cfg,
                       uint32_t now_ms)
{
    if (!frame || !state || !cfg) {
        return;
    }
    if (!state->initialized) {
        pixel_anim_init(state, 0x16162026u);
    }

    uint32_t speed = (cfg->anim_speed < 1u) ? 1u : cfg->anim_speed;
    uint32_t phase = (now_ms * speed) / 60u;

    switch (cfg->anim_id) {
        case CLOCK_ANIM_RAINBOW: {
            for (uint8_t y = 0; y < 16u; ++y) {
                for (uint8_t x = 0; x < 16u; ++x) {
                    uint8_t hue = (uint8_t)(phase + (uint32_t)x * 10u + (uint32_t)y * 10u);
                    clock_frame_set(frame, (int)x, (int)y, pixel_hsv_to_rgb(hue, 240u, 255u));
                }
            }
            break;
        }

        case CLOCK_ANIM_PLASMA: {
            uint8_t t = (uint8_t)phase;
            for (uint8_t y = 0; y < 16u; ++y) {
                for (uint8_t x = 0; x < 16u; ++x) {
                    uint8_t v1 = fast_sin8((uint8_t)(x * 16u + t));
                    uint8_t v2 = fast_sin8((uint8_t)(y * 16u - (t >> 1)));
                    uint8_t v3 = fast_sin8((uint8_t)((x + y) * 12u + t));
                    uint8_t hue = (uint8_t)(((uint16_t)v1 + v2 + v3) / 3u + t);
                    clock_frame_set(frame, (int)x, (int)y, pixel_hsv_to_rgb(hue, 235u, 255u));
                }
            }
            break;
        }

        case CLOCK_ANIM_MATRIX: {
            uint32_t step_interval = 140u - (speed * 10u);
            if (step_interval < 30u) {
                step_interval = 30u;
            }
            if (now_ms - state->last_step_ms >= step_interval) {
                state->last_step_ms = now_ms;
                for (uint8_t x = 0; x < 16u; ++x) {
                    if ((next_rng(state) % 4u) < state->rain_speed[x]) {
                        state->rain_pos[x]++;
                        if (state->rain_pos[x] >= (uint8_t)(16u + state->rain_len[x])) {
                            state->rain_pos[x] = 0u;
                            state->rain_len[x] = (uint8_t)(4u + (next_rng(state) % 7u));
                            state->rain_speed[x] = (uint8_t)(1u + (next_rng(state) % 3u));
                        }
                    }
                }
            }
            clock_frame_clear(frame, clock_rgb(0u, 4u, 2u));
            for (uint8_t x = 0; x < 16u; ++x) {
                int head = (int)state->rain_pos[x];
                int len = (int)state->rain_len[x];
                for (int k = 0; k < len; ++k) {
                    int y = head - k;
                    if (y < 0 || y >= 16) {
                        continue;
                    }
                    if (k == 0) {
                        clock_frame_set(frame, (int)x, y, clock_rgb(180u, 255u, 190u));
                    } else {
                        uint8_t g = (uint8_t)(220 - (k * 200) / len);
                        clock_frame_set(frame, (int)x, y, clock_rgb(0u, g, (uint8_t)(g / 5u)));
                    }
                }
            }
            break;
        }

        case CLOCK_ANIM_FIRE: {
            uint32_t step_interval = 120u - (speed * 8u);
            if (step_interval < 30u) {
                step_interval = 30u;
            }
            if (now_ms - state->last_step_ms >= step_interval) {
                state->last_step_ms = now_ms;
                /* Bottom spark row */
                for (uint8_t x = 0; x < 16u; ++x) {
                    uint8_t spark = (uint8_t)(170u + (next_rng(state) % 86u));
                    state->fire_heat[15u * 16u + x] = spark;
                }
                /* Propagate heat upward with slight cooling & diffusion */
                for (int y = 0; y < 15; ++y) {
                    for (int x = 0; x < 16; ++x) {
                        int xl = (x > 0) ? (x - 1) : 0;
                        int xr = (x < 15) ? (x + 1) : 15;
                        uint16_t avg = (uint16_t)state->fire_heat[(y + 1) * 16 + x]
                                     + (uint16_t)state->fire_heat[(y + 1) * 16 + xl]
                                     + (uint16_t)state->fire_heat[(y + 1) * 16 + xr]
                                     + (uint16_t)state->fire_heat[((y + 2 < 16) ? (y + 2) : 15) * 16 + x];
                        avg >>= 2;
                        uint8_t cool = (uint8_t)(8u + (next_rng(state) % 24u));
                        state->fire_heat[y * 16 + x] = (avg > cool) ? (uint8_t)(avg - cool) : 0u;
                    }
                }
            }
            for (uint8_t y = 0; y < 16u; ++y) {
                for (uint8_t x = 0; x < 16u; ++x) {
                    clock_frame_set(frame, (int)x, (int)y,
                                    fire_palette(state->fire_heat[(size_t)y * 16u + x]));
                }
            }
            break;
        }

        case CLOCK_ANIM_STARFIELD: {
            clock_frame_clear(frame, clock_rgb(2u, 4u, 14u));
            /* 24 deterministic twinkling stars */
            for (uint8_t i = 0; i < 24u; ++i) {
                uint8_t sx = (uint8_t)((i * 7u + 3u) % 16u);
                uint8_t sy = (uint8_t)((i * 11u + 5u) % 16u);
                uint8_t tw = fast_sin8((uint8_t)(phase * (1u + (i % 3u)) + i * 31u));
                uint8_t b = (uint8_t)(40u + ((uint16_t)tw * 215u) / 255u);
                clock_rgb_t c = (i % 4u == 0u) ? clock_rgb(b, (uint8_t)(b * 4u / 5u), (uint8_t)(b / 2u))
                                               : clock_rgb((uint8_t)(b * 4u / 5u), (uint8_t)(b * 9u / 10u), b);
                clock_frame_set(frame, (int)sx, (int)sy, c);
            }
            break;
        }

        case CLOCK_ANIM_HEARTBEAT:
        default: {
            static const uint16_t heart_big[12] = {
                0x0E70u, 0x1FF8u, 0x3FFCu, 0x7FFEu, 0x7FFEu, 0x7FFEu,
                0x3FFCu, 0x1FF8u, 0x0FF0u, 0x07E0u, 0x03C0u, 0x0180u
            };
            clock_frame_clear(frame, clock_rgb(8u, 0u, 8u));
            uint8_t beat = fast_sin8((uint8_t)(phase * 3u));
            uint8_t pulse = (uint8_t)(110u + ((uint16_t)beat * 145u) / 255u);
            clock_rgb_t fill = clock_rgb(pulse, (uint8_t)(pulse / 8u), (uint8_t)(pulse / 4u));
            clock_rgb_t hi = clock_rgb(255u, 150u, 170u);

            for (int row = 0; row < 12; ++row) {
                uint16_t bits = heart_big[row];
                for (int col = 0; col < 16; ++col) {
                    if ((bits & (1u << (15 - col))) != 0u) {
                        clock_frame_set(frame, col, row + 2, fill);
                    }
                }
            }
            /* Specular highlight */
            clock_frame_set(frame, 4, 4, hi);
            clock_frame_set(frame, 5, 4, hi);
            clock_frame_set(frame, 4, 5, hi);
            break;
        }
    }
}
