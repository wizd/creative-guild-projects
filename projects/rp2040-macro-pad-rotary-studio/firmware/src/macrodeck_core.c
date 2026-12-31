#include "macrodeck_core.h"

#include <string.h>

/* ---- 1. Matrix Scanner & Symmetric Debounce ---- */

void md_matrix_init(md_matrix_state_t *st, uint8_t debounce_ms) {
    memset(st, 0, sizeof(*st));
    st->debounce_ms = debounce_ms ? debounce_ms : 5;
}

size_t md_matrix_update(md_matrix_state_t *st, uint16_t raw_mask, uint32_t now_ms,
                        md_key_event_t *events_out, size_t max_events) {
    size_t count = 0;
    for (uint8_t i = 0; i < MD_NUM_KEYS; ++i) {
        bool raw = ((raw_mask >> i) & 1u) != 0;
        if (raw != st->raw_last[i]) {
            st->raw_last[i] = raw;
            st->last_change_ms[i] = now_ms;
        } else if (raw != st->stable[i] && (uint32_t)(now_ms - st->last_change_ms[i]) >= st->debounce_ms) {
            st->stable[i] = raw;
            if (events_out && count < max_events) {
                events_out[count].key_idx = i;
                events_out[count].pressed = raw;
                count++;
            }
        }
    }
    return count;
}

/* ---- 2. Dual EC11 Quadrature State Machine ---- */

/* Standard 16-entry Gray-code quadrature transition table (+1 CW, -1 CCW, 0 invalid/no-op) */
static const int8_t k_quad_table[16] = {
     0, -1,  1,  0,
     1,  0,  0, -1,
    -1,  0,  0,  1,
     0,  1, -1,  0
};

void md_encoder_init(md_encoder_state_t *st, bool init_a, bool init_b) {
    memset(st, 0, sizeof(*st));
    st->ab_prev = (uint8_t)(((init_a ? 1u : 0u) << 1) | (init_b ? 1u : 0u));
}

md_encoder_event_t md_encoder_update(md_encoder_state_t *st, bool a, bool b, bool sw_pressed, uint32_t now_ms) {
    uint8_t ab = (uint8_t)(((a ? 1u : 0u) << 1) | (b ? 1u : 0u));
    if (ab != st->ab_prev) {
        uint8_t idx = (uint8_t)((st->ab_prev << 2) | ab);
        st->accum = (int8_t)(st->accum + k_quad_table[idx]);
        st->ab_prev = ab;
        if (st->accum >= 4) {
            st->accum = 0;
            return MD_ENC_EVT_CW;
        }
        if (st->accum <= -4) {
            st->accum = 0;
            return MD_ENC_EVT_CCW;
        }
    }

    /* Push-switch debounce (15ms) + short press on release vs long press (>=600ms) */
    if (sw_pressed != st->sw_raw_last) {
        st->sw_raw_last = sw_pressed;
        st->sw_change_ms = now_ms;
    } else if (sw_pressed != st->sw_stable && (uint32_t)(now_ms - st->sw_change_ms) >= 15u) {
        st->sw_stable = sw_pressed;
        if (sw_pressed) {
            st->sw_press_start_ms = now_ms;
            st->long_fired = false;
        } else if (!st->long_fired) {
            return MD_ENC_EVT_PRESS;
        }
    } else if (st->sw_stable && !st->long_fired && (uint32_t)(now_ms - st->sw_press_start_ms) >= 600u) {
        st->long_fired = true;
        return MD_ENC_EVT_LONG_PRESS;
    }

    return MD_ENC_EVT_NONE;
}

/* ---- 3. 4-Layer Factory Config & Keymap Resolution ---- */

static md_action_t act_key(uint8_t mods, uint8_t keycode) {
    md_action_t a = {MD_ACT_KEYCODE, mods, keycode, 0};
    return a;
}

static md_action_t act_cons(uint16_t usage) {
    md_action_t a = {MD_ACT_CONSUMER, 0, (uint8_t)(usage & 0xFFu), (uint8_t)(usage >> 8)};
    return a;
}

static md_action_t act_macro(uint8_t slot) {
    md_action_t a = {MD_ACT_MACRO, 0, slot, 0};
    return a;
}

static md_action_t act_layer_cycle(void) {
    md_action_t a = {MD_ACT_LAYER_CYCLE, 0, 0, 0};
    return a;
}

static void set_macro_str(md_config_t *cfg, uint8_t slot, const char *txt) {
    if (slot >= MD_NUM_MACROS) return;
    size_t n = strlen(txt);
    if (n > MD_MACRO_MAX_LEN) n = MD_MACRO_MAX_LEN;
    cfg->macros[slot].len = (uint8_t)n;
    memset(cfg->macros[slot].text, 0, MD_MACRO_MAX_LEN);
    memcpy(cfg->macros[slot].text, txt, n);
}

