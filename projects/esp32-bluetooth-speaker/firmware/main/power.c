// SPDX-License-Identifier: MIT
#include "power.h"

#include "board_pins.h"
#include "driver/rtc_io.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_check.h"
#include "esp_log.h"
#include "esp_sleep.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#define SAMPLES 16
#define DIVIDER 2 // R8 = R9

static const char *TAG = "power";
static adc_oneshot_unit_handle_t s_adc;
static adc_cali_handle_t s_cali;
static adc_channel_t s_channel;
static battery_t s_battery;

void power_init(void)
{
    // External dividers and pull-ups drive these input-only pins
    const gpio_config_t io = {
        .pin_bit_mask = BIT64(PIN_VBUS_SENSE) | BIT64(PIN_CHRG_SENSE),
        .mode = GPIO_MODE_INPUT,
    };
    ESP_ERROR_CHECK(gpio_config(&io));

    adc_unit_t unit;
    ESP_ERROR_CHECK(adc_oneshot_io_to_channel(PIN_VBAT_SENSE, &unit, &s_channel));
    const adc_oneshot_unit_init_cfg_t unit_cfg = {.unit_id = unit};
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&unit_cfg, &s_adc));
    const adc_oneshot_chan_cfg_t chan_cfg = {.atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_12};
    ESP_ERROR_CHECK(adc_oneshot_config_channel(s_adc, s_channel, &chan_cfg));
    const adc_cali_line_fitting_config_t cali_cfg = {
        .unit_id = unit,
        .atten = ADC_ATTEN_DB_12,
        .bitwidth = ADC_BITWIDTH_12,
        .default_vref = 1100,
    };
    ESP_ERROR_CHECK(adc_cali_create_scheme_line_fitting(&cali_cfg, &s_cali));
    battery_init(&s_battery);
}

static uint32_t read_cell_mv(void)
{
    int sum = 0;
    int good = 0;
    for (int i = 0; i < SAMPLES; i++) {
        int mv;
        if (adc_oneshot_get_calibrated_result(s_adc, s_cali, s_channel, &mv) == ESP_OK) {
            sum += mv;
            good++;
        }
    }
    return good ? (uint32_t)(sum * DIVIDER / good) : 0;
}

power_status_t power_poll(uint32_t now_ms)
{
    power_status_t st = {.mv = read_cell_mv()};
    bool vbus = gpio_get_level(PIN_VBUS_SENSE);
    // The red LED driver pulls the same node low, but it only runs on battery
    bool charging = vbus && gpio_get_level(PIN_CHRG_SENSE) == 0;
    st.present = st.mv >= BATT_PRESENT_MV;
    if (!st.present) {
        // Running without a cell (bench supply on VSYS): never raise an alarm
        battery_init(&s_battery);
        st.state = vbus ? BATT_FULL : BATT_NORMAL;
        return st;
    }
    st.state = battery_update(&s_battery, st.mv, vbus, charging, now_ms);
    st.percent = s_battery.percent;
    return st;
}

void power_deep_sleep(void)
{
    ESP_LOGI(TAG, "entering deep sleep, PLAY wakes the speaker");
    while (gpio_get_level(PIN_BTN_PLAY) == 0) {
        vTaskDelay(pdMS_TO_TICKS(20)); // a held key would wake us immediately
    }
    ESP_ERROR_CHECK(esp_sleep_pd_config(ESP_PD_DOMAIN_RTC_PERIPH, ESP_PD_OPTION_ON));
    ESP_ERROR_CHECK(rtc_gpio_pullup_en(PIN_BTN_PLAY));
    ESP_ERROR_CHECK(rtc_gpio_pulldown_dis(PIN_BTN_PLAY));
    ESP_ERROR_CHECK(esp_sleep_enable_ext0_wakeup(PIN_BTN_PLAY, 0));
    esp_deep_sleep_start();
}
