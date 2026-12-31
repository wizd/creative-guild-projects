#include "valve_ctrl.h"
#include "board_pins.h"

#ifdef GROW02_HOST_TEST
#include "esp_mocks.h"
#else
#include "driver/gpio.h"
#include "esp_log.h"
#endif

#ifndef GROW02_HOST_TEST
static const char *TAG = "valve_ctrl";
#endif

static const int s_valve_pins[GROW02_MAX_ZONES] = {
    GROW02_PIN_VALVE_1,
    GROW02_PIN_VALVE_2,
    GROW02_PIN_VALVE_3,
    GROW02_PIN_VALVE_4
};

static bool s_active_high = true;
static bool s_valve_state[GROW02_MAX_ZONES] = {false, false, false, false};

static int level_for(bool open) {
    return s_active_high ? (open ? 1 : 0) : (open ? 0 : 1);
}

bool valve_ctrl_init(bool active_high) {
    s_active_high = active_high;
#ifdef GROW02_HOST_TEST
    for (int i = 0; i < GROW02_MAX_ZONES; i++) {
        s_valve_state[i] = false;
        mock_gpio_set_level(s_valve_pins[i], level_for(false));
    }
    mock_gpio_set_level(GROW02_PIN_LED_STATUS, 0);
    return true;
#else
    /* Release any deep-sleep GPIO holds before reconfiguring */
    gpio_deep_sleep_hold_dis();
    for (int i = 0; i < GROW02_MAX_ZONES; i++) {
        gpio_hold_dis((gpio_num_t)s_valve_pins[i]);
        gpio_set_level((gpio_num_t)s_valve_pins[i], level_for(false));
        gpio_config_t io = {
            .pin_bit_mask = (1ULL << s_valve_pins[i]),
            .mode = GPIO_MODE_OUTPUT,
            .pull_up_en = GPIO_PULLUP_DISABLE,
            .pull_down_en = active_high ? GPIO_PULLDOWN_ENABLE : GPIO_PULLDOWN_DISABLE,
            .intr_type = GPIO_INTR_DISABLE
        };
        if (gpio_config(&io) != ESP_OK) {
            ESP_LOGE(TAG, "Failed to configure valve %d GPIO %d", i + 1, s_valve_pins[i]);
            return false;
        }
        gpio_set_level((gpio_num_t)s_valve_pins[i], level_for(false));
        s_valve_state[i] = false;
    }

    gpio_config_t led_io = {
        .pin_bit_mask = (1ULL << GROW02_PIN_LED_STATUS),
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE
    };
    gpio_config(&led_io);
    gpio_set_level((gpio_num_t)GROW02_PIN_LED_STATUS, 0);
    return true;
#endif
}

void valve_ctrl_set_polarity(bool active_high) {
    if (s_active_high == active_high) return;
    s_active_high = active_high;
    for (uint8_t i = 0; i < GROW02_MAX_ZONES; i++) {
        valve_ctrl_set(i, s_valve_state[i]);
    }
}

bool valve_ctrl_set(uint8_t zone_index, bool open) {
    if (zone_index >= GROW02_MAX_ZONES) return false;
    s_valve_state[zone_index] = open;
#ifdef GROW02_HOST_TEST
    mock_gpio_set_level(s_valve_pins[zone_index], level_for(open));
#else
    gpio_set_level((gpio_num_t)s_valve_pins[zone_index], level_for(open));
    ESP_LOGI(TAG, "Valve Z%u (GPIO%d) -> %s", (unsigned)(zone_index + 1),
             s_valve_pins[zone_index], open ? "OPEN" : "CLOSED");
#endif
    return true;
}

bool valve_ctrl_get(uint8_t zone_index) {
    if (zone_index >= GROW02_MAX_ZONES) return false;
    return s_valve_state[zone_index];
}

uint8_t valve_ctrl_open_count(void) {
    uint8_t c = 0;
    for (int i = 0; i < GROW02_MAX_ZONES; i++) {
        if (s_valve_state[i]) c++;
    }
    return c;
}

void valve_ctrl_emergency_stop_all(void) {
    for (uint8_t i = 0; i < GROW02_MAX_ZONES; i++) {
        valve_ctrl_set(i, false);
    }
}

void valve_ctrl_prepare_deep_sleep(void) {
    valve_ctrl_emergency_stop_all();
    valve_ctrl_set_status_led(false);
#ifndef GROW02_HOST_TEST
    for (int i = 0; i < GROW02_MAX_ZONES; i++) {
        gpio_hold_en((gpio_num_t)s_valve_pins[i]);
    }
    gpio_deep_sleep_hold_en();
#endif
}

void valve_ctrl_set_status_led(bool on) {
#ifdef GROW02_HOST_TEST
    mock_gpio_set_level(GROW02_PIN_LED_STATUS, on ? 1 : 0);
#else
    gpio_set_level((gpio_num_t)GROW02_PIN_LED_STATUS, on ? 1 : 0);
#endif
}