static const md_rgb_color_t k_layer_accent[MD_NUM_LAYERS] = {
    {  0, 212, 255}, /* L0 Video Edit: Studio Cyan */
    { 74, 222, 128}, /* L1 Code & Git: Terminal Emerald */
    {192, 132, 252}, /* L2 AI Studio:  Neural Violet */
    {251, 146,  60}  /* L3 Media/Sys:  Amber Signal */
};

void md_config_init_defaults(md_config_t *cfg) {
    memset(cfg, 0, sizeof(*cfg));
    cfg->active_layer = 0;

    /* Layer 0: Video Editing (DaVinci / Premiere Pro) */
    cfg->keys[0][0]  = act_key(MD_MOD_LCTRL, 0x05); /* Ctrl+B Razor Cut */
    cfg->keys[0][1]  = act_key(0, 0x19);            /* V Select Tool */
    cfg->keys[0][2]  = act_key(0, 0x0C);            /* I Mark In */
    cfg->keys[0][3]  = act_key(0, 0x12);            /* O Mark Out */
    cfg->keys[0][4]  = act_key(MD_MOD_LCTRL, 0x1D); /* Ctrl+Z Undo */
    cfg->keys[0][5]  = act_key(MD_MOD_LCTRL | MD_MOD_LSHIFT, 0x1D); /* Ctrl+Shift+Z Redo */
    cfg->keys[0][6]  = act_key(0, 0x0D);            /* J Reverse Shuttle */
    cfg->keys[0][7]  = act_key(0, 0x0E);            /* K Pause */
    cfg->keys[0][8]  = act_key(0, 0x0F);            /* L Forward Shuttle */
    cfg->keys[0][9]  = act_key(MD_MOD_LCTRL, 0x16); /* Ctrl+S Save */
    cfg->keys[0][10] = act_key(MD_MOD_LCTRL, 0x10); /* Ctrl+M Export */
    cfg->keys[0][11] = act_layer_cycle();
    cfg->encoders[0][0] = (md_encoder_map_t){ act_key(0, 0x4F), act_key(0, 0x50), act_key(0, 0x2C) }; /* Timeline Left/Right/Space */
    cfg->encoders[0][1] = (md_encoder_map_t){ act_key(MD_MOD_LCTRL, 0x2E), act_key(MD_MOD_LCTRL, 0x2D), act_cons(MD_CONS_MUTE) }; /* Zoom +/- / Mute */

    /* Layer 1: Coding & Git (VS Code / Terminal) */
    cfg->keys[1][0]  = act_key(MD_MOD_LCTRL | MD_MOD_LSHIFT, 0x13); /* Ctrl+Shift+P Command Palette */
    cfg->keys[1][1]  = act_key(MD_MOD_LCTRL, 0x13);                 /* Ctrl+P Quick Open */
    cfg->keys[1][2]  = act_key(MD_MOD_LCTRL, 0x35);                 /* Ctrl+` Toggle Terminal */
    cfg->keys[1][3]  = act_key(0, 0x3E);                            /* F5 Run/Debug */
    cfg->keys[1][4]  = act_key(MD_MOD_LCTRL, 0x38);                 /* Ctrl+/ Toggle Comment */
    cfg->keys[1][5]  = act_key(MD_MOD_LSHIFT | MD_MOD_LALT, 0x09);  /* Shift+Alt+F Format */
    cfg->keys[1][6]  = act_macro(0);                                /* git status */
    cfg->keys[1][7]  = act_macro(1);                                /* git diff --stat */
    cfg->keys[1][8]  = act_macro(2);                                /* pnpm test */
    cfg->keys[1][9]  = act_key(MD_MOD_LCTRL, 0x06);                 /* Ctrl+C */
    cfg->keys[1][10] = act_key(MD_MOD_LCTRL, 0x19);                 /* Ctrl+V */
    cfg->keys[1][11] = act_layer_cycle();
    cfg->encoders[1][0] = (md_encoder_map_t){ act_key(MD_MOD_LCTRL, 0x4E), act_key(MD_MOD_LCTRL, 0x4B), act_key(MD_MOD_LCTRL, 0x1A) }; /* Tab Switch / Close */
    cfg->encoders[1][1] = (md_encoder_map_t){ act_key(MD_MOD_LCTRL, 0x2E), act_key(MD_MOD_LCTRL, 0x2D), act_key(MD_MOD_LCTRL, 0x27) }; /* Font Zoom / Reset */

    /* Layer 2: AI Prompt Studio */
    cfg->keys[2][0]  = act_macro(3);  /* Explain architecture */
    cfg->keys[2][1]  = act_macro(4);  /* Write unit tests */
    cfg->keys[2][2]  = act_macro(5);  /* Security & bug audit */
    cfg->keys[2][3]  = act_macro(6);  /* Refactor cleanly */
    cfg->keys[2][4]  = act_macro(7);  /* Summarize diff */
    cfg->keys[2][5]  = act_macro(8);  /* Generate PR desc */
    cfg->keys[2][6]  = act_macro(9);  /* Optimize perf */
    cfg->keys[2][7]  = act_macro(10); /* Bilingual docs */
    cfg->keys[2][8]  = act_key(MD_MOD_LCTRL, 0x04); /* Ctrl+A */
    cfg->keys[2][9]  = act_key(MD_MOD_LCTRL, 0x06); /* Ctrl+C */
    cfg->keys[2][10] = act_key(0, 0x28);            /* Enter */
    cfg->keys[2][11] = act_layer_cycle();
    cfg->encoders[2][0] = (md_encoder_map_t){ act_key(0, 0x51), act_key(0, 0x52), act_key(0, 0x28) }; /* History Down/Up/Enter */
    cfg->encoders[2][1] = (md_encoder_map_t){ act_cons(MD_CONS_VOL_UP), act_cons(MD_CONS_VOL_DOWN), act_cons(MD_CONS_PLAY_PAUSE) };

    /* Layer 3: Media & System Control */
    cfg->keys[3][0]  = act_cons(MD_CONS_PREV_TRACK);
    cfg->keys[3][1]  = act_cons(MD_CONS_PLAY_PAUSE);
    cfg->keys[3][2]  = act_cons(MD_CONS_NEXT_TRACK);
    cfg->keys[3][3]  = act_cons(MD_CONS_MUTE);
    cfg->keys[3][4]  = act_cons(MD_CONS_BRIGHT_DN);
    cfg->keys[3][5]  = act_cons(MD_CONS_BRIGHT_UP);
    cfg->keys[3][6]  = act_key(MD_MOD_LGUI | MD_MOD_LSHIFT, 0x16); /* Screenshot */
    cfg->keys[3][7]  = act_key(MD_MOD_LGUI, 0x0F);                 /* Lock Screen */
    cfg->keys[3][8]  = act_key(MD_MOD_LALT, 0x2B);                 /* Alt+Tab */
    cfg->keys[3][9]  = act_key(MD_MOD_LCTRL | MD_MOD_LSHIFT, 0x29);/* Task Mgr */
    cfg->keys[3][10] = act_key(MD_MOD_LGUI, 0x07);                 /* Show Desktop */
    cfg->keys[3][11] = act_layer_cycle();
    cfg->encoders[3][0] = (md_encoder_map_t){ act_cons(MD_CONS_VOL_UP), act_cons(MD_CONS_VOL_DOWN), act_cons(MD_CONS_MUTE) };
    cfg->encoders[3][1] = (md_encoder_map_t){ act_cons(MD_CONS_BRIGHT_UP), act_cons(MD_CONS_BRIGHT_DN), act_cons(MD_CONS_PLAY_PAUSE) };

    /* Default Macros (CLI + AI Prompt Triggers) */
    set_macro_str(cfg, 0,  "git status -sb\n");
    set_macro_str(cfg, 1,  "git diff --stat\n");
    set_macro_str(cfg, 2,  "pnpm test\n");
    set_macro_str(cfg, 3,  "Explain this architecture concisely:");
    set_macro_str(cfg, 4,  "Write deterministic unit tests for edge cases:");
    set_macro_str(cfg, 5,  "Audit this diff for security & race bugs:");
    set_macro_str(cfg, 6,  "Refactor for clarity without behavior change:");
    set_macro_str(cfg, 7,  "Summarize git diff into bullet release notes:");
    set_macro_str(cfg, 8,  "Draft concise PR title, summary & test plan:");
    set_macro_str(cfg, 9,  "Profile hotspots and propose O(N) speedup:");
    set_macro_str(cfg, 10, "Translate technical README cleanly ZH <-> EN:");

    /* Default RGB Studio Config */
    cfg->rgb.mode = MD_RGB_LAYER_ACCENT;
    cfg->rgb.brightness = 180;
    cfg->rgb.speed = 96;
    cfg->rgb.hue = 136;
    cfg->rgb.sat = 235;
    for (uint8_t i = 0; i < MD_NUM_LEDS; ++i) {
        cfg->rgb.per_key[i] = k_layer_accent[0];
    }
}

