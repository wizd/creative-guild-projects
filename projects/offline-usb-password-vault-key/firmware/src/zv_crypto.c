#include "zv_crypto.h"

#include <stdlib.h>
#include <string.h>

/* ============================================================================
 * Utilities: Secure Zeroization & Constant-Time Compare
 * ============================================================================ */

void zv_secure_zero(void *ptr, size_t len) {
    if (!ptr || len == 0) return;
    volatile uint8_t *p = (volatile uint8_t *)ptr;
    while (len--) {
        *p++ = 0;
    }
}

int zv_ct_memcmp(const uint8_t *a, const uint8_t *b, size_t len) {
    uint8_t diff = 0;
    for (size_t i = 0; i < len; i++) {
        diff |= (uint8_t)(a[i] ^ b[i]);
    }
    return (int)diff;
}

static inline uint32_t load_be32(const uint8_t *p) {
    return ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16) |
           ((uint32_t)p[2] << 8)  | ((uint32_t)p[3]);
}

static inline void store_be32(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)(v >> 24);
    p[1] = (uint8_t)(v >> 16);
    p[2] = (uint8_t)(v >> 8);
    p[3] = (uint8_t)(v);
}

static inline uint64_t load_le64(const uint8_t *p) {
    return ((uint64_t)p[0])       | ((uint64_t)p[1] << 8)  |
           ((uint64_t)p[2] << 16) | ((uint64_t)p[3] << 24) |
           ((uint64_t)p[4] << 32) | ((uint64_t)p[5] << 40) |
           ((uint64_t)p[6] << 48) | ((uint64_t)p[7] << 56);
}

static inline void store_le32(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)(v);
    p[1] = (uint8_t)(v >> 8);
    p[2] = (uint8_t)(v >> 16);
    p[3] = (uint8_t)(v >> 24);
}

static inline void store_le64(uint8_t *p, uint64_t v) {
    p[0] = (uint8_t)(v);
    p[1] = (uint8_t)(v >> 8);
    p[2] = (uint8_t)(v >> 16);
    p[3] = (uint8_t)(v >> 24);
    p[4] = (uint8_t)(v >> 32);
    p[5] = (uint8_t)(v >> 40);
    p[6] = (uint8_t)(v >> 48);
    p[7] = (uint8_t)(v >> 56);
}

static inline uint32_t rotr32(uint32_t x, unsigned n) {
    return (x >> n) | (x << (32u - n));
}

static inline uint64_t rotr64(uint64_t x, unsigned n) {
    return (x >> n) | (x << (64u - n));
}

/* ============================================================================
 * SHA-256 (FIPS 180-4)
 * ============================================================================ */

static const uint32_t SHA256_K[64] = {
    0x428a2f98u, 0x71374491u, 0xb5c0fbcfu, 0xe9b5dba5u,
    0x3956c25bu, 0x59f111f1u, 0x923f82a4u, 0xab1c5ed5u,
    0xd807aa98u, 0x12835b01u, 0x243185beu, 0x550c7dc3u,
    0x72be5d74u, 0x80deb1feu, 0x9bdc06a7u, 0xc19bf174u,
    0xe49b69c1u, 0xefbe4786u, 0x0fc19dc6u, 0x240ca1ccu,
    0x2de92c6fu, 0x4a7484aau, 0x5cb0a9dcu, 0x76f988dau,
    0x983e5152u, 0xa831c66du, 0xb00327c8u, 0xbf597fc7u,
    0xc6e00bf3u, 0xd5a79147u, 0x06ca6351u, 0x14292967u,
    0x27b70a85u, 0x2e1b2138u, 0x4d2c6dfcu, 0x53380d13u,
    0x650a7354u, 0x766a0abbu, 0x81c2c92eu, 0x92722c85u,
    0xa2bfe8a1u, 0xa81a664bu, 0xc24b8b70u, 0xc76c51a3u,
    0xd192e819u, 0xd6990624u, 0xf40e3585u, 0x106aa070u,
    0x19a4c116u, 0x1e376c08u, 0x2748774cu, 0x34b0bcb5u,
    0x391c0cb3u, 0x4ed8aa4au, 0x5b9cca4fu, 0x682e6ff3u,
    0x748f82eeu, 0x78a5636fu, 0x84c87814u, 0x8cc70208u,
    0x90befffa,  0xa4506cebu, 0xbef9a3f7u, 0xc67178f2u
};

typedef struct {
    uint32_t state[8];
    uint64_t bitlen;
    uint8_t  buf[64];
    size_t   buflen;
} sha256_ctx_t;

