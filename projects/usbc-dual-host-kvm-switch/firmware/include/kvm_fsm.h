#ifndef KVM_FSM_H
#define KVM_FSM_H

#include <stdbool.h>
#include <stdint.h>
#include "kvm_config.h"
#include "kvm_hal.h"

typedef enum {
    KVM_STATE_IDLE = 0,
    KVM_STATE_DISCONNECT_VBUS,
    KVM_STATE_ISOLATE_MUX,
    KVM_STATE_SWITCH_SELECT,
    KVM_STATE_REENUMERATE,
    KVM_STATE_FAULT
} kvm_state_t;

typedef struct {
    uint16_t vbus_off_ms;
    uint16_t discharge_ms;
    uint16_t settle_ms;
    uint16_t reenum_ms;
} kvm_timing_t;

typedef struct {
    uint32_t total_switches;
    uint32_t switches_to_a;
    uint32_t switches_to_b;
    uint32_t fault_count;
} kvm_stats_t;

typedef struct {
    const kvm_hal_t *hal;
    kvm_state_t state;
    kvm_host_t active_host;
    kvm_host_t target_host;
    uint32_t state_entered_ms;
    kvm_timing_t timing;
    kvm_stats_t stats;
    char alias_a[KVM_ALIAS_MAX_LEN + 1];
    char alias_b[KVM_ALIAS_MAX_LEN + 1];
    bool dirty_ui;
} kvm_fsm_t;

void kvm_fsm_init(kvm_fsm_t *fsm, const kvm_hal_t *hal, kvm_host_t initial_host);
void kvm_fsm_tick(kvm_fsm_t *fsm, uint32_t now_ms);

/* Returns true if transition accepted; false if busy, already on host, or in FAULT */
bool kvm_fsm_request_switch(kvm_fsm_t *fsm, kvm_host_t target, uint32_t now_ms);
bool kvm_fsm_request_toggle(kvm_fsm_t *fsm, uint32_t now_ms);

/* Clears FAULT latch if overcurrent pin has recovered */
bool kvm_fsm_clear_fault(kvm_fsm_t *fsm, uint32_t now_ms);

bool kvm_fsm_set_timing(kvm_fsm_t *fsm, const kvm_timing_t *timing);
bool kvm_fsm_set_alias(kvm_fsm_t *fsm, kvm_host_t host, const char *alias);

const char *kvm_state_name(kvm_state_t state);
uint8_t kvm_fsm_progress_pct(const kvm_fsm_t *fsm, uint32_t now_ms);

#endif /* KVM_FSM_H */