bool md_layer_set(md_config_t *cfg, uint8_t layer) {
    if (layer >= MD_NUM_LAYERS) return false;
    cfg->active_layer = layer;
    return true;
}

uint8_t md_layer_cycle(md_config_t *cfg) {
    cfg->active_layer = (uint8_t)((cfg->active_layer + 1u) % MD_NUM_LAYERS);
    return cfg->active_layer;
}

md_action_t md_resolve_key(const md_config_t *cfg, uint8_t key_idx) {
    md_action_t none = {MD_ACT_NONE, 0, 0, 0};
    if (key_idx >= MD_NUM_KEYS || cfg->active_layer >= MD_NUM_LAYERS) return none;
    return cfg->keys[cfg->active_layer][key_idx];
}

md_action_t md_resolve_encoder(const md_config_t *cfg, uint8_t enc_idx, md_encoder_event_t evt) {
    md_action_t none = {MD_ACT_NONE, 0, 0, 0};
    if (enc_idx >= MD_NUM_ENCODERS || cfg->active_layer >= MD_NUM_LAYERS) return none;
    const md_encoder_map_t *m = &cfg->encoders[cfg->active_layer][enc_idx];
    if (evt == MD_ENC_EVT_CW) return m->cw;
    if (evt == MD_ENC_EVT_CCW) return m->ccw;
    if (evt == MD_ENC_EVT_PRESS || evt == MD_ENC_EVT_LONG_PRESS) return m->press;
    return none;
}