static void sha256_transform(sha256_ctx_t *ctx, const uint8_t block[64]) {
    uint32_t w[64];
    for (int i = 0; i < 16; i++) {
        w[i] = load_be32(block + i * 4);
    }
    for (int i = 16; i < 64; i++) {
        uint32_t s0 = rotr32(w[i - 15], 7) ^ rotr32(w[i - 15], 18) ^ (w[i - 15] >> 3);
        uint32_t s1 = rotr32(w[i - 2], 17) ^ rotr32(w[i - 2], 19) ^ (w[i - 2] >> 10);
        w[i] = w[i - 16] + s0 + w[i - 7] + s1;
    }

    uint32_t a = ctx->state[0], b = ctx->state[1], c = ctx->state[2], d = ctx->state[3];
    uint32_t e = ctx->state[4], f = ctx->state[5], g = ctx->state[6], h = ctx->state[7];

    for (int i = 0; i < 64; i++) {
        uint32_t S1 = rotr32(e, 6) ^ rotr32(e, 11) ^ rotr32(e, 25);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t temp1 = h + S1 + ch + SHA256_K[i] + w[i];
        uint32_t S0 = rotr32(a, 2) ^ rotr32(a, 13) ^ rotr32(a, 22);
        uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
        uint32_t temp2 = S0 + maj;

        h = g; g = f; f = e; e = d + temp1;
        d = c; c = b; b = a; a = temp1 + temp2;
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
    for (size_t i = 0; i < len; i++) {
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
    for (int i = 7; i >= 0; i--) {
        ctx->buf[56 + (7 - i)] = (uint8_t)(ctx->bitlen >> (i * 8));
    }
    sha256_transform(ctx, ctx->buf);
    for (int i = 0; i < 8; i++) {
        store_be32(out + i * 4, ctx->state[i]);
    }
    zv_secure_zero(ctx, sizeof(*ctx));
}

void zv_sha256(const uint8_t *data, size_t len, uint8_t out[32]) {
    sha256_ctx_t ctx;
    sha256_init(&ctx);
    if (data && len > 0) sha256_update(&ctx, data, len);
    sha256_final(&ctx, out);
}

/* ============================================================================
 * HMAC-SHA256 & PBKDF2-HMAC-SHA256
 * ============================================================================ */

void zv_hmac_sha256(const uint8_t *key, size_t key_len,
                    const uint8_t *msg, size_t msg_len,
                    uint8_t out[32]) {
    uint8_t k_block[64];
    memset(k_block, 0, sizeof(k_block));
    if (key_len > 64) {
        zv_sha256(key, key_len, k_block);
    } else if (key && key_len > 0) {
        memcpy(k_block, key, key_len);
    }

    uint8_t i_pad[64], o_pad[64];
    for (int i = 0; i < 64; i++) {
        i_pad[i] = k_block[i] ^ 0x36u;
        o_pad[i] = k_block[i] ^ 0x5cu;
    }

    uint8_t inner[32];
    sha256_ctx_t ctx;
    sha256_init(&ctx);
    sha256_update(&ctx, i_pad, 64);
    if (msg && msg_len > 0) sha256_update(&ctx, msg, msg_len);
    sha256_final(&ctx, inner);

    sha256_init(&ctx);
    sha256_update(&ctx, o_pad, 64);
    sha256_update(&ctx, inner, 32);
    sha256_final(&ctx, out);

    zv_secure_zero(k_block, sizeof(k_block));
    zv_secure_zero(i_pad, sizeof(i_pad));
    zv_secure_zero(o_pad, sizeof(o_pad));
    zv_secure_zero(inner, sizeof(inner));
}

zv_status_t zv_pbkdf2_hmac_sha256(const uint8_t *password, size_t password_len,
                                  const uint8_t *salt, size_t salt_len,
                                  uint32_t iterations,
                                  uint8_t *out_key, size_t out_len) {
    if (!password || !salt || !out_key || iterations == 0 || out_len == 0) {
        return ZV_ERR_INVALID_ARG;
    }
    uint8_t *salt_blk = (uint8_t *)malloc(salt_len + 4);
    if (!salt_blk) return ZV_ERR_OOM;
    memcpy(salt_blk, salt, salt_len);

    uint32_t block_num = 1;
    size_t produced = 0;
    uint8_t u[32], t[32];

    while (produced < out_len) {
        store_be32(salt_blk + salt_len, block_num);
        zv_hmac_sha256(password, password_len, salt_blk, salt_len + 4, u);
        memcpy(t, u, 32);
        for (uint32_t it = 1; it < iterations; it++) {
            zv_hmac_sha256(password, password_len, u, 32, u);
            for (int j = 0; j < 32; j++) t[j] ^= u[j];
        }
        size_t take = (out_len - produced < 32) ? (out_len - produced) : 32;
        memcpy(out_key + produced, t, take);
        produced += take;
        block_num++;
    }

    zv_secure_zero(u, sizeof(u));
    zv_secure_zero(t, sizeof(t));
    zv_secure_zero(salt_blk, salt_len + 4);
    free(salt_blk);
    return ZV_OK;
}

/* ============================================================================
 * BLAKE2b (RFC 7693) & Argon2id (RFC 9106 v0x13)
 * ============================================================================ */

static const uint64_t BLAKE2B_IV[8] = {
    0x6a09e667f3bcc908ULL, 0xbb67ae8584caa73bULL,
    0x3c6ef372fe94f82bULL, 0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL, 0x9b05688c2b3e6c1fULL,
    0x1f83d9abfb41bd6bULL, 0x5be0cd19137e2179ULL
};

static const uint8_t BLAKE2B_SIGMA[12][16] = {
    { 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15 },
    { 14, 10, 4, 8, 9, 15, 13, 6, 1, 12, 0, 2, 11, 7, 5, 3 },
    { 11, 8, 12, 0, 5, 2, 15, 13, 10, 14, 3, 6, 7, 1, 9, 4 },
    { 7, 9, 3, 1, 13, 12, 11, 14, 2, 6, 5, 10, 4, 0, 15, 8 },
    { 9, 0, 5, 7, 2, 4, 10, 15, 14, 1, 11, 12, 6, 8, 3, 13 },
    { 2, 12, 6, 10, 0, 11, 8, 3, 4, 13, 7, 5, 15, 14, 1, 9 },
    { 12, 5, 1, 15, 14, 13, 4, 10, 0, 7, 6, 3, 9, 2, 8, 11 },
    { 13, 11, 7, 14, 12, 1, 3, 9, 5, 0, 15, 4, 8, 6, 2, 10 },
    { 6, 15, 14, 9, 11, 3, 0, 8, 12, 2, 13, 7, 1, 4, 10, 5 },
    { 10, 2, 8, 4, 7, 6, 1, 5, 15, 11, 9, 14, 3, 12, 13, 0 },
    { 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15 },
    { 14, 10, 4, 8, 9, 15, 13, 6, 1, 12, 0, 2, 11, 7, 5, 3 }
};

typedef struct {
    uint64_t h[8];
    uint64_t t[2];
    uint8_t  buf[128];
    size_t   buflen;
    size_t   outlen;
} blake2b_ctx_t;

#define B2_G(v, a, b, c, d, x, y) do { \
    v[a] = v[a] + v[b] + (x); v[d] = rotr64(v[d] ^ v[a], 32); \
    v[c] = v[c] + v[d];       v[b] = rotr64(v[b] ^ v[c], 24); \
    v[a] = v[a] + v[b] + (y); v[d] = rotr64(v[d] ^ v[a], 16); \
    v[c] = v[c] + v[d];       v[b] = rotr64(v[b] ^ v[c], 63); \
} while (0)

static void blake2b_compress(blake2b_ctx_t *ctx, const uint8_t block[128], int last) {
    uint64_t v[16], m[16];
    for (int i = 0; i < 8; i++) {
        v[i] = ctx->h[i];
        v[i + 8] = BLAKE2B_IV[i];
    }
    v[12] ^= ctx->t[0];
    v[13] ^= ctx->t[1];
    if (last) v[14] = ~v[14];

    for (int i = 0; i < 16; i++) m[i] = load_le64(block + i * 8);

    for (int r = 0; r < 12; r++) {
        const uint8_t *s = BLAKE2B_SIGMA[r];
        B2_G(v, 0, 4,  8, 12, m[s[0]],  m[s[1]]);
        B2_G(v, 1, 5,  9, 13, m[s[2]],  m[s[3]]);
        B2_G(v, 2, 6, 10, 14, m[s[4]],  m[s[5]]);
        B2_G(v, 3, 7, 11, 15, m[s[6]],  m[s[7]]);
        B2_G(v, 0, 5, 10, 15, m[s[8]],  m[s[9]]);
        B2_G(v, 1, 6, 11, 12, m[s[10]], m[s[11]]);
        B2_G(v, 2, 7,  8, 13, m[s[12]], m[s[13]]);
        B2_G(v, 3, 4,  9, 14, m[s[14]], m[s[15]]);
    }
    for (int i = 0; i < 8; i++) ctx->h[i] ^= v[i] ^ v[i + 8];
}

static void blake2b_init(blake2b_ctx_t *ctx, size_t outlen) {
    memcpy(ctx->h, BLAKE2B_IV, sizeof(BLAKE2B_IV));
    ctx->h[0] ^= 0x01010000ULL ^ (uint64_t)outlen;
    ctx->t[0] = 0;
    ctx->t[1] = 0;
    ctx->buflen = 0;
    ctx->outlen = outlen;
}

static void blake2b_update(blake2b_ctx_t *ctx, const uint8_t *data, size_t len) {
    for (size_t i = 0; i < len; i++) {
        if (ctx->buflen == 128) {
            ctx->t[0] += 128;
            if (ctx->t[0] < 128) ctx->t[1]++;
            blake2b_compress(ctx, ctx->buf, 0);
            ctx->buflen = 0;
        }
        ctx->buf[ctx->buflen++] = data[i];
    }
}

static void blake2b_final(blake2b_ctx_t *ctx, uint8_t *out) {
    ctx->t[0] += ctx->buflen;
    if (ctx->t[0] < ctx->buflen) ctx->t[1]++;
    while (ctx->buflen < 128) ctx->buf[ctx->buflen++] = 0;
    blake2b_compress(ctx, ctx->buf, 1);
    uint8_t full[64];
    for (int i = 0; i < 8; i++) store_le64(full + i * 8, ctx->h[i]);
    memcpy(out, full, ctx->outlen);
    zv_secure_zero(full, sizeof(full));
    zv_secure_zero(ctx, sizeof(*ctx));
}

void zv_blake2b(const uint8_t *data, size_t data_len, uint8_t *out, size_t out_len) {
    blake2b_ctx_t ctx;
    blake2b_init(&ctx, out_len);
    if (data && data_len > 0) blake2b_update(&ctx, data, data_len);
    blake2b_final(&ctx, out);
}

/* Argon2 variable-length hash H'(in, outlen) */
static void argon2_blake2b_long(const uint8_t *in, size_t inlen, uint8_t *out, uint32_t outlen) {
    uint8_t len_le[4];
    store_le32(len_le, outlen);
    if (outlen <= 64) {
        blake2b_ctx_t ctx;
        blake2b_init(&ctx, outlen);
        blake2b_update(&ctx, len_le, 4);
        blake2b_update(&ctx, in, inlen);
        blake2b_final(&ctx, out);
        return;
    }
    uint8_t v_prev[64], v_curr[64];
    blake2b_ctx_t ctx;
    blake2b_init(&ctx, 64);
    blake2b_update(&ctx, len_le, 4);
    blake2b_update(&ctx, in, inlen);
    blake2b_final(&ctx, v_prev);

    memcpy(out, v_prev, 32);
    uint32_t produced = 32;
    uint32_t remaining = outlen - 32;
    while (remaining > 64) {
        zv_blake2b(v_prev, 64, v_curr, 64);
        memcpy(out + produced, v_curr, 32);
        memcpy(v_prev, v_curr, 64);
        produced += 32;
        remaining -= 32;
    }
    zv_blake2b(v_prev, 64, out + produced, remaining);
    zv_secure_zero(v_prev, sizeof(v_prev));
    zv_secure_zero(v_curr, sizeof(v_curr));
}

typedef struct {
    uint64_t v[128];
} argon2_block_t;

static inline uint64_t f_blamka(uint64_t x, uint64_t y) {
    uint64_t m = (x & 0xFFFFFFFFULL) * (y & 0xFFFFFFFFULL);
    return x + y + 2ULL * m;
}

#define ARGON2_GB(a, b, c, d) do { \
    a = f_blamka(a, b); d = rotr64(d ^ a, 32); \
    c = f_blamka(c, d); b = rotr64(b ^ c, 24); \
    a = f_blamka(a, b); d = rotr64(d ^ a, 16); \
    c = f_blamka(c, d); b = rotr64(b ^ c, 63); \
} while (0)

