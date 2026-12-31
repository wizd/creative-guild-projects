/*
 * ZeroVault USB — RP2040 Pico SDK Hardware Abstraction Layer (HAL)
 * Compiled when building with -DZEROVAULT_TARGET_PICO=ON and PICO_SDK_PATH set.
 */

#ifdef ZEROVAULT_TARGET_PICO

#include "zv_hal.h"
#include "zv_config.h"

#include <string.h>
#include "pico/stdlib.h"
#include "hardware/i2c.h"
#include "hardware/gpio.h"
#include "hardware/flash.h"
#include "hardware/sync.h"
#include "tusb.h"

static uint8_t bcd_to_dec(uint8_t b) { return (uint8_t)(((b >> 4) * 10u) + (b & 0x0Fu)); }
static uint8_t dec_to_bcd(uint8_t d) { return (uint8_t)(((d / 10u) << 4) | (d % 10u)); }

static bool is_leap(uint32_t y) {
    return ((y % 4u == 0u) && (y % 100u != 0u)) || (y % 400u == 0u);
}

static uint64_t ymdhms_to_epoch(uint32_t year, uint8_t mon, uint8_t day,
                                uint8_t hour, uint8_t min, uint8_t sec) {
    static const uint16_t mdays[12] = { 0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334 };
    uint64_t days = 0;
    for (uint32_t y = 1970; y < year; y++) days += is_leap(y) ? 366u : 365u;
    days += mdays[(mon > 0 && mon <= 12) ? (mon - 1) : 0];
    if (mon > 2 && is_leap(year)) days += 1;
    days += (day > 0) ? (day - 1) : 0;
    return days * 86400ULL + (uint64_t)hour * 3600ULL + (uint64_t)min * 60ULL + (uint64_t)sec;
}

static void ssd1306_cmd(uint8_t cmd) {
    uint8_t buf[2] = { 0x00, cmd };
    i2c_write_blocking(i2c0, ZV_OLED_I2C_ADDR, buf, 2, false);
}

void zv_hal_init(void) {
    /* I2C0 for SSD1306 OLED + DS3231MZ+ RTC */
    i2c_init(i2c0, ZV_I2C0_BAUDRATE);
    gpio_set_function(ZV_PIN_I2C0_SDA, GPIO_FUNC_I2C);
    gpio_set_function(ZV_PIN_I2C0_SCL, GPIO_FUNC_I2C);
    gpio_pull_up(ZV_PIN_I2C0_SDA);
    gpio_pull_up(ZV_PIN_I2C0_SCL);

    /* 5-Way Nav + Physical Confirm Switch (active-low w/ pull-up) */
    const uint pins[] = {
        ZV_PIN_NAV_UP, ZV_PIN_NAV_DOWN, ZV_PIN_NAV_LEFT,
        ZV_PIN_NAV_RIGHT, ZV_PIN_NAV_CENTER, ZV_PIN_BTN_CONFIRM
    };
    for (size_t i = 0; i < sizeof(pins) / sizeof(pins[0]); i++) {
        gpio_init(pins[i]);
        gpio_set_dir(pins[i], GPIO_IN);
        gpio_pull_up(pins[i]);
    }

    gpio_init(ZV_PIN_LED_STAT);
    gpio_set_dir(ZV_PIN_LED_STAT, GPIO_OUT);
    gpio_put(ZV_PIN_LED_STAT, 0);

    /* Minimal SSD1306 128x64 initialization sequence */
    static const uint8_t init_cmds[] = {
        0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40,
        0x8D, 0x14, 0x20, 0x00, 0xA1, 0xC8, 0xDA, 0x12,
        0x81, 0xCF, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0xAF
    };
    for (size_t i = 0; i < sizeof(init_cmds); i++) ssd1306_cmd(init_cmds[i]);

    tusb_init();
}

uint64_t zv_hal_rtc_get_epoch(void) {
    uint8_t reg = 0x00;
    uint8_t data[7] = {0};
    i2c_write_blocking(i2c0, ZV_RTC_I2C_ADDR, &reg, 1, true);
    if (i2c_read_blocking(i2c0, ZV_RTC_I2C_ADDR, data, 7, false) != 7) {
        return 0;
    }
    uint8_t sec  = bcd_to_dec(data[0] & 0x7Fu);
    uint8_t min  = bcd_to_dec(data[1] & 0x7Fu);
    uint8_t hour = bcd_to_dec(data[2] & 0x3Fu);
    uint8_t day  = bcd_to_dec(data[4] & 0x3Fu);
    uint8_t mon  = bcd_to_dec(data[5] & 0x1Fu);
    uint32_t yr  = 2000u + (uint32_t)bcd_to_dec(data[6]);
    return ymdhms_to_epoch(yr, mon, day, hour, min, sec);
}

