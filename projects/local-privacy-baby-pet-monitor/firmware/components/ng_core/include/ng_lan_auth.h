#ifndef NG_LAN_AUTH_H
#define NG_LAN_AUTH_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define NG_AUTH_MAX_FAILURES      5u
#define NG_AUTH_LOCKOUT_SECONDS   300u
#define NG_TOKEN_MAX_LEN          128u

typedef struct {
    uint32_t failed_attempts;
    uint64_t locked_until_sec;
} ng_auth_guard_t;

/* Strict RFC1918 + loopback + link-local IPv4 LAN check (rejects all public IPs) */
bool ng_is_lan_ipv4(uint8_t a, uint8_t b, uint8_t c, uint8_t d);
bool ng_is_lan_ipv4_str(const char *ip_str);

/* FIPS 180-4 SHA-256 & RFC 2104 HMAC-SHA256 */
void ng_sha256(const uint8_t *data, size_t len, uint8_t out_hash[32]);
void ng_hmac_sha256(
    const uint8_t *key,
    size_t key_len,
    const uint8_t *msg,
    size_t msg_len,
    uint8_t out_mac[32]
);
bool ng_ct_equal(const uint8_t *a, const uint8_t *b, size_t len);

/* Issue and verify expiring HMAC-SHA256 LAN session tokens: "<exp_sec>.<64-hex-hmac>" */
bool ng_token_issue(
    const uint8_t *secret,
    size_t secret_len,
    uint64_t expires_at_sec,
    char *out_token,
    size_t out_cap
);

bool ng_token_verify(
    const uint8_t *secret,
    size_t secret_len,
    const char *token,
    uint64_t now_sec
);

/* PIN check with brute-force lockout guard */
void ng_auth_guard_init(ng_auth_guard_t *guard);
bool ng_auth_guard_check_pin(
    ng_auth_guard_t *guard,
    const char *expected_pin,
    const char *provided_pin,
    uint64_t now_sec
);

#ifdef __cplusplus
}
#endif

#endif /* NG_LAN_AUTH_H */