#define ARGON2_ROUND(v0,v1,v2,v3,v4,v5,v6,v7,v8,v9,v10,v11,v12,v13,v14,v15) do { \
    ARGON2_GB(v0, v4,  v8, v12); ARGON2_GB(v1, v5,  v9, v13); \
    ARGON2_GB(v2, v6, v10, v14); ARGON2_GB(v3, v7, v11, v15); \
    ARGON2_GB(v0, v5, v10, v15); ARGON2_GB(v1, v6, v11, v12); \
    ARGON2_GB(v2, v7,  v8, v13); ARGON2_GB(v3, v4,  v9, v14); \
} while (0)

static void argon2_fill_block(const argon2_block_t *prev, const argon2_block_t *ref,
                              argon2_block_t *next, int with_xor) {
    argon2_block_t r, z;
    for (int i = 0; i < 128; i++) {
        r.v[i] = prev->v[i] ^ ref->v[i];
        z.v[i] = r.v[i];
    }
    /* Row-wise permutation */
    for (int i = 0; i < 8; i++) {
        uint64_t *b = &z.v[16 * i];
        ARGON2_ROUND(b[0], b[1], b[2], b[3], b[4], b[5], b[6], b[7],
                     b[8], b[9], b[10], b[11], b[12], b[13], b[14], b[15]);
    }
    /* Column-wise permutation */
    for (int i = 0; i < 8; i++) {
        int c = 2 * i;
        ARGON2_ROUND(z.v[c + 0],   z.v[c + 1],   z.v[c + 16],  z.v[c + 17],
                     z.v[c + 32],  z.v[c + 33],  z.v[c + 48],  z.v[c + 49],
                     z.v[c + 64],  z.v[c + 65],  z.v[c + 80],  z.v[c + 81],
                     z.v[c + 96],  z.v[c + 97],  z.v[c + 112], z.v[c + 113]);
    }
    if (with_xor) {
        for (int i = 0; i < 128; i++) next->v[i] ^= r.v[i] ^ z.v[i];
    } else {
        for (int i = 0; i < 128; i++) next->v[i] = r.v[i] ^ z.v[i];
    }
}

