/**
 * @file expansion_bus.h
 * @brief Modular I2C0 / SPI3 / UART2 expansion interfaces and 2S battery ADC monitor.
 */
#ifndef R150_EXPANSION_BUS_H
#define R150_EXPANSION_BUS_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    int pin_i2c_sda;
    int pin_i2c_scl;
    int pin_spi_sck;
    int pin_spi_miso;
    int pin_spi_mosi;
    int pin_spi_cs;
    int pin_uart_tx;
    int pin_uart_rx;
    int uart_baud;
    int pin_status_led;
    int pin_buzzer;
} expansion_bus_cfg_t;

int expansion_bus_init(const expansion_bus_cfg_t *cfg);
void *expansion_get_i2c_bus(void);
uint8_t expansion_i2c_scan(uint8_t *out_addrs, uint8_t max_addrs);
int expansion_uart_write(const uint8_t *data, size_t len);
int expansion_uart_read(uint8_t *buf, size_t max_len, uint32_t timeout_ms);
float expansion_read_vbat(float divider_scale);
uint8_t expansion_vbat_to_pct(float vbat_v, float empty_v, float full_v);
void expansion_set_status_led(bool on);
void expansion_set_buzzer(bool on);

#ifdef __cplusplus
}
#endif

#endif /* R150_EXPANSION_BUS_H */
