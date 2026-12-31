#include "display.h"
#include "board.h"
#include "driver/gpio.h"
#include "encoder.h"
#include "esp_app_desc.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "knob.h"
#include "mqtt.h"
#include "net.h"
#include "settings.h"
#include "sh1106.h"
#include "state.h"
#include "ui.h"

#define TICK_MS 20
#define REDRAW_MS 500
#define HOLD_SHOW_MS 1000  /* start the reset countdown after this long */
#define HOLD_RESET_MS 6000

static void set_led(uint32_t ms)
{
    /* off = fine, slow blink = setup AP, fast blink = no network */
    bool on = !net_up() && (net_ap_active() ? ms % 2000 < 1000 : ms % 400 < 200);
    gpio_set_level(PIN_LED, on);
}

static void task(void *arg)
{
    static gfx_t fb;
    static history_t h; /* private copy: rendering must not hold the state lock */
    int page = net_ap_active() ? UI_PAGE_SYSTEM : CH_TEMP; /* first boot shows how to connect */
    int residual = 0;
    bool lit = true, was_down = false, armed = false;
    uint32_t down_ms = 0, drawn_ms = 0, active_ms = 0;
    for (;;) {
        uint32_t now = (uint32_t)(esp_timer_get_time() / 1000);
        bool redraw = now - drawn_ms >= REDRAW_MS;
        int steps = knob_steps(encoder_delta(), CONFIG_ENVMON_KNOB_COUNTS_PER_DETENT, &residual);
        bool down = encoder_pressed();
        if (steps || down) active_ms = now;

        if (steps) {
            if (lit) page = ui_next_page(page, steps);
            else sh1106_power(lit = true); /* the first movement only wakes the screen */
            redraw = true;
        }
        if (down && !was_down) {
            down_ms = now;
            armed = lit; /* a press that wakes the screen cannot also start a reset */
        }
        uint32_t held = down ? now - down_ms : 0;
        bool resetting = armed && page == UI_PAGE_SYSTEM && held > HOLD_SHOW_MS;
        if (resetting && held >= HOLD_RESET_MS) settings_factory_reset();
        if (!down && was_down && now - down_ms > 30 && now - down_ms < HOLD_SHOW_MS) {
            sh1106_power(lit = !lit); /* short press: screen on/off */
            redraw = true;
        }
        was_down = down;
        if (lit && settings.oled_off && now - active_ms > (uint32_t)settings.oled_off * 60000 && !net_ap_active()) {
            sh1106_power(lit = false);
        }

        if (lit && redraw) {
            state_t s = state_get();
            h = *history_lock();
            history_unlock();
            const ui_status_t st = {
                .ssid = net_ssid(), .ip = net_ip(), .host = settings.hostname,
                .version = esp_app_get_description()->version, .admin_code = admin_code,
                .ap_mode = net_ap_active(), .wifi_up = net_up(), .mqtt_up = mqtt_up(),
                .hold_s = resetting ? (int)((HOLD_RESET_MS - held + 999) / 1000) : 0,
            };
            ui_render(&fb, page, &s.sample, &h, &st);
            sh1106_show(&fb);
            drawn_ms = now;
        }
        set_led(now);
        vTaskDelay(pdMS_TO_TICKS(TICK_MS));
    }
}

void display_start(void)
{
    const gpio_config_t io = {.pin_bit_mask = 1ULL << PIN_LED, .mode = GPIO_MODE_OUTPUT};
    ESP_ERROR_CHECK(gpio_config(&io));
    ESP_ERROR_CHECK(encoder_init(PIN_ENC_A, PIN_ENC_B, PIN_ENC_SW));
    xTaskCreate(task, "display", 4096, NULL, 4, NULL);
}
