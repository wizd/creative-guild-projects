#include "i2c_bus.h"

static i2c_master_bus_handle_t bus;

esp_err_t i2c_bus_init(int sda, int scl)
{
    const i2c_master_bus_config_t cfg = {
        .i2c_port = I2C_NUM_0,
        .sda_io_num = sda,
        .scl_io_num = scl,
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7,
        .flags.enable_internal_pullup = false, /* 4.7k on the board */
    };
    return i2c_new_master_bus(&cfg, &bus);
}

esp_err_t i2c_bus_add(uint8_t addr, i2c_master_dev_handle_t *dev)
{
    const i2c_device_config_t cfg = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address = addr,
        .scl_speed_hz = 400000,
    };
    return i2c_master_bus_add_device(bus, &cfg, dev);
}

esp_err_t i2c_bus_recover(void) { return i2c_master_bus_reset(bus); }
