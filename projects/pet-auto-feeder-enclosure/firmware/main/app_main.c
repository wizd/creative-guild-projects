#include <stdio.h>
#include <string.h>
#include "button_led.h"
#include "esp_log.h"
#include "feed_engine.h"
#include "feed_log.h"
#include "feeder_types.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "ir_sensor.h"
#include "nvs_store.h"
#include "scheduler.h"
#include "sdkconfig.h"
#include "servo_gate.h"
#include "web_server.h"
#include "wifi_ntp.h"

static const char *TAG = "app_main";

#define CTRL_TICK_MS      20U
#define IR_POLL_DIVIDER   25U  /* 25 * 20ms = 500ms */
#define SCHED_DIVIDER     50U  /* 50 * 20ms = 1000ms */

static void on_schedule_triggered(uint8_t schedule_id, uint8_t portions)
{
    (void)feed_engine_dispense(portions, FEED_SRC_SCHEDULE, schedule_id, NULL);
}

static void feeder_control_task(void *arg)
{
    (void)arg;
    uint32_t tick_count = 0;

    for (;;) {
        uint32_t now_ms = tick_count * CTRL_TICK_MS;

        /* 1. Poll physical manual-feed / WiFi-reset button every 20 ms */
        button_event_t evt = button_led_poll(CTRL_TICK_MS);
        if (evt == BTN_EVENT_SHORT_PRESS) {
            feeder_settings_t cfg;
            feed_engine_get_settings(&cfg);
            ESP_LOGI(TAG, "Physical button pressed -> dispensing %u portion(s)", cfg.default_portions);
            (void)feed_engine_dispense(cfg.default_portions, FEED_SRC_BUTTON, 0, NULL);
        } else if (evt == BTN_EVENT_LONG_PRESS_WIFI_RESET) {
            ESP_LOGW(TAG, "Physical button 5s hold -> launching WiFi AP provisioning");
            button_led_beep(true, 200);
            (void)wifi_ntp_reset_credentials();
        }

        /* 2. Poll IR low-food sensor every 500 ms */
        if ((tick_count % IR_POLL_DIVIDER) == 0U) {
            ir_sensor_poll();
        }

        /* 3. Tick daily feed scheduler every 1000 ms when NTP time is valid */
        if ((tick_count % SCHED_DIVIDER) == 0U) {
            struct tm lt;
            if (wifi_ntp_get_local_time(&lt, NULL)) {
                (void)scheduler_tick(&lt);
            }
        }

        /* 4. Refresh Status & Low-Food Alert LEDs */
        net_status_t net;
        servo_status_t servo;
        wifi_ntp_get_status(&net);
        servo_gate_get_status(&servo);
        button_led_update_indicators(net.state, servo.busy, ir_sensor_is_low_food(), now_ms);

        tick_count++;
        vTaskDelay(pdMS_TO_TICKS(CTRL_TICK_MS));
    }
}

void app_main(void)
{
    ESP_LOGI(TAG, "=== %s v%s booting ===", FEEDER_MODEL_NAME, FEEDER_FW_VERSION);

    ESP_ERROR_CHECK(nvs_store_init());

    feeder_settings_t cfg;
    ESP_ERROR_CHECK(nvs_store_load_settings(&cfg));

    ESP_ERROR_CHECK(button_led_init(CONFIG_FEEDER_BUTTON_GPIO,
                                    CONFIG_FEEDER_LED_STATUS_GPIO,
                                    CONFIG_FEEDER_LED_ALERT_GPIO,
                                    CONFIG_FEEDER_BUZZER_GPIO));
    ESP_ERROR_CHECK(servo_gate_init(CONFIG_FEEDER_SERVO_GPIO, &cfg));
    ESP_ERROR_CHECK(ir_sensor_init(CONFIG_FEEDER_IR_DO_GPIO, CONFIG_FEEDER_IR_AO_GPIO, &cfg));
    ESP_ERROR_CHECK(feed_log_init());
    ESP_ERROR_CHECK(feed_engine_init(&cfg));
    ESP_ERROR_CHECK(scheduler_init(on_schedule_triggered));
    ESP_ERROR_CHECK(wifi_ntp_init(cfg.timezone));
    ESP_ERROR_CHECK(web_server_start());

    xTaskCreate(feeder_control_task, "feeder_ctrl", 4096, NULL, 5, NULL);
    ESP_LOGI(TAG, "GuildFeeder #26 online and ready.");
}
