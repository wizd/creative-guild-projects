#include "inmp441_mic.hpp"

#include "esp_check.h"
#include "esp_log.h"
#include <array>

namespace biassync {

namespace {
constexpr const char* kTag = "inmp441";
}

esp_err_t Inmp441Mic::init(int pin_sck, int pin_ws, int pin_sd) {
    i2s_chan_config_t chan_cfg = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
    ESP_RETURN_ON_ERROR(i2s_new_channel(&chan_cfg, nullptr, &rx_chan_), kTag, "i2s_new_channel failed");

    i2s_std_config_t std_cfg{};
    std_cfg.clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(16000);
    std_cfg.slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_MONO);
    std_cfg.slot_cfg.slot_mask = I2S_STD_SLOT_LEFT;  // Hardware L/R strapped to GND
    std_cfg.gpio_cfg.mclk = I2S_GPIO_UNUSED;
    std_cfg.gpio_cfg.bclk = static_cast<gpio_num_t>(pin_sck);
    std_cfg.gpio_cfg.ws = static_cast<gpio_num_t>(pin_ws);
    std_cfg.gpio_cfg.dout = I2S_GPIO_UNUSED;
    std_cfg.gpio_cfg.din = static_cast<gpio_num_t>(pin_sd);

    ESP_RETURN_ON_ERROR(i2s_channel_init_std_mode(rx_chan_, &std_cfg), kTag, "i2s init std failed");
    ESP_RETURN_ON_ERROR(i2s_channel_enable(rx_chan_), kTag, "i2s enable failed");
    ESP_LOGI(kTag, "INMP441 I2S microphone initialized @ 16 kHz");
    return ESP_OK;
}

AudioBands Inmp441Mic::sample_once() {
    if (!rx_chan_) return AudioBands{};
    std::array<int32_t, 128> raw{};
    std::array<int16_t, 128> pcm16{};
    size_t bytes_read = 0;

    if (i2s_channel_read(rx_chan_, raw.data(), sizeof(raw), &bytes_read, 5) != ESP_OK || bytes_read < 4) {
        return AudioBands{};
    }
    const size_t samples = bytes_read / sizeof(int32_t);
    for (size_t i = 0; i < samples; ++i) {
        pcm16[i] = static_cast<int16_t>(raw[i] >> 16);
    }
    return dsp_.process_block(pcm16.data(), samples);
}

}  // namespace biassync