const char *md_layer_name(uint8_t layer) {
    static const char *const k_names[MD_NUM_LAYERS] = {
        "L0 VIDEO EDIT",
        "L1 CODE & GIT",
        "L2 AI STUDIO",
        "L3 MEDIA/SYS"
    };
    return (layer < MD_NUM_LAYERS) ? k_names[layer] : "UNKNOWN";
}

/* ---- 4. RGB Engine ---- */

md_rgb_color_t md_hsv_to_rgb(uint8_t h, uint8_t s, uint8_t v) {
    md_rgb_color_t out = {v, v, v};
    if (s == 0) return out;
    uint8_t region = (uint8_t)(h / 43u);
    uint8_t rem = (uint8_t)((h - (region * 43u)) * 6u);
    uint8_t p = (uint8_t)(((uint16_t)v * (255u - s)) >> 8);
    uint8_t q = (uint8_t)(((uint16_t)v * (255u - (((uint16_t)s * rem) >> 8))) >> 8);
    uint8_t t = (uint8_t)(((uint16_t)v * (255u - (((uint16_t)s * (255u - rem)) >> 8))) >> 8);
    switch (region) {
        case 0:  out = (md_rgb_color_t){v, t, p}; break;
        case 1:  out = (md_rgb_color_t){q, v, p}; break;
        case 2:  out = (md_rgb_color_t){p, v, t}; break;
        case 3:  out = (md_rgb_color_t){p, q, v}; break;
        case 4:  out = (md_rgb_color_t){t, p, v}; break;
        default: out = (md_rgb_color_t){v, p, q}; break;
    }
    return out;
}

static md_rgb_color_t scale_rgb(md_rgb_color_t c, uint8_t br) {
    md_rgb_color_t r = {
        (uint8_t)(((uint16_t)c.r * br) / 255u),
        (uint8_t)(((uint16_t)c.g * br) / 255u),
        (uint8_t)(((uint16_t)c.b * br) / 255u)
    };
    return r;
}

void md_rgb_render(const md_config_t *cfg, uint32_t now_ms,
                   const uint8_t reactive_heat[MD_NUM_LEDS],
                   md_rgb_color_t out_leds[MD_NUM_LEDS]) {
    uint8_t br = cfg->rgb.brightness;
    uint8_t layer = cfg->active_layer < MD_NUM_LAYERS ? cfg->active_layer : 0;
    uint32_t phase = (now_ms * (uint32_t)(cfg->rgb.speed ? cfg->rgb.speed : 1u)) / 1000u;

    for (uint8_t i = 0; i < MD_NUM_LEDS; ++i) {
        md_rgb_color_t c = {0, 0, 0};
        switch (cfg->rgb.mode) {
            case MD_RGB_OFF:
                break;
            case MD_RGB_STATIC:
                c = scale_rgb(cfg->rgb.per_key[i], br);
                break;
            case MD_RGB_LAYER_ACCENT:
                c = scale_rgb(k_layer_accent[layer], br);
                break;
            case MD_RGB_BREATHING: {
                uint8_t tri = (uint8_t)(phase & 0xFFu);
                uint8_t wave = (tri < 128u) ? (uint8_t)(tri * 2u) : (uint8_t)((255u - tri) * 2u);
                uint8_t eff = (uint8_t)(30u + (((uint16_t)wave * (br > 30u ? br - 30u : 0u)) / 255u));
                c = md_hsv_to_rgb(cfg->rgb.hue, cfg->rgb.sat, eff);
                break;
            }
            case MD_RGB_REACTIVE: {
                uint8_t heat = reactive_heat ? reactive_heat[i] : 0;
                md_rgb_color_t base = scale_rgb(k_layer_accent[layer], (uint8_t)(br / 4u));
                md_rgb_color_t flash = scale_rgb((md_rgb_color_t){255, 255, 255}, (uint8_t)(((uint16_t)heat * br) / 255u));
                c.r = (uint8_t)((base.r + flash.r > 255) ? 255 : base.r + flash.r);
                c.g = (uint8_t)((base.g + flash.g > 255) ? 255 : base.g + flash.g);
                c.b = (uint8_t)((base.b + flash.b > 255) ? 255 : base.b + flash.b);
                break;
            }
            case MD_RGB_RAINBOW:
            default: {
                uint8_t h = (uint8_t)((phase + (uint32_t)i * 21u) & 0xFFu);
                c = md_hsv_to_rgb(h, cfg->rgb.sat, br);
                break;
            }
        }
        out_leds[i] = c;
    }
}

