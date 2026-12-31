#include "led_strip_ws2812.h"

#include "driver/rmt_encoder.h"
#include "driver/rmt_tx.h"
#include "esp_check.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"

#include <stdlib.h>
#include <string.h>

static const char *TAG = "ws2812_rmt";

/* 10 MHz RMT clock -> 1 tick = 100 ns */
#define WS2812_RMT_RESOLUTION_HZ 10000000u

typedef struct {
    rmt_encoder_t base;
    rmt_encoder_t *bytes_encoder;
    rmt_encoder_t *copy_encoder;
    int state;
    rmt_symbol_word_t reset_code;
} ws2812_encoder_t;

struct led_strip_ws2812_s {
    rmt_channel_handle_t tx_chan;
    rmt_encoder_handle_t encoder;
    uint16_t led_count;
    uint8_t *grb_buf;
};

static size_t ws2812_encode(rmt_encoder_t *encoder,
                            rmt_channel_handle_t channel,
                            const void *primary_data,
                            size_t data_size,
                            rmt_encode_state_t *ret_state)
{
    ws2812_encoder_t *ws = __containerof(encoder, ws2812_encoder_t, base);
    rmt_encode_state_t session_state = RMT_ENCODING_RESET;
    rmt_encode_state_t state = RMT_ENCODING_RESET;
    size_t encoded_symbols = 0;

    switch (ws->state) {
        case 0: /* Encode RGB/GRB pixel bytes */
            encoded_symbols += ws->bytes_encoder->encode(
                ws->bytes_encoder, channel, primary_data, data_size, &session_state);
            if (session_state & RMT_ENCODING_COMPLETE) {
                ws->state = 1;
            }
            if (session_state & RMT_ENCODING_MEM_FULL) {
                state |= RMT_ENCODING_MEM_FULL;
                goto out;
            }
            /* fall through */
        case 1: /* Append >= 80 us low reset pulse to latch WS2812B frame */
            encoded_symbols += ws->copy_encoder->encode(
                ws->copy_encoder, channel, &ws->reset_code, sizeof(ws->reset_code), &session_state);
            if (session_state & RMT_ENCODING_COMPLETE) {
                ws->state = 0;
                state |= RMT_ENCODING_COMPLETE;
            }
            if (session_state & RMT_ENCODING_MEM_FULL) {
                state |= RMT_ENCODING_MEM_FULL;
                goto out;
            }
            break;
        default:
            ws->state = 0;
            break;
    }

out:
    *ret_state = state;
    return encoded_symbols;
}

static esp_err_t ws2812_encoder_del(rmt_encoder_t *encoder)
{
    ws2812_encoder_t *ws = __containerof(encoder, ws2812_encoder_t, base);
    rmt_del_encoder(ws->bytes_encoder);
    rmt_del_encoder(ws->copy_encoder);
    free(ws);
    return ESP_OK;
}

static esp_err_t ws2812_encoder_reset(rmt_encoder_t *encoder)
{
    ws2812_encoder_t *ws = __containerof(encoder, ws2812_encoder_t, base);
    rmt_encoder_reset(ws->bytes_encoder);
    rmt_encoder_reset(ws->copy_encoder);
    ws->state = 0;
    return ESP_OK;
}

static esp_err_t create_ws2812_encoder(rmt_encoder_handle_t *ret_encoder)
{
    esp_err_t ret = ESP_OK;
    ws2812_encoder_t *ws = calloc(1, sizeof(ws2812_encoder_t));
    ESP_GOTO_ON_FALSE(ws, ESP_ERR_NO_MEM, err, TAG, "no mem for ws2812 encoder");

    ws->base.encode = ws2812_encode;
    ws->base.del = ws2812_encoder_del;
    ws->base.reset = ws2812_encoder_reset;

    /* WS2812B timing at 10 MHz (100 ns/tick):
     * Bit 0: 0.3 us HIGH (3 ticks) + 0.9 us LOW (9 ticks)
     * Bit 1: 0.6 us HIGH (6 ticks) + 0.6 us LOW (6 ticks)
     * Reset: > 80 us LOW (2 * 400 ticks = 80 us)
     */
    rmt_bytes_encoder_config_t bytes_cfg = {
        .bit0 = {
            .level0 = 1,
            .duration0 = 3,
            .level1 = 0,
            .duration1 = 9,
        },
        .bit1 = {
            .level0 = 1,
            .duration0 = 6,
            .level1 = 0,
            .duration1 = 6,
        },
        .flags = {
            .msb_first = 1,
        },
    };
    ESP_GOTO_ON_ERROR(rmt_new_bytes_encoder(&bytes_cfg, &ws->bytes_encoder),
                      err, TAG, "create bytes encoder failed");

    rmt_copy_encoder_config_t copy_cfg = {};
    ESP_GOTO_ON_ERROR(rmt_new_copy_encoder(&copy_cfg, &ws->copy_encoder),
                      err, TAG, "create copy encoder failed");

    ws->reset_code = (rmt_symbol_word_t){
        .level0 = 0,
        .duration0 = 400,
        .level1 = 0,
        .duration1 = 400,
    };

    *ret_encoder = &ws->base;
    return ESP_OK;

err:
    if (ws) {
        if (ws->bytes_encoder) {
            rmt_del_encoder(ws->bytes_encoder);
        }
        if (ws->copy_encoder) {
            rmt_del_encoder(ws->copy_encoder);
        }
        free(ws);
    }
    return ret;
}

