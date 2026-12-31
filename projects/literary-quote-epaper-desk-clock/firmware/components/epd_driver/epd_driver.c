#include "epd_driver.h"
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "qc_epd";
static spi_device_handle_t s_spi = NULL;

static void epd_cmd(uint8_t cmd) {
    gpio_set_level(QC_PIN_EPD_DC, 0);
    spi_transaction_t t = {.length = 8, .tx_buffer = &cmd};
    spi_device_polling_transmit(s_spi, &t);
}

static void epd_data(const uint8_t *data, size_t len) {
    if (!len) return;
    gpio_set_level(QC_PIN_EPD_DC, 1);
    spi_transaction_t t = {.length = len * 8, .tx_buffer = data};
    spi_device_polling_transmit(s_spi, &t);
}

static void epd_wait_busy(uint32_t timeout_ms) {
    uint32_t elapsed = 0;
    while (gpio_get_level(QC_PIN_EPD_BUSY) == 1 && elapsed < timeout_ms) {
        vTaskDelay(pdMS_TO_TICKS(10));
        elapsed += 10;
    }
}

int qc_epd_power_on(void) {
    gpio_config_t io = {
        .pin_bit_mask = (1ULL << QC_PIN_EPD_PWR_EN) | (1ULL << QC_PIN_EPD_DC),
        .mode = GPIO_MODE_OUTPUT,
    };
    gpio_config(&io);
    gpio_config_t busy_io = {
        .pin_bit_mask = (1ULL << QC_PIN_EPD_BUSY),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
    };
    gpio_config(&busy_io);

    /* Enable high-side P-MOSFET Q2; hardware RC on EPD_RST_RC provides clean 10ms POR */
    gpio_set_level(QC_PIN_EPD_PWR_EN, 0);
    vTaskDelay(pdMS_TO_TICKS(20));

    if (!s_spi) {
        spi_bus_config_t buscfg = {
            .mosi_io_num = QC_PIN_EPD_MOSI,
            .miso_io_num = -1,
            .sclk_io_num = QC_PIN_EPD_SCK,
            .quadwp_io_num = -1,
            .quadhd_io_num = -1,
            .max_transfer_sz = 16000,
        };
        spi_bus_initialize(SPI2_HOST, &buscfg, SPI_DMA_CH_AUTO);
        spi_device_interface_config_t devcfg = {
            .clock_speed_hz = 10 * 1000 * 1000,
            .mode = 0,
            .spics_io_num = QC_PIN_EPD_CS,
            .queue_size = 4,
        };
        spi_bus_add_device(SPI2_HOST, &devcfg, &s_spi);
    }
    return 0;
}

int qc_epd_init_panel(bool partial_mode) {
    /* SSD1683 / GDEY042T81 4.2" 400x300 init sequence */
    epd_cmd(0x12); /* SWRESET */
    epd_wait_busy(500);

    const uint8_t drv_out[3] = {0x2B, 0x01, 0x00}; /* 300 gates (0x012B + 1) */
    epd_cmd(0x01); epd_data(drv_out, 3);

    const uint8_t data_entry = 0x03; /* X inc, Y inc */
    epd_cmd(0x11); epd_data(&data_entry, 1);

    const uint8_t ram_x[2] = {0x00, 0x31}; /* 0..49 bytes = 400 px */
    const uint8_t ram_y[4] = {0x00, 0x00, 0x2B, 0x01}; /* 0..299 lines */
    epd_cmd(0x44); epd_data(ram_x, 2);
    epd_cmd(0x45); epd_data(ram_y, 4);

    const uint8_t border = partial_mode ? 0x80 : 0x01;
    epd_cmd(0x3C); epd_data(&border, 1);

    const uint8_t temp_sel = 0x80; /* Internal temperature sensor */
    epd_cmd(0x18); epd_data(&temp_sel, 1);
    return 0;
}

int qc_epd_push_frame(const uint8_t *fb_1bit, size_t len, bool full_refresh) {
    if (!fb_1bit || len != 15000) return -1;
    const uint8_t x0 = 0x00;
    const uint8_t y0[2] = {0x00, 0x00};
    epd_cmd(0x4E); epd_data(&x0, 1);
    epd_cmd(0x4F); epd_data(y0, 2);

    epd_cmd(0x24); /* Write B/W RAM */
    epd_data(fb_1bit, len);

    const uint8_t upd_ctrl = full_refresh ? 0xF7 : 0xFF; /* Full vs Fast Partial LUT */
    epd_cmd(0x22); epd_data(&upd_ctrl, 1);
    epd_cmd(0x20); /* Master Activation */
    epd_wait_busy(full_refresh ? 4000 : 1200);
    ESP_LOGI(TAG, "EPD frame pushed (%s refresh)", full_refresh ? "full" : "partial");
    return 0;
}

void qc_epd_deep_sleep(void) {
    const uint8_t mode = 0x01;
    epd_cmd(0x10); epd_data(&mode, 1);
    vTaskDelay(pdMS_TO_TICKS(5));
}

void qc_epd_power_off(void) {
    /* Cut EPD_3V3 rail completely via Q2 (0 uA panel leakage during ESP32 deep sleep) */
    gpio_set_level(QC_PIN_EPD_PWR_EN, 1);
}