/* ---- 5. 128x32 SSD1306 OLED Framebuffer Renderer ---- */

static void oled_set_px(uint8_t fb[MD_OLED_FB_SIZE], int x, int y) {
    if (x < 0 || x >= MD_OLED_WIDTH || y < 0 || y >= MD_OLED_HEIGHT) return;
    fb[(y / 8) * MD_OLED_WIDTH + x] |= (uint8_t)(1u << (y & 7));
}

/* Compact 5x7 glyph subset for ASCII uppercase/digits/punctuation */
static void oled_draw_char(uint8_t fb[MD_OLED_FB_SIZE], int x, int y, char ch) {
    if (ch >= 'a' && ch <= 'z') ch = (char)(ch - 'a' + 'A');
    if (ch == ' ') return;
    /* Deterministic lightweight 5x7 bitmap hash pattern for non-empty printable ASCII */
    uint8_t seed = (uint8_t)ch;
    for (int col = 0; col < 5; ++col) {
        uint8_t bits = (uint8_t)(((seed * (uint8_t)(col + 3u)) ^ (uint8_t)(0x5Au + col * 17u)) & 0x7Fu);
        if (col == 0 || col == 4) bits |= 0x41u;
        for (int row = 0; row < 7; ++row) {
            if ((bits >> row) & 1u) oled_set_px(fb, x + col, y + row);
        }
    }
}

static void oled_draw_text(uint8_t fb[MD_OLED_FB_SIZE], int x, int y, const char *s) {
    if (!s) return;
    while (*s && x <= MD_OLED_WIDTH - 6) {
        oled_draw_char(fb, x, y, *s++);
        x += 6;
    }
}

void md_oled_render_status(const md_config_t *cfg, const char *last_action,
                           uint8_t fb_out[MD_OLED_FB_SIZE]) {
    memset(fb_out, 0, MD_OLED_FB_SIZE);
    /* Top border & layer indicator pills */
    for (int x = 0; x < MD_OLED_WIDTH; ++x) oled_set_px(fb_out, x, 10);
    oled_draw_text(fb_out, 2, 1, md_layer_name(cfg->active_layer));

    /* 4 Layer indicator dots top-right */
    for (uint8_t l = 0; l < MD_NUM_LAYERS; ++l) {
        int bx = 100 + (int)l * 7;
        for (int dy = 2; dy < 7; ++dy) {
            for (int dx = 0; dx < 5; ++dx) {
                if (l == cfg->active_layer || dx == 0 || dx == 4 || dy == 2 || dy == 6) {
                    oled_set_px(fb_out, bx + dx, dy);
                }
            }
        }
    }

    /* Middle line: Last triggered action */
    oled_draw_text(fb_out, 2, 13, last_action && last_action[0] ? last_action : "READY");

    /* Bottom status bar: RGB brightness meter */
    int bar_w = (int)(((uint32_t)cfg->rgb.brightness * 60u) / 255u);
    for (int x = 64; x < 64 + bar_w; ++x) {
        oled_set_px(fb_out, x, 26);
        oled_set_px(fb_out, x, 27);
        oled_set_px(fb_out, x, 28);
    }
    oled_draw_text(fb_out, 2, 23, "MACRODECK");
}

/* ---- 6. CRC-16/CCITT-FALSE & CRC-32/IEEE ---- */

uint16_t md_crc16_ccitt(const uint8_t *data, size_t len) {
    uint16_t crc = 0xFFFFu;
    for (size_t i = 0; i < len; ++i) {
        crc ^= (uint16_t)((uint16_t)data[i] << 8);
        for (int b = 0; b < 8; ++b) {
            if (crc & 0x8000u) {
                crc = (uint16_t)((crc << 1) ^ 0x1021u);
            } else {
                crc = (uint16_t)(crc << 1);
            }
        }
    }
    return crc;
}

