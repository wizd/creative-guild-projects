/* Runs the real I2C drivers against behavioural models of the three chips (written from the datasheets). */
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "bh1750.h"
#include "bme280.h"
#include "i2c_bus.h"
#include "sh1106.h"

static int checks, fails;
#define CHECK(c) do { checks++; if (!(c)) { fails++; printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); } } while (0)

struct fake_dev { uint8_t addr; };
static struct fake_dev devs[128];
static unsigned now_ms;
static bool unplugged;
void vTaskDelay(unsigned ms) { now_ms += ms; }
esp_err_t i2c_bus_add(uint8_t addr, i2c_master_dev_handle_t *d) { devs[addr].addr = addr; *d = &devs[addr]; return ESP_OK; }

/* ---- BME280 ---- */
static uint8_t reg[256];
static unsigned bme_done;
static bool bme_hum_latched;
static void bme_reset(void)
{
    memset(reg, 0, sizeof reg);
    reg[0xD0] = 0x60;
    static const int16_t w[12] = {27504, 26435, -1000, (int16_t)36477, -10685, 3024, 2855, 140, -7, 15500, -14600, 6000};
    memcpy(reg + 0x88, w, sizeof w);
    reg[0xA1] = 75;
    static const uint8_t h[7] = {0x72, 0x01, 0x00, 0x13, 0x29, 0x03, 0x1E};
    memcpy(reg + 0xE1, h, sizeof h);
    static const uint8_t idle[8] = {0x80, 0, 0, 0x80, 0, 0, 0x80, 0};
    memcpy(reg + 0xF7, idle, sizeof idle);
    bme_hum_latched = false;
    bme_done = 0;
}
static void bme_write(uint8_t r, uint8_t v)
{
    reg[r] = v;
    if (r != 0xF4) return;
    bme_hum_latched = (reg[0xF2] & 7) != 0; /* ctrl_hum only takes effect with a ctrl_meas write */
    if ((v & 3) == 1) bme_done = now_ms + 17;
}
static uint8_t bme_reg(uint8_t r)
{
    bool busy = now_ms < bme_done;
    if (r == 0xF3) return busy ? 0x08 : 0;
    static const uint8_t data[8] = {0x65, 0x5A, 0xC0, 0x7E, 0xED, 0x00, 0x6E, 0x00}; /* adc_P 415148, adc_T 519888 */
    if (r >= 0xF7 && r <= 0xFE && bme_done && !busy && (r < 0xFD || bme_hum_latched)) return data[r - 0xF7];
    return reg[r];
}

/* ---- BH1750 ---- */
static bool bh_on;
static unsigned bh_done;

/* ---- SH1106: 132 x 64 RAM ---- */
static uint8_t ram[8][132];
static int page, col, data_bytes;
static bool panel_on, pump_on;
static void sh_cmd(const uint8_t *c, size_t n)
{
    for (size_t i = 0; i < n; i++) {
        uint8_t b = c[i];
        if ((b & 0xF0) == 0xB0) page = b & 0x0F;
        else if ((b & 0xF0) == 0x00) col = (col & 0xF0) | b;
        else if ((b & 0xF0) == 0x10) col = (col & 0x0F) | (b & 0x0F) << 4;
        else if (b == 0xAE || b == 0xAF) panel_on = b & 1;
        else if (b == 0xAD) pump_on = c[++i] == 0x8B;
        else if (b == 0xD5 || b == 0xA8 || b == 0xD3 || b == 0xDA || b == 0x81 || b == 0xD9 || b == 0xDB) i++;
        else CHECK(b == 0x40 || b == 0xA1 || b == 0xC8 || b == 0xA4 || b == 0xA6);
    }
}

