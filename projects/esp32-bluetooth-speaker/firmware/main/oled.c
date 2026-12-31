// SPDX-License-Identifier: MIT
#include "oled.h"

#include <string.h>

#include "board_pins.h"
#include "driver/i2c_master.h"
#include "esp_check.h"
#include "esp_log.h"

#define TIMEOUT_MS 100
#define CTRL_CMD 0x00
#define CTRL_DATA 0x40

static const char *TAG = "oled";
static i2c_master_bus_handle_t s_bus;
static i2c_master_dev_handle_t s_dev;
static canvas_t s_shown; // last picture sent, only changed pages are transferred

static esp_err_t command(const uint8_t *cmd, size_t len)
{
    uint8_t buf[32] = {CTRL_CMD};
    memcpy(buf + 1, cmd, len);
    return i2c_master_transmit(s_dev, buf, len + 1, TIMEOUT_MS);
}

static esp_err_t send_page(const canvas_t *c, int page)
{
    const uint8_t window[] = {0x21, 0, CANVAS_W - 1, 0x22, page, page};
    ESP_RETURN_ON_ERROR(command(window, sizeof(window)), TAG, "window");
    uint8_t buf[1 + CANVAS_W] = {CTRL_DATA};
    memcpy(buf + 1, c->px[page], CANVAS_W);
    return i2c_master_transmit(s_dev, buf, sizeof(buf), TIMEOUT_MS);
}

static void disable(void)
{
    ESP_LOGW(TAG, "display stopped answering, disabled");
    i2c_master_bus_rm_device(s_dev);
    s_dev = NULL;
}

bool oled_init(void)
{
    static const uint8_t INIT[] = {
        0xAE,             // display off
        0xD5, 0x80,       // clock
        0xA8, 0x3F,       // 64 rows
        0xD3, 0x00, 0x40, // no offset
        0x8D, 0x14,       // charge pump on
        0x20, 0x00,       // horizontal addressing
        0xA1, 0xC8,       // connector at the top
        0xDA, 0x12, 0x81, 0x7F, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6,
    };
    static const uint8_t ON = 0xAF;

    const i2c_master_bus_config_t bus = {
        .i2c_port = I2C_NUM_0,
        .sda_io_num = PIN_I2C_SDA,
        .scl_io_num = PIN_I2C_SCL,
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7,
    };
    ESP_ERROR_CHECK(i2c_new_master_bus(&bus, &s_bus));

    uint8_t addr = 0x3C;
    if (i2c_master_probe(s_bus, addr, TIMEOUT_MS) != ESP_OK) {
        addr = 0x3D;
        if (i2c_master_probe(s_bus, addr, TIMEOUT_MS) != ESP_OK) {
            ESP_LOGI(TAG, "no display found, running without one");
            return false;
        }
    }
    const i2c_device_config_t dev = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address = addr,
        .scl_speed_hz = 400000,
    };
    ESP_ERROR_CHECK(i2c_master_bus_add_device(s_bus, &dev, &s_dev));

    esp_err_t err = command(INIT, sizeof(INIT));
    memset(&s_shown, 0, sizeof(s_shown));
    for (int p = 0; p < CANVAS_PAGES && err == ESP_OK; p++) {
        err = send_page(&s_shown, p);
    }
    if (err == ESP_OK) {
        err = command(&ON, 1);
    }
    if (err != ESP_OK) {
        disable();
        return false;
    }
    ESP_LOGI(TAG, "SSD1306 at 0x%02X", addr);
    return true;
}

void oled_flush(const canvas_t *c)
{
    for (int p = 0; p < CANVAS_PAGES && s_dev; p++) {
        if (memcmp(c->px[p], s_shown.px[p], CANVAS_W) == 0) {
            continue;
        }
        if (send_page(c, p) != ESP_OK) {
            disable();
            return;
        }
        memcpy(s_shown.px[p], c->px[p], CANVAS_W);
    }
}

void oled_off(void)
{
    static const uint8_t OFF = 0xAE;
    if (s_dev) {
        command(&OFF, 1);
    }
}
