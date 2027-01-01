#include "vmix_proto.h"

#include <ctype.h>
#include <stdlib.h>
#include <string.h>

bool vmix_parse_tcp_tally(const char *line, size_t line_len, vmix_state_t *out_state) {
    if (!line || !out_state || line_len < 10) return false;
    const char *prefix = "TALLY OK ";
    size_t plen = 9;
    if (memcmp(line, prefix, plen) != 0) return false;

    uint8_t count = 0;
    for (size_t i = plen; i < line_len && count < VMIX_MAX_CAMERAS; ++i) {
        char ch = line[i];
        if (ch == '\r' || ch == '\n' || ch == ' ') break;
        if (ch == '0') {
            out_state->cam[count++] = VMIX_TALLY_OFF;
        } else if (ch == '1') {
            out_state->cam[count++] = VMIX_TALLY_PROGRAM;
        } else if (ch == '2') {
            out_state->cam[count++] = VMIX_TALLY_PREVIEW;
        } else {
            return false;
        }
    }
    if (count == 0) return false;
    for (uint8_t j = count; j < VMIX_MAX_CAMERAS; ++j) {
        out_state->cam[j] = VMIX_TALLY_OFF;
    }
    out_state->cam_count = count;
    return true;
}

static bool extract_xml_tag(const char *xml, size_t xml_len, const char *tag, char *out, size_t out_cap) {
    char open_tag[32];
    char close_tag[32];
    size_t tlen = strlen(tag);
    if (tlen + 4 >= sizeof(close_tag)) return false;

    open_tag[0] = '<';
    memcpy(open_tag + 1, tag, tlen);
    open_tag[1 + tlen] = '>';
    open_tag[2 + tlen] = '\0';

    close_tag[0] = '<';
    close_tag[1] = '/';
    memcpy(close_tag + 2, tag, tlen);
    close_tag[2 + tlen] = '>';
    close_tag[3 + tlen] = '\0';

    size_t olen = tlen + 2;
    size_t clen = tlen + 3;
    const char *start = NULL;
    for (size_t i = 0; i + olen <= xml_len; ++i) {
        if (memcmp(xml + i, open_tag, olen) == 0) {
            start = xml + i + olen;
            break;
        }
    }
    if (!start) return false;

    size_t rem = (size_t)((xml + xml_len) - start);
    const char *end = NULL;
    for (size_t i = 0; i + clen <= rem; ++i) {
        if (memcmp(start + i, close_tag, clen) == 0) {
            end = start + i;
            break;
        }
    }
    if (!end) return false;

    size_t vlen = (size_t)(end - start);
    if (vlen >= out_cap) vlen = out_cap - 1;
    memcpy(out, start, vlen);
    out[vlen] = '\0';
    return true;
}

bool vmix_parse_http_xml(const char *xml, size_t xml_len, vmix_state_t *out_state) {
    if (!xml || !out_state || xml_len < 16) return false;
    memset(out_state, 0, sizeof(*out_state));

    char buf[32];
    bool ok = false;
    if (extract_xml_tag(xml, xml_len, "active", buf, sizeof(buf))) {
        int active = (int)strtol(buf, NULL, 10);
        if (active >= 1 && active <= VMIX_MAX_CAMERAS) {
            out_state->cam[active - 1] = VMIX_TALLY_PROGRAM;
            out_state->cam_count = VMIX_MAX_CAMERAS;
            ok = true;
        }
    }
    if (extract_xml_tag(xml, xml_len, "preview", buf, sizeof(buf))) {
        int preview = (int)strtol(buf, NULL, 10);
        if (preview >= 1 && preview <= VMIX_MAX_CAMERAS) {
            if (out_state->cam[preview - 1] != VMIX_TALLY_PROGRAM) {
                out_state->cam[preview - 1] = VMIX_TALLY_PREVIEW;
            }
            out_state->cam_count = VMIX_MAX_CAMERAS;
            ok = true;
        }
    }
    if (extract_xml_tag(xml, xml_len, "recording", buf, sizeof(buf))) {
        out_state->recording = (strcmp(buf, "True") == 0 || strcmp(buf, "true") == 0);
    }
    if (extract_xml_tag(xml, xml_len, "streaming", buf, sizeof(buf))) {
        out_state->streaming = (strcmp(buf, "True") == 0 || strcmp(buf, "true") == 0);
    }
    return ok;
}