static void argon2_next_addresses(argon2_block_t *addr_blk, argon2_block_t *in_blk) {
    argon2_block_t zero, tmp;
    memset(&zero, 0, sizeof(zero));
    in_blk->v[6]++;
    argon2_fill_block(&zero, in_blk, &tmp, 0);
    argon2_fill_block(&zero, &tmp, addr_blk, 0);
}

static uint32_t argon2_index_alpha(uint32_t pass, uint32_t slice, uint32_t index,
                                   uint32_t lane_len, uint32_t seg_len,
                                   uint32_t pseudo_rand, int same_lane) {
    uint32_t ref_area_size;
    if (pass == 0) {
        if (slice == 0) {
            ref_area_size = index - 1;
        } else if (same_lane) {
            ref_area_size = slice * seg_len + index - 1;
        } else {
            ref_area_size = slice * seg_len - ((index == 0) ? 1u : 0u);
        }
    } else {
        if (same_lane) {
            ref_area_size = lane_len - seg_len + index - 1;
        } else {
            ref_area_size = lane_len - seg_len - ((index == 0) ? 1u : 0u);
        }
    }

    uint64_t rel = pseudo_rand;
    rel = (rel * rel) >> 32;
    rel = ref_area_size - 1u - ((ref_area_size * rel) >> 32);

    uint32_t start_pos = 0;
    if (pass != 0 && slice != 3) {
        start_pos = (slice + 1u) * seg_len;
    }
    return (uint32_t)((start_pos + rel) % lane_len);
}

