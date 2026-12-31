#include "ring.h"

#include <string.h>

#include "board.h"
#include "driver/gpio.h"
#include "driver/rmt_tx.h"
#include "esp_log.h"
#include "esp_rom_sys.h"
#include "freertos/FreeRTOS.h"

static const char *TAG = "ring";
static rmt_channel_handle_t channel;
static rmt_encoder_handle_t encoder;
static bool failed; // the ring is decoration, it must never hold up the timer

void ring_init(void)
{
    gpio_config_t out = {.pin_bit_mask = BIT64(PIN_LED_EN), .mode = GPIO_MODE_OUTPUT};
    ESP_ERROR_CHECK(gpio_config(&out));
    gpio_set_level(PIN_LED_EN, 0);

    const rmt_tx_channel_config_t cfg = {
        .gpio_num = PIN_LED_DATA, .clk_src = RMT_CLK_SRC_DEFAULT, .resolution_hz = 10000000, // 0.1 us ticks
        .mem_block_symbols = 48, .trans_queue_depth = 1,
    };
    ESP_ERROR_CHECK(rmt_new_tx_channel(&cfg, &channel));
    const rmt_bytes_encoder_config_t bits = {
        .bit0 = {.level0 = 1, .duration0 = 3, .level1 = 0, .duration1 = 9},
        .bit1 = {.level0 = 1, .duration0 = 9, .level1 = 0, .duration1 = 3},
        .flags.msb_first = 1,
    };
    ESP_ERROR_CHECK(rmt_new_bytes_encoder(&bits, &encoder));
    ESP_ERROR_CHECK(rmt_enable(channel));
}

void ring_show(const rgb_t pixels[RING_LEDS])
{
    if (failed)
        return;
    static bool powered;
    static uint8_t grb[RING_LEDS * 3]; // read by the RMT interrupt while sending
    if (!powered) {
        gpio_set_level(PIN_LED_EN, 1);
        esp_rom_delay_us(1000); // supply ramp plus the pixels' power-on reset
        powered = true;
    }
    if (rmt_tx_wait_all_done(channel, 10) != ESP_OK) {
        ESP_LOGE(TAG, "LED data stuck, ring disabled");
        failed = true;
        return;
    }
    for (int i = 0; i < RING_LEDS; i++) {
        grb[i * 3] = pixels[i].g;
        grb[i * 3 + 1] = pixels[i].r;
        grb[i * 3 + 2] = pixels[i].b;
    }
    // Callers refresh every 50 ms, far longer than the 280 us latch gap.
    const rmt_transmit_config_t tx = {.flags.queue_nonblocking = true};
    rmt_transmit(channel, encoder, grb, sizeof grb, &tx);
}

void ring_off(void)
{
    if (!failed)
        rmt_tx_wait_all_done(channel, 10);
    gpio_set_level(PIN_LED_EN, 0);
}
