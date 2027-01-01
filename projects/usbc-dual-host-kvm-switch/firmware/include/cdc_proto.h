#ifndef KVM_CDC_PROTO_H
#define KVM_CDC_PROTO_H

#include <stddef.h>
#include <stdint.h>
#include "kvm_fsm.h"

/*
 * Process one newline-stripped ASCII command line and write null-terminated
 * response (including trailing '\n') into resp_buf.
 * Returns number of bytes written.
 */
size_t kvm_cdc_handle_line(
    kvm_fsm_t *fsm,
    const char *line,
    uint32_t now_ms,
    char *resp_buf,
    size_t resp_cap
);

#endif /* KVM_CDC_PROTO_H */