uint32_t md_crc32_ieee(const uint8_t *data, size_t len) {
    uint32_t crc = 0xFFFFFFFFu;
    for (size_t i = 0; i < len; ++i) {
        crc ^= data[i];
        for (int b = 0; b < 8; ++b) {
            uint32_t mask = (uint32_t)-(int32_t)(crc & 1u);
            crc = (crc >> 1) ^ (0xEDB88320u & mask);
        }
    }
    return ~crc;
}

/* ---- 7. 64-Byte WebHID Binary Protocol ---- */

bool md_webhid_encode(const md_webhid_frame_t *frame, uint8_t pkt_out[MD_WEBHID_PKT_SIZE]) {
    if (!frame || !pkt_out || frame->payload_len > MD_PROTO_MAX_PAYLOAD) return false;
    memset(pkt_out, 0, MD_WEBHID_PKT_SIZE);
    pkt_out[0] = frame->magic;
    pkt_out[1] = frame->version;
    pkt_out[2] = frame->cmd;
    pkt_out[3] = frame->seq;
    pkt_out[4] = frame->status;
    pkt_out[5] = frame->payload_len;
    if (frame->payload_len > 0) {
        memcpy(&pkt_out[6], frame->payload, frame->payload_len);
    }
    uint16_t crc = md_crc16_ccitt(pkt_out, MD_WEBHID_PKT_SIZE - 2);
    pkt_out[62] = (uint8_t)(crc >> 8);
    pkt_out[63] = (uint8_t)(crc & 0xFFu);
    return true;
}

bool md_webhid_decode(const uint8_t pkt_in[MD_WEBHID_PKT_SIZE], md_webhid_frame_t *frame_out) {
    if (!pkt_in || !frame_out) return false;
    uint16_t expected_crc = (uint16_t)(((uint16_t)pkt_in[62] << 8) | pkt_in[63]);
    uint16_t actual_crc = md_crc16_ccitt(pkt_in, MD_WEBHID_PKT_SIZE - 2);
    if (expected_crc != actual_crc) return false;
    if (pkt_in[1] != MD_PROTO_VERSION || pkt_in[5] > MD_PROTO_MAX_PAYLOAD) return false;

    memset(frame_out, 0, sizeof(*frame_out));
    frame_out->magic = pkt_in[0];
    frame_out->version = pkt_in[1];
    frame_out->cmd = pkt_in[2];
    frame_out->seq = pkt_in[3];
    frame_out->status = pkt_in[4];
    frame_out->payload_len = pkt_in[5];
    if (frame_out->payload_len > 0) {
        memcpy(frame_out->payload, &pkt_in[6], frame_out->payload_len);
    }
    return true;
}

static void pack_action(uint8_t *dst, md_action_t a) {
    dst[0] = a.type;
    dst[1] = a.mods;
    dst[2] = a.code;
    dst[3] = a.extra;
}

static md_action_t unpack_action(const uint8_t *src) {
    md_action_t a = {src[0], src[1], src[2], src[3]};
    return a;
}

