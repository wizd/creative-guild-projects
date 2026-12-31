#ifndef GUILD16_CONFIG_CODEC_H
#define GUILD16_CONFIG_CODEC_H

#include "clock_types.h"

#ifdef __cplusplus
extern "C" {
#endif

/**
 * Serialize `clock_config_t` into JSON. Returns number of bytes written (excluding NUL),
 * or 0 on buffer overflow/invalid arguments.
 */
size_t config_codec_to_json(const clock_config_t *cfg, char *buf, size_t buf_cap);

/**
 * Apply a partial or complete JSON object patch onto `cfg`, clamping all fields to safe bounds.
 * Returns true if the input was a valid JSON object (even if only a subset of keys were present).
 */
bool config_codec_apply_json_patch(clock_config_t *cfg, const char *json, size_t json_len);

/**
 * Extract a JSON string value by key into `out` (unescaping basic JSON escapes).
 * Useful for WiFi credentials, preset names, OTA URLs, etc.
 */
bool config_codec_json_get_string(const char *json,
                                  size_t json_len,
                                  const char *key,
                                  char *out,
                                  size_t out_cap);

/**
 * Extract a JSON integer value by key.
 */
bool config_codec_json_get_int(const char *json,
                               size_t json_len,
                               const char *key,
                               int32_t *out_val);

/**
 * Extract a JSON boolean value by key.
 */
bool config_codec_json_get_bool(const char *json,
                                size_t json_len,
                                const char *key,
                                bool *out_val);

#ifdef __cplusplus
}
#endif

#endif /* GUILD16_CONFIG_CODEC_H */
