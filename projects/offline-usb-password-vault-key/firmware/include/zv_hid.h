#ifndef ZV_HID_H
#define ZV_HID_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "zv_config.h"

#ifdef __cplusplus
extern "C" {
#endif

/* USB HID Boot Keyboard Modifier Bits */
#define ZV_HID_MOD_NONE    0x00u
#define ZV_HID_MOD_LCTRL   0x01u
#define ZV_HID_MOD_LSHIFT  0x02u
#define ZV_HID_MOD_LALT    0x04u
#define ZV_HID_MOD_LGUI    0x08u

/* Standard USB HID Special Keycodes */
#define ZV_HID_KEY_ENTER   0x28u
#define ZV_HID_KEY_ESC     0x29u
#define ZV_HID_KEY_BKSP    0x2Au
#define ZV_HID_KEY_TAB     0x2Bu
#define ZV_HID_KEY_SPACE   0x2Cu

typedef struct {
    uint8_t modifier;
    uint8_t keycode;
} zv_hid_key_t;

/* Callback invoked for each key press+release event (implemented by TinyUSB on RP2040 or mock in tests) */
typedef void (*zv_hid_emit_fn)(uint8_t modifier, uint8_t keycode, void *ctx);

/* Map a single ASCII character ('\n', '\t', 0x20..0x7E) to US-ANSI USB-HID modifier + keycode */
zv_status_t zv_hid_ascii_to_key(char c, zv_hid_key_t *out);

/* Type an ASCII string ONLY when physical_confirm_latched is true; automatically clears the latch */
zv_status_t zv_hid_type_string_guarded(const char *text,
                                       bool *physical_confirm_latched,
                                       zv_hid_emit_fn emit,
                                       void *ctx);

#ifdef __cplusplus
}
#endif

#endif /* ZV_HID_H */