zv_status_t zv_argon2id(const uint8_t *password, size_t password_len,
                        const uint8_t *salt, size_t salt_len,
                        uint32_t t_cost, uint32_t m_cost_kib, uint32_t parallelism,
                        uint8_t *out_key, size_t out_len) {
    if (!password || !salt || !out_key || t_cost == 0 || parallelism == 0 ||
        m_cost_kib < 8u * parallelism || out_len < 4 || out_len > 64) {
        return ZV_ERR_INVALID_ARG;
    }

    uint32_t seg_len = m_cost_kib / (4u * parallelism);
    uint32_t lane_len = seg_len * 4u;
    uint32_t mem_blocks = lane_len * parallelism;

    argon2_block_t *mem = (argon2_block_t *)calloc(mem_blocks, sizeof(argon2_block_t));
    if (!mem) return ZV_ERR_OOM;

    /* H_0 = BLAKE2b-64(...) */
    uint8_t h0[64];
    uint8_t le[4];
    blake2b_ctx_t bctx;
    blake2b_init(&bctx, 64);
    store_le32(le, parallelism);          blake2b_update(&bctx, le, 4);
    store_le32(le, (uint32_t)out_len);    blake2b_update(&bctx, le, 4);
    store_le32(le, m_cost_kib);           blake2b_update(&bctx, le, 4);
    store_le32(le, t_cost);               blake2b_update(&bctx, le, 4);
    store_le32(le, 0x13u);                blake2b_update(&bctx, le, 4); /* version 1.3 */
    store_le32(le, 2u);                   blake2b_update(&bctx, le, 4); /* Argon2id = 2 */
    store_le32(le, (uint32_t)password_len); blake2b_update(&bctx, le, 4);
    if (password_len > 0)                 blake2b_update(&bctx, password, password_len);
    store_le32(le, (uint32_t)salt_len);   blake2b_update(&bctx, le, 4);
    if (salt_len > 0)                     blake2b_update(&bctx, salt, salt_len);
    store_le32(le, 0u);                   blake2b_update(&bctx, le, 4); /* secret K */
    store_le32(le, 0u);                   blake2b_update(&bctx, le, 4); /* associated data X */
    blake2b_final(&bctx, h0);

    /* Initialize first 2 blocks per lane */
    uint8_t h0_ext[72];
    uint8_t blk_bytes[1024];
    memcpy(h0_ext, h0, 64);
    for (uint32_t lane = 0; lane < parallelism; lane++) {
        for (uint32_t idx = 0; idx < 2; idx++) {
            store_le32(h0_ext + 64, idx);
            store_le32(h0_ext + 68, lane);
            argon2_blake2b_long(h0_ext, 72, blk_bytes, 1024);
            argon2_block_t *dst = &mem[lane * lane_len + idx];
            for (int w = 0; w < 128; w++) dst->v[w] = load_le64(blk_bytes + w * 8);
        }
    }

    /* Main filling loop */
    argon2_block_t addr_blk, in_blk;
    for (uint32_t pass = 0; pass < t_cost; pass++) {
        for (uint32_t slice = 0; slice < 4; slice++) {
            for (uint32_t lane = 0; lane < parallelism; lane++) {
                int data_indep = (pass == 0 && slice < 2);
                if (data_indep) {
                    memset(&in_blk, 0, sizeof(in_blk));
                    in_blk.v[0] = pass;
                    in_blk.v[1] = lane;
                    in_blk.v[2] = slice;
                    in_blk.v[3] = mem_blocks;
                    in_blk.v[4] = t_cost;
                    in_blk.v[5] = 2u; /* Argon2id */
                    in_blk.v[6] = 0;
                    argon2_next_addresses(&addr_blk, &in_blk);
                }

                uint32_t start_idx = (pass == 0 && slice == 0) ? 2u : 0u;
                uint32_t curr_off = lane * lane_len + slice * seg_len + start_idx;
                uint32_t prev_off = (curr_off % lane_len == 0) ? (curr_off + lane_len - 1u) : (curr_off - 1u);

                for (uint32_t idx = start_idx; idx < seg_len; idx++) {
                    if (curr_off % lane_len == 1u && idx != start_idx) {
                        prev_off = curr_off - 1u;
                    }
                    uint64_t pseudo_rand;
                    if (data_indep) {
                        if (idx % 128u == 0 && idx > 0) {
                            argon2_next_addresses(&addr_blk, &in_blk);
                        }
                        pseudo_rand = addr_blk.v[idx % 128u];
                    } else {
                        pseudo_rand = mem[prev_off].v[0];
                    }

                    uint32_t ref_lane = (uint32_t)((pseudo_rand >> 32) % parallelism);
                    if (pass == 0 && slice == 0) ref_lane = lane;

                    uint32_t ref_idx = argon2_index_alpha(
                        pass, slice, idx, lane_len, seg_len,
                        (uint32_t)(pseudo_rand & 0xFFFFFFFFULL),
                        ref_lane == lane
                    );
                    argon2_block_t *ref_blk = &mem[ref_lane * lane_len + ref_idx];
                    argon2_fill_block(&mem[prev_off], ref_blk, &mem[curr_off], pass > 0);

                    prev_off = curr_off;
                    curr_off++;
                }
            }
        }
    }

    /* Final block XOR across lanes */
    argon2_block_t final_blk = mem[lane_len - 1u];
    for (uint32_t lane = 1; lane < parallelism; lane++) {
        const argon2_block_t *last = &mem[lane * lane_len + lane_len - 1u];
        for (int w = 0; w < 128; w++) final_blk.v[w] ^= last->v[w];
    }
    for (int w = 0; w < 128; w++) store_le64(blk_bytes + w * 8, final_blk.v[w]);
    argon2_blake2b_long(blk_bytes, 1024, out_key, (uint32_t)out_len);

    zv_secure_zero(h0, sizeof(h0));
    zv_secure_zero(h0_ext, sizeof(h0_ext));
    zv_secure_zero(blk_bytes, sizeof(blk_bytes));
    zv_secure_zero(&final_blk, sizeof(final_blk));
    zv_secure_zero(mem, mem_blocks * sizeof(argon2_block_t));
    free(mem);
    return ZV_OK;
}

