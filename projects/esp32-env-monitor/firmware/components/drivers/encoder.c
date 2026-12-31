#include "encoder.h"
#include "driver/gpio.h"
#include "driver/pulse_cnt.h"
#include "esp_check.h"

#define LIMIT 1000

static pcnt_unit_handle_t unit;
static int sw_pin, last;

esp_err_t encoder_init(int a, int b, int sw)
{
    static const char *T = "encoder";
    sw_pin = sw;
    const gpio_config_t io = {.pin_bit_mask = 1ULL << sw, .mode = GPIO_MODE_INPUT}; /* 10k pull-ups on the board */
    ESP_RETURN_ON_ERROR(gpio_config(&io), T, "switch");
    const pcnt_unit_config_t uc = {.high_limit = LIMIT, .low_limit = -LIMIT, .flags.accum_count = true};
    ESP_RETURN_ON_ERROR(pcnt_new_unit(&uc, &unit), T, "unit");
    const pcnt_glitch_filter_config_t f = {.max_glitch_ns = 10000};
    ESP_RETURN_ON_ERROR(pcnt_unit_set_glitch_filter(unit, &f), T, "filter");
    pcnt_channel_handle_t ca, cb;
    const pcnt_chan_config_t c1 = {.edge_gpio_num = a, .level_gpio_num = b}, c2 = {.edge_gpio_num = b, .level_gpio_num = a};
    ESP_RETURN_ON_ERROR(pcnt_new_channel(unit, &c1, &ca), T, "ch a");
    ESP_RETURN_ON_ERROR(pcnt_new_channel(unit, &c2, &cb), T, "ch b");
    /* full x4 decoding; contact bounce on one line cancels itself out */
    pcnt_channel_set_edge_action(ca, PCNT_CHANNEL_EDGE_ACTION_DECREASE, PCNT_CHANNEL_EDGE_ACTION_INCREASE);
    pcnt_channel_set_level_action(ca, PCNT_CHANNEL_LEVEL_ACTION_KEEP, PCNT_CHANNEL_LEVEL_ACTION_INVERSE);
    pcnt_channel_set_edge_action(cb, PCNT_CHANNEL_EDGE_ACTION_INCREASE, PCNT_CHANNEL_EDGE_ACTION_DECREASE);
    pcnt_channel_set_level_action(cb, PCNT_CHANNEL_LEVEL_ACTION_KEEP, PCNT_CHANNEL_LEVEL_ACTION_INVERSE);
    /* accum_count needs watch points at both limits to survive the hardware wrap */
    ESP_RETURN_ON_ERROR(pcnt_unit_add_watch_point(unit, LIMIT), T, "watch");
    ESP_RETURN_ON_ERROR(pcnt_unit_add_watch_point(unit, -LIMIT), T, "watch");
    ESP_RETURN_ON_ERROR(pcnt_unit_enable(unit), T, "enable");
    ESP_RETURN_ON_ERROR(pcnt_unit_clear_count(unit), T, "clear");
    return pcnt_unit_start(unit);
}

int encoder_delta(void)
{
    int now = last;
    pcnt_unit_get_count(unit, &now);
    int d = now - last;
    last = now;
    return d;
}

bool encoder_pressed(void) { return gpio_get_level(sw_pin) == 0; }
