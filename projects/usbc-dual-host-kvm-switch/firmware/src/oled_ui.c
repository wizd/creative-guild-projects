#include "oled_ui.h"
#include <ctype.h>
#include <stdio.h>
#include <string.h>

/* Compact 5x7 uppercase/digits/symbols bitmap font (5 columns per glyph) */
static void get_glyph_5x7(char ch, uint8_t out[5]) {
    unsigned char u = (unsigned char)toupper((unsigned char)ch);
    memset(out, 0, 5);
    switch (u) {
        case 'A': out[0]=0x7E; out[1]=0x11; out[2]=0x11; out[3]=0x11; out[4]=0x7E; break;
        case 'B': out[0]=0x7F; out[1]=0x49; out[2]=0x49; out[3]=0x49; out[4]=0x36; break;
        case 'C': out[0]=0x3E; out[1]=0x41; out[2]=0x41; out[3]=0x41; out[4]=0x22; break;
        case 'D': out[0]=0x7F; out[1]=0x41; out[2]=0x41; out[3]=0x22; out[4]=0x1C; break;
        case 'E': out[0]=0x7F; out[1]=0x49; out[2]=0x49; out[3]=0x49; out[4]=0x41; break;
        case 'F': out[0]=0x7F; out[1]=0x09; out[2]=0x09; out[3]=0x09; out[4]=0x01; break;
        case 'G': out[0]=0x3E; out[1]=0x41; out[2]=0x49; out[3]=0x49; out[4]=0x7A; break;
        case 'H': out[0]=0x7F; out[1]=0x08; out[2]=0x08; out[3]=0x08; out[4]=0x7F; break;
        case 'I': out[0]=0x00; out[1]=0x41; out[2]=0x7F; out[3]=0x41; out[4]=0x00; break;
        case 'J': out[0]=0x20; out[1]=0x40; out[2]=0x41; out[3]=0x3F; out[4]=0x01; break;
        case 'K': out[0]=0x7F; out[1]=0x08; out[2]=0x14; out[3]=0x22; out[4]=0x41; break;
        case 'L': out[0]=0x7F; out[1]=0x40; out[2]=0x40; out[3]=0x40; out[4]=0x40; break;
        case 'M': out[0]=0x7F; out[1]=0x02; out[2]=0x0C; out[3]=0x02; out[4]=0x7F; break;
        case 'N': out[0]=0x7F; out[1]=0x04; out[2]=0x08; out[3]=0x10; out[4]=0x7F; break;
        case 'O': out[0]=0x3E; out[1]=0x41; out[2]=0x41; out[3]=0x41; out[4]=0x3E; break;
        case 'P': out[0]=0x7F; out[1]=0x09; out[2]=0x09; out[3]=0x09; out[4]=0x06; break;
        case 'Q': out[0]=0x3E; out[1]=0x41; out[2]=0x51; out[3]=0x21; out[4]=0x5E; break;
        case 'R': out[0]=0x7F; out[1]=0x09; out[2]=0x19; out[3]=0x29; out[4]=0x46; break;
        case 'S': out[0]=0x46; out[1]=0x49; out[2]=0x49; out[3]=0x49; out[4]=0x31; break;
        case 'T': out[0]=0x01; out[1]=0x01; out[2]=0x7F; out[3]=0x01; out[4]=0x01; break;
        case 'U': out[0]=0x3F; out[1]=0x40; out[2]=0x40; out[3]=0x40; out[4]=0x3F; break;
        case 'V': out[0]=0x1F; out[1]=0x20; out[2]=0x40; out[3]=0x20; out[4]=0x1F; break;
        case 'W': out[0]=0x3F; out[1]=0x40; out[2]=0x38; out[3]=0x40; out[4]=0x3F; break;
        case 'X': out[0]=0x63; out[1]=0x14; out[2]=0x08; out[3]=0x14; out[4]=0x63; break;
        case 'Y': out[0]=0x07; out[1]=0x08; out[2]=0x70; out[3]=0x08; out[4]=0x07; break;
        case 'Z': out[0]=0x61; out[1]=0x51; out[2]=0x49; out[3]=0x45; out[4]=0x43; break;
        case '0': out[0]=0x3E; out[1]=0x51; out[2]=0x49; out[3]=0x45; out[4]=0x3E; break;
        case '1': out[0]=0x00; out[1]=0x42; out[2]=0x7F; out[3]=0x40; out[4]=0x00; break;
        case '2': out[0]=0x42; out[1]=0x61; out[2]=0x51; out[3]=0x49; out[4]=0x46; break;
        case '3': out[0]=0x21; out[1]=0x41; out[2]=0x45; out[3]=0x4B; out[4]=0x31; break;
        case '4': out[0]=0x18; out[1]=0x14; out[2]=0x12; out[3]=0x7F; out[4]=0x10; break;
        case '5': out[0]=0x27; out[1]=0x45; out[2]=0x45; out[3]=0x45; out[4]=0x39; break;
        case '6': out[0]=0x3C; out[1]=0x4A; out[2]=0x49; out[3]=0x49; out[4]=0x30; break;
        case '7': out[0]=0x01; out[1]=0x71; out[2]=0x09; out[3]=0x05; out[4]=0x03; break;
        case '8': out[0]=0x36; out[1]=0x49; out[2]=0x49; out[3]=0x49; out[4]=0x36; break;
        case '9': out[0]=0x06; out[1]=0x49; out[2]=0x49; out[3]=0x29; out[4]=0x1E; break;
        case '-': out[0]=0x08; out[1]=0x08; out[2]=0x08; out[3]=0x08; out[4]=0x08; break;
        case ':': out[0]=0x00; out[1]=0x36; out[2]=0x36; out[3]=0x00; out[4]=0x00; break;
        case '!': out[0]=0x00; out[1]=0x00; out[2]=0x5F; out[3]=0x00; out[4]=0x00; break;
        case '>': out[0]=0x41; out[1]=0x22; out[2]=0x14; out[3]=0x08; out[4]=0x00; break;
        case '#': out[0]=0x14; out[1]=0x7F; out[2]=0x14; out[3]=0x7F; out[4]=0x14; break;
        case ' ': break;
        default:  out[0]=0x7F; out[1]=0x41; out[2]=0x41; out[3]=0x41; out[4]=0x7F; break;
    }
}