/* ============================================================================
 * AES-256 (FIPS 197) + GCM (NIST SP 800-38D)
 * ============================================================================ */

static const uint8_t AES_SBOX[256] = {
    0x63,0x7c,0x77,0x7b,0xf2,0x6b,0x6f,0xc5,0x30,0x01,0x67,0x2b,0xfe,0xd7,0xab,0x76,
    0xca,0x82,0xc9,0x7d,0xfa,0x59,0x47,0xf0,0xad,0xd4,0xa2,0xaf,0x9c,0xa4,0x72,0xc0,
    0xb7,0xfd,0x93,0x26,0x36,0x3f,0xf7,0xcc,0x34,0xa5,0xe5,0xf1,0x71,0xd8,0x31,0x15,
    0x04,0xc7,0x23,0xc3,0x18,0x96,0x05,0x9a,0x07,0x12,0x80,0xe2,0xeb,0x27,0xb2,0x75,
    0x09,0x83,0x2c,0x1a,0x1b,0x6e,0x5a,0xa0,0x52,0x3b,0xd6,0xb3,0x29,0xe3,0x2f,0x84,
    0x53,0xd1,0x00,0xed,0x20,0xfc,0xb1,0x5b,0x6a,0xcb,0xbe,0x39,0x4a,0x4c,0x58,0xcf,
    0xd0,0xef,0xaa,0xfb,0x43,0x4d,0x33,0x85,0x45,0xf9,0x02,0x7f,0x50,0x3c,0x9f,0xa8,
    0x51,0xa3,0x40,0x8f,0x92,0x9d,0x38,0xf5,0xbc,0xb6,0xda,0x21,0x10,0xff,0xf3,0xd2,
    0xcd,0x0c,0x13,0xec,0x5f,0x97,0x44,0x17,0xc4,0xa7,0x7e,0x3d,0x64,0x5d,0x19,0x73,
    0x60,0x81,0x4f,0xdc,0x22,0x2a,0x90,0x88,0x46,0xee,0xb8,0x14,0xde,0x5e,0x0b,0xdb,
    0xe0,0x32,0x3a,0x0a,0x49,0x06,0x24,0x5c,0xc2,0xd3,0xac,0x62,0x91,0x95,0xe4,0x79,
    0xe7,0xc8,0x37,0x6d,0x8d,0xd5,0x4e,0xa9,0x6c,0x56,0xf4,0xea,0x65,0x7a,0xae,0x08,
    0xba,0x78,0x25,0x2e,0x1c,0xa6,0xb4,0xc6,0xe8,0xdd,0x74,0x1f,0x4b,0xbd,0x8b,0x8a,
    0x70,0x3e,0xb5,0x66,0x48,0x03,0xf6,0x0e,0x61,0x35,0x57,0xb9,0x86,0xc1,0x1d,0x9e,
    0xe1,0xf8,0x98,0x11,0x69,0xd9,0x8e,0x94,0x9b,0x1e,0x87,0xe9,0xce,0x55,0x28,0xdf,
    0x8c,0xa1,0x89,0x0d,0xbf,0xe6,0x42,0x68,0x41,0x99,0x2d,0x0f,0xb0,0x54,0xbb,0x16
};

