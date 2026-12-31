#include "board.h"

#include <stdatomic.h>

#include "driver/gpio.h"
#include "driver/ledc.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "esp_sleep.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "pomo_input.h"

static encoder_t encoder;
static atomic_int knob;
static adc_oneshot_unit_handle_t adc;
static adc_cali_handle_t adc_cali;

static void encoder_isr(void *arg)
{
    int step = encoder_feed(&encoder, gpio_get_level(PIN_ENC_A), gpio_get_level(PIN_ENC_B));
    if (step)
        atomic_fetch_add(&knob, step);
}

static void init_inputs(void)
{
    // The internal pull-ups speed up the 100k external ones while awake.
    gpio_config_t in = {
        .pin_bit_mask = BIT64(PIN_ENC_A) | BIT64(PIN_ENC_B),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .intr_type = GPIO_INTR_ANYEDGE,
    };
    ESP_ERROR_CHECK(gpio_config(&in));
    in.pin_bit_mask = BIT64(PIN_ENC_SW);
    in.intr_type = GPIO_INTR_DISABLE;
    ESP_ERROR_CHECK(gpio_config(&in));
    vTaskDelay(pdMS_TO_TICKS(5)); // let the RC filters settle
    encoder_init(&encoder, gpio_get_level(PIN_ENC_A), gpio_get_level(PIN_ENC_B));
    ESP_ERROR_CHECK(gpio_install_isr_service(0));
    ESP_ERROR_CHECK(gpio_isr_handler_add(PIN_ENC_A, encoder_isr, NULL));
    ESP_ERROR_CHECK(gpio_isr_handler_add(PIN_ENC_B, encoder_isr, NULL));
}

static void init_buzzer(void)
{
#if !CONFIG_POMO_QEMU // LEDC registers read back as zero in the emulator, the driver aborts
    const ledc_timer_config_t timer = {
        .speed_mode = LEDC_LOW_SPEED_MODE, .duty_resolution = LEDC_TIMER_10_BIT, .timer_num = LEDC_TIMER_0,
        .freq_hz = 2700, .clk_cfg = LEDC_AUTO_CLK,
    };
    ESP_ERROR_CHECK(ledc_timer_config(&timer));
    const ledc_channel_config_t channel = {
        .gpio_num = PIN_BUZZER, .speed_mode = LEDC_LOW_SPEED_MODE, .channel = LEDC_CHANNEL_0,
        .timer_sel = LEDC_TIMER_0, .duty = 0,
    };
    ESP_ERROR_CHECK(ledc_channel_config(&channel));
#endif
}

static void init_battery(void)
{
#if !CONFIG_POMO_QEMU // no ADC in the emulator
    const adc_oneshot_unit_init_cfg_t unit = {.unit_id = ADC_UNIT_1};
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&unit, &adc));
    const adc_oneshot_chan_cfg_t channel = {.atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_DEFAULT};
    ESP_ERROR_CHECK(adc_oneshot_config_channel(adc, ADC_CHANNEL_0, &channel));
    const adc_cali_curve_fitting_config_t cali = {
        .unit_id = ADC_UNIT_1, .chan = ADC_CHANNEL_0, .atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_DEFAULT,
    };
    if (adc_cali_create_scheme_curve_fitting(&cali, &adc_cali) != ESP_OK)
        adc_cali = NULL;
#endif
}

void board_init(void)
{
    init_inputs();
    init_buzzer();
    init_battery();
}

int board_take_knob(void)
{
    int steps = atomic_exchange(&knob, 0);
#if CONFIG_POMO_ENCODER_REVERSE
    return -steps;
#else
    return steps;
#endif
}

bool board_button(void)
{
    return gpio_get_level(PIN_ENC_SW) == 0;
}

void board_tone(uint16_t hz, uint8_t volume_pct)
{
#if CONFIG_POMO_QEMU
    ESP_LOGI("buzzer", "%u Hz, volume %u", hz, volume_pct);
#else
    uint32_t duty = 0;
    if (hz && volume_pct) {
        ledc_set_freq(LEDC_LOW_SPEED_MODE, LEDC_TIMER_0, hz);
        duty = 512 * volume_pct * volume_pct / 10000; // 50 % duty is the loudest
    }
    ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, duty);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
#endif
}

int board_battery_mv(void)
{
    if (!adc || !adc_cali)
        return -1;
    int sum = 0;
    for (int i = 0; i < 16; i++) {
        int raw, mv;
        if (adc_oneshot_read(adc, ADC_CHANNEL_0, &raw) != ESP_OK || adc_cali_raw_to_voltage(adc_cali, raw, &mv) != ESP_OK)
            return -1;
        sum += mv;
    }
    int mv = sum * 2 / 16;
    return mv > 2500 ? mv : -1;
}

int board_battery_pct(int mv)
{
    // Resting voltage of a typical Li-ion cell at 0, 10, ... 100 %.
    static const uint16_t curve[11] = {3300, 3600, 3680, 3730, 3770, 3810, 3870, 3940, 4010, 4090, 4180};
    if (mv < 0)
        return -1;
    if (mv <= curve[0])
        return 0;
    for (int i = 1; i <= 10; i++)
        if (mv < curve[i])
            return (i - 1) * 10 + (mv - curve[i - 1]) * 10 / (curve[i] - curve[i - 1]);
    return 100;
}

void board_deep_sleep(void)
{
    board_tone(0, 0);
    while (board_button()) // the wake-up level is low, a held button would wake us at once
        vTaskDelay(pdMS_TO_TICKS(20));
    vTaskDelay(pdMS_TO_TICKS(50));
    ESP_ERROR_CHECK(esp_deep_sleep_enable_gpio_wakeup(BIT64(PIN_ENC_SW), ESP_GPIO_WAKEUP_GPIO_LOW));
    esp_deep_sleep_start();
}
