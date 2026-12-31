#include "soil_sensor.h"
#include "board_pins.h"

#include <stddef.h>
#include <string.h>

#ifdef GROW02_HOST_TEST
#include "esp_mocks.h"
#else
#include "driver/gpio.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#endif

#ifndef GROW02_HOST_TEST
static const char *TAG = "soil_sensor";
#endif

static const int s_soil_channels[GROW02_MAX_ZONES] = {
    GROW02_ADC_CH_SOIL_1,
    GROW02_ADC_CH_SOIL_2,
    GROW02_ADC_CH_SOIL_3,
    GROW02_ADC_CH_SOIL_4
};

#ifndef GROW02_HOST_TEST
static adc_oneshot_unit_handle_t s_adc_handle = NULL;
static adc_cali_handle_t s_cali_handle = NULL;
static bool s_cali_ready = false;
#endif

uint16_t soil_sensor_trimmed_mean(const uint16_t *samples, size_t count) {
    if (!samples || count == 0) return 0;
    uint16_t buf[32];
    if (count > 32) count = 32;
    memcpy(buf, samples, count * sizeof(uint16_t));

    /* Insertion sort (tiny array <= 32) */
    for (size_t i = 1; i < count; i++) {
        uint16_t key = buf[i];
        size_t j = i;
        while (j > 0 && buf[j - 1] > key) {
            buf[j] = buf[j - 1];
            j--;
        }
        buf[j] = key;
    }

    size_t trim = (count >= 6) ? (count / 8 + 1) : 0;
    if (trim * 2 >= count) trim = 0;

    uint32_t sum = 0;
    size_t n = 0;
    for (size_t i = trim; i < count - trim; i++) {
        sum += buf[i];
        n++;
    }
    return (n > 0) ? (uint16_t)(sum / n) : buf[count / 2];
}

uint8_t soil_sensor_mv_to_pct(uint16_t mv, uint16_t dry_mv, uint16_t wet_mv, bool *fault) {
    /* Capacitive sensors output ~0.8V..2.8V; <200mV (short/unpowered) or >3200mV (open) = fault */
    if (mv < 200 || mv > 3200 || dry_mv <= wet_mv) {
        if (fault) *fault = true;
        return 0;
    }
    if (fault) *fault = false;

    if (mv >= dry_mv) return 0;
    if (mv <= wet_mv) return 100;

    uint32_t num = (uint32_t)(dry_mv - mv) * 100u;
    uint32_t den = (uint32_t)(dry_mv - wet_mv);
    uint32_t pct = (num + den / 2u) / den;
    if (pct > 100u) pct = 100u;
    return (uint8_t)pct;
}

uint8_t soil_sensor_vbat_to_pct(uint16_t vbat_mv) {
    /* 12V 4S LiFePO4 nominal curve: 11.2V = 0%, 13.4V = 100% */
    if (vbat_mv <= 11200) return 0;
    if (vbat_mv >= 13400) return 100;
    return (uint8_t)(((uint32_t)(vbat_mv - 11200u) * 100u) / (13400u - 11200u));
}

bool soil_sensor_init(void) {
#ifdef GROW02_HOST_TEST
    mock_gpio_set_level(GROW02_PIN_SENSOR_PWR_EN, 0);
    return true;
#else
    gpio_hold_dis((gpio_num_t)GROW02_PIN_SENSOR_PWR_EN);
    gpio_config_t pwr_io = {
        .pin_bit_mask = (1ULL << GROW02_PIN_SENSOR_PWR_EN),
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_ENABLE,
        .intr_type = GPIO_INTR_DISABLE
    };
    if (gpio_config(&pwr_io) != ESP_OK) return false;
    gpio_set_level((gpio_num_t)GROW02_PIN_SENSOR_PWR_EN, 0);

    gpio_config_t rain_io = {
        .pin_bit_mask = (1ULL << GROW02_PIN_RAIN_SENSE),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE
    };
    gpio_config(&rain_io);

    adc_oneshot_unit_init_cfg_t unit_cfg = {
        .unit_id = ADC_UNIT_1,
        .ulp_mode = ADC_ULP_MODE_DISABLE
    };
    if (adc_oneshot_new_unit(&unit_cfg, &s_adc_handle) != ESP_OK) {
        ESP_LOGE(TAG, "adc_oneshot_new_unit failed");
        return false;
    }

    adc_oneshot_chan_cfg_t ch_cfg = {
        .bitwidth = ADC_BITWIDTH_DEFAULT,
        .atten = ADC_ATTEN_DB_12
    };
    for (int i = 0; i < GROW02_MAX_ZONES; i++) {
        adc_oneshot_config_channel(s_adc_handle, (adc_channel_t)s_soil_channels[i], &ch_cfg);
    }
    adc_oneshot_config_channel(s_adc_handle, (adc_channel_t)GROW02_ADC_CH_VBAT, &ch_cfg);

#if ADC_CALI_SCHEME_CURVE_FITTING_SUPPORTED
    adc_cali_curve_fitting_config_t cal_cfg = {
        .unit_id = ADC_UNIT_1,
        .atten = ADC_ATTEN_DB_12,
        .bitwidth = ADC_BITWIDTH_DEFAULT
    };
    s_cali_ready = (adc_cali_create_scheme_curve_fitting(&cal_cfg, &s_cali_handle) == ESP_OK);
#elif ADC_CALI_SCHEME_LINE_FITTING_SUPPORTED
    adc_cali_line_fitting_config_t cal_cfg = {
        .unit_id = ADC_UNIT_1,
        .atten = ADC_ATTEN_DB_12,
        .bitwidth = ADC_BITWIDTH_DEFAULT
    };
    s_cali_ready = (adc_cali_create_scheme_line_fitting(&cal_cfg, &s_cali_handle) == ESP_OK);
#else
    s_cali_ready = false;
#endif
    return true;
#endif
}

