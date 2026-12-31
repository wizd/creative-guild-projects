#ifndef ZV_HAL_H
#define ZV_HAL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef enum {
    ZV_BTN_NONE = 0,
    ZV_BTN_UP,
    ZV_BTN_DOWN,
    ZV_BTN_LEFT,
    ZV_BTN_RIGHT,
    ZV_BTN_CENTER,
    ZV_BTN_CONFIRM
} zv_button_t;

void zv_hal_init(void);
uint64_t zv_hal_rtc_get_epoch(void);
bool zv_hal_rtc_set_epoch(uint64_t epoch);
zv_button_t zv_hal_poll_button(void);
void zv_hal_led_set(bool on);
void zv_hal_oled_clear(void);
void zv_hal_oled_draw_line(uint8_t row, const char *text);
void zv_hal_oled_flush(void);
void zv_hal_hid_send_key(uint8_t modifier, uint8_t keycode, void *ctx);
const uint8_t *zv_hal_flash_vault_ptr(size_t *out_size);
void zv_hal_flash_wipe_vault(void *ctx);

#endif /* ZV_HAL_H */
