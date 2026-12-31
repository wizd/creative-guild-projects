#ifndef MACRODECK_CORE_H
#define MACRODECK_CORE_H

#include <stddef.h>
#include "macrodeck_types.h"

/* ---- 1. Matrix Scanner & Symmetric Debounce ---- */
typedef struct {
    uint8_t  debounce_ms;
    bool     stable[MD_NUM_KEYS];
    bool     raw_last[MD_NUM_KEYS];
    uint32_t last_change_ms[MD_NUM_KEYS];
} md_matrix_state_t;

typedef struct {
    uint8_t key_idx;
    bool    pressed;
} md_key_event_t;

void   md_matrix_init(md_matrix_state_t *st, uint8_t debounce_ms);
size_t md_matrix_update(md_matrix_state_t *st, uint16_t raw_mask, uint32_t now_ms,
                        md_key_event_t *events_out, size_t max_events);

/* ---- 2. Dual EC11 Quadrature Encoder + Push Button ---- */
typedef struct {
    uint8_t  ab_prev;
    int8_t   accum;
    bool     sw_stable;
    bool     sw_raw_last;
    uint32_t sw_change_ms;
    uint32_t sw_press_start_ms;
    bool     long_fired;
} md_encoder_state_t;

typedef enum {
    MD_ENC_EVT_NONE       = 0,
    MD_ENC_EVT_CW         = 1,
    MD_ENC_EVT_CCW        = 2,
    MD_ENC_EVT_PRESS      = 3,
    MD_ENC_EVT_LONG_PRESS = 4
} md_encoder_event_t;

void md_encoder_init(md_encoder_state_t *st, bool init_a, bool init_b);
md_encoder_event_t md_encoder_update(md_encoder_state_t *st, bool a, bool b, bool sw_pressed, uint32_t now_ms);

/* ---- 3. Config, 4-Layer Keymap & Defaults ---- */
void        md_config_init_defaults(md_config_t *cfg);
bool        md_layer_set(md_config_t *cfg, uint8_t layer);
uint8_t     md_layer_cycle(md_config_t *cfg);
md_action_t md_resolve_key(const md_config_t *cfg, uint8_t key_idx);
md_action_t md_resolve_encoder(const md_config_t *cfg, uint8_t enc_idx, md_encoder_event_t evt);
const char *md_layer_name(uint8_t layer);

/* ---- 4. RGB Engine (12x SK6812MINI-E / WS2812B) ---- */
md_rgb_color_t md_hsv_to_rgb(uint8_t h, uint8_t s, uint8_t v);
void           md_rgb_render(const md_config_t *cfg, uint32_t now_ms,
                             const uint8_t reactive_heat[MD_NUM_LEDS],
                             md_rgb_color_t out_leds[MD_NUM_LEDS]);

/* ---- 5. 128x32 SSD1306 OLED Framebuffer Renderer ---- */
#define MD_OLED_FB_SIZE ((MD_OLED_WIDTH * MD_OLED_HEIGHT) / 8) /* 512 bytes */
void md_oled_render_status(const md_config_t *cfg, const char *last_action,
                           uint8_t fb_out[MD_OLED_FB_SIZE]);

/* ---- 6. Integrity Checksums ---- */
uint16_t md_crc16_ccitt(const uint8_t *data, size_t len);
uint32_t md_crc32_ieee(const uint8_t *data, size_t len);

/* ---- 7. 64-Byte WebHID Protocol ---- */
bool md_webhid_encode(const md_webhid_frame_t *frame, uint8_t pkt_out[MD_WEBHID_PKT_SIZE]);
bool md_webhid_decode(const uint8_t pkt_in[MD_WEBHID_PKT_SIZE], md_webhid_frame_t *frame_out);

typedef bool (*md_flash_save_cb_t)(const uint8_t *blob, size_t len, void *ctx);

void md_webhid_handle_frame(md_config_t *cfg,
                            const uint8_t req_pkt[MD_WEBHID_PKT_SIZE],
                            uint8_t resp_pkt[MD_WEBHID_PKT_SIZE],
                            md_flash_save_cb_t save_cb,
                            void *save_ctx);

/* ---- 8. Flash / EEPROM Persistence ---- */
size_t md_storage_serialize(const md_config_t *cfg, uint8_t *buf, size_t buf_cap);
bool   md_storage_deserialize(md_config_t *cfg, const uint8_t *buf, size_t buf_len);

#endif /* MACRODECK_CORE_H */
