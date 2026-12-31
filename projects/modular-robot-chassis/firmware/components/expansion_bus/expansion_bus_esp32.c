#include "expansion_bus.h"
#include <stddef.h>
#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "driver/spi_master.h"
#include "driver/uart.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_err.h"
#include "esp_log.h"

static const char *TAG = "expansion_bus";

static i2c_master_bus_handle_t s_i2c_bus = NULL;
static adc_oneshot_unit_handle_t s_adc1 = NULL;
static int s_pin_led = -1;
static int s_pin_buzzer = -1;
static bool s_uart_ready = false;

int expansion_bus_init(const expansion_bus_cfg_t *cfg) {
    if (!cfg) return -1;
    s_pin_led = cfg->pin_status_led;
    s_pin_buzzer = cfg->pin_buzzer;

    /* 1. I2C0 Master Bus (shared by on-board PCF8574T + J_I2C expansion) */
    i2c_master_bus_config_t i2c_cfg = {
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .i2c_port = I2C_NUM_0,
        .scl_io_num = (gpio_num_t)cfg->pin_i2c_scl,
        .sda_io_num = (gpio_num_t)cfg->pin_i2c_sda,
        .glitch_ignore_cnt = 7,
        .flags.enable_internal_pullup = true,
    };
    ESP_ERROR_CHECK(i2c_new_master_bus(&i2c_cfg, &s_i2c_bus));

    /* 2. SPI3 (VSPI) Expansion Bus */
    spi_bus_config_t spi_cfg = {
        .mosi_io_num = cfg->pin_spi_mosi,
        .miso_io_num = cfg->pin_spi_miso,
        .sclk_io_num = cfg->pin_spi_sck,
        .quadwp_io_num = -1,
        .quadhd_io_num = -1,
        .max_transfer_sz = 4096,
    };
    ESP_ERROR_CHECK(spi_bus_initialize(SPI3_HOST, &spi_cfg, SPI_DMA_CH_AUTO));

    /* 3. UART2 Expansion Bus */
    uart_config_t uart_cfg = {
        .baud_rate = cfg->uart_baud > 0 ? cfg->uart_baud : 115200,
        .data_bits = UART_DATA_8_BITS,
        .parity = UART_PARITY_DISABLE,
        .stop_bits = UART_STOP_BITS_1,
        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,
        .source_clk = UART_SCLK_DEFAULT,
    };
    ESP_ERROR_CHECK(uart_driver_install(UART_NUM_2, 512, 512, 0, NULL, 0));
    ESP_ERROR_CHECK(uart_param_config(UART_NUM_2, &uart_cfg));
    ESP_ERROR_CHECK(uart_set_pin(UART_NUM_2, cfg->pin_uart_tx, cfg->pin_uart_rx,
                                 UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE));
    s_uart_ready = true;

    /* 4. ADC1_CH0 (GPIO36) Battery Voltage Monitor (WiFi safe) */
    adc_oneshot_unit_init_cfg_t adc_init_cfg = {
        .unit_id = ADC_UNIT_1,
    };
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&adc_init_cfg, &s_adc1));
    adc_oneshot_chan_cfg_t chan_cfg = {
        .bitwidth = ADC_BITWIDTH_12,
        .atten = ADC_ATTEN_DB_12,
    };
    ESP_ERROR_CHECK(adc_oneshot_config_channel(s_adc1, ADC_CHANNEL_0, &chan_cfg));

    /* 5. Status LED & Buzzer GPIO */
    uint64_t out_mask = 0;
    if (s_pin_led >= 0)    out_mask |= (1ULL << s_pin_led);
    if (s_pin_buzzer >= 0) out_mask |= (1ULL << s_pin_buzzer);
    if (out_mask) {
        gpio_config_t io_cfg = {
            .pin_bit_mask = out_mask,
            .mode = GPIO_MODE_OUTPUT,
            .pull_up_en = GPIO_PULLUP_DISABLE,
            .pull_down_en = GPIO_PULLDOWN_DISABLE,
            .intr_type = GPIO_INTR_DISABLE,
        };
        ESP_ERROR_CHECK(gpio_config(&io_cfg));
        expansion_set_status_led(false);
        expansion_set_buzzer(false);
    }

    ESP_LOGI(TAG, "Expansion buses ready (I2C0=%d/%d, SPI3=%d/%d/%d, UART2=%d/%d)",
             cfg->pin_i2c_sda, cfg->pin_i2c_scl,
             cfg->pin_spi_sck, cfg->pin_spi_miso, cfg->pin_spi_mosi,
             cfg->pin_uart_tx, cfg->pin_uart_rx);
    return 0;
}

void *expansion_get_i2c_bus(void) {
    return (void *)s_i2c_bus;
}

uint8_t expansion_i2c_scan(uint8_t *out_addrs, uint8_t max_addrs) {
    if (!s_i2c_bus || !out_addrs || max_addrs == 0) return 0;
    uint8_t found = 0;
    for (uint8_t addr = 0x08; addr <= 0x77 && found < max_addrs; ++addr) {
        if (i2c_master_probe(s_i2c_bus, addr, 15) == ESP_OK) {
            out_addrs[found++] = addr;
        }
    }
    return found;
}

int expansion_uart_write(const uint8_t *data, size_t len) {
    if (!s_uart_ready || !data || len == 0) return -1;
    return uart_write_bytes(UART_NUM_2, data, len);
}

int expansion_uart_read(uint8_t *buf, size_t max_len, uint32_t timeout_ms) {
    if (!s_uart_ready || !buf || max_len == 0) return -1;
    return uart_read_bytes(UART_NUM_2, buf, (uint32_t)max_len, timeout_ms);
}

float expansion_read_vbat(float divider_scale) {
    if (!s_adc1) return 0.0f;
    int sum = 0;
    for (int i = 0; i < 4; ++i) {
        int raw = 0;
        if (adc_oneshot_read(s_adc1, ADC_CHANNEL_0, &raw) == ESP_OK) {
            sum += raw;
        }
    }
    const float avg_raw = (float)sum * 0.25f;
    /* 12-bit ADC @ DB_12 attenuation (~3.15 V full-scale on ESP32) */
    const float v_pin = (avg_raw / 4095.0f) * 3.15f;
    return v_pin * divider_scale;
}

uint8_t expansion_vbat_to_pct(float vbat_v, float empty_v, float full_v) {
    if (vbat_v <= empty_v) return 0;
    if (vbat_v >= full_v)  return 100;
    return (uint8_t)(((vbat_v - empty_v) / (full_v - empty_v)) * 100.0f);
}

void expansion_set_status_led(bool on) {
    if (s_pin_led >= 0) gpio_set_level((gpio_num_t)s_pin_led, on ? 1 : 0);
}

void expansion_set_buzzer(bool on) {
    if (s_pin_buzzer >= 0) gpio_set_level((gpio_num_t)s_pin_buzzer, on ? 1 : 0);
}
