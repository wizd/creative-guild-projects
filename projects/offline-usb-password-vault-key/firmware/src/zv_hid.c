#include "zv_hid.h"

/* ============================================================================
 * USB HID Usage Tables v1.12 (Section 10 — US ANSI Keyboard Layout)
 * ============================================================================ */

zv_status_t zv_hid_ascii_to_key(char c, zv_hid_key_t *out) {
    if (!out) return ZV_ERR_INVALID_ARG;
    out->modifier = ZV_HID_MOD_NONE;
    out->keycode = 0;

    if (c >= 'a' && c <= 'z') {
        out->keycode = (uint8_t)(0x04u + (uint8_t)(c - 'a'));
        return ZV_OK;
    }
    if (c >= 'A' && c <= 'Z') {
        out->modifier = ZV_HID_MOD_LSHIFT;
        out->keycode = (uint8_t)(0x04u + (uint8_t)(c - 'A'));
        return ZV_OK;
    }
    if (c >= '1' && c <= '9') {
        out->keycode = (uint8_t)(0x1Eu + (uint8_t)(c - '1'));
        return ZV_OK;
    }
    if (c == '0') {
        out->keycode = 0x27u;
        return ZV_OK;
    }

    switch (c) {
        case '\n': case '\r': out->keycode = ZV_HID_KEY_ENTER; return ZV_OK;
        case '\t': out->keycode = ZV_HID_KEY_TAB;   return ZV_OK;
        case ' ':  out->keycode = ZV_HID_KEY_SPACE; return ZV_OK;

        /* Unshifted symbols */
        case '-':  out->keycode = 0x2Du; return ZV_OK;
        case '=':  out->keycode = 0x2Eu; return ZV_OK;
        case '[':  out->keycode = 0x2Fu; return ZV_OK;
        case ']':  out->keycode = 0x30u; return ZV_OK;
        case '\\': out->keycode = 0x31u; return ZV_OK;
        case ';':  out->keycode = 0x33u; return ZV_OK;
        case '\'': out->keycode = 0x34u; return ZV_OK;
        case '`':  out->keycode = 0x35u; return ZV_OK;
        case ',':  out->keycode = 0x36u; return ZV_OK;
        case '.':  out->keycode = 0x37u; return ZV_OK;
        case '/':  out->keycode = 0x38u; return ZV_OK;

        /* Shifted top-row digits */
        case '!': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x1Eu; return ZV_OK;
        case '@': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x1Fu; return ZV_OK;
        case '#': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x20u; return ZV_OK;
        case '$': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x21u; return ZV_OK;
        case '%': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x22u; return ZV_OK;
        case '^': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x23u; return ZV_OK;
        case '&': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x24u; return ZV_OK;
        case '*': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x25u; return ZV_OK;
        case '(': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x26u; return ZV_OK;
        case ')': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x27u; return ZV_OK;

        /* Shifted punctuation */
        case '_': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x2Du; return ZV_OK;
        case '+': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x2Eu; return ZV_OK;
        case '{': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x2Fu; return ZV_OK;
        case '}': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x30u; return ZV_OK;
        case '|': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x31u; return ZV_OK;
        case ':': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x33u; return ZV_OK;
        case '"': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x34u; return ZV_OK;
        case '~': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x35u; return ZV_OK;
        case '<': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x36u; return ZV_OK;
        case '>': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x37u; return ZV_OK;
        case '?': out->modifier = ZV_HID_MOD_LSHIFT; out->keycode = 0x38u; return ZV_OK;

        default:
            return ZV_ERR_UNSUPPORTED_CHAR;
    }
}

zv_status_t zv_hid_type_string_guarded(const char *text,
                                       bool *physical_confirm_latched,
                                       zv_hid_emit_fn emit,
                                       void *ctx) {
    if (!text || !physical_confirm_latched || !emit) return ZV_ERR_INVALID_ARG;
    if (!(*physical_confirm_latched)) {
        return ZV_ERR_CONFIRM_REQUIRED;
    }

    /* Validate all characters before emitting a single keystroke */
    for (const char *p = text; *p != '\0'; p++) {
        zv_hid_key_t k;
        zv_status_t st = zv_hid_ascii_to_key(*p, &k);
        if (st != ZV_OK) {
            *physical_confirm_latched = false;
            return st;
        }
    }

    /* Consume the hardware confirmation latch immediately (single-use per press) */
    *physical_confirm_latched = false;

    for (const char *p = text; *p != '\0'; p++) {
        zv_hid_key_t k;
        (void)zv_hid_ascii_to_key(*p, &k);
        emit(k.modifier, k.keycode, ctx);
    }
    return ZV_OK;
}