static const uint8_t AES_RCON[8] = { 0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80 };

static inline uint8_t xtime(uint8_t x) {
    return (uint8_t)((x << 1) ^ ((x & 0x80u) ? 0x1bu : 0x00u));
}

static void aes256_key_expand(const uint8_t key[32], uint8_t rk[240]) {
    memcpy(rk, key, 32);
    int rcon_idx = 0;
    for (int i = 32; i < 240; i += 4) {
        uint8_t t[4] = { rk[i - 4], rk[i - 3], rk[i - 2], rk[i - 1] };
        if (i % 32 == 0) {
            uint8_t tmp = t[0];
            t[0] = AES_SBOX[t[1]] ^ AES_RCON[rcon_idx++];
            t[1] = AES_SBOX[t[2]];
            t[2] = AES_SBOX[t[3]];
            t[3] = AES_SBOX[tmp];
        } else if (i % 32 == 16) {
            t[0] = AES_SBOX[t[0]];
            t[1] = AES_SBOX[t[1]];
            t[2] = AES_SBOX[t[2]];
            t[3] = AES_SBOX[t[3]];
        }
        for (int j = 0; j < 4; j++) rk[i + j] = rk[i - 32 + j] ^ t[j];
    }
}

static void aes256_encrypt_block(const uint8_t rk[240], const uint8_t in[16], uint8_t out[16]) {
    uint8_t s[16];
    for (int i = 0; i < 16; i++) s[i] = in[i] ^ rk[i];

    for (int round = 1; round <= 14; round++) {
        /* SubBytes */
        for (int i = 0; i < 16; i++) s[i] = AES_SBOX[s[i]];
        /* ShiftRows */
        uint8_t t;
        t = s[1]; s[1] = s[5]; s[5] = s[9]; s[9] = s[13]; s[13] = t;
        t = s[2]; s[2] = s[10]; s[10] = t; t = s[6]; s[6] = s[14]; s[14] = t;
        t = s[15]; s[15] = s[11]; s[11] = s[7]; s[7] = s[3]; s[3] = t;
        /* MixColumns (except final round) */
        if (round < 14) {
            for (int c = 0; c < 4; c++) {
                uint8_t *col = &s[c * 4];
                uint8_t a0 = col[0], a1 = col[1], a2 = col[2], a3 = col[3];
                uint8_t xr = a0 ^ a1 ^ a2 ^ a3;
                col[0] ^= xr ^ xtime(a0 ^ a1);
                col[1] ^= xr ^ xtime(a1 ^ a2);
                col[2] ^= xr ^ xtime(a2 ^ a3);
                col[3] ^= xr ^ xtime(a3 ^ a0);
            }
        }
        /* AddRoundKey */
        const uint8_t *k = rk + round * 16;
        for (int i = 0; i < 16; i++) s[i] ^= k[i];
    }
    memcpy(out, s, 16);
}

/* GF(2^128) multiplication for GHASH (polynomial x^128 + x^7 + x^2 + x + 1) */
static void gf128_mul(const uint8_t x[16], const uint8_t y[16], uint8_t out[16]) {
    uint8_t z[16] = {0};
    uint8_t v[16];
    memcpy(v, y, 16);

    for (int i = 0; i < 128; i++) {
        if ((x[i >> 3] >> (7 - (i & 7))) & 1u) {
            for (int j = 0; j < 16; j++) z[j] ^= v[j];
        }
        uint8_t lsb = v[15] & 1u;
        for (int j = 15; j > 0; j--) {
            v[j] = (uint8_t)((v[j] >> 1) | ((v[j - 1] & 1u) << 7));
        }
        v[0] >>= 1;
        if (lsb) v[0] ^= 0xe1u;
    }
    memcpy(out, z, 16);
}

static void ghash_update(const uint8_t h[16], uint8_t y[16], const uint8_t *data, size_t len) {
    uint8_t blk[16];
    size_t pos = 0;
    while (pos < len) {
        size_t chunk = (len - pos < 16) ? (len - pos) : 16;
        memset(blk, 0, 16);
        memcpy(blk, data + pos, chunk);
        for (int i = 0; i < 16; i++) y[i] ^= blk[i];
        gf128_mul(y, h, y);
        pos += chunk;
    }
}

