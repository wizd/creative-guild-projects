#include "kvm_fsm.h"
#include <string.h>

static void apply_idle_outputs(kvm_fsm_t *fsm) {
    fsm->hal->set_mux_select(fsm->active_host);
    fsm->hal->set_hub_reset(false);
    fsm->hal->set_mux_oe(true);
    fsm->hal->set_vbus_enable(true);
    fsm->hal->set_leds(fsm->active_host == KVM_HOST_A, fsm->active_host == KVM_HOST_B, false);
}

static void enter_fault(kvm_fsm_t *fsm, uint32_t now_ms) {
    if (fsm->state != KVM_STATE_FAULT) {
        fsm->stats.fault_count++;
    }
    fsm->state = KVM_STATE_FAULT;
    fsm->state_entered_ms = now_ms;
    fsm->hal->set_vbus_enable(false);
    fsm->hal->set_mux_oe(false);
    fsm->hal->set_hub_reset(true);
    fsm->hal->set_leds(false, false, true);
    fsm->dirty_ui = true;
}

void kvm_fsm_init(kvm_fsm_t *fsm, const kvm_hal_t *hal, kvm_host_t initial_host) {
    memset(fsm, 0, sizeof(*fsm));
    fsm->hal = hal;
    fsm->state = KVM_STATE_IDLE;
    fsm->active_host = initial_host;
    fsm->target_host = initial_host;
    fsm->timing.vbus_off_ms = KVM_DEFAULT_VBUS_OFF_MS;
    fsm->timing.discharge_ms = KVM_DEFAULT_DISCHARGE_MS;
    fsm->timing.settle_ms = KVM_DEFAULT_SETTLE_MS;
    fsm->timing.reenum_ms = KVM_DEFAULT_REENUM_MS;
    strncpy(fsm->alias_a, "MacBook Work", KVM_ALIAS_MAX_LEN);
    strncpy(fsm->alias_b, "Desktop Rig", KVM_ALIAS_MAX_LEN);
    fsm->dirty_ui = true;
    apply_idle_outputs(fsm);
}

bool kvm_fsm_request_switch(kvm_fsm_t *fsm, kvm_host_t target, uint32_t now_ms) {
    if (fsm->state != KVM_STATE_IDLE) {
        return false;
    }
    if (target == fsm->active_host) {
        return false;
    }
    fsm->target_host = target;
    fsm->state = KVM_STATE_DISCONNECT_VBUS;
    fsm->state_entered_ms = now_ms;
    /* Stage 1: cut downstream VBUS and assert hub reset cleanly */
    fsm->hal->set_vbus_enable(false);
    fsm->hal->set_hub_reset(true);
    fsm->hal->set_leds(target == KVM_HOST_A, target == KVM_HOST_B, false);
    fsm->dirty_ui = true;
    return true;
}

bool kvm_fsm_request_toggle(kvm_fsm_t *fsm, uint32_t now_ms) {
    kvm_host_t next = (fsm->active_host == KVM_HOST_A) ? KVM_HOST_B : KVM_HOST_A;
    return kvm_fsm_request_switch(fsm, next, now_ms);
}

bool kvm_fsm_clear_fault(kvm_fsm_t *fsm, uint32_t now_ms) {
    if (fsm->state != KVM_STATE_FAULT) {
        return true;
    }
    if (fsm->hal->read_oc_fault()) {
        return false; /* Overcurrent still physically asserted */
    }
    fsm->state = KVM_STATE_IDLE;
    fsm->state_entered_ms = now_ms;
    apply_idle_outputs(fsm);
    fsm->dirty_ui = true;
    return true;
}

void kvm_fsm_tick(kvm_fsm_t *fsm, uint32_t now_ms) {
    /* Hardware overcurrent monitor has highest priority */
    if (fsm->hal->read_oc_fault()) {
        if (fsm->state != KVM_STATE_FAULT) {
            enter_fault(fsm, now_ms);
        }
        return;
    }

    uint32_t elapsed = now_ms - fsm->state_entered_ms;

    switch (fsm->state) {
        case KVM_STATE_IDLE:
        case KVM_STATE_FAULT:
            break;

        case KVM_STATE_DISCONNECT_VBUS:
            if (elapsed >= fsm->timing.vbus_off_ms) {
                /* Stage 2: tri-state high-speed muxes so host sees clean detach */
                fsm->state = KVM_STATE_ISOLATE_MUX;
                fsm->state_entered_ms = now_ms;
                fsm->hal->set_mux_oe(false);
                fsm->dirty_ui = true;
            }
            break;

        case KVM_STATE_ISOLATE_MUX:
            if (elapsed >= fsm->timing.discharge_ms) {
                /* Stage 3: flip mux SEL while isolated (zero bus glitch) */
                fsm->state = KVM_STATE_SWITCH_SELECT;
                fsm->state_entered_ms = now_ms;
                fsm->hal->set_mux_select(fsm->target_host);
                fsm->dirty_ui = true;
            }
            break;

        case KVM_STATE_SWITCH_SELECT:
            if (elapsed >= fsm->timing.settle_ms) {
                /* Stage 4: release hub reset, re-enable mux OE and downstream VBUS */
                fsm->state = KVM_STATE_REENUMERATE;
                fsm->state_entered_ms = now_ms;
                fsm->hal->set_hub_reset(false);
                fsm->hal->set_mux_oe(true);
                fsm->hal->set_vbus_enable(true);
                fsm->dirty_ui = true;
            }
            break;

        case KVM_STATE_REENUMERATE:
            if (elapsed >= fsm->timing.reenum_ms) {
                fsm->active_host = fsm->target_host;
                fsm->stats.total_switches++;
                if (fsm->active_host == KVM_HOST_A) {
                    fsm->stats.switches_to_a++;
                } else {
                    fsm->stats.switches_to_b++;
                }
                fsm->state = KVM_STATE_IDLE;
                fsm->state_entered_ms = now_ms;
                apply_idle_outputs(fsm);
                fsm->dirty_ui = true;
            }
            break;
    }
}

