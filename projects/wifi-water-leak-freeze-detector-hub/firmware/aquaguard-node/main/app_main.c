/*
 * AquaGuard Hub — ESP32-C3 Ultra-Low-Power Water Leak & Freeze Detector Firmware
 *
 * Deep-sleep (<15 uA hardware target) with:
 * - Instant hardware comparator wake (GPIO2 active-low, <50 ms budget)
 * - Capacitive touch test/mute wake (GPIO3 active-high, wet-lockout guarded)
 * - Daily 24 h RTC timer heartbeat for offline & low-battery monitoring
 * - SHT40 I2C high-accuracy freeze detection (<3.0 C warning, 4.5 C clear)
 * - PAM8904 18 Vpp boosted 4 kHz piezo buzzer alarm
 * - HMAC-SHA256 authenticated telemetry POST to self-hosted AquaGuard Server
 *
 * License: MIT (Copyright 2026 Creative Guild Contributors)
 */

#include <stdio.h>
#include <string.h>
#include <time.h>

#include "board_pins.h"
#include "aquaguard_fsm.h"
#include "aquaguard_power.h"
#include "aquaguard_protocol.h"
#include "aquaguard_sht40.h"

#include "driver/gpio.h"
#include "driver/i2c.h"
#include "driver/ledc.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_event.h"
#include "esp_http_client.h"
#include "esp_log.h"
#include "esp_sleep.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "freertos/task.h"
#include "nvs_flash.h"

static const char *TAG = "aquaguard";

/* Retained across ESP32-C3 deep sleep in RTC slow memory */
RTC_DATA_ATTR static ag_fsm_t s_fsm;
RTC_DATA_ATTR static bool s_fsm_initialized = false;
RTC_DATA_ATTR static uint32_t s_boot_counter = 0;

static EventGroupHandle_t s_wifi_events;
#define WIFI_CONNECTED_BIT BIT0
#define WIFI_FAIL_BIT      BIT1

static ag_wake_reason_t detect_wake_reason(void) {
    esp_sleep_wakeup_cause_t cause = esp_sleep_get_wakeup_cause();
    if (cause == ESP_SLEEP_WAKEUP_TIMER) {
        return AG_WAKE_TIMER_HEARTBEAT;
    }
    if (cause == ESP_SLEEP_WAKEUP_GPIO) {
        uint64_t status = esp_sleep_get_gpio_wakeup_status();
        if (status & (1ULL << AG_PIN_LEAK_WAKE_N)) {
            return AG_WAKE_LEAK_IRQ;
        }
        if (status & (1ULL << AG_PIN_TOUCH_WAKE)) {
            return AG_WAKE_TOUCH_PAD;
        }
    }
    return AG_WAKE_COLD_BOOT;
}

static bool read_sht40(ag_sht40_reading_t *reading) {
    i2c_config_t conf = {
        .mode = I2C_MODE_MASTER,
        .sda_io_num = AG_PIN_I2C_SDA,
        .scl_io_num = AG_PIN_I2C_SCL,
        .sda_pullup_en = GPIO_PULLUP_ENABLE,
        .scl_pullup_en = GPIO_PULLUP_ENABLE,
        .master.clk_speed = 100000,
    };
    i2c_param_config(I2C_NUM_0, &conf);
    if (i2c_driver_install(I2C_NUM_0, conf.mode, 0, 0, 0) != ESP_OK) {
        return false;
    }

    uint8_t cmd = AG_SHT40_CMD_MEAS_HIGH;
    uint8_t rx[6] = {0};
    esp_err_t err = i2c_master_write_to_device(I2C_NUM_0, AG_SHT40_I2C_ADDR, &cmd, 1, pdMS_TO_TICKS(50));
    if (err == ESP_OK) {
        vTaskDelay(pdMS_TO_TICKS(10));
        err = i2c_master_read_from_device(I2C_NUM_0, AG_SHT40_I2C_ADDR, rx, sizeof(rx), pdMS_TO_TICKS(50));
    }
    i2c_driver_delete(I2C_NUM_0);
    return (err == ESP_OK) && ag_sht40_parse_frame(rx, reading);
}

