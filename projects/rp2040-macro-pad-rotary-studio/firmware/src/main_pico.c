/*
 * MacroDeck RP2040 Target Firmware Entrypoint (Pico SDK + TinyUSB)
 * Connects the hardware-independent libmacrodeck_core engine to RP2040 GPIO,
 * PIO WS2812 RGB, I2C0 SSD1306 OLED, On-Chip QSPI Flash, and Composite USB HID.
 */

#include <string.h>
#include "pico/stdlib.h"
#include "hardware/i2c.h"
#include "hardware/pio.h"
#include "hardware/flash.h"
#include "hardware/sync.h"
#include "tusb.h"
#include "ws2812.pio.h"

#include "board_pins.h"
#include "macrodeck_core.h"

/* Reserve last 4KB sector of 2MB W25Q16JV Flash for persistent keymap/RGB config */
#define MD_FLASH_OFFSET (2u * 1024u * 1024u - FLASH_SECTOR_SIZE)

static const uint8_t k_row_pins[MD_NUM_ROWS] = {MD_PIN_ROW0, MD_PIN_ROW1, MD_PIN_ROW2};
static const uint8_t k_col_pins[MD_NUM_COLS] = {MD_PIN_COL0, MD_PIN_COL1, MD_PIN_COL2, MD_PIN_COL3};

static md_config_t        g_cfg;
static md_matrix_state_t  g_matrix;
static md_encoder_state_t g_enc[MD_NUM_ENCODERS];
static uint8_t            g_heat[MD_NUM_LEDS];
static uint8_t            g_oled_fb[MD_OLED_FB_SIZE];
static char               g_last_label[24] = "READY";
static bool               g_oled_dirty = true;

static bool rp2040_flash_save(const uint8_t *blob, size_t len, void *ctx) {
    (void)ctx;
    if (len > FLASH_SECTOR_SIZE) return false;
    uint8_t page_buf[FLASH_SECTOR_SIZE];
    memset(page_buf, 0xFF, sizeof(page_buf));
    memcpy(page_buf, blob, len);
    uint32_t ints = save_and_disable_interrupts();
    flash_range_erase(MD_FLASH_OFFSET, FLASH_SECTOR_SIZE);
    flash_range_program(MD_FLASH_OFFSET, page_buf, FLASH_SECTOR_SIZE);
    restore_interrupts(ints);
    return true;
}

static void rp2040_flash_load(void) {
    const uint8_t *flash_ptr = (const uint8_t *)(XIP_BASE + MD_FLASH_OFFSET);
    if (!md_storage_deserialize(&g_cfg, flash_ptr, FLASH_SECTOR_SIZE)) {
        md_config_init_defaults(&g_cfg);
    }
}

static void oled_i2c_cmd(uint8_t cmd) {
    uint8_t buf[2] = {0x00, cmd};
    i2c_write_blocking(i2c0, MD_OLED_I2C_ADDR, buf, 2, false);
}

static void oled_init_ssd1306(void) {
    static const uint8_t init_seq[] = {
        0xAE, 0xD5, 0x80, 0xA8, 0x1F, 0xD3, 0x00, 0x40,
        0x8D, 0x14, 0x20, 0x00, 0xA1, 0xC8, 0xDA, 0x02,
        0x81, 0xCF, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0xAF
    };
    for (size_t i = 0; i < sizeof(init_seq); ++i) oled_i2c_cmd(init_seq[i]);
}

static void oled_flush(void) {
    oled_i2c_cmd(0x21); oled_i2c_cmd(0); oled_i2c_cmd(MD_OLED_WIDTH - 1);
    oled_i2c_cmd(0x22); oled_i2c_cmd(0); oled_i2c_cmd((MD_OLED_HEIGHT / 8) - 1);
    uint8_t tx[1 + MD_OLED_FB_SIZE];
    tx[0] = 0x40;
    memcpy(&tx[1], g_oled_fb, MD_OLED_FB_SIZE);
    i2c_write_blocking(i2c0, MD_OLED_I2C_ADDR, tx, sizeof(tx), false);
}

static uint16_t scan_raw_matrix(void) {
    uint16_t mask = 0;
    for (uint8_t r = 0; r < MD_NUM_ROWS; ++r) {
        gpio_put(k_row_pins[r], 0);
        sleep_us(5);
        for (uint8_t c = 0; c < MD_NUM_COLS; ++c) {
            if (!gpio_get(k_col_pins[c])) {
                mask |= (uint16_t)(1u << (r * MD_NUM_COLS + c));
            }
        }
        gpio_put(k_row_pins[r], 1);
    }
    return mask;
}

static void dispatch_action(md_action_t act, bool pressed) {
    if (!tud_hid_n_ready(0)) return;
    if (act.type == MD_ACT_KEYCODE) {
        uint8_t keycode[6] = {0};
        if (pressed) keycode[0] = act.code;
        tud_hid_n_keyboard_report(0, 1, pressed ? act.mods : 0, keycode);
    } else if (act.type == MD_ACT_CONSUMER && pressed) {
        uint16_t usage = (uint16_t)(act.code | ((uint16_t)act.extra << 8));
        tud_hid_n_report(0, 2, &usage, sizeof(usage));
        uint16_t zero = 0;
        tud_hid_n_report(0, 2, &zero, sizeof(zero));
    } else if (act.type == MD_ACT_LAYER_CYCLE && pressed) {
        md_layer_cycle(&g_cfg);
        strncpy(g_last_label, md_layer_name(g_cfg.active_layer), sizeof(g_last_label) - 1);
        g_oled_dirty = true;
    } else if (act.type == MD_ACT_LAYER_SET && pressed) {
        md_layer_set(&g_cfg, act.code);
        strncpy(g_last_label, md_layer_name(g_cfg.active_layer), sizeof(g_last_label) - 1);
        g_oled_dirty = true;
    }
}