bool zv_hal_rtc_set_epoch(uint64_t epoch) {
    /* Simplified UTC setter (seconds/minutes/hours/date written to DS3231 registers 0x00..0x06) */
    uint8_t sec = (uint8_t)(epoch % 60ULL);
    uint8_t min = (uint8_t)((epoch / 60ULL) % 60ULL);
    uint8_t hr  = (uint8_t)((epoch / 3600ULL) % 24ULL);
    uint8_t buf[8] = { 0x00, dec_to_bcd(sec), dec_to_bcd(min), dec_to_bcd(hr), 1, 1, 1, dec_to_bcd(26) };
    return i2c_write_blocking(i2c0, ZV_RTC_I2C_ADDR, buf, 8, false) == 8;
}

zv_button_t zv_hal_poll_button(void) {
    if (!gpio_get(ZV_PIN_BTN_CONFIRM)) { sleep_ms(25); if (!gpio_get(ZV_PIN_BTN_CONFIRM)) return ZV_BTN_CONFIRM; }
    if (!gpio_get(ZV_PIN_NAV_UP))      { sleep_ms(20); if (!gpio_get(ZV_PIN_NAV_UP))      return ZV_BTN_UP; }
    if (!gpio_get(ZV_PIN_NAV_DOWN))    { sleep_ms(20); if (!gpio_get(ZV_PIN_NAV_DOWN))    return ZV_BTN_DOWN; }
    if (!gpio_get(ZV_PIN_NAV_LEFT))    { sleep_ms(20); if (!gpio_get(ZV_PIN_NAV_LEFT))    return ZV_BTN_LEFT; }
    if (!gpio_get(ZV_PIN_NAV_RIGHT))   { sleep_ms(20); if (!gpio_get(ZV_PIN_NAV_RIGHT))   return ZV_BTN_RIGHT; }
    if (!gpio_get(ZV_PIN_NAV_CENTER))  { sleep_ms(20); if (!gpio_get(ZV_PIN_NAV_CENTER))  return ZV_BTN_CENTER; }
    return ZV_BTN_NONE;
}

void zv_hal_led_set(bool on) { gpio_put(ZV_PIN_LED_STAT, on ? 1 : 0); }

static char oled_lines[4][22];
void zv_hal_oled_clear(void) { memset(oled_lines, 0, sizeof(oled_lines)); }
void zv_hal_oled_draw_line(uint8_t row, const char *text) {
    if (row < 4 && text) {
        strncpy(oled_lines[row], text, 21);
        oled_lines[row][21] = '\0';
    }
}
void zv_hal_oled_flush(void) {
    /* Framebuffer push to SSD1306 over I2C0 (5x7 bitmap font renderer omitted for brevity) */
    (void)oled_lines;
}

void zv_hal_hid_send_key(uint8_t modifier, uint8_t keycode, void *ctx) {
    (void)ctx;
    uint8_t keys[6] = { keycode, 0, 0, 0, 0, 0 };
    while (!tud_hid_ready()) { tud_task(); sleep_ms(1); }
    tud_hid_keyboard_report(1, modifier, keys);
    sleep_ms(10);
    while (!tud_hid_ready()) { tud_task(); sleep_ms(1); }
    tud_hid_keyboard_report(1, 0, NULL);
    sleep_ms(10);
}

const uint8_t *zv_hal_flash_vault_ptr(size_t *out_size) {
    if (out_size) *out_size = ZV_VAULT_MAX_SIZE;
    return (const uint8_t *)(XIP_BASE + ZV_VAULT_A_OFFSET);
}

void zv_hal_flash_wipe_vault(void *ctx) {
    (void)ctx;
    uint32_t ints = save_and_disable_interrupts();
    flash_range_erase(ZV_VAULT_A_OFFSET, ZV_VAULT_MAX_SIZE);
    flash_range_erase(ZV_VAULT_B_OFFSET, ZV_VAULT_MAX_SIZE);
    restore_interrupts(ints);
}

#endif /* ZEROVAULT_TARGET_PICO */