esp_err_t led_strip_ws2812_new(const led_strip_ws2812_config_t *config,
                               led_strip_ws2812_handle_t *ret_handle)
{
    ESP_RETURN_ON_FALSE(config && ret_handle && config->led_count > 0,
                        ESP_ERR_INVALID_ARG, TAG, "invalid arguments");

    struct led_strip_ws2812_s *strip = calloc(1, sizeof(struct led_strip_ws2812_s));
    ESP_RETURN_ON_FALSE(strip, ESP_ERR_NO_MEM, TAG, "no mem for strip handle");

    strip->led_count = config->led_count;
    strip->grb_buf = calloc((size_t)config->led_count * 3u, sizeof(uint8_t));
    if (!strip->grb_buf) {
        free(strip);
        return ESP_ERR_NO_MEM;
    }

    rmt_tx_channel_config_t tx_cfg = {
        .clk_src = RMT_CLK_SRC_DEFAULT,
        .gpio_num = config->gpio_num,
        .mem_block_symbols = config->use_dma ? 1024 : 64,
        .resolution_hz = WS2812_RMT_RESOLUTION_HZ,
        .trans_queue_depth = 4,
        .flags = {
            .with_dma = config->use_dma ? 1u : 0u,
        },
    };

    esp_err_t ret = rmt_new_tx_channel(&tx_cfg, &strip->tx_chan);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "rmt_new_tx_channel failed: %s", esp_err_to_name(ret));
        free(strip->grb_buf);
        free(strip);
        return ret;
    }

    ret = create_ws2812_encoder(&strip->encoder);
    if (ret != ESP_OK) {
        rmt_del_channel(strip->tx_chan);
        free(strip->grb_buf);
        free(strip);
        return ret;
    }

    ret = rmt_enable(strip->tx_chan);
    if (ret != ESP_OK) {
        rmt_del_encoder(strip->encoder);
        rmt_del_channel(strip->tx_chan);
        free(strip->grb_buf);
        free(strip);
        return ret;
    }

    ESP_LOGI(TAG, "WS2812B RMT TX ready on GPIO %d (%u LEDs, DMA=%d)",
             config->gpio_num, (unsigned)config->led_count, (int)config->use_dma);
    *ret_handle = strip;
    return ESP_OK;
}

esp_err_t led_strip_ws2812_refresh(led_strip_ws2812_handle_t handle,
                                   const clock_rgb_t *physical_pixels,
                                   size_t count)
{
    ESP_RETURN_ON_FALSE(handle && physical_pixels, ESP_ERR_INVALID_ARG, TAG, "invalid args");

    size_t n = (count < handle->led_count) ? count : handle->led_count;
    for (size_t i = 0; i < n; ++i) {
        /* WS2812B wire order is Green, Red, Blue */
        handle->grb_buf[i * 3u + 0u] = physical_pixels[i].g;
        handle->grb_buf[i * 3u + 1u] = physical_pixels[i].r;
        handle->grb_buf[i * 3u + 2u] = physical_pixels[i].b;
    }

    rmt_transmit_config_t tx_config = {
        .loop_count = 0,
    };
    esp_err_t ret = rmt_transmit(handle->tx_chan,
                                 handle->encoder,
                                 handle->grb_buf,
                                 (size_t)handle->led_count * 3u,
                                 &tx_config);
    if (ret != ESP_OK) {
        return ret;
    }
    return rmt_tx_wait_all_done(handle->tx_chan, pdMS_TO_TICKS(100));
}

esp_err_t led_strip_ws2812_clear(led_strip_ws2812_handle_t handle)
{
    ESP_RETURN_ON_FALSE(handle, ESP_ERR_INVALID_ARG, TAG, "invalid handle");
    memset(handle->grb_buf, 0, (size_t)handle->led_count * 3u);
    rmt_transmit_config_t tx_config = {
        .loop_count = 0,
    };
    esp_err_t ret = rmt_transmit(handle->tx_chan,
                                 handle->encoder,
                                 handle->grb_buf,
                                 (size_t)handle->led_count * 3u,
                                 &tx_config);
    if (ret != ESP_OK) {
        return ret;
    }
    return rmt_tx_wait_all_done(handle->tx_chan, pdMS_TO_TICKS(100));
}

esp_err_t led_strip_ws2812_del(led_strip_ws2812_handle_t handle)
{
    if (!handle) {
        return ESP_OK;
    }
    rmt_disable(handle->tx_chan);
    rmt_del_encoder(handle->encoder);
    rmt_del_channel(handle->tx_chan);
    free(handle->grb_buf);
    free(handle);
    return ESP_OK;
}