esp_err_t i2c_master_transmit(i2c_master_dev_handle_t d, const uint8_t *w, size_t n, int ms)
{
    if (unplugged) return ESP_FAIL;
    if (d->addr == 0x76) {
        CHECK(n == 2);
        bme_write(w[0], w[1]);
    } else if (d->addr == 0x23) {
        CHECK(n == 1);
        if (w[0] == 0x01) bh_on = true;
        else if (w[0] == 0x20 && bh_on) bh_done = now_ms + 180;
        else CHECK(!"unexpected BH1750 opcode");
    } else if (d->addr == 0x3C) {
        if (w[0] == 0x00) sh_cmd(w + 1, n - 1);
        else {
            CHECK(w[0] == 0x40);
            for (size_t i = 1; i < n; i++) {
                CHECK(page < 8 && col < 132);
                ram[page][col++] = w[i];
                data_bytes++;
            }
        }
    }
    (void)ms;
    return ESP_OK;
}
esp_err_t i2c_master_receive(i2c_master_dev_handle_t d, uint8_t *r, size_t n, int ms)
{
    (void)ms;
    if (unplugged) return ESP_FAIL;
    CHECK(d->addr == 0x23 && n == 2 && now_ms >= bh_done);
    bh_on = false; /* one-time mode powers down */
    r[0] = 0x83; r[1] = 0x90; /* datasheet example: 0x8390 = 28067 lx */
    return ESP_OK;
}
esp_err_t i2c_master_transmit_receive(i2c_master_dev_handle_t d, const uint8_t *w, size_t n, uint8_t *r, size_t m, int ms)
{
    (void)ms;
    if (unplugged) return ESP_FAIL;
    CHECK(d->addr == 0x76 && n == 1);
    for (size_t i = 0; i < m; i++) r[i] = bme_reg((uint8_t)(w[0] + i));
    return ESP_OK;
}

static bool screen_is(const gfx_t *g)
{
    for (int p = 0; p < 8; p++) {
        if (memcmp(ram[p] + 2, g->px + p * GFX_W, GFX_W)) return false;
    }
    return true;
}

int main(void)
{
    float t, h, p, lux;
    bme_reset();
    for (int i = 0; i < 3; i++) {
        t = h = p = 0;
        CHECK(bme280_read(&t, &h, &p) == ESP_OK);
        CHECK(fabsf(t - 25.08f) < 0.01f && fabsf(p - 1006.53f) < 0.01f && h > 0 && h < 100);
        now_ms += 2000;
    }
    unplugged = true;
    CHECK(bme280_read(&t, &h, &p) != ESP_OK && bh1750_read(&lux) != ESP_OK);
    unplugged = false;
    bme_reset(); /* power-cycled chip: calibration and ctrl_hum must be set up again */
    CHECK(bme280_read(&t, &h, &p) == ESP_OK && !isnan(h) && fabsf(t - 25.08f) < 0.01f);
    unplugged = true;
    bme280_read(&t, &h, &p);
    unplugged = false;
    reg[0xD0] = 0x58; /* BMP280 sold as BME280 */
    CHECK(bme280_read(&t, &h, &p) == ESP_ERR_NOT_FOUND);

    CHECK(bh1750_read(&lux) == ESP_OK && fabsf(lux - 28066.7f) < 1);

    gfx_t g;
    memset(ram, 0xA5, sizeof ram); /* SH1106 RAM is random after power-up */
    gfx_clear(&g);
    gfx_text(&g, &font_big, 0, 16, "23.4");
    CHECK(sh1106_show(&g) == ESP_OK && panel_on && pump_on && screen_is(&g));
    data_bytes = 0;
    CHECK(sh1106_show(&g) == ESP_OK && data_bytes == 0); /* nothing changed, nothing sent */
    gfx_pixel(&g, 127, 63);
    CHECK(sh1106_show(&g) == ESP_OK && data_bytes == GFX_W && screen_is(&g)); /* only one row */
    CHECK(sh1106_power(false) == ESP_OK && !panel_on && sh1106_power(true) == ESP_OK && panel_on);
    unplugged = true;
    gfx_pixel(&g, 0, 0);
    CHECK(sh1106_show(&g) != ESP_OK);
    unplugged = false;
    memset(ram, 0xA5, sizeof ram);
    panel_on = false;
    CHECK(sh1106_show(&g) == ESP_OK && panel_on && screen_is(&g));

    printf("%d driver checks, %d failures\n", checks, fails);
    return fails != 0;
}