static uint16_t measure_battery_mv(void) {
    gpio_set_direction(AG_PIN_VBAT_MEAS_EN, GPIO_MODE_OUTPUT);
    gpio_set_level(AG_PIN_VBAT_MEAS_EN, 0); /* Enable P-MOSFET Q2 */
    vTaskDelay(pdMS_TO_TICKS(2));

    adc_oneshot_unit_handle_t adc = NULL;
    adc_oneshot_unit_init_cfg_t init_cfg = { .unit_id = ADC_UNIT_1 };
    int raw = 0;
    if (adc_oneshot_new_unit(&init_cfg, &adc) == ESP_OK) {
        adc_oneshot_chan_cfg_t ch_cfg = {
            .atten = ADC_ATTEN_DB_12,
            .bitwidth = ADC_BITWIDTH_DEFAULT,
        };
        adc_oneshot_config_channel(adc, ADC_CHANNEL_0, &ch_cfg);
        adc_oneshot_read(adc, ADC_CHANNEL_0, &raw);
        adc_oneshot_del_unit(adc);
    }

    gpio_set_level(AG_PIN_VBAT_MEAS_EN, 1); /* Shut off divider immediately */
    /* 12-bit ADC full-scale ~3100 mV, 200k/200k divider factor = 2 */
    uint32_t mv = ((uint32_t)raw * 3100U * 2U) / 4095U;
    return (uint16_t)mv;
}

static void drive_buzzer(bool enable, uint32_t duration_ms) {
    gpio_set_direction(AG_PIN_BUZZER_EN, GPIO_MODE_OUTPUT);
    if (!enable) {
        gpio_set_level(AG_PIN_BUZZER_EN, 0);
        return;
    }
    ledc_timer_config_t timer = {
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .duty_resolution = LEDC_TIMER_10_BIT,
        .timer_num = LEDC_TIMER_0,
        .freq_hz = AG_BUZZER_FREQ_HZ,
        .clk_cfg = LEDC_AUTO_CLK,
    };
    ledc_timer_config(&timer);
    ledc_channel_config_t ch = {
        .gpio_num = AG_PIN_BUZZER_PWM,
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .channel = LEDC_CHANNEL_0,
        .timer_sel = LEDC_TIMER_0,
        .duty = 512,
        .hpoint = 0,
    };
    ledc_channel_config(&ch);
    gpio_set_level(AG_PIN_BUZZER_EN, 1);
    vTaskDelay(pdMS_TO_TICKS(duration_ms));
    ledc_stop(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, 0);
    gpio_set_level(AG_PIN_BUZZER_EN, 0);
}

static void wifi_event_handler(void *arg, esp_event_base_t base, int32_t id, void *data) {
    (void)arg;
    (void)data;
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START) {
        esp_wifi_connect();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        xEventGroupSetBits(s_wifi_events, WIFI_FAIL_BIT);
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        xEventGroupSetBits(s_wifi_events, WIFI_CONNECTED_BIT);
    }
}

static bool post_telemetry_wifi(const char *payload, ag_server_reply_t *reply_out) {
    if (strlen(CONFIG_AQUAGUARD_WIFI_SSID) == 0) {
        ESP_LOGW(TAG, "Wi-Fi SSID not provisioned; skipping upload");
        return false;
    }
    s_wifi_events = xEventGroupCreate();
    esp_netif_init();
    esp_event_loop_create_default();
    esp_netif_create_default_wifi_sta();

    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    esp_wifi_init(&cfg);
    esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, &wifi_event_handler, NULL);
    esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, &wifi_event_handler, NULL);

    wifi_config_t wcfg = {0};
    strncpy((char *)wcfg.sta.ssid, CONFIG_AQUAGUARD_WIFI_SSID, sizeof(wcfg.sta.ssid) - 1);
    strncpy((char *)wcfg.sta.password, CONFIG_AQUAGUARD_WIFI_PASSWORD, sizeof(wcfg.sta.password) - 1);
    esp_wifi_set_mode(WIFI_MODE_STA);
    esp_wifi_set_config(WIFI_IF_STA, &wcfg);
    esp_wifi_start();

    EventBits_t bits = xEventGroupWaitBits(s_wifi_events, WIFI_CONNECTED_BIT | WIFI_FAIL_BIT, pdFALSE, pdFALSE, pdMS_TO_TICKS(8000));
    bool ok = false;
    if (bits & WIFI_CONNECTED_BIT) {
        char sig_hex[65];
        ag_hmac_sha256_hex(
            (const uint8_t *)CONFIG_AQUAGUARD_DEVICE_SECRET,
            strlen(CONFIG_AQUAGUARD_DEVICE_SECRET),
            (const uint8_t *)payload,
            strlen(payload),
            sig_hex
        );

        char resp_buf[256] = {0};
        esp_http_client_config_t hcfg = {
            .url = CONFIG_AQUAGUARD_SERVER_URL,
            .method = HTTP_METHOD_POST,
            .timeout_ms = 4000,
        };
        esp_http_client_handle_t client = esp_http_client_init(&hcfg);
        esp_http_client_set_header(client, "Content-Type", "application/json");
        esp_http_client_set_header(client, "X-AquaGuard-Signature", sig_hex);
        esp_http_client_set_post_field(client, payload, (int)strlen(payload));
        if (esp_http_client_perform(client) == ESP_OK && esp_http_client_get_status_code(client) == 200) {
            int n = esp_http_client_read(client, resp_buf, sizeof(resp_buf) - 1);
            if (n > 0) {
                resp_buf[n] = '\0';
                ok = ag_protocol_parse_reply(resp_buf, reply_out);
            } else {
                ok = true;
            }
        }
        esp_http_client_cleanup(client);
    }

    esp_wifi_stop();
    esp_wifi_deinit();
    return ok;
}

