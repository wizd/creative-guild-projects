#ifndef GUILD16_CUSTOM_PATTERN_H
#define GUILD16_CUSTOM_PATTERN_H

#include "clock_types.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    PATTERN_PRESET_GUILD16 = 0,
    PATTERN_PRESET_SMILEY = 1,
    PATTERN_PRESET_INVADER = 2,
    PATTERN_PRESET_ROCKET = 3,
    PATTERN_PRESET_HEART = 4,
    PATTERN_PRESET_COFFEE = 5,
    PATTERN_PRESET_COUNT
} pattern_preset_t;

const char *custom_pattern_preset_name(pattern_preset_t preset);
bool custom_pattern_preset_from_name(const char *name, pattern_preset_t *out_preset);
void custom_pattern_load_preset(clock_frame_t *frame, pattern_preset_t preset);

/** Encode 256 RGB pixels into 1536 lowercase hex chars + NUL (out_cap >= 1537). */
bool custom_pattern_encode_hex(const clock_frame_t *frame, char *out_hex, size_t out_cap);

/** Decode 1536 hex chars into a 16x16 RGB888 frame. */
bool custom_pattern_decode_hex(const char *hex, size_t hex_len, clock_frame_t *out_frame);

/** Parse "#RRGGBB" or "RRGGBB" hex string into RGB888. */
bool clock_parse_hex_color(const char *str, clock_rgb_t *out_color);

#ifdef __cplusplus
}
#endif

#endif /* GUILD16_CUSTOM_PATTERN_H */
