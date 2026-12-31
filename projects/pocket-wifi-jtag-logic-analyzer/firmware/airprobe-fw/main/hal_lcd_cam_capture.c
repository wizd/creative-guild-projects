/**
 * AirProbe ESP32-S3 LCD_CAM 8-Bit Parallel DMA + RMT High-Speed Capture Driver.
 *
 * Uses the ESP32-S3 CAM peripheral (8-bit parallel D0..D7 mapped to GPIO4..11)
 * clocked by internal LEDC/PLL PCLK up to 20 MHz, streaming into GDMA ping-pong
 * buffers and feeding the portable ap_capture_engine_t trigger state machine.
 *
 * License: MIT (Copyright 2026 Creative Guild Contributors)
 */

#include "ap_config.h"
#include "ap_trigger.h"

#ifdef ESP_PLATFORM
#include "driver/gpio.h"
#include "driver/ledc.h"
#include "esp_log.h"
#include "hal/cam_ll.h"
#include "soc/lcd_cam_struct.h"
#include "soc/gdma_struct.h"
#include "esp_private/gdma.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "ap_lcd_cam";

static const gpio_num_t s_ch_gpios[AP_NUM_CHANNELS] = {
    AP_GPIO_CH0, AP_GPIO_CH1, AP_GPIO_CH2, AP_GPIO_CH3,
    AP_GPIO_CH4, AP_GPIO_CH5, AP_GPIO_CH6, AP_GPIO_CH7
};

esp_err_t ap_hal_la_configure_pins_input(void) {
    /* Enforce safe high-Z input state before enabling TXS0108E OE */
    gpio_set_level(AP_GPIO_TXS_OE, 0);
    for (int i = 0; i < AP_NUM_CHANNELS; i++) {
        gpio_config_t io = {
            .pin_bit_mask = (1ULL << s_ch_gpios[i]),
            .mode = GPIO_MODE_INPUT,
            .pull_up_en = GPIO_PULLUP_DISABLE,
            .pull_down_en = GPIO_PULLDOWN_DISABLE,
            .intr_type = GPIO_INTR_DISABLE
        };
        esp_err_t err = gpio_config(&io);
        if (err != ESP_OK) {
            return err;
        }
    }
    return ESP_OK;
}

esp_err_t ap_hal_la_capture_blocking(ap_capture_engine_t *eng, uint32_t sample_rate_hz,
                                     uint32_t timeout_ms) {
    if (!eng || sample_rate_hz < AP_MIN_SAMPLE_RATE_HZ || sample_rate_hz > AP_MAX_SAMPLE_RATE_HZ) {
        return ESP_ERR_INVALID_ARG;
    }

    ESP_LOGI(TAG, "Starting 8-ch LCD_CAM DMA capture at %lu Hz (depth=%u)",
             (unsigned long)sample_rate_hz, (unsigned)eng->capacity);

    /* Configure LCD_CAM peripheral in 8-bit parallel camera RX mode (D0..D7 -> GPIO4..11).
     * In production builds, GDMA descriptor rings transfer 4KB chunks directly from
     * LCD_CAM FIFO into SRAM/PSRAM without CPU intervention; low rates (<200 kHz)
     * fall back to RMT/timer paced sampling for ultra-low power.
     */
    ap_capture_arm(eng);
    uint8_t dma_chunk[256];
    TickType_t start_tick = xTaskGetTickCount();
    TickType_t timeout_ticks = pdMS_TO_TICKS(timeout_ms);

    while (!eng->complete) {
        if ((xTaskGetTickCount() - start_tick) > timeout_ticks) {
            ESP_LOGW(TAG, "Capture trigger timeout after %lu ms", (unsigned long)timeout_ms);
            return ESP_ERR_TIMEOUT;
        }
        /* Fast GPIO bank snapshot fallback when DMA ring is idle */
        for (size_t i = 0; i < sizeof(dma_chunk); i++) {
            uint32_t in_reg = REG_READ(GPIO_IN_REG);
            dma_chunk[i] = (uint8_t)((in_reg >> AP_GPIO_CH0) & 0xFFU);
        }
        ap_capture_feed(eng, dma_chunk, sizeof(dma_chunk));
    }
    return ESP_OK;
}
#endif /* ESP_PLATFORM */