void soil_sensor_set_power(bool on) {
#ifdef GROW02_HOST_TEST
    mock_gpio_set_level(GROW02_PIN_SENSOR_PWR_EN, on ? 1 : 0);
#else
    gpio_set_level((gpio_num_t)GROW02_PIN_SENSOR_PWR_EN, on ? 1 : 0);
#endif
}

static uint16_t read_channel_mv(int channel) {
    uint16_t samples[GROW02_ADC_SAMPLES_PER_CH];
    for (int i = 0; i < GROW02_ADC_SAMPLES_PER_CH; i++) {
#ifdef GROW02_HOST_TEST
        samples[i] = mock_adc_read_mv(channel);
#else
        int raw = 0;
        int mv = 0;
        if (s_adc_handle && adc_oneshot_read(s_adc_handle, (adc_channel_t)channel, &raw) == ESP_OK) {
            if (s_cali_ready && adc_cali_raw_to_voltage(s_cali_handle, raw, &mv) == ESP_OK) {
                samples[i] = (uint16_t)(mv > 0 ? mv : 0);
            } else {
                samples[i] = (uint16_t)((raw * 3300) / 4095);
            }
        } else {
            samples[i] = 0;
        }
#endif
    }
    return soil_sensor_trimmed_mean(samples, GROW02_ADC_SAMPLES_PER_CH);
}

bool soil_sensor_read_all(const garden_config_t *cfg, soil_reading_t out[GROW02_MAX_ZONES],
                          uint16_t *vbat_mv, uint8_t *vbat_pct, bool *rain_detected) {
    if (!cfg || !out) return false;

    /* Power-gate capacitive sensors only during measurement to prevent corrosion & save 20mA */
    soil_sensor_set_power(true);
#ifndef GROW02_HOST_TEST
    vTaskDelay(pdMS_TO_TICKS(GROW02_SENSOR_SETTLE_MS));
#endif

    for (int i = 0; i < GROW02_MAX_ZONES; i++) {
        uint16_t mv = read_channel_mv(s_soil_channels[i]);
        bool fault = false;
        uint8_t pct = soil_sensor_mv_to_pct(mv, cfg->zones[i].dry_mv, cfg->zones[i].wet_mv, &fault);
        out[i].raw_mv = mv;
        out[i].moisture_pct = pct;
        out[i].fault = fault;
    }

    uint16_t vbat_adc_mv = read_channel_mv(GROW02_ADC_CH_VBAT);
    uint16_t pack_mv = (uint16_t)((float)vbat_adc_mv * GROW02_VBAT_DIVIDER_RATIO + 0.5f);

    if (vbat_mv) *vbat_mv = pack_mv;
    if (vbat_pct) *vbat_pct = soil_sensor_vbat_to_pct(pack_mv);

#ifdef GROW02_HOST_TEST
    if (rain_detected) *rain_detected = (mock_gpio_get_level(GROW02_PIN_RAIN_SENSE) == 0);
#else
    if (rain_detected) *rain_detected = (gpio_get_level((gpio_num_t)GROW02_PIN_RAIN_SENSE) == 0);
#endif

    soil_sensor_set_power(false);
    return true;
}

void soil_sensor_deinit_for_sleep(void) {
    soil_sensor_set_power(false);
#ifndef GROW02_HOST_TEST
    gpio_hold_en((gpio_num_t)GROW02_PIN_SENSOR_PWR_EN);
#endif
}
