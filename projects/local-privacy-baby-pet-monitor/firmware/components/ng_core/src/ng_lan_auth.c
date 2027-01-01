#include "ng_lan_auth.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const uint32_t SHA256_K[64] = {
    0x428a2f98u, 0x71374491u, 0xb5c0fbcfu, 0xe9b5dba5u, 0x3956c25bu, 0x59f111f1u, 0x923f82a4u, 0xab1c5ed5u,
    0xd807aa98u, 0x12835b01u, 0x243185beu, 0x550c7dc3u, 0x72be5d74u, 0x80deb1feu, 0x9bdc06a7u, 0xc19bf174u,
    0xe49b69c1u, 0xefbe4786u, 0x0fc19dc6u, 0x240ca1ccu, 0x2de92c6fu, 0x4a7484aau, 0x5cb0a9dcu, 0x76f988dau,
    0x983e5152u, 0xa831c66du, 0xb00327c8u, 0xbf597fc7u, 0xc6e00bf3u, 0xd5a79147u, 0x06ca6351u, 0x14292967u,
    0x27b70a85u, 0x2e1b2138u, 0x4d2c6dfcu, 0x53380d13u, 0x650a7354u, 0x766a0abbu, 0x81c2c92eu, 0x92722c85u,
    0xa2bfe8a1u, 0xa81a664bu, 0xc24b8b70u, 0xc76c51a3u, 0xd192e819u, 0xd6990624u, 0xf40e3585u, 0x106aa070u,
    0x19a4c116u, 0x1e376c08u, 0x2748774cu, 0x34b0bcb5u, 0x391c0cb3u, 0x4ed8aa4au, 0x5b9cca4fu, 0x682e6ff3u,
    0x748f82eeu, 0x78a5636fu, 0x84c87814u, 0x8cc70208u, 0x90befffau, 0xa4506cebu, 0xbef9a3f7u, 0xc67178f2u
};

static inline uint32_t rotr32(uint32_t x, uint32_t n) {
    return (x >> n) | (x << (32u - n));
}

typedef struct {
    uint32_t state[8];
    uint64_t bitlen;
    uint8_t buf[64];
    size_t buflen;
} sha256_ctx_t;

static void sha256_transform(sha256_ctx_t *ctx, const uint8_t block[64]) {
    uint32_t w[64];
    for (int i = 0; i < 16; ++i) {
        w[i] = ((uint32_t)block[i * 4] << 24) |
               ((uint32_t)block[i * 4 + 1] << 16) |
               ((uint32_t)block[i * 4 + 2] << 8) |
               ((uint32_t)block[i * 4 + 3]);
    }
    for (int i = 16; i < 64; ++i) {
        uint32_t s0 = rotr32(w[i - 15], 7) ^ rotr32(w[i - 15], 18) ^ (w[i - 15] >> 3);
        uint32_t s1 = rotr32(w[i - 2], 17) ^ rotr32(w[i - 2], 19) ^ (w[i - 2] >> 10);
        w[i] = w[i - 16] + s0 + w[i - 7] + s1;
    }

    uint32_t a = ctx->state[0], b = ctx->state[1], c = ctx->state[2], d = ctx->state[3];
    uint32_t e = ctx->state[4], f = ctx->state[5], g = ctx->state[6], h = ctx->state[7];

    for (int i = 0; i < 64; ++i) {
        uint32_t S1 = rotr32(e, 6) ^ rotr32(e, 11) ^ rotr32(e, 25);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t t1 = h + S1 + ch + SHA256_K[i] + w[i];
        uint32_t S0 = rotr32(a, 2) ^ rotr32(a, 13) ^ rotr32(a, 22);
        uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
        uint32_t t2 = S0 + maj;

        h = g; g = f; f = e; e = d + t1;
        d = c; c = b; b = a; a = t1 + t2;
    }

    ctx->state[0] += a; ctx->state[1] += b; ctx->state[2] += c; ctx->state[3] += d;
    ctx->state[4] += e; ctx->state[5] += f; ctx->state[6] += g; ctx->state[7] += h;
}

