#include "aquarium_hal.h"

#include "driver/gpio.h"
#include "driver/ledc.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "esp_rom_sys.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "aqua_hal";

/* LEDC allocation */
#define LED_PWM_TIMER        LEDC_TIMER_0
#define LED_PWM_CHANNEL      LEDC_CHANNEL_0
#define LED_PWM_FREQ_HZ      1000
#define LED_PWM_RES          LEDC_TIMER_12_BIT

#define SERVO_PWM_TIMER      LEDC_TIMER_1
#define SERVO_PWM_CHANNEL    LEDC_CHANNEL_1
#define SERVO_PWM_FREQ_HZ    50
#define SERVO_PWM_RES        LEDC_TIMER_14_BIT
#define SERVO_PERIOD_US      20000U
#define SERVO_MAX_DUTY       ((1U << 14) - 1U)

/* ADC1 channels matching GPIO34 and GPIO35 on ESP32 */
#define PH_ADC_CHANNEL       ADC_CHANNEL_6
#define PUMP_ADC_CHANNEL     ADC_CHANNEL_7

static adc_oneshot_unit_handle_t s_adc1 = NULL;
static adc_cali_handle_t s_adc_cali = NULL;
static bool s_cali_ok = false;

static bool s_heater_on = false;
static bool s_pump_on = false;
static uint16_t s_led_duty = 0;
static uint16_t s_servo_us = 0;

static const gpio_num_t s_led_pins[AQUA_LED_COUNT] = {
    [AQUA_LED_WIFI]   = (gpio_num_t)AQUA_PIN_LED_WIFI,
    [AQUA_LED_HEATER] = (gpio_num_t)AQUA_PIN_LED_HEATER,
    [AQUA_LED_PUMP]   = (gpio_num_t)AQUA_PIN_LED_PUMP,
    [AQUA_LED_LIGHT]  = (gpio_num_t)AQUA_PIN_LED_LIGHT,
    [AQUA_LED_ALARM]  = (gpio_num_t)AQUA_PIN_LED_ALARM,
};

static portMUX_TYPE s_ow_mux = portMUX_INITIALIZER_UNLOCKED;

static void init_adc_calibration(void)
{
#if ADC_CALI_SCHEME_LINE_FITTING_SUPPORTED
    adc_cali_line_fitting_config_t cali_cfg = {
        .unit_id = ADC_UNIT_1,
        .atten = ADC_ATTEN_DB_12,
        .bitwidth = ADC_BITWIDTH_12,
    };
    if (adc_cali_create_scheme_line_fitting(&cali_cfg, &s_adc_cali) == ESP_OK) {
        s_cali_ok = true;
    }
#endif
}

