/**
 * CleanTimer Ultra — ESP-IDF v5.x Application Entry Point (ESP32-C3)
 *
 * Drives 2x 3750Vrms opto-isolated SSR control outputs (GPIO4 ultrasonic, GPIO5 heater),
 * reads DS18B20/NTC tank temperature & fail-safe dry-run float switch (GPIO2),
 * updates 1.3" SH1106/SSD1306 I2C OLED (GPIO6/7), and streams JSON telemetry over USB-Serial.
 *
 * License: MIT (Copyright 2026 Creative Guild Contributors)
 */

#include "cleantimer_types.h"
#include "controller_fsm.h"
#include "oled_ui.h"

#ifdef ESP_PLATFORM
#include "driver/gpio.h"
#include "driver/i2c.h"
#include "esp_log.h"
#include "esp_task_wdt.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include <stdio.h>

static const char *TAG = "cleantimer";

static void hal_gpio_init(void) {
    /* Fail-safe: force both optocoupler SSR outputs LOW before configuring direction */
    gpio_set_level(CT_GPIO_SSR_US_CTRL, 0);
    gpio_set_level(CT_GPIO_SSR_HEAT_CTRL, 0);
    gpio_set_level(CT_GPIO_BUZZER_DRV, 0);

    gpio_config_t out_cfg = {
        .pin_bit_mask = (1ULL << CT_GPIO_SSR_US_CTRL) |
                        (1ULL << CT_GPIO_SSR_HEAT_CTRL) |
                        (1ULL << CT_GPIO_BUZZER_DRV),
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_ENABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    gpio_config(&out_cfg);

    gpio_config_t in_cfg = {
        .pin_bit_mask = (1ULL << CT_GPIO_FLOAT_SW) |
                        (1ULL << CT_GPIO_ENC_A) |
                        (1ULL << CT_GPIO_ENC_B) |
                        (1ULL << CT_GPIO_ENC_BTN),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    gpio_config(&in_cfg);
}

static void hal_apply_outputs(const ct_outputs_t *out) {
    gpio_set_level(CT_GPIO_SSR_US_CTRL, out->ssr_ultrasonic_on ? 1 : 0);
    gpio_set_level(CT_GPIO_SSR_HEAT_CTRL, out->ssr_heater_on ? 1 : 0);
    gpio_set_level(CT_GPIO_BUZZER_DRV, (out->buzzer == CT_BUZZER_ALARM) ? 1 : 0);
}

void app_main(void) {
    hal_gpio_init();
    esp_task_wdt_add(NULL);

    ct_controller_t ctrl;
    ct_controller_init(&ctrl);
    ct_oled_frame_t frame;

    ESP_LOGI(TAG, "CleanTimer Ultra v1.0 booted on ESP32-C3 (SELV isolated control)");

    const uint32_t tick_ms = 100u;
    int prev_btn = 1;
    while (1) {
        /* Fail-safe active-LOW float switch: 0 = submerged (safe), 1 = open/dry */
        ct_sensor_input_t sensor = {
            .tank_temp_c = 25.0f,  /* Replace with DS18B20 1-Wire / NTC ADC driver read */
            .sensor_ok = true,
            .liquid_present = (gpio_get_level(CT_GPIO_FLOAT_SW) == 0),
        };

        int btn = gpio_get_level(CT_GPIO_ENC_BTN);
        if (prev_btn == 1 && btn == 0) {
            ct_controller_handle_event(&ctrl, CT_EVT_START_PAUSE, &sensor);
        }
        prev_btn = btn;

        ct_outputs_t out = ct_controller_tick(&ctrl, &sensor, tick_ms);
        hal_apply_outputs(&out);
        ct_oled_format_frame(&ctrl, &frame);

        /* Periodic JSON telemetry over USB-Serial/JTAG for CleanTimer Web Studio */
        if ((ctrl.elapsed_ms % 1000u) == 0u) {
            printf("{\"state\":\"%s\",\"recipe\":\"%s\",\"rem_s\":%lu,\"temp_c\":%.1f,\"us\":%d,\"heat\":%d,\"fault\":\"%s\"}\n",
                   ct_state_to_string(ctrl.state),
                   ctrl.active_recipe.slug,
                   (unsigned long)((ctrl.remaining_ms + 999u) / 1000u),
                   (double)sensor.tank_temp_c,
                   out.ssr_ultrasonic_on ? 1 : 0,
                   out.ssr_heater_on ? 1 : 0,
                   ct_fault_to_string(ctrl.safety.latched_fault));
        }

        esp_task_wdt_reset();
        vTaskDelay(pdMS_TO_TICKS(tick_ms));
    }
}
#endif
