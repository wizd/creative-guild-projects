#include "board_pins.h"
#include "inmp441_mic.hpp"
#include "rmt_led_driver.hpp"
#include "sync_transport.hpp"

#include "biassync/color_pipeline.hpp"
#include "biassync/effects.hpp"
#include "driver/gpio.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"

#include <array>

namespace {
constexpr const char* kTag = "biassync_main";
constexpr uint16_t kDefaultTotalLeds = 120;  // 60 CH_A + 60 CH_B (supports up to 300 total)
constexpr uint16_t kDefaultChALeds = 60;
constexpr uint32_t kTargetFramePeriodMs = 16;  // ~60 fps
}  // namespace

extern "C" void app_main(void) {
    ESP_ERROR_CHECK(nvs_flash_init());
    ESP_LOGI(kTag, "BiasSync TV Firmware v1.0.0 starting on ESP32-S3 (MIT License)");

    // Configure status LED & BOOT/mode button
    gpio_config_t led_cfg{};
    led_cfg.pin_bit_mask = (1ULL << BIASSYNC_PIN_STATUS_LED);
    led_cfg.mode = GPIO_MODE_OUTPUT;
    gpio_config(&led_cfg);

    gpio_config_t btn_cfg{};
    btn_cfg.pin_bit_mask = (1ULL << BIASSYNC_PIN_BTN_BOOT);
    btn_cfg.mode = GPIO_MODE_INPUT;
    btn_cfg.pull_up_en = GPIO_PULLUP_ENABLE;
    gpio_config(&btn_cfg);

    biassync::RmtLedDriver rmt_driver;
    ESP_ERROR_CHECK(rmt_driver.init(
        BIASSYNC_PIN_LED_CH_A, BIASSYNC_PIN_LED_CH_B, BIASSYNC_PIN_LED_OE_N));

    biassync::Inmp441Mic mic;
    mic.init(BIASSYNC_PIN_I2S_SCK, BIASSYNC_PIN_I2S_WS, BIASSYNC_PIN_I2S_SD);

    biassync::SyncTransport transport;
    transport.init_usb_serial();
    // Note: call transport.init_udp_sockets() once Wi-Fi station/AP IP is obtained

    biassync::ColorPipeline pipeline(2.2f);
    pipeline.set_strip_type(biassync::StripType::SK6812_GRBW);
    pipeline.set_brightness(200);

    biassync::EffectParams effect{};
    effect.mode = biassync::BuiltinMode::Bias6500K;

    std::array<biassync::Rgb, biassync::kMaxTotalLeds> frame_pixels{};
    std::array<uint8_t, biassync::kMaxChannelLeds * 4> wire_a{};
    std::array<uint8_t, biassync::kMaxChannelLeds * 4> wire_b{};

    bool prev_btn = true;
    biassync::SyncSource source = biassync::SyncSource::Standalone;
    uint32_t frame_counter = 0;

    while (true) {
        const uint32_t now_ms = static_cast<uint32_t>(esp_timer_get_time() / 1000ULL);

        // Edge-detect BOOT button to cycle across all 12 built-in PC-free modes
        const bool btn = gpio_get_level(static_cast<gpio_num_t>(BIASSYNC_PIN_BTN_BOOT)) != 0;
        if (prev_btn && !btn) {
            const uint8_t next = (static_cast<uint8_t>(effect.mode) + 1U) %
                                 static_cast<uint8_t>(biassync::BuiltinMode::Count);
            effect.mode = static_cast<biassync::BuiltinMode>(next);
            ESP_LOGI(kTag, "Switched standalone mode -> %s", biassync::EffectEngine::mode_name(effect.mode));
        }
        prev_btn = btn;

        transport.poll(now_ms, frame_pixels.data(), kDefaultTotalLeds, source);

        if (source == biassync::SyncSource::Standalone) {
            biassync::AudioBands audio{};
            if (static_cast<uint8_t>(effect.mode) >= static_cast<uint8_t>(biassync::BuiltinMode::MusicSpectrum)) {
                audio = mic.sample_once();
            }
            biassync::EffectEngine::render(effect, now_ms, audio, frame_pixels.data(), kDefaultTotalLeds);
        }

        const auto tel = pipeline.process_frame(
            frame_pixels.data(),
            kDefaultTotalLeds,
            kDefaultChALeds,
            wire_a.data(),
            wire_a.size(),
            wire_b.data(),
            wire_b.size());

        const size_t bpp = (pipeline.strip_type() == biassync::StripType::SK6812_GRBW) ? 4 : 3;
        rmt_driver.transmit(
            wire_a.data(), kDefaultChALeds * bpp,
            wire_b.data(), (kDefaultTotalLeds - kDefaultChALeds) * bpp);

        if ((++frame_counter % 60U) == 0U) {
            gpio_set_level(static_cast<gpio_num_t>(BIASSYNC_PIN_STATUS_LED), (frame_counter / 60U) & 1U);
            ESP_LOGD(kTag, "src=%u chA=%lumA chB=%lumA total=%lumA limited=%d",
                     static_cast<unsigned>(source),
                     static_cast<unsigned long>(tel.estimated_ch_a_ma),
                     static_cast<unsigned long>(tel.estimated_ch_b_ma),
                     static_cast<unsigned long>(tel.estimated_total_ma),
                     tel.current_limited ? 1 : 0);
        }

        vTaskDelay(pdMS_TO_TICKS(kTargetFramePeriodMs));
    }
}