aqua_err_t aqua_hal_init(void)
{
    /* 1. Digital outputs: relays, buzzer, 5 MCU-driven status LEDs */
    uint64_t out_mask = (1ULL << AQUA_PIN_RELAY_HEATER) |
                        (1ULL << AQUA_PIN_RELAY_PUMP) |
                        (1ULL << AQUA_PIN_BUZZER) |
                        (1ULL << AQUA_PIN_LED_WIFI) |
                        (1ULL << AQUA_PIN_LED_HEATER) |
                        (1ULL << AQUA_PIN_LED_PUMP) |
                        (1ULL << AQUA_PIN_LED_LIGHT) |
                        (1ULL << AQUA_PIN_LED_ALARM);

    gpio_config_t out_cfg = {
        .pin_bit_mask = out_mask,
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    if (gpio_config(&out_cfg) != ESP_OK) {
        return AQUA_ERR_HW;
    }

    aqua_hal_set_heater_relay(false);
    aqua_hal_set_pump_relay(false);
    aqua_hal_set_buzzer(false);
    for (int i = 0; i < AQUA_LED_COUNT; ++i) {
        aqua_hal_set_status_led((aqua_status_led_t)i, false);
    }

    /* 2. User button input */
    gpio_config_t btn_cfg = {
        .pin_bit_mask = (1ULL << AQUA_PIN_BTN_USER),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    if (gpio_config(&btn_cfg) != ESP_OK) {
        return AQUA_ERR_HW;
    }

    /* 3. DS18B20 1-Wire open-drain bus */
    gpio_config_t ow_cfg = {
        .pin_bit_mask = (1ULL << AQUA_PIN_ONEWIRE_DQ),
        .mode = GPIO_MODE_INPUT_OUTPUT_OD,
        .pull_up_en = GPIO_PULLUP_DISABLE, /* External 4.7k pull-up on PCB */
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    if (gpio_config(&ow_cfg) != ESP_OK) {
        return AQUA_ERR_HW;
    }
    gpio_set_level((gpio_num_t)AQUA_PIN_ONEWIRE_DQ, 1);

    /* 4. LED strip PWM (1 kHz, 12-bit) */
    ledc_timer_config_t led_timer = {
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .duty_resolution = LED_PWM_RES,
        .timer_num = LED_PWM_TIMER,
        .freq_hz = LED_PWM_FREQ_HZ,
        .clk_cfg = LEDC_AUTO_CLK,
    };
    if (ledc_timer_config(&led_timer) != ESP_OK) {
        return AQUA_ERR_HW;
    }
    ledc_channel_config_t led_ch = {
        .gpio_num = AQUA_PIN_LED_PWM,
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .channel = LED_PWM_CHANNEL,
        .intr_type = LEDC_INTR_DISABLE,
        .timer_sel = LED_PWM_TIMER,
        .duty = 0,
        .hpoint = 0,
    };
    if (ledc_channel_config(&led_ch) != ESP_OK) {
        return AQUA_ERR_HW;
    }

    /* 5. Feeder servo PWM (50 Hz, 14-bit) */
    ledc_timer_config_t srv_timer = {
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .duty_resolution = SERVO_PWM_RES,
        .timer_num = SERVO_PWM_TIMER,
        .freq_hz = SERVO_PWM_FREQ_HZ,
        .clk_cfg = LEDC_AUTO_CLK,
    };
    if (ledc_timer_config(&srv_timer) != ESP_OK) {
        return AQUA_ERR_HW;
    }
    ledc_channel_config_t srv_ch = {
        .gpio_num = AQUA_PIN_SERVO_PWM,
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .channel = SERVO_PWM_CHANNEL,
        .intr_type = LEDC_INTR_DISABLE,
        .timer_sel = SERVO_PWM_TIMER,
        .duty = 0,
        .hpoint = 0,
    };
    if (ledc_channel_config(&srv_ch) != ESP_OK) {
        return AQUA_ERR_HW;
    }

    /* 6. ADC1 oneshot for pH & pump current sense (WiFi-safe ADC1) */
    adc_oneshot_unit_init_cfg_t unit_cfg = {
        .unit_id = ADC_UNIT_1,
        .ulp_mode = ADC_ULP_MODE_DISABLE,
    };
    if (adc_oneshot_new_unit(&unit_cfg, &s_adc1) != ESP_OK) {
        return AQUA_ERR_HW;
    }
    adc_oneshot_chan_cfg_t ch_cfg = {
        .atten = ADC_ATTEN_DB_12,
        .bitwidth = ADC_BITWIDTH_12,
    };
    if (adc_oneshot_config_channel(s_adc1, PH_ADC_CHANNEL, &ch_cfg) != ESP_OK ||
        adc_oneshot_config_channel(s_adc1, PUMP_ADC_CHANNEL, &ch_cfg) != ESP_OK) {
        return AQUA_ERR_HW;
    }
    init_adc_calibration();

    ESP_LOGI(TAG, "Aquarium HAL initialized (cali=%s)", s_cali_ok ? "efuse" : "linear");
    return AQUA_OK;
}

void aqua_hal_set_heater_relay(bool on)
{
    s_heater_on = on;
    gpio_set_level((gpio_num_t)AQUA_PIN_RELAY_HEATER, on ? 1 : 0);
}

void aqua_hal_set_pump_relay(bool on)
{
    s_pump_on = on;
    gpio_set_level((gpio_num_t)AQUA_PIN_RELAY_PUMP, on ? 1 : 0);
}

bool aqua_hal_get_heater_relay(void) { return s_heater_on; }
bool aqua_hal_get_pump_relay(void) { return s_pump_on; }

void aqua_hal_set_led_pwm(uint16_t duty_12bit)
{
    if (duty_12bit > 4095U) {
        duty_12bit = 4095U;
    }
    s_led_duty = duty_12bit;
    ledc_set_duty(LEDC_LOW_SPEED_MODE, LED_PWM_CHANNEL, duty_12bit);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LED_PWM_CHANNEL);
}

uint16_t aqua_hal_get_led_pwm(void) { return s_led_duty; }

void aqua_hal_set_servo_pulse_us(uint16_t pulse_us)
{
    uint32_t duty = 0;
    if (pulse_us > 0U) {
        if (pulse_us < 500U) {
            pulse_us = 500U;
        }
        if (pulse_us > 2500U) {
            pulse_us = 2500U;
        }
        duty = ((uint32_t)pulse_us * SERVO_MAX_DUTY) / SERVO_PERIOD_US;
    }
    s_servo_us = pulse_us;
    ledc_set_duty(LEDC_LOW_SPEED_MODE, SERVO_PWM_CHANNEL, duty);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, SERVO_PWM_CHANNEL);
}

uint16_t aqua_hal_get_servo_pulse_us(void) { return s_servo_us; }

void aqua_hal_set_status_led(aqua_status_led_t led, bool on)
{
    if (led < AQUA_LED_COUNT) {
        gpio_set_level(s_led_pins[led], on ? 1 : 0);
    }
}

void aqua_hal_set_buzzer(bool on)
{
    gpio_set_level((gpio_num_t)AQUA_PIN_BUZZER, on ? 1 : 0);
}

bool aqua_hal_read_user_button(void)
{
    return gpio_get_level((gpio_num_t)AQUA_PIN_BTN_USER) == 0;
}

static aqua_err_t read_adc_channel_mv(adc_channel_t ch, uint32_t *out_mv)
{
    if (out_mv == NULL || s_adc1 == NULL) {
        return AQUA_ERR_INVALID_ARG;
    }
    int raw = 0;
    if (adc_oneshot_read(s_adc1, ch, &raw) != ESP_OK) {
        return AQUA_ERR_HW;
    }
    if (s_cali_ok && s_adc_cali != NULL) {
        int mv = 0;
        if (adc_cali_raw_to_voltage(s_adc_cali, raw, &mv) == ESP_OK && mv >= 0) {
            *out_mv = (uint32_t)mv;
            return AQUA_OK;
        }
    }
    /* Fallback linear scaling for 12-bit 0..3300 mV */
    *out_mv = (uint32_t)((raw * 3300) / 4095);
    return AQUA_OK;
}

aqua_err_t aqua_hal_read_ph_mv(uint32_t *out_mv)
{
    return read_adc_channel_mv(PH_ADC_CHANNEL, out_mv);
}

aqua_err_t aqua_hal_read_pump_isense_mv(uint32_t *out_mv)
{
    return read_adc_channel_mv(PUMP_ADC_CHANNEL, out_mv);
}

/* =========================================================================
 * 1-Wire Bit-Bang Timing (Dallas/Maxim AN126 Standard Speed)
 * ========================================================================= */
bool aqua_hal_ow_reset(void)
{
    gpio_num_t pin = (gpio_num_t)AQUA_PIN_ONEWIRE_DQ;
    portENTER_CRITICAL(&s_ow_mux);
    gpio_set_level(pin, 0);
    esp_rom_delay_us(480);
    gpio_set_level(pin, 1);
    esp_rom_delay_us(70);
    int presence = gpio_get_level(pin);
    esp_rom_delay_us(410);
    portEXIT_CRITICAL(&s_ow_mux);
    return presence == 0;
}

static void ow_write_bit(uint8_t bit)
{
    gpio_num_t pin = (gpio_num_t)AQUA_PIN_ONEWIRE_DQ;
    portENTER_CRITICAL(&s_ow_mux);
    gpio_set_level(pin, 0);
    if (bit) {
        esp_rom_delay_us(6);
        gpio_set_level(pin, 1);
        esp_rom_delay_us(64);
    } else {
        esp_rom_delay_us(60);
        gpio_set_level(pin, 1);
        esp_rom_delay_us(10);
    }
    portEXIT_CRITICAL(&s_ow_mux);
}

static uint8_t ow_read_bit(void)
{
    gpio_num_t pin = (gpio_num_t)AQUA_PIN_ONEWIRE_DQ;
    portENTER_CRITICAL(&s_ow_mux);
    gpio_set_level(pin, 0);
    esp_rom_delay_us(6);
    gpio_set_level(pin, 1);
    esp_rom_delay_us(9);
    uint8_t bit = (uint8_t)(gpio_get_level(pin) & 1);
    esp_rom_delay_us(55);
    portEXIT_CRITICAL(&s_ow_mux);
    return bit;
}

void aqua_hal_ow_write_byte(uint8_t byte)
{
    for (int i = 0; i < 8; ++i) {
        ow_write_bit((byte >> i) & 1U);
    }
}

uint8_t aqua_hal_ow_read_byte(void)
{
    uint8_t val = 0;
    for (int i = 0; i < 8; ++i) {
        if (ow_read_bit()) {
            val |= (uint8_t)(1U << i);
        }
    }
    return val;
}

uint64_t aqua_hal_uptime_ms(void)
{
    return (uint64_t)(esp_timer_get_time() / 1000LL);
}

void aqua_hal_delay_ms(uint32_t ms)
{
    vTaskDelay(pdMS_TO_TICKS(ms));
}