void tud_hid_set_report_cb(uint8_t itf, uint8_t report_id, hid_report_type_t report_type,
                           uint8_t const *buffer, uint16_t bufsize) {
    (void)report_id;
    (void)report_type;
    if (itf == 1 && bufsize == MD_WEBHID_PKT_SIZE) {
        uint8_t resp[MD_WEBHID_PKT_SIZE];
        md_webhid_handle_frame(&g_cfg, buffer, resp, rp2040_flash_save, NULL);
        tud_hid_n_report(1, 0, resp, MD_WEBHID_PKT_SIZE);
        g_oled_dirty = true;
    }
}

uint16_t tud_hid_get_report_cb(uint8_t itf, uint8_t report_id, hid_report_type_t report_type,
                               uint8_t *buffer, uint16_t reqlen) {
    (void)itf; (void)report_id; (void)report_type; (void)buffer; (void)reqlen;
    return 0;
}

int main(void) {
    stdio_init_all();
    tusb_init();
    rp2040_flash_load();
    md_matrix_init(&g_matrix, 5);

    for (uint8_t r = 0; r < MD_NUM_ROWS; ++r) {
        gpio_init(k_row_pins[r]);
        gpio_set_dir(k_row_pins[r], GPIO_OUT);
        gpio_put(k_row_pins[r], 1);
    }
    for (uint8_t c = 0; c < MD_NUM_COLS; ++c) {
        gpio_init(k_col_pins[c]);
        gpio_set_dir(k_col_pins[c], GPIO_IN);
        gpio_pull_up(k_col_pins[c]);
    }

    const uint8_t enc_pins[6] = {
        MD_PIN_ENC1_A, MD_PIN_ENC1_B, MD_PIN_ENC1_SW,
        MD_PIN_ENC2_A, MD_PIN_ENC2_B, MD_PIN_ENC2_SW
    };
    for (size_t i = 0; i < 6; ++i) {
        gpio_init(enc_pins[i]);
        gpio_set_dir(enc_pins[i], GPIO_IN);
        gpio_pull_up(enc_pins[i]);
    }
    md_encoder_init(&g_enc[0], gpio_get(MD_PIN_ENC1_A), gpio_get(MD_PIN_ENC1_B));
    md_encoder_init(&g_enc[1], gpio_get(MD_PIN_ENC2_A), gpio_get(MD_PIN_ENC2_B));

    i2c_init(i2c0, 400 * 1000);
    gpio_set_function(MD_PIN_I2C_SDA, GPIO_FUNC_I2C);
    gpio_set_function(MD_PIN_I2C_SCL, GPIO_FUNC_I2C);
    gpio_pull_up(MD_PIN_I2C_SDA);
    gpio_pull_up(MD_PIN_I2C_SCL);
    oled_init_ssd1306();

    uint pio_off = pio_add_program(pio0, &ws2812_program);
    ws2812_program_init(pio0, 0, pio_off, MD_PIN_LED_DIN, 800000.0f);

    uint32_t last_rgb_ms = 0;
    while (true) {
        tud_task();
        uint32_t now = to_ms_since_boot(get_absolute_time());

        md_key_event_t evts[MD_NUM_KEYS];
        size_t n = md_matrix_update(&g_matrix, scan_raw_matrix(), now, evts, MD_NUM_KEYS);
        for (size_t i = 0; i < n; ++i) {
            if (evts[i].pressed) g_heat[evts[i].key_idx] = 255;
            dispatch_action(md_resolve_key(&g_cfg, evts[i].key_idx), evts[i].pressed);
        }

        md_encoder_event_t e0 = md_encoder_update(&g_enc[0], gpio_get(MD_PIN_ENC1_A), gpio_get(MD_PIN_ENC1_B), !gpio_get(MD_PIN_ENC1_SW), now);
        md_encoder_event_t e1 = md_encoder_update(&g_enc[1], gpio_get(MD_PIN_ENC2_A), gpio_get(MD_PIN_ENC2_B), !gpio_get(MD_PIN_ENC2_SW), now);
        if (e0 != MD_ENC_EVT_NONE) dispatch_action(md_resolve_encoder(&g_cfg, 0, e0), true);
        if (e1 != MD_ENC_EVT_NONE) dispatch_action(md_resolve_encoder(&g_cfg, 1, e1), true);

        if (now - last_rgb_ms >= 20u) {
            last_rgb_ms = now;
            md_rgb_color_t leds[MD_NUM_LEDS];
            md_rgb_render(&g_cfg, now, g_heat, leds);
            for (uint8_t i = 0; i < MD_NUM_LEDS; ++i) {
                uint32_t grb = ((uint32_t)leds[i].g << 16) | ((uint32_t)leds[i].r << 8) | leds[i].b;
                pio_sm_put_blocking(pio0, 0, grb << 8u);
                if (g_heat[i] > 12) g_heat[i] = (uint8_t)(g_heat[i] - 12); else g_heat[i] = 0;
            }
        }

        if (g_oled_dirty) {
            md_oled_render_status(&g_cfg, g_last_label, g_oled_fb);
            oled_flush();
            g_oled_dirty = false;
        }
    }
}
