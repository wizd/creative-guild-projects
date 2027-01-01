#ifndef AIRGAUGE_PROTOCOL_H
#define AIRGAUGE_PROTOCOL_H

#include "airgauge_fsm.h"
#include "airgauge_units.h"
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Format a JSON telemetry line compatible with software/airgauge-app over Web Serial / BLE NUS */
size_t airgauge_proto_format_telemetry(const airgauge_fsm_t *fsm,
                                       airgauge_unit_t unit,
                                       uint32_t timestamp_ms,
                                       char *out_buf,
                                       size_t out_len);

#ifdef __cplusplus
}
#endif

#endif /* AIRGAUGE_PROTOCOL_H */
