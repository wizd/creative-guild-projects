#include "board_pins.h"
#include "mailguard_protocol.h"
#include "mailguard_sensor_fsm.h"
#include "transport.h"
#include "vl53l0x_min.h"

#include "driver/gpio.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "esp_sleep.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"

static const char *TAG = "mg_outdoor";

/* Persists across ESP32-C3 deep sleep (<25uA quiescent budget) */
RTC_DATA_ATTR static mg_sensor_rtc_state_t s_rtc_state;
RTC_DATA_ATTR static uint32_t s_rtc_magic;
#define MG_RTC_MAGIC 0x4D473634u

static uint16_t measure_battery_mv(void) {
    /* Turn on Q2 P-MOSFET for 200k/200k divider only during 2ms sample window */
    gpio_set_level(MG_PIN_BAT_MEAS_EN_N, 0);
    vTaskDelay(pdMS_TO_TICKS(2));

    adc_oneshot_unit_handle_t adc = NULL;
    adc_oneshot_unit_init_cfg_t unit_cfg = {.unit_id = ADC_UNIT_1};
    uint16_t mv = 3000u;
    if (adc_oneshot_new_unit(&unit_cfg, &adc) == ESP_OK) {
        adc_oneshot_chan_cfg_t ch_cfg = {
            .atten = ADC_ATTEN_DB_12,
            .bitwidth = ADC_BITWIDTH_DEFAULT,
        };
        adc_oneshot_config_channel(adc, ADC_CHANNEL_0, &ch_cfg);
        int raw = 0;
        if (adc_oneshot_read(adc, ADC_CHANNEL_0, &raw) == ESP_OK) {
            /* 12-bit 0..4095 scaled to ~3100mV full-scale x2 divider */
            mv = (uint16_t)(((uint32_t)raw * 3100u * 2u) / 4095u);
        }
        adc_oneshot_del_unit(adc);
    }

    gpio_set_level(MG_PIN_BAT_MEAS_EN_N, 1);
    return mv;
}

static void configure_gpios(void) {
    gpio_config_t out_cfg = {
        .pin_bit_mask = (1ULL << MG_PIN_BAT_MEAS_EN_N) |
                        (1ULL << MG_PIN_SENS_PWR_EN_N) |
                        (1ULL << MG_PIN_VL53_XSHUT) |
                        (1ULL << MG_PIN_STATUS_LED),
        .mode = GPIO_MODE_OUTPUT,
    };
    gpio_config(&out_cfg);
    gpio_set_level(MG_PIN_BAT_MEAS_EN_N, 1);
    gpio_set_level(MG_PIN_SENS_PWR_EN_N, 1);
    gpio_set_level(MG_PIN_VL53_XSHUT, 0);
    gpio_set_level(MG_PIN_STATUS_LED, 1);

    gpio_config_t in_cfg = {
        .pin_bit_mask = (1ULL << MG_PIN_REED_WAKE),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE, /* External 1M pull-up R1 minimizes sleep leakage */
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
    };
    gpio_config(&in_cfg);
}

void app_main(void) {
    nvs_flash_init();
    configure_gpios();

    if (s_rtc_magic != MG_RTC_MAGIC) {
        mg_sensor_rtc_init(&s_rtc_state, (uint16_t)CONFIG_MAILGUARD_EMPTY_DISTANCE_MM);
        s_rtc_magic = MG_RTC_MAGIC;
    }

    esp_sleep_wakeup_cause_t cause = esp_sleep_get_wakeup_cause();
    mg_wake_reason_t wake_reason = MG_WAKE_COLD_BOOT;
    if (cause == ESP_SLEEP_WAKEUP_GPIO) {
        wake_reason = MG_WAKE_REED_EXT;
        /* Brief settle so parcel lands cleanly after mailbox flap opens/closes */
        vTaskDelay(pdMS_TO_TICKS(150));
    } else if (cause == ESP_SLEEP_WAKEUP_TIMER) {
        wake_reason = MG_WAKE_TIMER_HEARTBEAT;
    }

    bool reed_open = (gpio_get_level(MG_PIN_REED_WAKE) != 0);
    uint16_t bat_mv = measure_battery_mv();
    uint16_t samples[5] = {0};
    bool tof_ok = mg_vl53l0x_power_and_sample(samples, 5);

    mg_sensor_config_t cfg = mg_sensor_default_config();
    cfg.empty_distance_mm = (uint16_t)CONFIG_MAILGUARD_EMPTY_DISTANCE_MM;
    cfg.delivery_delta_mm = (uint16_t)CONFIG_MAILGUARD_DELIVERY_DELTA_MM;
    cfg.heartbeat_interval_s = (uint32_t)CONFIG_MAILGUARD_HEARTBEAT_SEC;

    uint32_t dev_hash = mg_fnv1a_32(CONFIG_MAILGUARD_DEVICE_ID);
    mg_sensor_decision_t dec = mg_sensor_evaluate(
        &cfg,
        &s_rtc_state,
        wake_reason,
        reed_open,
        tof_ok ? samples : NULL,
        tof_ok ? 5u : 0u,
        bat_mv,
        -58,
        dev_hash
    );

    ESP_LOGI(
        TAG,
        "wake=%d evt=%s dist=%umm base=%umm bat=%umV(%u%%) tx=%d",
        (int)wake_reason,
        mg_event_type_str(dec.event_type),
        (unsigned)dec.filtered_distance_mm,
        (unsigned)s_rtc_state.baseline_mm,
        (unsigned)bat_mv,
        (unsigned)dec.battery_pct,
        (int)dec.should_transmit
    );

    if (dec.should_transmit) {
        mg_transport_send(CONFIG_MAILGUARD_DEVICE_ID, &dec.telemetry);
    }

    /* Arm edge-opposite GPIO wakeup on reed switch + periodic heartbeat timer */
    esp_deepsleep_gpio_wake_up_mode_t wake_level = reed_open
        ? ESP_GPIO_WAKEUP_GPIO_LOW
        : ESP_GPIO_WAKEUP_GPIO_HIGH;
    esp_deep_sleep_enable_gpio_wakeup(1ULL << MG_PIN_REED_WAKE, wake_level);
    esp_sleep_enable_timer_wakeup((uint64_t)dec.next_sleep_s * 1000000ULL);
    esp_deep_sleep_start();
}
