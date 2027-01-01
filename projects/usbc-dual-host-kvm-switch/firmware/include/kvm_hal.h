#ifndef KVM_HAL_H
#define KVM_HAL_H

#include <stdbool.h>
#include <stdint.h>

typedef enum {
    KVM_HOST_A = 0,
    KVM_HOST_B = 1
} kvm_host_t;

typedef struct {
    void (*set_mux_select)(kvm_host_t host);
    void (*set_mux_oe)(bool enabled);
    void (*set_hub_reset)(bool in_reset);
    void (*set_vbus_enable)(bool enabled);
    void (*set_leds)(bool host_a, bool host_b, bool fault);
    bool (*read_oc_fault)(void);
    bool (*read_btn_main)(void);
    bool (*read_btn_ext)(void);
    uint32_t (*millis)(void);
    void (*oled_flush)(const uint8_t *fb, uint16_t len);
} kvm_hal_t;

#endif /* KVM_HAL_H */
