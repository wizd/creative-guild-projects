#include "airgauge_protocol.h"
#include <stdio.h>

size_t airgauge_proto_format_telemetry(const airgauge_fsm_t *fsm,
                                       airgauge_unit_t unit,
                                       uint32_t timestamp_ms,
                                       char *out_buf,
                                       size_t out_len) {
    if (!fsm || !out_buf || out_len == 0) return 0;
    int n = snprintf(
        out_buf,
        out_len,
        "{\"t\":%u,\"state\":\"%s\",\"p_kpa\":%.2f,\"target_kpa\":%.2f,"
        "\"unit\":\"%s\",\"vbat\":%.2f,\"pump\":%s,\"run_ms\":%u,"
        "\"zero_kpa\":%.2f,\"span\":%.5f}\n",
        (unsigned)timestamp_ms,
        airgauge_state_name(fsm->state),
        fsm->filtered_kpa,
        fsm->target_kpa,
        airgauge_unit_label(unit),
        fsm->battery_v,
        fsm->pump_on ? "true" : "false",
        (unsigned)fsm->pump_run_ms,
        fsm->cal.zero_offset_kpa,
        fsm->cal.span_scale
    );
    return (n > 0 && (size_t)n < out_len) ? (size_t)n : 0;
}