static void sha256_init(sha256_ctx_t *ctx) {
    ctx->state[0] = 0x6a09e667u; ctx->state[1] = 0xbb67ae85u;
    ctx->state[2] = 0x3c6ef372u; ctx->state[3] = 0xa54ff53au;
    ctx->state[4] = 0x510e527fu; ctx->state[5] = 0x9b05688cu;
    ctx->state[6] = 0x1f83d9abu; ctx->state[7] = 0x5be0cd19u;
    ctx->bitlen = 0;
    ctx->buflen = 0;
}

static void sha256_update(sha256_ctx_t *ctx, const uint8_t *data, size_t len) {
    for (size_t i = 0; i < len; ++i) {
        ctx->buf[ctx->buflen++] = data[i];
        if (ctx->buflen == 64) {
            sha256_transform(ctx, ctx->buf);
            ctx->bitlen += 512;
            ctx->buflen = 0;
        }
    }
}

static void sha256_final(sha256_ctx_t *ctx, uint8_t out[32]) {
    ctx->bitlen += (uint64_t)ctx->buflen * 8u;
    ctx->buf[ctx->buflen++] = 0x80u;
    if (ctx->buflen > 56) {
        while (ctx->buflen < 64) ctx->buf[ctx->buflen++] = 0;
        sha256_transform(ctx, ctx->buf);
        ctx->buflen = 0;
    }
    while (ctx->buflen < 56) ctx->buf[ctx->buflen++] = 0;
    for (int i = 7; i >= 0; --i) {
        ctx->buf[56 + (7 - i)] = (uint8_t)((ctx->bitlen >> (i * 8)) & 0xFFu);
    }
    sha256_transform(ctx, ctx->buf);
    for (int i = 0; i < 8; ++i) {
        out[i * 4]     = (uint8_t)((ctx->state[i] >> 24) & 0xFFu);
        out[i * 4 + 1] = (uint8_t)((ctx->state[i] >> 16) & 0xFFu);
        out[i * 4 + 2] = (uint8_t)((ctx->state[i] >> 8) & 0xFFu);
        out[i * 4 + 3] = (uint8_t)(ctx->state[i] & 0xFFu);
    }
}

void ng_sha256(const uint8_t *data, size_t len, uint8_t out_hash[32]) {
    sha256_ctx_t ctx;
    sha256_init(&ctx);
    if (data && len > 0) {
        sha256_update(&ctx, data, len);
    }
    sha256_final(&ctx, out_hash);
}

void ng_hmac_sha256(
    const uint8_t *key,
    size_t key_len,
    const uint8_t *msg,
    size_t msg_len,
    uint8_t out_mac[32]
) {
    uint8_t k_block[64];
    memset(k_block, 0, sizeof(k_block));
    if (key_len > 64) {
        ng_sha256(key, key_len, k_block);
    } else if (key && key_len > 0) {
        memcpy(k_block, key, key_len);
    }

    uint8_t o_pad[64], i_pad[64];
    for (int i = 0; i < 64; ++i) {
        o_pad[i] = k_block[i] ^ 0x5cu;
        i_pad[i] = k_block[i] ^ 0x36u;
    }

    uint8_t inner_hash[32];
    sha256_ctx_t ctx;
    sha256_init(&ctx);
    sha256_update(&ctx, i_pad, 64);
    if (msg && msg_len > 0) {
        sha256_update(&ctx, msg, msg_len);
    }
    sha256_final(&ctx, inner_hash);

    sha256_init(&ctx);
    sha256_update(&ctx, o_pad, 64);
    sha256_update(&ctx, inner_hash, 32);
    sha256_final(&ctx, out_mac);
}

bool ng_ct_equal(const uint8_t *a, const uint8_t *b, size_t len) {
    if (!a || !b) {
        return false;
    }
    uint8_t diff = 0;
    for (size_t i = 0; i < len; ++i) {
        diff |= (uint8_t)(a[i] ^ b[i]);
    }
    return diff == 0;
}

