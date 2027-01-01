#include "board.h"
#include "driver/gpio.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"

static const char *TAG = "airtally_main";

static airtally_device_cfg_t s_cfg;
static obs_ws_client_t s_obs;
static vmix_state_t s_vmix;
static tally_battery_t s_bat;
static volatile uint32_t s_selftest_until_ms = 0;

static uint32_t now_ms(void) {
    return (uint32_t)(esp_timer_get_time() / 1000LL);
}

static void button_poll_task(void *arg) {
    (void)arg;
    gpio_config_t io_cfg = {};
    io_cfg.pin_bit_mask = (1ULL << PIN_BTN_MODE);
    io_cfg.mode = GPIO_MODE_INPUT;
    io_cfg.pull_up_en = GPIO_PULLUP_ENABLE;
    gpio_config(&io_cfg);

    bool pressed = false;
    uint32_t press_start = 0;
    uint8_t tap_count = 0;
    uint32_t last_release = 0;

    while (true) {
        bool down = (gpio_get_level((gpio_num_t)PIN_BTN_MODE) == 0);
        uint32_t t = now_ms();

        if (down && !pressed) {
            pressed = true;
            press_start = t;
        } else if (!down && pressed) {
            pressed = false;
            uint32_t dur = t - press_start;
            if (dur >= 3000u) {
                ESP_LOGW(TAG, "3s hold detected: entering SoftAP Wi-Fi provisioning mode");
                airtally_net_start_softap();
                tap_count = 0;
            } else if (dur >= 40u) {
                tap_count++;
                last_release = t;
            }
        }

        if (!pressed && tap_count > 0 && (t - last_release) > 320u) {
            tally_btn_event_t ev = tally_classify_button(80u, tap_count);
            if (ev == BTN_EVENT_BRIGHTNESS_STEP) {
                s_cfg.tally.front_brightness_pct = tally_cycle_brightness(s_cfg.tally.front_brightness_pct);
                airtally_nvs_save(&s_cfg);
                ESP_LOGI(TAG, "Brightness cycled to %u%%", s_cfg.tally.front_brightness_pct);
            } else if (ev == BTN_EVENT_SELF_TEST) {
                s_selftest_until_ms = t + 3200u;
                ESP_LOGI(TAG, "Double-tap local RGB self-test triggered");
            }
            tap_count = 0;
        }
        vTaskDelay(pdMS_TO_TICKS(20));
    }
}

extern "C" void app_main(void) {
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);

    obs_ws_client_init(&s_obs);
    airtally_nvs_load(&s_cfg);
    airtally_led_init();
    airtally_battery_init();
    airtally_net_start(&s_cfg, &s_obs, &s_vmix);

    xTaskCreate(button_poll_task, "btn_poll", 3072, nullptr, 5, nullptr);

    tally_rgb_t frame[AIRTALLY_TOTAL_LEDS];
    uint32_t last_bat_ms = 0;

    while (true) {
        uint32_t t = now_ms();
        if (t - last_bat_ms >= 2000u) {
            airtally_battery_sample(&s_bat);
            last_bat_ms = t;
        }

        tally_state_t st;
        if (t < s_selftest_until_ms) {
            uint32_t phase = ((s_selftest_until_ms - t) / 800u) % 4u;
            st = (phase == 0) ? TALLY_STATE_PROGRAM
               : (phase == 1) ? TALLY_STATE_PREVIEW
               : (phase == 2) ? TALLY_STATE_RECORDING
                              : TALLY_STATE_MUTE_ALERT;
        } else if (s_cfg.protocol == 1) {
            st = tally_resolve_from_vmix(&s_cfg.tally, &s_vmix);
        } else {
            st = tally_resolve_from_obs(&s_cfg.tally, &s_obs.studio);
        }

        tally_render_leds(st, &s_cfg.tally, &s_bat, t, frame);
        airtally_led_show(frame);
        vTaskDelay(pdMS_TO_TICKS(50));
    }
}
