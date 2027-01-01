#include "http_rest_api.hpp"
#include "ir_hub_core.hpp"
#include "ir_rmt_driver.hpp"
#include "mqtt_ha_discovery.hpp"
#include "sht40_driver.hpp"

#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"

namespace {
constexpr const char* TAG = "irhub_main";
}  // namespace

extern "C" void app_main(void) {
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ESP_ERROR_CHECK(nvs_flash_init());
    }

    static irhub::IrRmtDriver rmt;
    static irhub::Sht40Driver sht40;
    static irhub::MacroScheduler scheduler;
    static irhub::ClimateRule default_rule{
        true,
        27.5f,
        24.0f,
        300000,
        {irhub::IrProtocol::NEC, 0x20, 0xA1, 0, 32, false, 38000, {}},
        {irhub::IrProtocol::NEC, 0x20, 0xA0, 0, 32, false, 38000, {}},
    };
    static irhub::ClimateAutomationEngine climate(default_rule);
    static irhub::MqttHaClient mqtt;
    static irhub::HubRuntimeState state{&rmt, &scheduler, &climate, 24.5f, 50.0f};

    ESP_ERROR_CHECK(rmt.init());
    ESP_ERROR_CHECK(sht40.init());

    // Register built-in "Movie Night / 观影模式" scene macro
    irhub::SceneMacro movie_night;
    movie_night.id = "movie_night";
    movie_night.name = "观影模式 Movie Night";
    movie_night.steps = {
        {"TV Power ON", {irhub::IrProtocol::NEC, 0x04, 0x08, 0, 32, false, 38000, {}}, 1500},
        {"TV HDMI 2", {irhub::IrProtocol::NEC, 0x04, 0x5A, 0, 32, false, 38000, {}}, 300},
        {"Ambient Light OFF", {irhub::IrProtocol::NEC, 0x00, 0x40, 0, 32, false, 38000, {}}, 0},
    };
    scheduler.register_macro(movie_night);

    // Note: Wi-Fi credentials & MQTT broker URI are provisioned at runtime via BLE/Captive Portal NVS
    // (never hardcoded in firmware source per zero-trust security policy).
    ESP_ERROR_CHECK(irhub::start_rest_api_server(&state));
    ESP_LOGI(TAG, "IR-Blaster Hub 360 booted. Ready for Wi-Fi / HA MQTT / Local REST control.");

    uint64_t last_sensor_ms = 0;
    while (true) {
        uint64_t now_ms = static_cast<uint64_t>(esp_timer_get_time() / 1000ULL);
        scheduler.tick(now_ms, [&](const irhub::IrFrame& frame, const std::string& label) {
            ESP_LOGI(TAG, "Macro step TX: %s", label.c_str());
            rmt.transmit(frame);
        });

        if (now_ms - last_sensor_ms >= 10000ULL) {
            last_sensor_ms = now_ms;
            auto reading = sht40.read_high_precision();
            if (reading.crc_ok) {
                state.last_temp_c = reading.temperature_c;
                state.last_rh = reading.humidity_rh;
                mqtt.publish_sensors(reading.temperature_c, reading.humidity_rh);

                irhub::IrFrame auto_tx;
                auto action = climate.evaluate(reading.temperature_c, now_ms, &auto_tx);
                if (action != irhub::ClimateAction::NONE) {
                    ESP_LOGI(TAG, "SHT40 climate linkage triggered (%.2f C)", reading.temperature_c);
                    rmt.transmit(auto_tx);
                }
            }
        }
        vTaskDelay(pdMS_TO_TICKS(50));
    }
}
