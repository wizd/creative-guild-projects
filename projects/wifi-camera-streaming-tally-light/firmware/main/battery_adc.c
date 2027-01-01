#include "board.h"
#include "driver/gpio.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_log.h"

static const char *TAG = "airtally_bat";
static adc_oneshot_unit_handle_t s_adc = NULL;
static adc_cali_handle_t s_cali = NULL;

void airtally_battery_init(void) {
    adc_oneshot_unit_init_cfg_t unit_cfg = { .unit_id = ADC_UNIT_1 };
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&unit_cfg, &s_adc));

    adc_oneshot_chan_cfg_t ch_cfg = {
        .atten = ADC_ATTEN_DB_12,
        .bitwidth = ADC_BITWIDTH_DEFAULT,
    };
    ESP_ERROR_CHECK(adc_oneshot_config_channel(s_adc, ADC_CHANNEL_0, &ch_cfg));

    adc_cali_curve_fitting_config_t cal_cfg = {
        .unit_id = ADC_UNIT_1,
        .atten = ADC_ATTEN_DB_12,
        .bitwidth = ADC_BITWIDTH_DEFAULT,
    };
    if (adc_cali_create_scheme_curve_fitting(&cal_cfg, &s_cali) != ESP_OK) {
        s_cali = NULL;
    }

    gpio_config_t io = {
        .pin_bit_mask = (1ULL << PIN_CHG_STAT) | (1ULL << PIN_STDBY_STAT),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
    };
    gpio_config(&io);
    ESP_LOGI(TAG, "Battery ADC1_CH0 + TP4056 CHRG/STDBY monitor ready");
}

void airtally_battery_sample(tally_battery_t *out_bat) {
    if (!s_adc || !out_bat) return;
    int sum = 0;
    for (int i = 0; i < 8; ++i) {
        int raw = 0;
        adc_oneshot_read(s_adc, ADC_CHANNEL_0, &raw);
        sum += raw;
    }
    int avg_raw = sum / 8;
    int mv = 0;
    if (s_cali) {
        adc_cali_raw_to_voltage(s_cali, avg_raw, &mv);
    } else {
        mv = (avg_raw * 2500) / 4095;
    }
    bool charging = (gpio_get_level((gpio_num_t)PIN_CHG_STAT) == 0);
    tally_battery_from_adc_mv((uint16_t)(mv > 0 ? mv : 0), charging, out_bat);
}