static void gcm_compute_tag(const uint8_t rk[240], const uint8_t h[16],
                            const uint8_t j0[16],
                            const uint8_t *aad, size_t aad_len,
                            const uint8_t *ct, size_t ct_len,
                            uint8_t tag[16]) {
    uint8_t y[16] = {0};
    if (aad && aad_len > 0) ghash_update(h, y, aad, aad_len);
    if (ct && ct_len > 0)   ghash_update(h, y, ct, ct_len);

    uint8_t len_blk[16];
    uint64_t aad_bits = (uint64_t)aad_len * 8ULL;
    uint64_t ct_bits  = (uint64_t)ct_len * 8ULL;
    for (int i = 0; i < 8; i++) {
        len_blk[i]     = (uint8_t)(aad_bits >> (56 - i * 8));
        len_blk[8 + i] = (uint8_t)(ct_bits  >> (56 - i * 8));
    }
    for (int i = 0; i < 16; i++) y[i] ^= len_blk[i];
    gf128_mul(y, h, y);

    uint8_t s0[16];
    aes256_encrypt_block(rk, j0, s0);
    for (int i = 0; i < 16; i++) tag[i] = y[i] ^ s0[i];
    zv_secure_zero(s0, sizeof(s0));
}

static void gcm_gctr(const uint8_t rk[240], const uint8_t icb[16],
                     const uint8_t *in, size_t len, uint8_t *out) {
    uint8_t cb[16], ks[16];
    memcpy(cb, icb, 16);
    size_t pos = 0;
    while (pos < len) {
        uint32_t ctr = load_be32(cb + 12) + 1u;
        store_be32(cb + 12, ctr);
        aes256_encrypt_block(rk, cb, ks);
        size_t chunk = (len - pos < 16) ? (len - pos) : 16;
        for (size_t i = 0; i < chunk; i++) out[pos + i] = in[pos + i] ^ ks[i];
        pos += chunk;
    }
    zv_secure_zero(ks, sizeof(ks));
}

zv_status_t zv_aes256_gcm_encrypt(const uint8_t key[32],
                                  const uint8_t nonce[12],
                                  const uint8_t *aad, size_t aad_len,
                                  const uint8_t *plaintext, size_t pt_len,
                                  uint8_t *ciphertext,
                                  uint8_t tag[16]) {
    if (!key || !nonce || !tag || (pt_len > 0 && (!plaintext || !ciphertext))) {
        return ZV_ERR_INVALID_ARG;
    }
    uint8_t rk[240], h[16], zero[16] = {0}, j0[16];
    aes256_key_expand(key, rk);
    aes256_encrypt_block(rk, zero, h);

    memcpy(j0, nonce, 12);
    j0[12] = 0; j0[13] = 0; j0[14] = 0; j0[15] = 1;

    if (pt_len > 0) gcm_gctr(rk, j0, plaintext, pt_len, ciphertext);
    gcm_compute_tag(rk, h, j0, aad, aad_len, ciphertext, pt_len, tag);

    zv_secure_zero(rk, sizeof(rk));
    zv_secure_zero(h, sizeof(h));
    return ZV_OK;
}

zv_status_t zv_aes256_gcm_decrypt(const uint8_t key[32],
                                  const uint8_t nonce[12],
                                  const uint8_t *aad, size_t aad_len,
                                  const uint8_t *ciphertext, size_t ct_len,
                                  const uint8_t tag[16],
                                  uint8_t *plaintext) {
    if (!key || !nonce || !tag || (ct_len > 0 && (!ciphertext || !plaintext))) {
        return ZV_ERR_INVALID_ARG;
    }
    uint8_t rk[240], h[16], zero[16] = {0}, j0[16], expected_tag[16];
    aes256_key_expand(key, rk);
    aes256_encrypt_block(rk, zero, h);

    memcpy(j0, nonce, 12);
    j0[12] = 0; j0[13] = 0; j0[14] = 0; j0[15] = 1;

    /* Authenticate BEFORE decrypting (verify-then-decrypt) */
    gcm_compute_tag(rk, h, j0, aad, aad_len, ciphertext, ct_len, expected_tag);
    int mismatch = zv_ct_memcmp(expected_tag, tag, 16);
    zv_secure_zero(expected_tag, sizeof(expected_tag));

    if (mismatch != 0) {
        if (plaintext && ct_len > 0) zv_secure_zero(plaintext, ct_len);
        zv_secure_zero(rk, sizeof(rk));
        zv_secure_zero(h, sizeof(h));
        return ZV_ERR_AUTH_FAILED;
    }

    if (ct_len > 0) gcm_gctr(rk, j0, ciphertext, ct_len, plaintext);
    zv_secure_zero(rk, sizeof(rk));
    zv_secure_zero(h, sizeof(h));
    return ZV_OK;
}
