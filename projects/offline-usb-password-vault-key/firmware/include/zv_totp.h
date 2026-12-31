#ifndef ZV_TOTP_H
#define ZV_TOTP_H

#include <stddef.h>
#include <stdint.h>
#include "zv_config.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    ZV_TOTP_SHA1   = 0,
    ZV_TOTP_SHA256 = 1,
    ZV_TOTP_SHA512 = 2
} zv_totp_algo_t;

/* RFC 4648 Base32 decoder (case-insensitive, ignores spaces/hyphens/'=') */
zv_status_t zv_base32_decode(const char *encoded, uint8_t *out, size_t max_out, size_t *out_len);

/* RFC 4226 HOTP / RFC 6238 TOTP numeric value */
zv_status_t zv_totp_compute(const uint8_t *key, size_t key_len,
                            uint64_t unix_time,
                            uint32_t period_sec,
                            uint8_t digits,
                            zv_totp_algo_t algo,
                            uint32_t *out_code);

/* Format TOTP code as zero-padded ASCII string (out_str size >= digits + 1) */
zv_status_t zv_totp_format(const uint8_t *key, size_t key_len,
                           uint64_t unix_time,
                           uint32_t period_sec,
                           uint8_t digits,
                           zv_totp_algo_t algo,
                           char *out_str, size_t out_str_cap);

/* Seconds remaining in current TOTP time step */
uint32_t zv_totp_remaining_sec(uint64_t unix_time, uint32_t period_sec);

#ifdef __cplusplus
}
#endif

#endif /* ZV_TOTP_H */
