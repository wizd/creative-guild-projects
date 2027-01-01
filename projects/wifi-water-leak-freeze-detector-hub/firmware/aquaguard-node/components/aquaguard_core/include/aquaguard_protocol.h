#ifndef AQUAGUARD_PROTOCOL_H
#define AQUAGUARD_PROTOCOL_H

#include "aquaguard_types.h"
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    bool    ok;
    bool    mute_active;
    int32_t freeze_threshold_mc;
} ag_server_reply_t;

int ag_protocol_encode_telemetry(
    char *buf,
    size_t buf_len,
    const char *device_id,
    const char *fw_version,
    const ag_sensor_sample_t *sample,
    const ag_fsm_output_t *out,
    uint32_t seq
);

void ag_hmac_sha256_hex(
    const uint8_t *key,
    size_t key_len,
    const uint8_t *msg,
    size_t msg_len,
    char hex_out[65]
);

bool ag_protocol_parse_reply(const char *json_body, ag_server_reply_t *reply);

#ifdef __cplusplus
}
#endif

#endif /* AQUAGUARD_PROTOCOL_H */