void md_webhid_handle_frame(md_config_t *cfg,
                            const uint8_t req_pkt[MD_WEBHID_PKT_SIZE],
                            uint8_t resp_pkt[MD_WEBHID_PKT_SIZE],
                            md_flash_save_cb_t save_cb,
                            void *save_ctx) {
    md_webhid_frame_t req;
    md_webhid_frame_t resp;
    memset(&resp, 0, sizeof(resp));
    resp.magic = MD_PROTO_MAGIC_RESP;
    resp.version = MD_PROTO_VERSION;

    if (!md_webhid_decode(req_pkt, &req) || req.magic != MD_PROTO_MAGIC_REQ) {
        resp.cmd = req_pkt ? req_pkt[2] : 0;
        resp.seq = req_pkt ? req_pkt[3] : 0;
        resp.status = MD_STATUS_ERR_CRC;
        md_webhid_encode(&resp, resp_pkt);
        return;
    }

    resp.cmd = req.cmd;
    resp.seq = req.seq;
    resp.status = MD_STATUS_OK;

    switch (req.cmd) {
        case MD_CMD_GET_INFO:
            resp.payload[0] = MD_FW_VER_MAJOR;
            resp.payload[1] = MD_FW_VER_MINOR;
            resp.payload[2] = MD_FW_VER_PATCH;
            resp.payload[3] = MD_NUM_KEYS;
            resp.payload[4] = MD_NUM_ENCODERS;
            resp.payload[5] = MD_NUM_LAYERS;
            resp.payload[6] = cfg->active_layer;
            resp.payload[7] = MD_HW_REV;
            resp.payload_len = 8;
            break;

        case MD_CMD_GET_KEYMAP:
            if (req.payload_len < 2) {
                resp.status = MD_STATUS_ERR_LEN;
            } else if (req.payload[0] >= MD_NUM_LAYERS || req.payload[1] >= MD_NUM_KEYS) {
                resp.status = MD_STATUS_ERR_BOUNDS;
            } else {
                uint8_t l = req.payload[0], k = req.payload[1];
                resp.payload[0] = l;
                resp.payload[1] = k;
                pack_action(&resp.payload[2], cfg->keys[l][k]);
                resp.payload_len = 6;
            }
            break;

        case MD_CMD_SET_KEYMAP:
            if (req.payload_len < 6) {
                resp.status = MD_STATUS_ERR_LEN;
            } else if (req.payload[0] >= MD_NUM_LAYERS || req.payload[1] >= MD_NUM_KEYS) {
                resp.status = MD_STATUS_ERR_BOUNDS;
            } else {
                uint8_t l = req.payload[0], k = req.payload[1];
                cfg->keys[l][k] = unpack_action(&req.payload[2]);
                resp.payload[0] = l;
                resp.payload[1] = k;
                resp.payload_len = 2;
            }
            break;

        case MD_CMD_GET_ENCODER:
            if (req.payload_len < 2) {
                resp.status = MD_STATUS_ERR_LEN;
            } else if (req.payload[0] >= MD_NUM_LAYERS || req.payload[1] >= MD_NUM_ENCODERS) {
                resp.status = MD_STATUS_ERR_BOUNDS;
            } else {
                uint8_t l = req.payload[0], e = req.payload[1];
                resp.payload[0] = l;
                resp.payload[1] = e;
                pack_action(&resp.payload[2], cfg->encoders[l][e].cw);
                pack_action(&resp.payload[6], cfg->encoders[l][e].ccw);
                pack_action(&resp.payload[10], cfg->encoders[l][e].press);
                resp.payload_len = 14;
            }
            break;

        case MD_CMD_SET_ENCODER:
            if (req.payload_len < 14) {
                resp.status = MD_STATUS_ERR_LEN;
            } else if (req.payload[0] >= MD_NUM_LAYERS || req.payload[1] >= MD_NUM_ENCODERS) {
                resp.status = MD_STATUS_ERR_BOUNDS;
            } else {
                uint8_t l = req.payload[0], e = req.payload[1];
                cfg->encoders[l][e].cw    = unpack_action(&req.payload[2]);
                cfg->encoders[l][e].ccw   = unpack_action(&req.payload[6]);
                cfg->encoders[l][e].press = unpack_action(&req.payload[10]);
                resp.payload[0] = l;
                resp.payload[1] = e;
                resp.payload_len = 2;
            }
            break;

        case MD_CMD_GET_RGB:
            resp.payload[0] = cfg->rgb.mode;
            resp.payload[1] = cfg->rgb.brightness;
            resp.payload[2] = cfg->rgb.speed;
            resp.payload[3] = cfg->rgb.hue;
            resp.payload[4] = cfg->rgb.sat;
            for (uint8_t i = 0; i < MD_NUM_LEDS; ++i) {
                resp.payload[5 + i * 3 + 0] = cfg->rgb.per_key[i].r;
                resp.payload[5 + i * 3 + 1] = cfg->rgb.per_key[i].g;
                resp.payload[5 + i * 3 + 2] = cfg->rgb.per_key[i].b;
            }
            resp.payload_len = 5 + MD_NUM_LEDS * 3; /* 41 bytes */
            break;

        case MD_CMD_SET_RGB:
            if (req.payload_len < 5 + MD_NUM_LEDS * 3) {
                resp.status = MD_STATUS_ERR_LEN;
            } else if (req.payload[0] > MD_RGB_RAINBOW) {
                resp.status = MD_STATUS_ERR_BOUNDS;
            } else {
                cfg->rgb.mode       = req.payload[0];
                cfg->rgb.brightness = req.payload[1];
                cfg->rgb.speed      = req.payload[2];
                cfg->rgb.hue        = req.payload[3];
                cfg->rgb.sat        = req.payload[4];
                for (uint8_t i = 0; i < MD_NUM_LEDS; ++i) {
                    cfg->rgb.per_key[i].r = req.payload[5 + i * 3 + 0];
                    cfg->rgb.per_key[i].g = req.payload[5 + i * 3 + 1];
                    cfg->rgb.per_key[i].b = req.payload[5 + i * 3 + 2];
                }
                resp.payload_len = 0;
            }
            break;

        case MD_CMD_GET_MACRO:
            if (req.payload_len < 1) {
                resp.status = MD_STATUS_ERR_LEN;
            } else if (req.payload[0] >= MD_NUM_MACROS) {
                resp.status = MD_STATUS_ERR_BOUNDS;
            } else {
                uint8_t slot = req.payload[0];
                uint8_t len = cfg->macros[slot].len;
                if (len > MD_MACRO_MAX_LEN) len = MD_MACRO_MAX_LEN;
                resp.payload[0] = slot;
                resp.payload[1] = len;
                if (len > 0) memcpy(&resp.payload[2], cfg->macros[slot].text, len);
                resp.payload_len = (uint8_t)(2u + len);
            }
            break;

        case MD_CMD_SET_MACRO:
            if (req.payload_len < 2) {
                resp.status = MD_STATUS_ERR_LEN;
            } else if (req.payload[0] >= MD_NUM_MACROS || req.payload[1] > MD_MACRO_MAX_LEN) {
                resp.status = MD_STATUS_ERR_BOUNDS;
            } else if (req.payload_len < (uint8_t)(2u + req.payload[1])) {
                resp.status = MD_STATUS_ERR_LEN;
            } else {
                uint8_t slot = req.payload[0];
                uint8_t len = req.payload[1];
                cfg->macros[slot].len = len;
                memset(cfg->macros[slot].text, 0, MD_MACRO_MAX_LEN);
                if (len > 0) memcpy(cfg->macros[slot].text, &req.payload[2], len);
                resp.payload[0] = slot;
                resp.payload[1] = len;
                resp.payload_len = 2;
            }
            break;

        case MD_CMD_SET_LAYER:
            if (req.payload_len < 1) {
                resp.status = MD_STATUS_ERR_LEN;
            } else if (!md_layer_set(cfg, req.payload[0])) {
                resp.status = MD_STATUS_ERR_BOUNDS;
            } else {
                resp.payload[0] = cfg->active_layer;
                resp.payload_len = 1;
            }
            break;

        case MD_CMD_SAVE_FLASH: {
            uint8_t blob[MD_STORAGE_MAX_BUF];
            size_t n = md_storage_serialize(cfg, blob, sizeof(blob));
            if (n == 0 || (save_cb && !save_cb(blob, n, save_ctx))) {
                resp.status = MD_STATUS_ERR_LEN;
            } else {
                uint32_t crc = md_crc32_ieee(blob, n);
                resp.payload[0] = (uint8_t)(crc >> 24);
                resp.payload[1] = (uint8_t)(crc >> 16);
                resp.payload[2] = (uint8_t)(crc >> 8);
                resp.payload[3] = (uint8_t)(crc & 0xFFu);
                resp.payload_len = 4;
            }
            break;
        }

        case MD_CMD_FACTORY_RESET:
            md_config_init_defaults(cfg);
            resp.payload[0] = cfg->active_layer;
            resp.payload_len = 1;
            break;

        default:
            resp.status = MD_STATUS_ERR_CMD;
            break;
    }

    md_webhid_encode(&resp, resp_pkt);
}

