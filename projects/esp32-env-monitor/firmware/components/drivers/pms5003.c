#include "pms5003.h"
#include "driver/gpio.h"
#include "driver/uart.h"
#include "esp_check.h"

#define PORT UART_NUM_1

static pms_parser_t parser;
static int set_pin;

esp_err_t pms5003_init(int tx, int rx, int set, int reset)
{
    const uart_config_t cfg = {
        .baud_rate = 9600,
        .data_bits = UART_DATA_8_BITS,
        .parity = UART_PARITY_DISABLE,
        .stop_bits = UART_STOP_BITS_1,
        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,
        .source_clk = UART_SCLK_DEFAULT,
    };
    set_pin = set;
    /* 1 KiB holds about one second at line rate; the sensor sends at most ~160 bytes/s */
    ESP_RETURN_ON_ERROR(uart_driver_install(PORT, 1024, 0, 0, NULL, 0), "pms", "uart");
    ESP_RETURN_ON_ERROR(uart_param_config(PORT, &cfg), "pms", "uart cfg");
    ESP_RETURN_ON_ERROR(uart_set_pin(PORT, tx, rx, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE), "pms", "uart pins");
    gpio_set_level(set, 1);
    gpio_set_level(reset, 1);
    const gpio_config_t io = {.pin_bit_mask = 1ULL << set | 1ULL << reset, .mode = GPIO_MODE_OUTPUT};
    return gpio_config(&io);
}

void pms5003_power(bool on) { gpio_set_level(set_pin, on); }

bool pms5003_poll(pms_data_t *out)
{
    uint8_t buf[128];
    bool got = false;
    int n;
    while ((n = uart_read_bytes(PORT, buf, sizeof buf, 0)) > 0) {
        for (int i = 0; i < n; i++) got |= pms_feed(&parser, buf[i], out);
    }
    return got;
}
