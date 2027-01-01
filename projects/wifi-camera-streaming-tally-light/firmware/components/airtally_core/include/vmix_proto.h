#ifndef AIRTALLY_VMIX_PROTO_H
#define AIRTALLY_VMIX_PROTO_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define VMIX_MAX_CAMERAS 8

typedef enum {
    VMIX_TALLY_OFF = 0,
    VMIX_TALLY_PROGRAM = 1,
    VMIX_TALLY_PREVIEW = 2
} vmix_tally_code_t;

typedef struct {
    vmix_tally_code_t cam[VMIX_MAX_CAMERAS]; /* Index 0 = CAM1 .. 7 = CAM8 */
    uint8_t cam_count;
    bool recording;
    bool streaming;
} vmix_state_t;

/**
 * Parse a vMix TCP tally response line, e.g. "TALLY OK 01200010\r\n".
 * Returns true if line is a valid TALLY OK payload.
 */
bool vmix_parse_tcp_tally(const char *line, size_t line_len, vmix_state_t *out_state);

/**
 * Parse a vMix HTTP /api XML snapshot for <active>, <preview>, <recording>, <streaming>.
 * Returns true if active/preview input numbers were parsed.
 */
bool vmix_parse_http_xml(const char *xml, size_t xml_len, vmix_state_t *out_state);

#ifdef __cplusplus
}
#endif

#endif /* AIRTALLY_VMIX_PROTO_H */
