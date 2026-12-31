#ifndef GUILD16_LED_STRIP_WS2812_H
#define GUILD16_LED_STRIP_WS2812_H

#include "clock_types.h"
#include "esp_err.h"

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct led_strip_ws2812_s *led_strip_ws2812_handle_t;

typedef struct {
    int gpio_num;            /* Data GPIO (default GPIO4 -> SN74AHCT1G125 -> WS2812B DIN) */
    uint16_t led_count;      /* Number of LEDs (256 for 16x16 matrix) */
    bool use_dma;            /* Enable RMT DMA on ESP32-S3 for flicker-free WiFi coexistence */
} led_strip_ws2812_config_t;

esp_err_t led_strip_ws2812_new(const led_strip_ws2812_config_t *config,
                               led_strip_ws2812_handle_t *ret_handle);

esp_err_t led_strip_ws2812_refresh(led_strip_ws2812_handle_t handle,
                                   const clock_rgb_t *physical_pixels,
                                   size_t count);

esp_err_t led_strip_ws2812_clear(led_strip_ws2812_handle_t handle);

esp_err_t led_strip_ws2812_del(led_strip_ws2812_handle_t handle);

#ifdef __cplusplus
}
#endif

#endif /* GUILD16_LED_STRIP_WS2812_H */