bool ng_is_lan_ipv4(uint8_t a, uint8_t b, uint8_t c, uint8_t d) {
    (void)c;
    (void)d;
    if (a == 10u) return true;                          /* 10.0.0.0/8 */
    if (a == 172u && b >= 16u && b <= 31u) return true; /* 172.16.0.0/12 */
    if (a == 192u && b == 168u) return true;            /* 192.168.0.0/16 */
    if (a == 127u) return true;                         /* 127.0.0.0/8 loopback */
    if (a == 169u && b == 254u) return true;            /* 169.254.0.0/16 link-local */
    return false;
}

bool ng_is_lan_ipv4_str(const char *ip_str) {
    if (!ip_str) {
        return false;
    }
    unsigned int a = 0, b = 0, c = 0, d = 0;
    char extra = 0;
    if (sscanf(ip_str, "%u.%u.%u.%u%c", &a, &b, &c, &d, &extra) != 4) {
        return false;
    }
    if (a > 255u || b > 255u || c > 255u || d > 255u) {
        return false;
    }
    return ng_is_lan_ipv4((uint8_t)a, (uint8_t)b, (uint8_t)c, (uint8_t)d);
}

bool ng_token_issue(
    const uint8_t *secret,
    size_t secret_len,
    uint64_t expires_at_sec,
    char *out_token,
    size_t out_cap
) {
    if (!secret || secret_len == 0 || !out_token || out_cap < 86) {
        return false;
    }
    char payload[32];
    int n = snprintf(payload, sizeof(payload), "%llu", (unsigned long long)expires_at_sec);
    if (n <= 0 || (size_t)n >= sizeof(payload)) {
        return false;
    }
    uint8_t mac[32];
    ng_hmac_sha256(secret, secret_len, (const uint8_t *)payload, (size_t)n, mac);

    static const char HEX[] = "0123456789abcdef";
    char mac_hex[65];
    for (int i = 0; i < 32; ++i) {
        mac_hex[i * 2] = HEX[(mac[i] >> 4) & 0x0Fu];
        mac_hex[i * 2 + 1] = HEX[mac[i] & 0x0Fu];
    }
    mac_hex[64] = '\0';

    int written = snprintf(out_token, out_cap, "%s.%s", payload, mac_hex);
    return written > 0 && (size_t)written < out_cap;
}

bool ng_token_verify(
    const uint8_t *secret,
    size_t secret_len,
    const char *token,
    uint64_t now_sec
) {
    if (!secret || secret_len == 0 || !token) {
        return false;
    }
    const char *dot = strchr(token, '.');
    if (!dot || dot == token || strlen(dot + 1) != 64) {
        return false;
    }
    char *endptr = NULL;
    unsigned long long exp = strtoull(token, &endptr, 10);
    if (endptr != dot || exp < (unsigned long long)now_sec) {
        return false;
    }
    char expected[NG_TOKEN_MAX_LEN];
    if (!ng_token_issue(secret, secret_len, (uint64_t)exp, expected, sizeof(expected))) {
        return false;
    }
    size_t exp_len = strlen(expected);
    if (strlen(token) != exp_len) {
        return false;
    }
    return ng_ct_equal((const uint8_t *)expected, (const uint8_t *)token, exp_len);
}

void ng_auth_guard_init(ng_auth_guard_t *guard) {
    if (!guard) {
        return;
    }
    guard->failed_attempts = 0;
    guard->locked_until_sec = 0;
}

bool ng_auth_guard_check_pin(
    ng_auth_guard_t *guard,
    const char *expected_pin,
    const char *provided_pin,
    uint64_t now_sec
) {
    if (!guard || !expected_pin || !provided_pin) {
        return false;
    }
    if (guard->locked_until_sec > now_sec) {
        return false;
    }
    size_t exp_len = strlen(expected_pin);
    size_t prov_len = strlen(provided_pin);
    bool match = (exp_len == prov_len) &&
                 ng_ct_equal((const uint8_t *)expected_pin, (const uint8_t *)provided_pin, exp_len);
    if (match) {
        guard->failed_attempts = 0;
        guard->locked_until_sec = 0;
        return true;
    }
    guard->failed_attempts++;
    if (guard->failed_attempts >= NG_AUTH_MAX_FAILURES) {
        guard->locked_until_sec = now_sec + NG_AUTH_LOCKOUT_SECONDS;
    }
    return false;
}
