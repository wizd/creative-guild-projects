#include "led_halo.hpp"
#include "pinout.hpp"

#include <algorithm>
#include <cmath>
#include "driver/rmt_tx.h"
#include "esp_log.h"

namespace pipo {

namespace {
constexpr const char* kTag = "led_halo";

RgbColor hsvToRgb(float h_deg, float s, float v) {
    h_deg = std::fmod(h_deg, 360.0f);
    if (h_deg < 0.0f) h_deg += 360.0f;
    const float c = v * s;
    const float x = c * (1.0f - std::fabs(std::fmod(h_deg / 60.0f, 2.0f) - 1.0f));
    const float m = v - c;
    float r = 0, g = 0, b = 0;
    if (h_deg < 60) { r = c; g = x; }
    else if (h_deg < 120) { r = x; g = c; }
    else if (h_deg < 180) { g = c; b = x; }
    else if (h_deg < 240) { g = x; b = c; }
    else if (h_deg < 300) { r = x; b = c; }
    else { r = c; b = x; }
    return {
        static_cast<uint8_t>(std::clamp((r + m) * 255.0f, 0.0f, 255.0f)),
        static_cast<uint8_t>(std::clamp((g + m) * 255.0f, 0.0f, 255.0f)),
        static_cast<uint8_t>(std::clamp((b + m) * 255.0f, 0.0f, 255.0f)),
    };
}
}  // namespace

bool LedHalo::init() {
    rmt_tx_channel_config_t tx_cfg{};
    tx_cfg.gpio_num = static_cast<gpio_num_t>(pins::kLedDin);
    tx_cfg.clk_src = RMT_CLK_SRC_DEFAULT;
    tx_cfg.resolution_hz = 10 * 1000 * 1000;  // 10 MHz (100 ns tick)
    tx_cfg.mem_block_symbols = 64;
    tx_cfg.trans_queue_depth = 4;

    rmt_channel_handle_t chan = nullptr;
    if (rmt_new_tx_channel(&tx_cfg, &chan) != ESP_OK) {
        ESP_LOGE(kTag, "RMT TX channel init failed");
        return false;
    }
    rmt_enable(chan);
    rmt_chan_ = chan;

    rmt_bytes_encoder_config_t enc_cfg{};
    // WS2812B / SK6812-SIDE timing at 10 MHz (100ns/tick): T0H=300ns, T0L=900ns, T1H=700ns, T1L=500ns
    enc_cfg.bit0 = { .duration0 = 3, .level0 = 1, .duration1 = 9, .level1 = 0 };
    enc_cfg.bit1 = { .duration0 = 7, .level0 = 1, .duration1 = 5, .level1 = 0 };
    enc_cfg.flags.msb_first = 1;
    rmt_encoder_handle_t enc = nullptr;
    if (rmt_new_bytes_encoder(&enc_cfg, &enc) != ESP_OK) {
        return false;
    }
    rmt_enc_ = enc;
    return true;
}

void LedHalo::render(const EulerAngles& euler, float fsr_pressure, float shake, uint8_t preset_idx, bool charging) {
    // Base hue per preset (Cyan 185°, Violet 275°, Amber 28°, Emerald 145°)
    static constexpr float kPresetHue[4] = {185.0f, 275.0f, 28.0f, 145.0f};
    const float base_hue = kPresetHue[preset_idx % 4] + euler.yaw_deg * 0.25f;
    const float base_v = std::clamp(0.28f + fsr_pressure * 0.55f + shake * 0.25f, 0.15f, 0.85f);

    // Directional emphasis for D1(Left), D2(Front), D3(Right), D4(Rear)
    const float roll_n = std::clamp(euler.roll_deg / 60.0f, -1.0f, 1.0f);
    const float pitch_n = std::clamp(euler.pitch_deg / 60.0f, -1.0f, 1.0f);
    const float dir_boost[4] = {
        std::clamp(-roll_n, 0.0f, 1.0f),   // D1 Left
        std::clamp(pitch_n, 0.0f, 1.0f),   // D2 Front
        std::clamp(roll_n, 0.0f, 1.0f),    // D3 Right
        std::clamp(-pitch_n, 0.0f, 1.0f),  // D4 Rear
    };

    RgbColor px[4]{};
    for (int i = 0; i < 4; ++i) {
        const float hue = charging ? 35.0f : (base_hue - fsr_pressure * 140.0f);
        const float val = std::clamp(base_v + dir_boost[i] * 0.35f, 0.12f, 0.90f);
        px[i] = hsvToRgb(hue, 0.92f, val);
    }
    flush(px);
}

void LedHalo::flush(const RgbColor pixels[4]) {
    if (!rmt_chan_ || !rmt_enc_) return;
    uint8_t grb[12]{};
    for (int i = 0; i < 4; ++i) {
        grb[i * 3 + 0] = pixels[i].g;
        grb[i * 3 + 1] = pixels[i].r;
        grb[i * 3 + 2] = pixels[i].b;
    }
    rmt_transmit_config_t cfg{};
    cfg.loop_count = 0;
    rmt_transmit(static_cast<rmt_channel_handle_t>(rmt_chan_),
                 static_cast<rmt_encoder_handle_t>(rmt_enc_),
                 grb, sizeof(grb), &cfg);
}

}  // namespace pipo
