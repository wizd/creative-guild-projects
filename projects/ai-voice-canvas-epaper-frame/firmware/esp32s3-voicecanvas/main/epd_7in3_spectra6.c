#include "epd_7in3_spectra6.h"

#include "board_config.h"
#include "voicecanvas_protocol.h"
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "epd_s6";
static spi_device_handle_t s_epd_spi = NULL;

static void epd_send_cmd(uint8_t cmd) {
    gpio_set_level(VC_PIN_EPD_DC, 0);
    spi_transaction_t t = {
        .length = 8,
        .tx_buffer = &cmd,
    };
    spi_device_polling_transmit(s_epd_spi, &t);
}

static void epd_send_data(const uint8_t *data, size_t len) {
    if (len == 0) return;
    gpio_set_level(VC_PIN_EPD_DC, 1);
    const size_t chunk = 4096;
    for (size_t off = 0; off < len; off += chunk) {
        size_t n = (len - off > chunk) ? chunk : (len - off);
        spi_transaction_t t = {
            .length = n * 8,
            .tx_buffer = data + off,
        };
        spi_device_polling_transmit(s_epd_spi, &t);
    }
}

static void epd_send_byte(uint8_t val) {
    epd_send_data(&val, 1);
}

static esp_err_t epd_wait_busy(uint32_t timeout_ms) {
    uint32_t elapsed = 0;
    while (gpio_get_level(VC_PIN_EPD_BUSY) == 0) {
        vTaskDelay(pdMS_TO_TICKS(20));
        elapsed += 20;
        if (elapsed >= timeout_ms) {
            ESP_LOGE(TAG, "EPD BUSY timeout after %lu ms", (unsigned long)timeout_ms);
            return ESP_ERR_TIMEOUT;
        }
    }
    return ESP_OK;
}

esp_err_t epd_init_and_power_on(void) {
    gpio_config_t out_cfg = {
        .pin_bit_mask = (1ULL << VC_PIN_EPD_DC) | (1ULL << VC_PIN_EPD_RST) | (1ULL << VC_PIN_EPD_PWR_EN),
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    gpio_config(&out_cfg);

    gpio_config_t in_cfg = {
        .pin_bit_mask = (1ULL << VC_PIN_EPD_BUSY),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    gpio_config(&in_cfg);

    /* Enable PMOS Q1 (active-LOW) to power 7.3" E-Ink boost circuit */
    gpio_set_level(VC_PIN_EPD_PWR_EN, 0);
    vTaskDelay(pdMS_TO_TICKS(30));

    spi_bus_config_t buscfg = {
        .mosi_io_num = VC_PIN_EPD_MOSI,
        .miso_io_num = -1,
        .sclk_io_num = VC_PIN_EPD_SCLK,
        .quadwp_io_num = -1,
        .quadhd_io_num = -1,
        .max_transfer_sz = 4096,
    };
    esp_err_t err = spi_bus_initialize(SPI2_HOST, &buscfg, SPI_DMA_CH_AUTO);
    if (err != ESP_OK && err != ESP_ERR_INVALID_STATE) {
        return err;
    }

    spi_device_interface_config_t devcfg = {
        .clock_speed_hz = 10 * 1000 * 1000, /* 10 MHz */
        .mode = 0,
        .spics_io_num = VC_PIN_EPD_CS,
        .queue_size = 4,
    };
    ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST, &devcfg, &s_epd_spi));

    /* Hardware reset pulse */
    gpio_set_level(VC_PIN_EPD_RST, 1);
    vTaskDelay(pdMS_TO_TICKS(20));
    gpio_set_level(VC_PIN_EPD_RST, 0);
    vTaskDelay(pdMS_TO_TICKS(5));
    gpio_set_level(VC_PIN_EPD_RST, 1);
    vTaskDelay(pdMS_TO_TICKS(30));
    ESP_ERROR_CHECK(epd_wait_busy(5000));

    /* Spectra 6 7.3" 800x480 controller init sequence (CMDH/PWR/PSR/TRES/BTST/TCON) */
    epd_send_cmd(0xAA);
    const uint8_t cmdh[] = {0x49, 0x55, 0x20, 0x08, 0x09, 0x18};
    epd_send_data(cmdh, sizeof(cmdh));

    epd_send_cmd(0x01); /* PWRR */
    epd_send_byte(0x3F);

    epd_send_cmd(0x00); /* PSR: 800x480 landscape */
    const uint8_t psr[] = {0x5F, 0x69};
    epd_send_data(psr, sizeof(psr));

    epd_send_cmd(0x03); /* POFS */
    const uint8_t pofs[] = {0x00, 0x54, 0x00, 0x44};
    epd_send_data(pofs, sizeof(pofs));

    epd_send_cmd(0x05); /* BTST1 */
    const uint8_t btst1[] = {0x40, 0x1F, 0x1F, 0x2C};
    epd_send_data(btst1, sizeof(btst1));

    epd_send_cmd(0x06); /* BTST2 */
    const uint8_t btst2[] = {0x6F, 0x1F, 0x17, 0x49};
    epd_send_data(btst2, sizeof(btst2));

    epd_send_cmd(0x08); /* BTST3 */
    const uint8_t btst3[] = {0x6F, 0x1F, 0x1F, 0x22};
    epd_send_data(btst3, sizeof(btst3));

    epd_send_cmd(0x30); /* PLL */
    epd_send_byte(0x08);

    epd_send_cmd(0x50); /* CDI */
    epd_send_byte(0x3F);

    epd_send_cmd(0x60); /* TCON */
    const uint8_t tcon[] = {0x02, 0x00};
    epd_send_data(tcon, sizeof(tcon));

    epd_send_cmd(0x61); /* TRES: 800 (0x0320) x 480 (0x01E0) */
    const uint8_t tres[] = {0x03, 0x20, 0x01, 0xE0};
    epd_send_data(tres, sizeof(tres));

    epd_send_cmd(0xE3); /* PWS */
    epd_send_byte(0x2F);

    return ESP_OK;
}

