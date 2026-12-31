#include "display_task.h"

#include "app_state.h"
#include "clock_render.h"
#include "driver/gpio.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "led_strip_ws2812.h"
#include "matrix_map.h"
#include "ntp_service.h"
#include "pixel_anim.h"
#include "power_limiter.h"
#include "sdkconfig.h"
#include "wifi_manager.h"

static const char *TAG = "display";

#ifndef CONFIG_GUILD16_LED_GPIO
#define CONFIG_GUILD16_LED_GPIO 4
#endif
#ifndef CONFIG_GUILD16_STATUS_LED_GPIO
#define CONFIG_GUILD16_STATUS_LED_GPIO 2
#endif
#ifndef CONFIG_GUILD16_RESET_BTN_GPIO
#define CONFIG_GUILD16_RESET_BTN_GPIO 0
#endif

static led_strip_ws2812_handle_t s_strip = NULL;

static void init_aux_gpios(void)
{
    if (CONFIG_GUILD16_STATUS_LED_GPIO >= 0) {
        gpio_config_t led_cfg = {
            .pin_bit_mask = (1ULL << CONFIG_GUILD16_STATUS_LED_GPIO),
            .mode = GPIO_MODE_OUTPUT,
            .pull_up_en = GPIO_PULLUP_DISABLE,
            .pull_down_en = GPIO_PULLDOWN_DISABLE,
            .intr_type = GPIO_INTR_DISABLE,
        };
        (void)gpio_config(&led_cfg);
        (void)gpio_set_level((gpio_num_t)CONFIG_GUILD16_STATUS_LED_GPIO, 0);
    }

    if (CONFIG_GUILD16_RESET_BTN_GPIO >= 0) {
        gpio_config_t btn_cfg = {
            .pin_bit_mask = (1ULL << CONFIG_GUILD16_RESET_BTN_GPIO),
            .mode = GPIO_MODE_INPUT,
            .pull_up_en = GPIO_PULLUP_ENABLE,
            .pull_down_en = GPIO_PULLDOWN_DISABLE,
            .intr_type = GPIO_INTR_DISABLE,
        };
        (void)gpio_config(&btn_cfg);
    }
}

static void display_render_loop(void *arg)
{
    (void)arg;
    pixel_anim_state_t anim_state;
    pixel_anim_init(&anim_state, 0x16162026u);

    clock_frame_t logical_frame;
    clock_frame_t limited_frame;
    clock_rgb_t physical_leds[CLOCK_LED_COUNT];

    uint32_t btn_hold_ms = 0u;
    const TickType_t frame_period = pdMS_TO_TICKS(33); /* ~30 FPS */

    while (1) {
        uint32_t now_ms = (uint32_t)(esp_timer_get_time() / 1000LL);

        /* Poll internal BOOT/reset button (hold >= 5s clears WiFi credentials) */
        if (CONFIG_GUILD16_RESET_BTN_GPIO >= 0) {
            if (gpio_get_level((gpio_num_t)CONFIG_GUILD16_RESET_BTN_GPIO) == 0) {
                btn_hold_ms += 33u;
                if (btn_hold_ms >= 5000u) {
                    ESP_LOGW(TAG, "Reset button held 5s: clearing WiFi credentials & rebooting");
                    (void)wifi_manager_factory_reset_and_reboot();
                    btn_hold_ms = 0u;
                }
            } else {
                btn_hold_ms = 0u;
            }
        }

        clock_config_t cfg;
        runtime_status_t st;
        app_state_get_config(&cfg);
        app_state_get_status(&st);

        /* Heartbeat status LED: fast blink in AP/OTA, slow pulse when healthy */
        if (CONFIG_GUILD16_STATUS_LED_GPIO >= 0) {
            bool led_on = (st.wifi_ap_mode || st.ota_in_progress)
                              ? (((now_ms / 200u) & 1u) != 0u)
                              : (((now_ms / 1000u) & 1u) != 0u);
            (void)gpio_set_level((gpio_num_t)CONFIG_GUILD16_STATUS_LED_GPIO, led_on ? 1 : 0);
        }

        if (st.overlay != CLOCK_OVERLAY_NONE) {
            clock_render_overlay(&logical_frame, st.overlay, st.ota_progress_pct, now_ms);
        } else if (cfg.mode == CLOCK_MODE_DIGITAL) {
            clock_time_t now_time;
            ntp_service_get_time(&now_time);
            clock_render_digital(&logical_frame, &cfg, &now_time);
        } else if (cfg.mode == CLOCK_MODE_ANIMATION) {
            pixel_anim_render(&logical_frame, &anim_state, &cfg, now_ms);
        } else {
            app_state_get_pattern(&logical_frame);
        }

        /* Apply perceptual gamma + brightness + 5V/3A enclosure software current limiter */
        power_budget_result_t pwr = power_limiter_apply(
            &logical_frame, &limited_frame, cfg.brightness, cfg.max_current_ma, true);

        app_state_update_preview(&logical_frame,
                                 pwr.raw_estimated_ma,
                                 pwr.limited_estimated_ma,
                                 pwr.capped);

        /* Map logical XY to physical serpentine/progressive LED wiring and push via RMT DMA */
        matrix_remap_frame(&limited_frame, physical_leds, &cfg.layout);
        if (s_strip) {
            (void)led_strip_ws2812_refresh(s_strip, physical_leds, CLOCK_LED_COUNT);
        }

        vTaskDelay(frame_period);
    }
}

esp_err_t display_task_start(void)
{
    init_aux_gpios();

    led_strip_ws2812_config_t strip_cfg = {
        .gpio_num = CONFIG_GUILD16_LED_GPIO,
        .led_count = CLOCK_LED_COUNT,
        .use_dma = true,
    };
    esp_err_t err = led_strip_ws2812_new(&strip_cfg, &s_strip);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "WS2812B RMT init failed: %s", esp_err_to_name(err));
        return err;
    }
    (void)led_strip_ws2812_clear(s_strip);

    BaseType_t ok = xTaskCreatePinnedToCore(
        display_render_loop, "display_loop", 6144, NULL, 5, NULL, 1);
    return (ok == pdPASS) ? ESP_OK : ESP_ERR_NO_MEM;
}