static void enter_deep_sleep(uint32_t sleep_sec) {
    /* Wake on hardware comparator leak IRQ (GPIO2 low) or capacitive touch (GPIO3 high) */
    gpio_config_t irq_cfg = {
        .pin_bit_mask = (1ULL << AG_PIN_LEAK_WAKE_N) | (1ULL << AG_PIN_TOUCH_WAKE),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
    };
    gpio_config(&irq_cfg);

    esp_deep_sleep_enable_gpio_wakeup(1ULL << AG_PIN_LEAK_WAKE_N, ESP_GPIO_WAKEUP_GPIO_LOW);
    esp_deep_sleep_enable_gpio_wakeup(1ULL << AG_PIN_TOUCH_WAKE, ESP_GPIO_WAKEUP_GPIO_HIGH);
    esp_sleep_enable_timer_wakeup((uint64_t)sleep_sec * 1000000ULL);
    ESP_LOGI(TAG, "Entering deep sleep for %lu s (<15 uA hardware target)", (unsigned long)sleep_sec);
    esp_deep_sleep_start();
}

void app_main(void) {
    int64_t t0_us = esp_timer_get_time();
    nvs_flash_init();
    if (!s_fsm_initialized) {
        ag_fsm_init(&s_fsm, NULL);
        s_fsm_initialized = true;
    }
    s_boot_counter++;

    gpio_set_direction(AG_PIN_LEAK_WAKE_N, GPIO_MODE_INPUT);
    gpio_set_direction(AG_PIN_DRIP_SENSE, GPIO_MODE_INPUT);
    gpio_set_direction(AG_PIN_TOUCH_WAKE, GPIO_MODE_INPUT);

    ag_sensor_sample_t sample = {0};
    sample.wake_reason = detect_wake_reason();
    sample.floor_probe_wet = (gpio_get_level(AG_PIN_LEAK_WAKE_N) == 0);
    sample.drip_probe_wet = (gpio_get_level(AG_PIN_DRIP_SENSE) == 0);
    sample.touch_pressed = (gpio_get_level(AG_PIN_TOUCH_WAKE) == 1);
    sample.now_sec = (uint32_t)time(NULL);

    /* Measure touch hold duration for mute vs self-test */
    if (sample.touch_pressed) {
        uint32_t held = 0;
        while (gpio_get_level(AG_PIN_TOUCH_WAKE) == 1 && held < 3500U) {
            vTaskDelay(pdMS_TO_TICKS(50));
            held += 50U;
        }
        sample.touch_hold_ms = held;
    }

    ag_sht40_reading_t sht = {0};
    sample.sht40_valid = read_sht40(&sht);
    sample.temp_mc = sht.temp_mc;
    sample.humidity_mrh = sht.humidity_mrh;
    sample.battery_mv = measure_battery_mv();
    sample.rssi_dbm = -58;
    sample.wake_latency_ms = (uint32_t)((esp_timer_get_time() - t0_us) / 1000LL);

    ag_fsm_output_t out = ag_fsm_step(&s_fsm, &sample);

    if (out.buzzer_on) {
        drive_buzzer(true, out.state == AG_STATE_SELF_TEST ? 1500U : 4000U);
    }

    if (out.wifi_tx_required) {
        char json_buf[512];
        if (ag_protocol_encode_telemetry(
                json_buf, sizeof(json_buf), CONFIG_AQUAGUARD_DEVICE_ID, AG_FW_VERSION, &sample, &out, s_boot_counter
            ) > 0) {
            ag_server_reply_t reply = {0};
            if (post_telemetry_wifi(json_buf, &reply)) {
                ag_fsm_apply_server_sync(&s_fsm, sample.now_sec, reply.mute_active, reply.freeze_threshold_mc);
            }
        }
    }

    enter_deep_sleep(out.next_sleep_sec);
}