void kvm_oled_clear(kvm_oled_t *oled) {
    memset(oled->fb, 0, sizeof(oled->fb));
}

void kvm_oled_set_pixel(kvm_oled_t *oled, uint8_t x, uint8_t y, bool on) {
    if (x >= KVM_OLED_WIDTH || y >= KVM_OLED_HEIGHT) return;
    uint16_t idx = (uint16_t)(y / 8u) * KVM_OLED_WIDTH + x;
    uint8_t mask = (uint8_t)(1u << (y % 8u));
    if (on) {
        oled->fb[idx] |= mask;
    } else {
        oled->fb[idx] &= (uint8_t)(~mask);
    }
}

bool kvm_oled_get_pixel(const kvm_oled_t *oled, uint8_t x, uint8_t y) {
    if (x >= KVM_OLED_WIDTH || y >= KVM_OLED_HEIGHT) return false;
    uint16_t idx = (uint16_t)(y / 8u) * KVM_OLED_WIDTH + x;
    return (oled->fb[idx] & (uint8_t)(1u << (y % 8u))) != 0u;
}

void kvm_oled_draw_char(kvm_oled_t *oled, uint8_t x, uint8_t y, char ch) {
    uint8_t cols[5];
    get_glyph_5x7(ch, cols);
    for (uint8_t c = 0; c < 5; ++c) {
        for (uint8_t r = 0; r < 7; ++r) {
            if (cols[c] & (1u << r)) {
                kvm_oled_set_pixel(oled, (uint8_t)(x + c), (uint8_t)(y + r), true);
            }
        }
    }
}

void kvm_oled_draw_text(kvm_oled_t *oled, uint8_t x, uint8_t y, const char *text) {
    uint8_t cur_x = x;
    for (size_t i = 0; text[i] != '\0' && (cur_x + 5u) < KVM_OLED_WIDTH; ++i) {
        kvm_oled_draw_char(oled, cur_x, y, text[i]);
        cur_x = (uint8_t)(cur_x + 6u);
    }
}

void kvm_oled_render_status(kvm_oled_t *oled, const kvm_fsm_t *fsm, uint32_t now_ms) {
    kvm_oled_clear(oled);

    /* Top border divider */
    for (uint8_t x = 0; x < KVM_OLED_WIDTH; ++x) {
        kvm_oled_set_pixel(oled, x, 10, true);
    }

    if (fsm->state == KVM_STATE_FAULT) {
        kvm_oled_draw_text(oled, 2, 1, "!! OVERCURRENT !!");
        kvm_oled_draw_text(oled, 2, 14, "VBUS CUT - CHECK USB");
        kvm_oled_draw_text(oled, 2, 23, "HOLD BTN 2S TO RESET");
        return;
    }

    char header[32];
    snprintf(
        header, sizeof(header), "HOST %s  #%lu",
        (fsm->active_host == KVM_HOST_A) ? "A" : "B",
        (unsigned long)fsm->stats.total_switches
    );
    kvm_oled_draw_text(oled, 2, 1, header);

    const char *alias = (fsm->active_host == KVM_HOST_A) ? fsm->alias_a : fsm->alias_b;
    kvm_oled_draw_text(oled, 2, 13, alias);

    if (fsm->state == KVM_STATE_IDLE) {
        kvm_oled_draw_text(oled, 2, 23, "USB3 4-PORT READY");
    } else {
        /* Draw progress bar during safe disconnect-delay-reenumerate transition */
        uint8_t pct = kvm_fsm_progress_pct(fsm, now_ms);
        uint8_t bar_w = (uint8_t)((pct * 120u) / 100u);
        for (uint8_t x = 4; x < 124; ++x) {
            kvm_oled_set_pixel(oled, x, 24, true);
            kvm_oled_set_pixel(oled, x, 30, true);
        }
        for (uint8_t y = 24; y <= 30; ++y) {
            kvm_oled_set_pixel(oled, 4, y, true);
            kvm_oled_set_pixel(oled, 123, y, true);
        }
        for (uint8_t x = 5; x < (uint8_t)(5 + bar_w) && x < 123; ++x) {
            for (uint8_t y = 25; y <= 29; ++y) {
                kvm_oled_set_pixel(oled, x, y, true);
            }
        }
    }
}
