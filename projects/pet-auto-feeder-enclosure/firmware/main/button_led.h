#ifndef BUTTON_LED_H
#define BUTTON_LED_H

#include "esp_err.h"
#include "feeder_types.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    BTN_EVENT_NONE = 0,
    BTN_EVENT_SHORT_PRESS = 1,
    BTN_EVENT_LONG_PRESS_WIFI_RESET = 2
} button_event_t;

typedef struct {
    bool     last_raw;
    bool     stable_pressed;
    uint32_t debounce_ms;
    uint32_t press_duration_ms;
    bool     long_fired;
} button_fsm_t;

#define BTN_DEBOUNCE_MS      40U
#define BTN_LONG_PRESS_MS    5000U

/* Pure button state machine step (host-testable) */
button_event_t button_fsm_step(button_fsm_t *fsm, bool raw_pressed, uint32_t dt_ms);

esp_err_t button_led_init(int btn_gpio, int status_led_gpio, int alert_led_gpio, int buzzer_gpio);
button_event_t button_led_poll(uint32_t dt_ms);
void      button_led_update_indicators(wifi_state_t wifi_state, bool feeding, bool low_food, uint32_t tick_ms);
void      button_led_beep(bool enabled, uint16_t duration_ms);

#ifdef __cplusplus
}
#endif

#endif /* BUTTON_LED_H */
