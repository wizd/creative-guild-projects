// SPDX-License-Identifier: MIT
#include "buttons.h"

#include "app_events.h"
#include "board_pins.h"
#include "esp_check.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#define POLL_MS 10

static const struct {
    gpio_num_t pin;
    uint16_t long_ms;
    uint16_t repeat_ms;
} KEYS[KEY_COUNT] = {
    [KEY_VOLDN] = {PIN_BTN_VOLDN, 400, 120},
    [KEY_PREV] = {PIN_BTN_PREV, 1000, 0},
    [KEY_PLAY] = {PIN_BTN_PLAY, 2000, 0},
    [KEY_NEXT] = {PIN_BTN_NEXT, 1000, 0},
    [KEY_VOLUP] = {PIN_BTN_VOLUP, 400, 120},
};

static void buttons_task(void *arg)
{
    (void)arg;
    button_fsm_t fsm[KEY_COUNT];
    bool armed[KEY_COUNT] = {0}; // ignore keys held during power-up, e.g. the wake-up key
    for (int i = 0; i < KEY_COUNT; i++) {
        button_fsm_init(&fsm[i], KEYS[i].long_ms, KEYS[i].repeat_ms);
    }
    TickType_t wake = xTaskGetTickCount();
    while (true) {
        for (int i = 0; i < KEY_COUNT; i++) {
            bool pressed = gpio_get_level(KEYS[i].pin) == 0;
            armed[i] |= !pressed;
            button_event_t e = button_fsm_update(&fsm[i], pressed && armed[i], app_now_ms());
            if (e != BTN_EVT_NONE) {
                app_event_post(&(app_event_t){.id = APP_EVT_KEY, .key = i, .action = e});
            }
        }
        vTaskDelayUntil(&wake, pdMS_TO_TICKS(POLL_MS));
    }
}

void buttons_init(void)
{
    gpio_config_t io = {.mode = GPIO_MODE_INPUT, .pull_up_en = GPIO_PULLUP_ENABLE};
    for (int i = 0; i < KEY_COUNT; i++) {
        io.pin_bit_mask |= BIT64(KEYS[i].pin);
    }
    ESP_ERROR_CHECK(gpio_config(&io));
    BaseType_t ok = xTaskCreate(buttons_task, "buttons", 2560, NULL, 5, NULL);
    ESP_ERROR_CHECK(ok == pdPASS ? ESP_OK : ESP_ERR_NO_MEM);
}
