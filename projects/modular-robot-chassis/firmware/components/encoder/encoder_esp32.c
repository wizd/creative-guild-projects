#include "encoder.h"
#include <stddef.h>
#include "driver/pulse_cnt.h"
#include "esp_err.h"
#include "esp_log.h"

static const char *TAG = "encoder";

#define PCNT_HIGH_LIMIT  10000
#define PCNT_LOW_LIMIT  -10000

static pcnt_unit_handle_t s_unit_l = NULL;
static pcnt_unit_handle_t s_unit_r = NULL;
static bool s_inv_l = false;
static bool s_inv_r = false;
static int64_t s_total_l = 0;
static int64_t s_total_r = 0;

static esp_err_t setup_quad_unit(int pin_a, int pin_b, uint32_t glitch_ns, pcnt_unit_handle_t *out_unit) {
    pcnt_unit_config_t unit_cfg = {
        .high_limit = PCNT_HIGH_LIMIT,
        .low_limit = PCNT_LOW_LIMIT,
    };
    pcnt_unit_handle_t unit = NULL;
    esp_err_t err = pcnt_new_unit(&unit_cfg, &unit);
    if (err != ESP_OK) return err;

    pcnt_glitch_filter_config_t filter_cfg = {
        .max_glitch_ns = glitch_ns > 0 ? glitch_ns : 1000,
    };
    ESP_ERROR_CHECK(pcnt_unit_set_glitch_filter(unit, &filter_cfg));

    pcnt_chan_config_t chan_a_cfg = {
        .edge_gpio_num = pin_a,
        .level_gpio_num = pin_b,
    };
    pcnt_channel_handle_t chan_a = NULL;
    ESP_ERROR_CHECK(pcnt_new_channel(unit, &chan_a_cfg, &chan_a));

    pcnt_chan_config_t chan_b_cfg = {
        .edge_gpio_num = pin_b,
        .level_gpio_num = pin_a,
    };
    pcnt_channel_handle_t chan_b = NULL;
    ESP_ERROR_CHECK(pcnt_new_channel(unit, &chan_b_cfg, &chan_b));

    /* Full 4x quadrature decoding */
    ESP_ERROR_CHECK(pcnt_channel_set_edge_action(chan_a, PCNT_CHANNEL_EDGE_ACTION_DECREASE, PCNT_CHANNEL_EDGE_ACTION_INCREASE));
    ESP_ERROR_CHECK(pcnt_channel_set_level_action(chan_a, PCNT_CHANNEL_LEVEL_ACTION_KEEP, PCNT_CHANNEL_LEVEL_ACTION_INVERSE));
    ESP_ERROR_CHECK(pcnt_channel_set_edge_action(chan_b, PCNT_CHANNEL_EDGE_ACTION_INCREASE, PCNT_CHANNEL_EDGE_ACTION_DECREASE));
    ESP_ERROR_CHECK(pcnt_channel_set_level_action(chan_b, PCNT_CHANNEL_LEVEL_ACTION_KEEP, PCNT_CHANNEL_LEVEL_ACTION_INVERSE));

    ESP_ERROR_CHECK(pcnt_unit_enable(unit));
    ESP_ERROR_CHECK(pcnt_unit_clear_count(unit));
    ESP_ERROR_CHECK(pcnt_unit_start(unit));

    *out_unit = unit;
    return ESP_OK;
}

int encoder_init(const encoder_cfg_t *cfg) {
    if (!cfg) return -1;
    s_inv_l = cfg->invert_left;
    s_inv_r = cfg->invert_right;
    s_total_l = 0;
    s_total_r = 0;

    if (setup_quad_unit(cfg->pin_l_a, cfg->pin_l_b, cfg->glitch_filter_ns, &s_unit_l) != ESP_OK) {
        return -1;
    }
    if (setup_quad_unit(cfg->pin_r_a, cfg->pin_r_b, cfg->glitch_filter_ns, &s_unit_r) != ESP_OK) {
        return -1;
    }
    ESP_LOGI(TAG, "Dual PCNT quadrature encoders initialized (L:%d/%d R:%d/%d)",
             cfg->pin_l_a, cfg->pin_l_b, cfg->pin_r_a, cfg->pin_r_b);
    return 0;
}

void encoder_read_deltas(int32_t *out_delta_left, int32_t *out_delta_right) {
    int count_l = 0;
    int count_r = 0;
    if (s_unit_l) {
        pcnt_unit_get_count(s_unit_l, &count_l);
        pcnt_unit_clear_count(s_unit_l);
    }
    if (s_unit_r) {
        pcnt_unit_get_count(s_unit_r, &count_r);
        pcnt_unit_clear_count(s_unit_r);
    }
    int32_t dl = s_inv_l ? -(int32_t)count_l : (int32_t)count_l;
    int32_t dr = s_inv_r ? -(int32_t)count_r : (int32_t)count_r;
    s_total_l += dl;
    s_total_r += dr;
    if (out_delta_left)  *out_delta_left = dl;
    if (out_delta_right) *out_delta_right = dr;
}

void encoder_get_totals(int64_t *out_total_left, int64_t *out_total_right) {
    if (out_total_left)  *out_total_left = s_total_l;
    if (out_total_right) *out_total_right = s_total_r;
}

void encoder_reset(void) {
    if (s_unit_l) pcnt_unit_clear_count(s_unit_l);
    if (s_unit_r) pcnt_unit_clear_count(s_unit_r);
    s_total_l = 0;
    s_total_r = 0;
}