esp_err_t epd_display_packed_frame(const uint8_t *packed_4bit_pixels, size_t len_bytes) {
    if (len_bytes != VC_EPD_PAYLOAD_BYTES) {
        ESP_LOGE(TAG, "Unexpected payload size: %u (expected %u)", (unsigned)len_bytes, (unsigned)VC_EPD_PAYLOAD_BYTES);
        return ESP_ERR_INVALID_SIZE;
    }

    ESP_LOGI(TAG, "Transferring %u bytes (800x480 4-bit Spectra 6) over SPI...", (unsigned)len_bytes);
    epd_send_cmd(0x10); /* DTM1: Start data transmission */
    epd_send_data(packed_4bit_pixels, len_bytes);

    epd_send_cmd(0x04); /* PON: Power ON charge pump */
    ESP_ERROR_CHECK(epd_wait_busy(5000));

    epd_send_cmd(0x12); /* DRF: Display Refresh (~18-25s for 6-color Spectra) */
    epd_send_byte(0x00);
    esp_err_t err = epd_wait_busy(35000);
    if (err != ESP_OK) return err;

    epd_send_cmd(0x02); /* POF: Power OFF high-voltage boost */
    epd_send_byte(0x00);
    return epd_wait_busy(5000);
}

void epd_deep_sleep_and_power_off(void) {
    if (s_epd_spi != NULL) {
        epd_send_cmd(0x07); /* DSLP */
        epd_send_byte(0xA5);
        vTaskDelay(pdMS_TO_TICKS(20));
        spi_bus_remove_device(s_epd_spi);
        s_epd_spi = NULL;
        spi_bus_free(SPI2_HOST);
    }
    /* Pull SPI & control pins LOW before cutting PMOS power to avoid back-powering through ESD diodes */
    gpio_set_level(VC_PIN_EPD_DC, 0);
    gpio_set_level(VC_PIN_EPD_RST, 0);
    gpio_set_level(VC_PIN_EPD_PWR_EN, 1); /* PMOS Q1 OFF -> 0 uA leakage */
}