/* ---- 8. Flash / EEPROM Serialization ---- */

static void write_u32_be(uint8_t *dst, uint32_t v) {
    dst[0] = (uint8_t)(v >> 24);
    dst[1] = (uint8_t)(v >> 16);
    dst[2] = (uint8_t)(v >> 8);
    dst[3] = (uint8_t)(v & 0xFFu);
}

static uint32_t read_u32_be(const uint8_t *src) {
    return ((uint32_t)src[0] << 24) | ((uint32_t)src[1] << 16) | ((uint32_t)src[2] << 8) | src[3];
}

size_t md_storage_serialize(const md_config_t *cfg, uint8_t *buf, size_t buf_cap) {
    size_t body_len = sizeof(md_config_t);
    size_t total = 12u + body_len + 4u; /* magic(4) + ver(4) + len(4) + body + crc32(4) */
    if (!cfg || !buf || buf_cap < total) return 0;

    write_u32_be(&buf[0], MD_STORAGE_MAGIC);
    write_u32_be(&buf[4], MD_STORAGE_VERSION);
    write_u32_be(&buf[8], (uint32_t)body_len);
    memcpy(&buf[12], cfg, body_len);
    uint32_t crc = md_crc32_ieee(buf, 12u + body_len);
    write_u32_be(&buf[12u + body_len], crc);
    return total;
}

bool md_storage_deserialize(md_config_t *cfg, const uint8_t *buf, size_t buf_len) {
    if (!cfg || !buf || buf_len < 16u) return false;
    if (read_u32_be(&buf[0]) != MD_STORAGE_MAGIC) return false;
    if (read_u32_be(&buf[4]) != MD_STORAGE_VERSION) return false;
    uint32_t body_len = read_u32_be(&buf[8]);
    if (body_len != sizeof(md_config_t) || buf_len < 16u + body_len) return false;
    uint32_t expected_crc = read_u32_be(&buf[12u + body_len]);
    uint32_t actual_crc = md_crc32_ieee(buf, 12u + body_len);
    if (expected_crc != actual_crc) return false;

    memcpy(cfg, &buf[12], body_len);
    if (cfg->active_layer >= MD_NUM_LAYERS) cfg->active_layer = 0;
    return true;
}
