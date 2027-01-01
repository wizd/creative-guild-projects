#include "rmt_led_driver.hpp"

#include "driver/gpio.h"
#include "esp_check.h"
#include "esp_log.h"

namespace biassync {

namespace {
constexpr const char* kTag = "rmt_led";
constexpr uint32_t kRmtResolutionHz = 10'000'000;  // 100 ns per tick

// SK6812 / WS2812B compatible timing at 10 MHz (100 ns ticks):
//   bit 0: T0H = 300 ns (3 ticks), T0L = 900 ns (9 ticks)
//   bit 1: T1H = 600 ns (6 ticks), T1L = 600 ns (6 ticks)
//   reset: >= 80 us LOW (handled by rmt_tx_wait_all_done + reset encoder symbol)
struct LedStripEncoder {
    rmt_encoder_t base;
    rmt_encoder_t* bytes_encoder;
    rmt_encoder_t* copy_encoder;
    int state;
    rmt_symbol_word_t reset_code;
};

size_t IRAM_ATTR encode_led_strip(
    rmt_encoder_t* encoder,
    rmt_channel_handle_t channel,
    const void* primary_data,
    size_t data_size,
    rmt_encode_state_t* ret_state) {
    auto* led_enc = __containerof(encoder, LedStripEncoder, base);
    rmt_encode_state_t session_state = RMT_ENCODING_RESET;
    int state = RMT_ENCODING_RESET;
    size_t encoded_symbols = 0;

    switch (led_enc->state) {
        case 0:
            encoded_symbols += led_enc->bytes_encoder->encode(
                led_enc->bytes_encoder, channel, primary_data, data_size, &session_state);
            if (session_state & RMT_ENCODING_COMPLETE) {
                led_enc->state = 1;
            }
            if (session_state & RMT_ENCODING_MEM_FULL) {
                state |= RMT_ENCODING_MEM_FULL;
                goto out;
            }
            [[fallthrough]];
        case 1:
            encoded_symbols += led_enc->copy_encoder->encode(
                led_enc->copy_encoder, channel, &led_enc->reset_code,
                sizeof(led_enc->reset_code), &session_state);
            if (session_state & RMT_ENCODING_COMPLETE) {
                led_enc->state = 0;
                state |= RMT_ENCODING_COMPLETE;
            }
            if (session_state & RMT_ENCODING_MEM_FULL) {
                state |= RMT_ENCODING_MEM_FULL;
                goto out;
            }
            break;
    }
out:
    *ret_state = static_cast<rmt_encode_state_t>(state);
    return encoded_symbols;
}

esp_err_t del_led_encoder(rmt_encoder_t* encoder) {
    auto* led_enc = __containerof(encoder, LedStripEncoder, base);
    rmt_del_encoder(led_enc->bytes_encoder);
    rmt_del_encoder(led_enc->copy_encoder);
    delete led_enc;
    return ESP_OK;
}

esp_err_t reset_led_encoder(rmt_encoder_t* encoder) {
    auto* led_enc = __containerof(encoder, LedStripEncoder, base);
    rmt_encoder_reset(led_enc->bytes_encoder);
    rmt_encoder_reset(led_enc->copy_encoder);
    led_enc->state = 0;
    return ESP_OK;
}
}  // namespace

esp_err_t RmtLedDriver::create_channel(int gpio_num, rmt_channel_handle_t* out_chan) {
    rmt_tx_channel_config_t cfg{};
    cfg.gpio_num = static_cast<gpio_num_t>(gpio_num);
    cfg.clk_src = RMT_CLK_SRC_DEFAULT;
    cfg.resolution_hz = kRmtResolutionHz;
    cfg.mem_block_symbols = 64;
    cfg.trans_queue_depth = 2;
    cfg.flags.with_dma = true;  // Hardware DMA eliminates Wi-Fi/USB ISR timing jitter
    ESP_RETURN_ON_ERROR(rmt_new_tx_channel(&cfg, out_chan), kTag, "rmt_new_tx_channel failed");
    return rmt_enable(*out_chan);
}

esp_err_t RmtLedDriver::create_led_encoder(rmt_encoder_handle_t* out_enc) {
    auto* enc = new LedStripEncoder{};
    enc->base.encode = encode_led_strip;
    enc->base.del = del_led_encoder;
    enc->base.reset = reset_led_encoder;

    rmt_bytes_encoder_config_t bytes_cfg{};
    bytes_cfg.bit0.level0 = 1;
    bytes_cfg.bit0.duration0 = 3;  // 300 ns
    bytes_cfg.bit0.level1 = 0;
    bytes_cfg.bit0.duration1 = 9;  // 900 ns
    bytes_cfg.bit1.level0 = 1;
    bytes_cfg.bit1.duration0 = 6;  // 600 ns
    bytes_cfg.bit1.level1 = 0;
    bytes_cfg.bit1.duration1 = 6;  // 600 ns
    bytes_cfg.flags.msb_first = 1;
    ESP_RETURN_ON_ERROR(rmt_new_bytes_encoder(&bytes_cfg, &enc->bytes_encoder), kTag, "bytes encoder failed");

    rmt_copy_encoder_config_t copy_cfg{};
    ESP_RETURN_ON_ERROR(rmt_new_copy_encoder(&copy_cfg, &enc->copy_encoder), kTag, "copy encoder failed");

    // 100 us LOW reset latch (500 + 500 ticks @ 100 ns)
    enc->reset_code.level0 = 0;
    enc->reset_code.duration0 = 500;
    enc->reset_code.level1 = 0;
    enc->reset_code.duration1 = 500;
    *out_enc = &enc->base;
    return ESP_OK;
}

esp_err_t RmtLedDriver::init(int gpio_ch_a, int gpio_ch_b, int gpio_oe_n) {
    gpio_oe_n_ = gpio_oe_n;
    gpio_config_t oe_cfg{};
    oe_cfg.pin_bit_mask = (1ULL << gpio_oe_n_);
    oe_cfg.mode = GPIO_MODE_OUTPUT;
    ESP_RETURN_ON_ERROR(gpio_config(&oe_cfg), kTag, "OE_N gpio config failed");
    set_output_enabled(false);  // Keep 74AHCT125 tri-stated until RMT channels are ready

    ESP_RETURN_ON_ERROR(create_channel(gpio_ch_a, &ch_a_), kTag, "CH_A init failed");
    ESP_RETURN_ON_ERROR(create_channel(gpio_ch_b, &ch_b_), kTag, "CH_B init failed");
    ESP_RETURN_ON_ERROR(create_led_encoder(&enc_a_), kTag, "CH_A encoder failed");
    ESP_RETURN_ON_ERROR(create_led_encoder(&enc_b_), kTag, "CH_B encoder failed");

    set_output_enabled(true);
    ESP_LOGI(kTag, "Dual-channel RMT DMA ready (GPIO %d, GPIO %d)", gpio_ch_a, gpio_ch_b);
    return ESP_OK;
}

void RmtLedDriver::set_output_enabled(bool enabled) {
    if (gpio_oe_n_ >= 0) {
        gpio_set_level(static_cast<gpio_num_t>(gpio_oe_n_), enabled ? 0 : 1);
    }
}

esp_err_t RmtLedDriver::transmit(
    const uint8_t* wire_a,
    size_t len_a,
    const uint8_t* wire_b,
    size_t len_b) {
    rmt_transmit_config_t tx_cfg{};
    tx_cfg.loop_count = 0;

    if (wire_a && len_a > 0) {
        ESP_RETURN_ON_ERROR(rmt_transmit(ch_a_, enc_a_, wire_a, len_a, &tx_cfg), kTag, "CH_A tx failed");
    }
    if (wire_b && len_b > 0) {
        ESP_RETURN_ON_ERROR(rmt_transmit(ch_b_, enc_b_, wire_b, len_b, &tx_cfg), kTag, "CH_B tx failed");
    }
    if (wire_a && len_a > 0) {
        ESP_RETURN_ON_ERROR(rmt_tx_wait_all_done(ch_a_, 100), kTag, "CH_A wait timeout");
    }
    if (wire_b && len_b > 0) {
        ESP_RETURN_ON_ERROR(rmt_tx_wait_all_done(ch_b_, 100), kTag, "CH_B wait timeout");
    }
    return ESP_OK;
}

}  // namespace biassync
