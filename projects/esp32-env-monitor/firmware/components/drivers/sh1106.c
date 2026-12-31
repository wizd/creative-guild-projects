#include "sh1106.h"
#include <string.h>
#include "i2c_bus.h"

#define ADDR 0x3C
#define COL_OFFSET 2 /* the 128 px panel sits in the middle of the 132 column RAM */

static i2c_master_dev_handle_t dev;
static bool ready;
static gfx_t shown;

static esp_err_t cmds(const uint8_t *c, size_t n)
{
    uint8_t b[32] = {0x00}; /* control byte: only commands follow */
    memcpy(b + 1, c, n);
    return i2c_master_transmit(dev, b, n + 1, I2C_TIMEOUT_MS);
}

static esp_err_t send_row(int page, const uint8_t *px)
{
    const uint8_t pos[] = {(uint8_t)(0xB0 | page), COL_OFFSET & 0x0F, 0x10 | COL_OFFSET >> 4};
    esp_err_t e = cmds(pos, sizeof pos);
    if (e != ESP_OK) return e;
    uint8_t b[1 + GFX_W] = {0x40}; /* control byte: only data follows */
    memcpy(b + 1, px, GFX_W);
    return i2c_master_transmit(dev, b, sizeof b, I2C_TIMEOUT_MS);
}

static esp_err_t setup(void)
{
    static const uint8_t init[] = {
        0xAE,       /* display off */
        0xD5, 0x80, /* clock */
        0xA8, 0x3F, /* 64 rows */
        0xD3, 0x00, /* no vertical offset */
        0x40,       /* start line 0 */
        0xAD, 0x8B, /* internal DC-DC on */
        0xA1, 0xC8, /* connector at the top */
        0xDA, 0x12, /* COM pins */
        0x81, 0x80, /* contrast */
        0xD9, 0x22, 0xDB, 0x35, /* pre-charge, VCOM */
        0xA4, 0xA6, /* show RAM, not inverted */
    };
    esp_err_t e;
    if (!dev && (e = i2c_bus_add(ADDR, &dev)) != ESP_OK) return e;
    if ((e = cmds(init, sizeof init)) != ESP_OK) return e;
    memset(&shown, 0, sizeof shown);
    for (int p = 0; p < GFX_H / 8; p++) {
        if ((e = send_row(p, shown.px + p * GFX_W)) != ESP_OK) return e;
    }
    const uint8_t on = 0xAF;
    if ((e = cmds(&on, 1)) != ESP_OK) return e;
    ready = true;
    return ESP_OK;
}

esp_err_t sh1106_show(const gfx_t *g)
{
    esp_err_t e = ready ? ESP_OK : setup();
    for (int p = 0; e == ESP_OK && p < GFX_H / 8; p++) {
        const uint8_t *row = g->px + p * GFX_W;
        if (memcmp(row, shown.px + p * GFX_W, GFX_W) == 0) continue;
        if ((e = send_row(p, row)) == ESP_OK) memcpy(shown.px + p * GFX_W, row, GFX_W);
    }
    if (e != ESP_OK) ready = false;
    return e;
}

esp_err_t sh1106_power(bool on)
{
    const uint8_t c = on ? 0xAF : 0xAE;
    return ready ? cmds(&c, 1) : ESP_ERR_INVALID_STATE;
}

esp_err_t sh1106_contrast(uint8_t level)
{
    const uint8_t c[] = {0x81, level};
    return ready ? cmds(c, 2) : ESP_ERR_INVALID_STATE;
}