bool kvm_fsm_set_timing(kvm_fsm_t *fsm, const kvm_timing_t *t) {
    if (!t) return false;
    if (t->vbus_off_ms < KVM_MIN_TIMING_MS || t->vbus_off_ms > KVM_MAX_TIMING_MS) return false;
    if (t->discharge_ms < KVM_MIN_TIMING_MS || t->discharge_ms > KVM_MAX_TIMING_MS) return false;
    if (t->settle_ms < KVM_MIN_TIMING_MS || t->settle_ms > KVM_MAX_TIMING_MS) return false;
    if (t->reenum_ms < KVM_MIN_TIMING_MS || t->reenum_ms > KVM_MAX_TIMING_MS) return false;
    fsm->timing = *t;
    return true;
}

bool kvm_fsm_set_alias(kvm_fsm_t *fsm, kvm_host_t host, const char *alias) {
    if (!alias || alias[0] == '\0') return false;
    char clean[KVM_ALIAS_MAX_LEN + 1];
    size_t out = 0;
    for (size_t i = 0; alias[i] != '\0' && out < KVM_ALIAS_MAX_LEN; ++i) {
        unsigned char c = (unsigned char)alias[i];
        /* Strip control chars, quotes and backslashes for safe JSON/OLED output */
        if (c < 0x20u || c == '"' || c == '\\') {
            continue;
        }
        clean[out++] = (char)c;
    }
    clean[out] = '\0';
    if (out == 0) return false;
    if (host == KVM_HOST_A) {
        memcpy(fsm->alias_a, clean, out + 1);
    } else {
        memcpy(fsm->alias_b, clean, out + 1);
    }
    fsm->dirty_ui = true;
    return true;
}

const char *kvm_state_name(kvm_state_t state) {
    switch (state) {
        case KVM_STATE_IDLE: return "IDLE";
        case KVM_STATE_DISCONNECT_VBUS: return "DISCONNECT_VBUS";
        case KVM_STATE_ISOLATE_MUX: return "ISOLATE_MUX";
        case KVM_STATE_SWITCH_SELECT: return "SWITCH_SELECT";
        case KVM_STATE_REENUMERATE: return "REENUMERATE";
        case KVM_STATE_FAULT: return "FAULT";
        default: return "UNKNOWN";
    }
}

uint8_t kvm_fsm_progress_pct(const kvm_fsm_t *fsm, uint32_t now_ms) {
    uint32_t total = (uint32_t)fsm->timing.vbus_off_ms + fsm->timing.discharge_ms
                   + fsm->timing.settle_ms + fsm->timing.reenum_ms;
    if (total == 0u || fsm->state == KVM_STATE_IDLE) return 100u;
    if (fsm->state == KVM_STATE_FAULT) return 0u;
    uint32_t elapsed = now_ms - fsm->state_entered_ms;
    uint32_t done = 0u;
    switch (fsm->state) {
        case KVM_STATE_DISCONNECT_VBUS:
            done = (elapsed > fsm->timing.vbus_off_ms) ? fsm->timing.vbus_off_ms : elapsed;
            break;
        case KVM_STATE_ISOLATE_MUX:
            done = fsm->timing.vbus_off_ms + ((elapsed > fsm->timing.discharge_ms) ? fsm->timing.discharge_ms : elapsed);
            break;
        case KVM_STATE_SWITCH_SELECT:
            done = (uint32_t)fsm->timing.vbus_off_ms + fsm->timing.discharge_ms
                 + ((elapsed > fsm->timing.settle_ms) ? fsm->timing.settle_ms : elapsed);
            break;
        case KVM_STATE_REENUMERATE:
            done = (uint32_t)fsm->timing.vbus_off_ms + fsm->timing.discharge_ms + fsm->timing.settle_ms
                 + ((elapsed > fsm->timing.reenum_ms) ? fsm->timing.reenum_ms : elapsed);
            break;
        default:
            break;
    }
    uint32_t pct = (done * 100u) / total;
    return (pct > 100u) ? 100u : (uint8_t)pct;
}
