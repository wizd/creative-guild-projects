#include "ir_sensor.h"

#include <string.h>
#include "driver/gpio.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"

static const char *TAG = "ir_sensor";

static int                      s_do_gpio = -1;
static adc_channel_t            s_adc_ch = ADC_CHANNEL_6; /* GPIO34 = ADC1_CH6 */
static adc_oneshot_unit_handle_t s_adc_handle = NULL;
static feeder_settings_t        s_cfg;
static ir_status_t              s_state;

static adc_channel_t gpio_to_adc1_channel(int gpio)
{
    switch (gpio) {
    case 36: return ADC_CHANNEL_0;
    case 37: return ADC_CHANNEL_1;
    case 38: return ADC_CHANNEL_2;
    case 39: return ADC_CHANNEL_3;
    case 32: return ADC_CHANNEL_4;
    case 33: return ADC_CHANNEL_5;
    case 34: return ADC_CHANNEL_6;
    case 35: return ADC_CHANNEL_7;
    default: return ADC_CHANNEL_6;
    }
}

void ir_sensor_eval_sample(ir_status_t *state,
                           const feeder_settings_t *cfg,
                           bool raw_digital,
                           uint16_t adc_mv)
{
    if (!state || !cfg) {
        return;
    }

    state->raw_digital = raw_digital;
    state->adc_mv = adc_mv;
    state->mode = cfg->ir_mode;

    bool candidate_low = false;
    if (cfg->ir_mode == IR_MODE_DIGITAL) {
        candidate_low = cfg->ir_low_active_high ? raw_digital : !raw_digital;
    } else {
        /* Analog mode with hysteresis band to avoid kibble-vibration chatter.
         * When ir_low_active_high == true: higher mV = less reflection = low food. */
        uint16_t half_hyst = cfg->ir_adc_hysteresis_mv / 2U;
        uint16_t hi = (uint16_t)(cfg->ir_adc_threshold_mv + half_hyst);
        uint16_t lo = (cfg->ir_adc_threshold_mv > half_hyst)
                          ? (uint16_t)(cfg->ir_adc_threshold_mv - half_hyst)
                          : 0U;

        if (cfg->ir_low_active_high) {
            if (!state->low_food) {
                candidate_low = (adc_mv >= hi);
            } else {
                candidate_low = (adc_mv > lo);
            }
        } else {
            if (!state->low_food) {
                candidate_low = (adc_mv <= lo);
            } else {
                candidate_low = (adc_mv < hi);
            }
        }
    }

    if (candidate_low != state->low_food) {
        state->debounce_count++;
        if (state->debounce_count >= IR_DEBOUNCE_SAMPLES) {
            state->low_food = candidate_low;
            state->debounce_count = 0;
        }
    } else {
        state->debounce_count = 0;
    }
}

esp_err_t ir_sensor_init(int do_gpio, int ao_gpio, const feeder_settings_t *cfg)
{
    if (!cfg) {
        return ESP_ERR_INVALID_ARG;
    }
    s_do_gpio = do_gpio;
    s_cfg = *cfg;
    memset(&s_state, 0, sizeof(s_state));
    s_state.mode = cfg->ir_mode;

    gpio_config_t io_conf = {
        .pin_bit_mask = (1ULL << do_gpio),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,   /* GPIO34-39 are input-only without internal pullup */
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    esp_err_t err = gpio_config(&io_conf);
    if (err != ESP_OK) {
        return err;
    }

    /* Configure ADC1 (safe alongside Wi-Fi!) for analog IR readout */
    s_adc_ch = gpio_to_adc1_channel(ao_gpio);
    adc_oneshot_unit_init_cfg_t unit_cfg = {
        .unit_id = ADC_UNIT_1,
        .ulp_mode = ADC_ULP_MODE_DISABLE,
    };
    err = adc_oneshot_new_unit(&unit_cfg, &s_adc_handle);
    if (err != ESP_OK) {
        ESP_LOGW(TAG, "ADC1 init failed (%s), falling back to digital-only", esp_err_to_name(err));
        s_adc_handle = NULL;
    } else {
        adc_oneshot_chan_cfg_t chan_cfg = {
            .bitwidth = ADC_BITWIDTH_12,
            .atten = ADC_ATTEN_DB_12,
        };
        (void)adc_oneshot_config_channel(s_adc_handle, s_adc_ch, &chan_cfg);
    }

    ESP_LOGI(TAG, "IR sensor initialized (DO=GPIO%d, AO=GPIO%d/ADC1_CH%d)",
             do_gpio, ao_gpio, (int)s_adc_ch);
    return ESP_OK;
}

void ir_sensor_apply_settings(const feeder_settings_t *cfg)
{
    if (!cfg) {
        return;
    }
    s_cfg = *cfg;
    s_state.mode = cfg->ir_mode;
    s_state.debounce_count = 0;
}

void ir_sensor_poll(void)
{
    bool raw_dig = (s_do_gpio >= 0) ? (gpio_get_level((gpio_num_t)s_do_gpio) != 0) : false;
    uint16_t adc_mv = 0;

    if (s_adc_handle != NULL) {
        int raw = 0;
        if (adc_oneshot_read(s_adc_handle, s_adc_ch, &raw) == ESP_OK) {
            if (raw < 0) raw = 0;
            if (raw > 4095) raw = 4095;
            /* Linear approximation for 12-bit 0..3300 mV at DB_12 attenuation */
            adc_mv = (uint16_t)(((uint32_t)raw * 3300U) / 4095U);
        }
    }

    bool prev_low = s_state.low_food;
    ir_sensor_eval_sample(&s_state, &s_cfg, raw_dig, adc_mv);
    if (prev_low != s_state.low_food) {
        ESP_LOGW(TAG, "Food level changed: %s (DO=%d, AO=%umV)",
                 s_state.low_food ? "LOW FOOD" : "OK", raw_dig ? 1 : 0, adc_mv);
    }
}

void ir_sensor_get_status(ir_status_t *out)
{
    if (!out) {
        return;
    }
    *out = s_state;
}

bool ir_sensor_is_low_food(void)
{
    return s_state.low_food;
}
