#ifndef AUTOSCAN_ELM327_H
#define AUTOSCAN_ELM327_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "can_types.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    obd2_hal_t hal;
    obd2_can_protocol_t protocol;
    bool echo;
    bool linefeeds;
    bool spaces;
    bool headers;
    bool koeo_clear_armed; /* Must be explicitly armed via ATSAFE1 before Mode 04 */
    double last_rpm;
    double last_speed_kmh;
} elm327_t;

void elm327_init(elm327_t *elm, const obd2_hal_t *hal);

/**
 * Process one ASCII line (e.g. "ATZ", "ATSP6", "ATRV", "010C", "03", "04")
 * and write the ELM327-formatted response (ending with "\r>") into out_buf.
 * Returns number of bytes written (excluding NUL).
 */
size_t elm327_handle_line(elm327_t *elm, const char *line, char *out_buf, size_t out_cap);

#ifdef __cplusplus
}
#endif

#endif /* AUTOSCAN_ELM327_H */
