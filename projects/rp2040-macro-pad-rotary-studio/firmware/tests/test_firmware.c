#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "macrodeck_core.h"

static int g_tests_run = 0;

#define RUN_TEST(fn) do { \
    printf("  [RUN ] %s\n", #fn); \
    fn(); \
    g_tests_run++; \
    printf("  [PASS] %s\n", #fn); \
} while (0)

static void test_matrix_debounce_and_nkro(void) {
    md_matrix_state_t st;
    md_matrix_init(&st, 5);
    md_key_event_t evts[MD_NUM_KEYS];

    /* 2ms bounce spike on key 0 must NOT trigger press */
    assert(md_matrix_update(&st, 0x0001u, 10, evts, MD_NUM_KEYS) == 0);
    assert(md_matrix_update(&st, 0x0001u, 12, evts, MD_NUM_KEYS) == 0);
    assert(md_matrix_update(&st, 0x0000u, 13, evts, MD_NUM_KEYS) == 0);
    assert(md_matrix_update(&st, 0x0000u, 20, evts, MD_NUM_KEYS) == 0);
    assert(!st.stable[0]);

    /* Stable 5ms hold on all 12 keys simultaneously (NKRO) */
    assert(md_matrix_update(&st, 0x0FFFu, 100, evts, MD_NUM_KEYS) == 0);
    assert(md_matrix_update(&st, 0x0FFFu, 104, evts, MD_NUM_KEYS) == 0);
    size_t n = md_matrix_update(&st, 0x0FFFu, 105, evts, MD_NUM_KEYS);
    assert(n == MD_NUM_KEYS);
    for (size_t i = 0; i < MD_NUM_KEYS; ++i) {
        assert(evts[i].key_idx == i && evts[i].pressed);
        assert(st.stable[i]);
    }

    /* Release key 3 after 5ms */
    assert(md_matrix_update(&st, 0x0FF7u, 200, evts, MD_NUM_KEYS) == 0);
    n = md_matrix_update(&st, 0x0FF7u, 205, evts, MD_NUM_KEYS);
    assert(n == 1 && evts[0].key_idx == 3 && !evts[0].pressed);
}

static void test_encoder_quadrature_and_button(void) {
    md_encoder_state_t enc;
    md_encoder_init(&enc, true, true); /* idle detent 11 */

    /* CW Gray sequence: 11 -> 01 -> 00 -> 10 -> 11 */
    assert(md_encoder_update(&enc, false, true,  false, 10) == MD_ENC_EVT_NONE);
    assert(md_encoder_update(&enc, false, false, false, 12) == MD_ENC_EVT_NONE);
    assert(md_encoder_update(&enc, true,  false, false, 14) == MD_ENC_EVT_NONE);
    assert(md_encoder_update(&enc, true,  true,  false, 16) == MD_ENC_EVT_CW);

    /* Contact chatter (half-step back & forth) must NOT emit event */
    assert(md_encoder_update(&enc, false, true, false, 20) == MD_ENC_EVT_NONE);
    assert(md_encoder_update(&enc, true,  true, false, 21) == MD_ENC_EVT_NONE);
    assert(md_encoder_update(&enc, false, true, false, 22) == MD_ENC_EVT_NONE);
    assert(md_encoder_update(&enc, true,  true, false, 23) == MD_ENC_EVT_NONE);

    /* CCW Gray sequence: 11 -> 10 -> 00 -> 01 -> 11 */
    assert(md_encoder_update(&enc, true,  false, false, 30) == MD_ENC_EVT_NONE);
    assert(md_encoder_update(&enc, false, false, false, 32) == MD_ENC_EVT_NONE);
    assert(md_encoder_update(&enc, false, true,  false, 34) == MD_ENC_EVT_NONE);
    assert(md_encoder_update(&enc, true,  true,  false, 36) == MD_ENC_EVT_CCW);

    /* Short press (debounced 15ms, released at 120ms) */
    assert(md_encoder_update(&enc, true, true, true,  100) == MD_ENC_EVT_NONE);
    assert(md_encoder_update(&enc, true, true, true,  115) == MD_ENC_EVT_NONE);
    assert(md_encoder_update(&enc, true, true, false, 150) == MD_ENC_EVT_NONE);
    assert(md_encoder_update(&enc, true, true, false, 165) == MD_ENC_EVT_PRESS);

    /* Long press (>=600ms hold) */
    assert(md_encoder_update(&enc, true, true, true, 500) == MD_ENC_EVT_NONE);
    assert(md_encoder_update(&enc, true, true, true, 515) == MD_ENC_EVT_NONE);
    assert(md_encoder_update(&enc, true, true, true, 1115) == MD_ENC_EVT_LONG_PRESS);
    /* Releasing after long press must NOT double-fire short press */
    assert(md_encoder_update(&enc, true, true, false, 1200) == MD_ENC_EVT_NONE);
    assert(md_encoder_update(&enc, true, true, false, 1220) == MD_ENC_EVT_NONE);
}

static void test_layers_and_defaults(void) {
    md_config_t cfg;
    md_config_init_defaults(&cfg);
    assert(cfg.active_layer == 0);
    assert(strcmp(md_layer_name(0), "L0 VIDEO EDIT") == 0);

    /* Key 11 is layer cycle on every layer */
    md_action_t k11 = md_resolve_key(&cfg, 11);
    assert(k11.type == MD_ACT_LAYER_CYCLE);

    assert(md_layer_cycle(&cfg) == 1);
    assert(md_layer_cycle(&cfg) == 2);
    /* Layer 2 key 0 triggers AI prompt macro slot 3 */
    md_action_t ai0 = md_resolve_key(&cfg, 0);
    assert(ai0.type == MD_ACT_MACRO && ai0.code == 3);
    assert(cfg.macros[3].len > 10);

    assert(md_layer_cycle(&cfg) == 3);
    assert(md_layer_cycle(&cfg) == 0);
    assert(!md_layer_set(&cfg, 4));
    assert(md_layer_set(&cfg, 2) && cfg.active_layer == 2);

    /* Out-of-bounds safety */
    assert(md_resolve_key(&cfg, 99).type == MD_ACT_NONE);
    assert(md_resolve_encoder(&cfg, 5, MD_ENC_EVT_CW).type == MD_ACT_NONE);
}

static void test_rgb_and_oled_rendering(void) {
    md_config_t cfg;
    md_config_init_defaults(&cfg);

    md_rgb_color_t leds[MD_NUM_LEDS];
    uint8_t heat[MD_NUM_LEDS] = {0};
    heat[4] = 255;

    cfg.rgb.mode = MD_RGB_LAYER_ACCENT;
    md_rgb_render(&cfg, 500, heat, leds);
    assert(leds[0].b > 100 && leds[0].g > 100);

    cfg.rgb.mode = MD_RGB_REACTIVE;
    md_rgb_render(&cfg, 500, heat, leds);
    assert(leds[4].r > leds[0].r);

    cfg.rgb.mode = MD_RGB_RAINBOW;
    md_rgb_render(&cfg, 1234, heat, leds);
    assert(!(leds[0].r == leds[6].r && leds[0].g == leds[6].g && leds[0].b == leds[6].b));

    cfg.rgb.mode = MD_RGB_OFF;
    md_rgb_render(&cfg, 1234, heat, leds);
    assert(leds[0].r == 0 && leds[0].g == 0 && leds[0].b == 0);

    /* OLED 128x32 framebuffer renders active glyphs */
    uint8_t fb[MD_OLED_FB_SIZE];
    md_oled_render_status(&cfg, "CUT CTRL+B", fb);
    size_t lit_bytes = 0;
    for (size_t i = 0; i < MD_OLED_FB_SIZE; ++i) {
        if (fb[i] != 0) lit_bytes++;
    }
    assert(lit_bytes > 80);
}

typedef struct {
    uint8_t buf[MD_STORAGE_MAX_BUF];
    size_t  len;
    int     saves;
} mock_flash_t;

static bool mock_flash_save(const uint8_t *blob, size_t len, void *ctx) {
    mock_flash_t *mf = (mock_flash_t *)ctx;
    if (len > sizeof(mf->buf)) return false;
    memcpy(mf->buf, blob, len);
    mf->len = len;
    mf->saves++;
    return true;
}

static void test_webhid_protocol_and_flash(void) {
    md_config_t cfg;
    md_config_init_defaults(&cfg);
    mock_flash_t flash = {0};

    uint8_t req_pkt[MD_WEBHID_PKT_SIZE];
    uint8_t resp_pkt[MD_WEBHID_PKT_SIZE];
    md_webhid_frame_t req, resp;

    /* 1. GET_INFO + print canonical cross-language test vector */
    memset(&req, 0, sizeof(req));
    req.magic = MD_PROTO_MAGIC_REQ;
    req.version = MD_PROTO_VERSION;
    req.cmd = MD_CMD_GET_INFO;
    req.seq = 0x2A;
    req.payload_len = 0;
    assert(md_webhid_encode(&req, req_pkt));

    /* Verify deterministic CRC-16/CCITT-FALSE vector */
    uint16_t crc = (uint16_t)(((uint16_t)req_pkt[62] << 8) | req_pkt[63]);
    printf("    [VEC ] GET_INFO seq=0x2A crc16=0x%04X\n", crc);

    md_webhid_handle_frame(&cfg, req_pkt, resp_pkt, mock_flash_save, &flash);
    assert(md_webhid_decode(resp_pkt, &resp));
    assert(resp.magic == MD_PROTO_MAGIC_RESP && resp.status == MD_STATUS_OK);
    assert(resp.seq == 0x2A && resp.payload_len == 8);
    assert(resp.payload[3] == MD_NUM_KEYS && resp.payload[4] == MD_NUM_ENCODERS && resp.payload[5] == MD_NUM_LAYERS);

    /* 2. Corrupt byte triggers ERR_CRC */
    req_pkt[10] ^= 0xFFu;
    md_webhid_handle_frame(&cfg, req_pkt, resp_pkt, mock_flash_save, &flash);
    assert(md_webhid_decode(resp_pkt, &resp));
    assert(resp.status == MD_STATUS_ERR_CRC);

    /* 3. SET_KEYMAP + GET_KEYMAP round-trip */
    memset(&req, 0, sizeof(req));
    req.magic = MD_PROTO_MAGIC_REQ;
    req.version = MD_PROTO_VERSION;
    req.cmd = MD_CMD_SET_KEYMAP;
    req.seq = 2;
    req.payload_len = 6;
    req.payload[0] = 1; /* layer 1 */
    req.payload[1] = 5; /* key 5 */
    req.payload[2] = MD_ACT_KEYCODE;
    req.payload[3] = MD_MOD_LCTRL | MD_MOD_LALT;
    req.payload[4] = 0x17; /* T */
    req.payload[5] = 0;
    assert(md_webhid_encode(&req, req_pkt));
    md_webhid_handle_frame(&cfg, req_pkt, resp_pkt, mock_flash_save, &flash);
    assert(md_webhid_decode(resp_pkt, &resp) && resp.status == MD_STATUS_OK);

    req.cmd = MD_CMD_GET_KEYMAP;
    req.seq = 3;
    req.payload_len = 2;
    assert(md_webhid_encode(&req, req_pkt));
    md_webhid_handle_frame(&cfg, req_pkt, resp_pkt, mock_flash_save, &flash);
    assert(md_webhid_decode(resp_pkt, &resp) && resp.status == MD_STATUS_OK);
    assert(resp.payload[2] == MD_ACT_KEYCODE && resp.payload[3] == (MD_MOD_LCTRL | MD_MOD_LALT) && resp.payload[4] == 0x17);

    /* 4. SET_MACRO + GET_MACRO round-trip */
    const char *custom_prompt = "Review PR for RTOS deadlocks:";
    memset(&req, 0, sizeof(req));
    req.magic = MD_PROTO_MAGIC_REQ;
    req.version = MD_PROTO_VERSION;
    req.cmd = MD_CMD_SET_MACRO;
    req.seq = 4;
    req.payload[0] = 12;
    req.payload[1] = (uint8_t)strlen(custom_prompt);
    memcpy(&req.payload[2], custom_prompt, req.payload[1]);
    req.payload_len = (uint8_t)(2u + req.payload[1]);
    assert(md_webhid_encode(&req, req_pkt));
    md_webhid_handle_frame(&cfg, req_pkt, resp_pkt, mock_flash_save, &flash);
    assert(md_webhid_decode(resp_pkt, &resp) && resp.status == MD_STATUS_OK);

    /* 5. SET_LAYER + SAVE_FLASH + Deserialize round-trip + Corrupt CRC rejection */
    memset(&req, 0, sizeof(req));
    req.magic = MD_PROTO_MAGIC_REQ;
    req.version = MD_PROTO_VERSION;
    req.cmd = MD_CMD_SET_LAYER;
    req.seq = 5;
    req.payload[0] = 2;
    req.payload_len = 1;
    assert(md_webhid_encode(&req, req_pkt));
    md_webhid_handle_frame(&cfg, req_pkt, resp_pkt, mock_flash_save, &flash);
    assert(md_webhid_decode(resp_pkt, &resp) && resp.status == MD_STATUS_OK && cfg.active_layer == 2);

    req.cmd = MD_CMD_SAVE_FLASH;
    req.seq = 6;
    req.payload_len = 0;
    assert(md_webhid_encode(&req, req_pkt));
    md_webhid_handle_frame(&cfg, req_pkt, resp_pkt, mock_flash_save, &flash);
    assert(md_webhid_decode(resp_pkt, &resp) && resp.status == MD_STATUS_OK && flash.saves == 1);

    md_config_t restored;
    assert(md_storage_deserialize(&restored, flash.buf, flash.len));
    assert(restored.active_layer == 2);
    assert(restored.keys[1][5].code == 0x17);
    assert(strncmp(restored.macros[12].text, custom_prompt, strlen(custom_prompt)) == 0);

    /* Bit-flip inside flash image must fail CRC-32 validation */
    flash.buf[32] ^= 0x01u;
    assert(!md_storage_deserialize(&restored, flash.buf, flash.len));

    /* 6. FACTORY_RESET restores layer 0 */
    req.cmd = MD_CMD_FACTORY_RESET;
    req.seq = 7;
    req.payload_len = 0;
    assert(md_webhid_encode(&req, req_pkt));
    md_webhid_handle_frame(&cfg, req_pkt, resp_pkt, mock_flash_save, &flash);
    assert(md_webhid_decode(resp_pkt, &resp) && resp.status == MD_STATUS_OK && cfg.active_layer == 0);
}

int main(void) {
    printf("=== MacroDeck C11 Firmware Core Test Suite ===\n");
    RUN_TEST(test_matrix_debounce_and_nkro);
    RUN_TEST(test_encoder_quadrature_and_button);
    RUN_TEST(test_layers_and_defaults);
    RUN_TEST(test_rgb_and_oled_rendering);
    RUN_TEST(test_webhid_protocol_and_flash);
    printf("=== ALL %d FIRMWARE TEST GROUPS PASSED ===\n", g_tests_run);
    return 0;
}
