#pragma once

#include <cstddef>
#include <cstdint>
#include "driver/rmt_tx.h"
#include "esp_err.h"

namespace biassync {

// Dual-channel RMT TX + DMA zero-jitter addressable LED driver (WS2812B / SK6812 RGBW).
// Uses 10 MHz RMT resolution (100 ns/tick) and hardware DMA to eliminate Wi-Fi/USB ISR jitter.
class RmtLedDriver {
public:
    esp_err_t init(int gpio_ch_a, int gpio_ch_b, int gpio_oe_n);
    esp_err_t transmit(
        const uint8_t* wire_a,
        size_t len_a,
        const uint8_t* wire_b,
        size_t len_b);
    void set_output_enabled(bool enabled);

private:
    esp_err_t create_channel(int gpio_num, rmt_channel_handle_t* out_chan);
    esp_err_t create_led_encoder(rmt_encoder_handle_t* out_enc);

    rmt_channel_handle_t ch_a_ = nullptr;
    rmt_channel_handle_t ch_b_ = nullptr;
    rmt_encoder_handle_t enc_a_ = nullptr;
    rmt_encoder_handle_t enc_b_ = nullptr;
    int gpio_oe_n_ = -1;
};

}  // namespace biassync
