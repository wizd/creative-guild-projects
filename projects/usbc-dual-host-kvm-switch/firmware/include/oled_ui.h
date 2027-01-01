#ifndef KVM_OLED_UI_H
#define KVM_OLED_UI_H

#include <stdint.h>
#include "kvm_config.h"
#include "kvm_fsm.h"

typedef struct {
    uint8_t fb[KVM_OLED_BUF_SIZE];
} kvm_oled_t;

void kvm_oled_clear(kvm_oled_t *oled);
void kvm_oled_set_pixel(kvm_oled_t *oled, uint8_t x, uint8_t y, bool on);
bool kvm_oled_get_pixel(const kvm_oled_t *oled, uint8_t x, uint8_t y);
void kvm_oled_draw_char(kvm_oled_t *oled, uint8_t x, uint8_t y, char ch);
void kvm_oled_draw_text(kvm_oled_t *oled, uint8_t x, uint8_t y, const char *text);
void kvm_oled_render_status(kvm_oled_t *oled, const kvm_fsm_t *fsm, uint32_t now_ms);

#endif /* KVM_OLED_UI_H */
