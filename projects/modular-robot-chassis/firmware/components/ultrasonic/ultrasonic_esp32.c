#include "ultrasonic.h"
#include <stddef.h>
#include "driver/gpio.h"
#include "esp_err.h"
#include "esp_log.h"
#include "esp_rom_sys.h"
#include "esp_timer.h"

static const char *TAG = "ultrasonic";

static int s_pin_trig = -1;
static int s_pin_echo = -1;
static volatile int64_t s_rise_us = 0;
static volatile uint32_t s_last_echo_us = 0;
static volatile bool s_echo_done = false;

static void IRAM_ATTR echo_isr_handler(void *arg) {
    (void)arg;
    const int level = gpio_get_level((gpio_num_t)s_pin_echo);
    const int64_t now = esp_timer_get_time();
    if (level) {
        s_rise_us = now;
    } else if (s_rise_us > 0) {
        const int64_t delta = now - s_rise_us;
        if (delta > 0 && delta < 30000) {
            s_last_echo_us = (uint32_t)delta;
            s_echo_done = true;
        }
        s_rise_us = 0;
    }
}

int ultrasonic_hw_init(int pin_trig, int pin_echo) {
    s_pin_trig = pin_trig;
    s_pin_echo = pin_echo;

    gpio_config_t trig_cfg = {
        .pin_bit_mask = (1ULL << pin_trig),
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    ESP_ERROR_CHECK(gpio_config(&trig_cfg));
    gpio_set_level((gpio_num_t)pin_trig, 0);

    gpio_config_t echo_cfg = {
        .pin_bit_mask = (1ULL << pin_echo),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_ANYEDGE,
    };
    ESP_ERROR_CHECK(gpio_config(&echo_cfg));

    esp_err_t isr_err = gpio_install_isr_service(0);
    if (isr_err != ESP_OK && isr_err != ESP_ERR_INVALID_STATE) {
        return -1;
    }
    ESP_ERROR_CHECK(gpio_isr_handler_add((gpio_num_t)pin_echo, echo_isr_handler, NULL));

    ESP_LOGI(TAG, "HC-SR04 initialized (TRIG=GPIO%d, ECHO=GPIO%d)", pin_trig, pin_echo);
    return 0;
}

float ultrasonic_hw_measure_cm(void) {
    if (s_pin_trig < 0 || s_pin_echo < 0) return SONAR_MAX_CM;

    s_echo_done = false;
    s_rise_us = 0;
    s_last_echo_us = 0;

    gpio_set_level((gpio_num_t)s_pin_trig, 0);
    esp_rom_delay_us(2);
    gpio_set_level((gpio_num_t)s_pin_trig, 1);
    esp_rom_delay_us(10);
    gpio_set_level((gpio_num_t)s_pin_trig, 0);

    const int64_t deadline = esp_timer_get_time() + 26000; /* 26 ms max (~4.4 m) */
    while (!s_echo_done && esp_timer_get_time() < deadline) {
        esp_rom_delay_us(100);
    }

    if (!s_echo_done) {
        return SONAR_MAX_CM;
    }
    return sonar_echo_us_to_cm(s_last_echo_us);
}
