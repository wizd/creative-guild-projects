#include "board.h"
#include "driver/rmt_tx.h"
#include "esp_check.h"
#include "esp_log.h"

static const char *TAG = "airtally_led";

/* 10MHz RMT resolution -> 100ns per tick (WS2812B-2020 timing: T0H=0.3us/T0L=0.9us, T1H=0.9us/T1L=0.3us) */
#define LED_RMT_RES_HZ 10000000

static rmt_channel_handle_t s_led_chan = NULL;
static rmt_encoder_handle_t s_bytes_enc = NULL;

void airtally_led_init(void) {
    rmt_tx_channel_config_t tx_cfg = {
        .gpio_num = PIN_LED_DATA,
        .clk_src = RMT_CLK_SRC_DEFAULT,
        .resolution_hz = LED_RMT_RES_HZ,
        .mem_block_symbols = 64,
        .trans_queue_depth = 4,
    };
    ESP_ERROR_CHECK(rmt_new_tx_channel(&tx_cfg, &s_led_chan));

    rmt_bytes_encoder_config_t enc_cfg = {
        .bit0 = { .level0 = 1, .duration0 = 3, .level1 = 0, .duration1 = 9 },
        .bit1 = { .level0 = 1, .duration0 = 9, .level1 = 0, .duration1 = 3 },
        .flags = { .msb_first = 1 },
    };
    ESP_ERROR_CHECK(rmt_new_bytes_encoder(&enc_cfg, &s_bytes_enc));
    ESP_ERROR_CHECK(rmt_enable(s_led_chan));
    ESP_LOGI(TAG, "RMT WS2812B-2020 driver ready on GPIO%d (%d LEDs)", PIN_LED_DATA, AIRTALLY_TOTAL_LEDS);
}

void airtally_led_show(const tally_rgb_t leds[AIRTALLY_TOTAL_LEDS]) {
    if (!s_led_chan || !s_bytes_enc || !leds) return;
    /* WS2812B-2020 expects GRB byte order */
    uint8_t grb[AIRTALLY_TOTAL_LEDS * 3];
    for (int i = 0; i < AIRTALLY_TOTAL_LEDS; ++i) {
        grb[i * 3 + 0] = leds[i].g;
        grb[i * 3 + 1] = leds[i].r;
        grb[i * 3 + 2] = leds[i].b;
    }
    rmt_transmit_config_t tx_opt = { .loop_count = 0 };
    ESP_ERROR_CHECK(rmt_transmit(s_led_chan, s_bytes_enc, grb, sizeof(grb), &tx_opt));
    rmt_tx_wait_all_done(s_led_chan, 50);
}
