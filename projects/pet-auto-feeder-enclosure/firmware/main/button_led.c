#include "button_led.h"

#include <string.h>
#include "driver/gpio.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "button_led";

static int          s_btn_gpio = -1;
static int          s_led_status_gpio = -1;
static int          s_led_alert_gpio = -1;
static int          s_buzzer_gpio = -1;
static button_fsm_t s_fsm;

button_event_t button_fsm_step(button_fsm_t *fsm, bool raw_pressed, uint32_t dt_ms)
{
    if (!fsm) {
        return BTN_EVENT_NONE;
    }

    if (raw_pressed != fsm->last_raw) {
        fsm->last_raw = raw_pressed;
        fsm->debounce_ms = 0;
    } else if (raw_pressed != fsm->stable_pressed) {
        fsm->debounce_ms += dt_ms;
        if (fsm->debounce_ms >= BTN_DEBOUNCE_MS) {
            fsm->stable_pressed = raw_pressed;
            fsm->debounce_ms = 0;
            if (fsm->stable_pressed) {
                /* Press edge */
                fsm->press_duration_ms = 0;
                fsm->long_fired = false;
            } else {
                /* Release edge: fire short press only if long press was not triggered */
                if (!fsm->long_fired) {
                    fsm->press_duration_ms = 0;
                    return BTN_EVENT_SHORT_PRESS;
                }
                fsm->press_duration_ms = 0;
                fsm->long_fired = false;
            }
        }
    }

    if (fsm->stable_pressed && !fsm->long_fired) {
        fsm->press_duration_ms += dt_ms;
        if (fsm->press_duration_ms >= BTN_LONG_PRESS_MS) {
            fsm->long_fired = true;
            return BTN_EVENT_LONG_PRESS_WIFI_RESET;
        }
    }

    return BTN_EVENT_NONE;
}

esp_err_t button_led_init(int btn_gpio, int status_led_gpio, int alert_led_gpio, int buzzer_gpio)
{
    s_btn_gpio = btn_gpio;
    s_led_status_gpio = status_led_gpio;
    s_led_alert_gpio = alert_led_gpio;
    s_buzzer_gpio = buzzer_gpio;
    memset(&s_fsm, 0, sizeof(s_fsm));

    gpio_config_t btn_cfg = {
        .pin_bit_mask = (1ULL << btn_gpio),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    esp_err_t err = gpio_config(&btn_cfg);
    if (err != ESP_OK) {
        return err;
    }

    uint64_t out_mask = (1ULL << status_led_gpio) | (1ULL << alert_led_gpio);
    if (buzzer_gpio >= 0) {
        out_mask |= (1ULL << buzzer_gpio);
    }

    gpio_config_t out_cfg = {
        .pin_bit_mask = out_mask,
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    err = gpio_config(&out_cfg);
    if (err != ESP_OK) {
        return err;
    }

    (void)gpio_set_level((gpio_num_t)status_led_gpio, 0);
    (void)gpio_set_level((gpio_num_t)alert_led_gpio, 0);
    if (buzzer_gpio >= 0) {
        (void)gpio_set_level((gpio_num_t)buzzer_gpio, 0);
    }

    ESP_LOGI(TAG, "Button GPIO%d, Status LED GPIO%d, Alert LED GPIO%d, Buzzer GPIO%d",
             btn_gpio, status_led_gpio, alert_led_gpio, buzzer_gpio);
    return ESP_OK;
}

button_event_t button_led_poll(uint32_t dt_ms)
{
    if (s_btn_gpio < 0) {
        return BTN_EVENT_NONE;
    }
    /* Active-low tactile switch */
    bool pressed = (gpio_get_level((gpio_num_t)s_btn_gpio) == 0);
    return button_fsm_step(&s_fsm, pressed, dt_ms);
}

void button_led_update_indicators(wifi_state_t wifi_state, bool feeding, bool low_food, uint32_t tick_ms)
{
    int status_on = 0;
    if (feeding) {
        /* Fast blink (100ms) while dispensing */
        status_on = ((tick_ms / 100U) % 2U) == 0U ? 1 : 0;
    } else if (wifi_state == WIFI_STATE_STA_CONNECTED) {
        /* Solid on when connected to Wi-Fi */
        status_on = 1;
    } else if (wifi_state == WIFI_STATE_AP_PORTAL) {
        /* Slow pulse (600ms) in Captive Portal AP provisioning mode */
        status_on = ((tick_ms / 600U) % 2U) == 0U ? 1 : 0;
    } else {
        /* Medium blink (250ms) while connecting */
        status_on = ((tick_ms / 250U) % 2U) == 0U ? 1 : 0;
    }

    /* Alert LED blinks steadily when low food is detected */
    int alert_on = low_food ? (((tick_ms / 500U) % 2U) == 0U ? 1 : 0) : 0;

    if (s_led_status_gpio >= 0) {
        (void)gpio_set_level((gpio_num_t)s_led_status_gpio, status_on);
    }
    if (s_led_alert_gpio >= 0) {
        (void)gpio_set_level((gpio_num_t)s_led_alert_gpio, alert_on);
    }
}

void button_led_beep(bool enabled, uint16_t duration_ms)
{
    if (!enabled || s_buzzer_gpio < 0 || duration_ms == 0) {
        return;
    }
    if (duration_ms > 500) {
        duration_ms = 500;
    }
    (void)gpio_set_level((gpio_num_t)s_buzzer_gpio, 1);
    vTaskDelay(pdMS_TO_TICKS(duration_ms));
    (void)gpio_set_level((gpio_num_t)s_buzzer_gpio, 0);
}
