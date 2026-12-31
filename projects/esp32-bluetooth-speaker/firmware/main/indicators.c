// SPDX-License-Identifier: MIT
#include "indicators.h"

#include "app_events.h"
#include "board_pins.h"
#include "esp_check.h"

static pattern_player_t s_blue, s_red, s_beep;

void indicators_init(void)
{
    const gpio_config_t io = {
        .pin_bit_mask = BIT64(PIN_LED_BLUE) | BIT64(PIN_LED_RED) | BIT64(PIN_BUZZER),
        .mode = GPIO_MODE_OUTPUT,
    };
    ESP_ERROR_CHECK(gpio_config(&io));
    indicators_tick(app_now_ms());
}

void indicators_blue(const pattern_t *p)
{
    pattern_set(&s_blue, p, app_now_ms());
}

void indicators_red(const pattern_t *p)
{
    pattern_set(&s_red, p, app_now_ms());
}

void indicators_beep(const pattern_t *p)
{
    pattern_play(&s_beep, p, app_now_ms());
}

void indicators_tick(uint32_t now_ms)
{
    gpio_set_level(PIN_LED_BLUE, pattern_level(&s_blue, now_ms));
    gpio_set_level(PIN_LED_RED, pattern_level(&s_red, now_ms));
    gpio_set_level(PIN_BUZZER, pattern_level(&s_beep, now_ms));
}
