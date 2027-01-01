#include "cdc_proto.h"
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static bool starts_with_ci(const char *s, const char *prefix) {
    while (*prefix) {
        if (toupper((unsigned char)*s) != toupper((unsigned char)*prefix)) {
            return false;
        }
        s++;
        prefix++;
    }
    return true;
}

static const char *skip_spaces(const char *s) {
    while (*s == ' ' || *s == '\t') s++;
    return s;
}

size_t kvm_cdc_handle_line(
    kvm_fsm_t *fsm,
    const char *line,
    uint32_t now_ms,
    char *resp_buf,
    size_t resp_cap
) {
    if (!fsm || !line || !resp_buf || resp_cap == 0) {
        return 0;
    }

    /* Trim leading whitespace and copy to bounded buffer without trailing CR/LF */
    char buf[KVM_CDC_LINE_MAX];
    const char *p = skip_spaces(line);
    size_t len = 0;
    while (p[len] != '\0' && p[len] != '\r' && p[len] != '\n' && len < sizeof(buf) - 1) {
        buf[len] = p[len];
        len++;
    }
    while (len > 0 && (buf[len - 1] == ' ' || buf[len - 1] == '\t')) {
        len--;
    }
    buf[len] = '\0';

    if (len == 0) {
        return 0;
    }

    int n = 0;
    if (starts_with_ci(buf, "PING") && buf[4] == '\0') {
        n = snprintf(resp_buf, resp_cap, "OK PONG\n");
    } else if (starts_with_ci(buf, "STATUS") && buf[6] == '\0') {
        n = snprintf(
            resp_buf, resp_cap,
            "OK {\"host\":\"%s\",\"target\":\"%s\",\"state\":\"%s\",\"aliasA\":\"%s\",\"aliasB\":\"%s\","
            "\"switches\":%lu,\"toA\":%lu,\"toB\":%lu,\"faults\":%lu,\"fault\":%s,\"uptimeMs\":%lu,"
            "\"timing\":{\"vbusOffMs\":%u,\"dischargeMs\":%u,\"settleMs\":%u,\"reenumMs\":%u}}\n",
            (fsm->active_host == KVM_HOST_A) ? "A" : "B",
            (fsm->target_host == KVM_HOST_A) ? "A" : "B",
            kvm_state_name(fsm->state),
            fsm->alias_a,
            fsm->alias_b,
            (unsigned long)fsm->stats.total_switches,
            (unsigned long)fsm->stats.switches_to_a,
            (unsigned long)fsm->stats.switches_to_b,
            (unsigned long)fsm->stats.fault_count,
            (fsm->state == KVM_STATE_FAULT) ? "true" : "false",
            (unsigned long)now_ms,
            (unsigned)fsm->timing.vbus_off_ms,
            (unsigned)fsm->timing.discharge_ms,
            (unsigned)fsm->timing.settle_ms,
            (unsigned)fsm->timing.reenum_ms
        );
    } else if (starts_with_ci(buf, "STATS") && buf[5] == '\0') {
        n = snprintf(
            resp_buf, resp_cap,
            "OK {\"switches\":%lu,\"toA\":%lu,\"toB\":%lu,\"faults\":%lu}\n",
            (unsigned long)fsm->stats.total_switches,
            (unsigned long)fsm->stats.switches_to_a,
            (unsigned long)fsm->stats.switches_to_b,
            (unsigned long)fsm->stats.fault_count
        );
    } else if (starts_with_ci(buf, "SWITCH ")) {
        const char *arg = skip_spaces(buf + 7);
        if (fsm->state == KVM_STATE_FAULT) {
            n = snprintf(resp_buf, resp_cap, "ERR FAULT\n");
        } else if (fsm->state != KVM_STATE_IDLE) {
            n = snprintf(resp_buf, resp_cap, "ERR BUSY\n");
        } else if (starts_with_ci(arg, "A") && arg[1] == '\0') {
            if (fsm->active_host == KVM_HOST_A) {
                n = snprintf(resp_buf, resp_cap, "OK ALREADY A\n");
            } else {
                kvm_fsm_request_switch(fsm, KVM_HOST_A, now_ms);
                n = snprintf(resp_buf, resp_cap, "OK SWITCHING A\n");
            }
        } else if (starts_with_ci(arg, "B") && arg[1] == '\0') {
            if (fsm->active_host == KVM_HOST_B) {
                n = snprintf(resp_buf, resp_cap, "OK ALREADY B\n");
            } else {
                kvm_fsm_request_switch(fsm, KVM_HOST_B, now_ms);
                n = snprintf(resp_buf, resp_cap, "OK SWITCHING B\n");
            }
        } else if (starts_with_ci(arg, "TOGGLE") && arg[6] == '\0') {
            kvm_host_t next = (fsm->active_host == KVM_HOST_A) ? KVM_HOST_B : KVM_HOST_A;
            kvm_fsm_request_switch(fsm, next, now_ms);
            n = snprintf(resp_buf, resp_cap, "OK SWITCHING %s\n", (next == KVM_HOST_A) ? "A" : "B");
        } else {
            n = snprintf(resp_buf, resp_cap, "ERR BAD_ARG\n");
        }
    } else if (starts_with_ci(buf, "ALIAS ")) {
        const char *arg = skip_spaces(buf + 6);
        kvm_host_t host = KVM_HOST_A;
        bool valid_host = false;
        if ((arg[0] == 'A' || arg[0] == 'a') && arg[1] == ' ') {
            host = KVM_HOST_A;
            valid_host = true;
        } else if ((arg[0] == 'B' || arg[0] == 'b') && arg[1] == ' ') {
            host = KVM_HOST_B;
            valid_host = true;
        }
        if (!valid_host) {
            n = snprintf(resp_buf, resp_cap, "ERR BAD_ARG\n");
        } else {
            const char *name = skip_spaces(arg + 2);
            if (kvm_fsm_set_alias(fsm, host, name)) {
                n = snprintf(
                    resp_buf, resp_cap, "OK ALIAS %s %s\n",
                    (host == KVM_HOST_A) ? "A" : "B",
                    (host == KVM_HOST_A) ? fsm->alias_a : fsm->alias_b
                );
            } else {
                n = snprintf(resp_buf, resp_cap, "ERR INVALID_ALIAS\n");
            }
        }
    } else if (starts_with_ci(buf, "TIMING ")) {
        unsigned int v1 = 0, v2 = 0, v3 = 0, v4 = 0;
        if (sscanf(buf + 7, "%u %u %u %u", &v1, &v2, &v3, &v4) == 4) {
            kvm_timing_t t = {(uint16_t)v1, (uint16_t)v2, (uint16_t)v3, (uint16_t)v4};
            if (kvm_fsm_set_timing(fsm, &t)) {
                n = snprintf(resp_buf, resp_cap, "OK TIMING %u %u %u %u\n", v1, v2, v3, v4);
            } else {
                n = snprintf(resp_buf, resp_cap, "ERR RANGE\n");
            }
        } else {
            n = snprintf(resp_buf, resp_cap, "ERR BAD_ARG\n");
        }
    } else if (starts_with_ci(buf, "RESET") && buf[5] == '\0') {
        if (kvm_fsm_clear_fault(fsm, now_ms)) {
            n = snprintf(resp_buf, resp_cap, "OK RESET\n");
        } else {
            n = snprintf(resp_buf, resp_cap, "ERR FAULT_ACTIVE\n");
        }
    } else if (starts_with_ci(buf, "HELP") && buf[4] == '\0') {
        n = snprintf(resp_buf, resp_cap, "OK COMMANDS: PING STATUS SWITCH ALIAS TIMING STATS RESET HELP\n");
    } else {
        n = snprintf(resp_buf, resp_cap, "ERR UNKNOWN_CMD\n");
    }

    if (n < 0) return 0;
    return ((size_t)n >= resp_cap) ? (resp_cap - 1) : (size_t)n;
}
