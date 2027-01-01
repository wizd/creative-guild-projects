#include "findtag_crypto.h"
#include <string.h>

static const uint32_t SHA256_K[64] = {
    0x428a2f98U, 0x71374491U, 0xb5c0fbcfU, 0xe9b5dba5U, 0x3956c25bU, 0x59f111f1U, 0x923f82a4U, 0xab1c5ed5U,
    0xd807aa98U, 0x12835b01U, 0x243185beU, 0x550c7dc3U, 0x72be5d74U, 0x80deb1feU, 0x9bdc06a7U, 0xc19bf174U,
    0xe49b69c1U, 0xefbe4786U, 0x0fc19dc6U, 0x240ca1ccU, 0x2de92c6fU, 0x4a7484aaU, 0x5cb0a9dcU, 0x76f988daU,
    0x983e5152U, 0xa831c66dU, 0xb00327c8U, 0xbf597fc7U, 0xc6e00bf3U, 0xd5a79147U, 0x06ca6351U, 0x14292967U,
    0x27b70a85U, 0x2e1b2138U, 0x4d2c6dfcU, 0x53380d13U, 0x650a7354U, 0x766a0abbU, 0x81c2c92eU, 0x92722c85U,
    0xa2bfe8a1U, 0xa81a664bU, 0xc24b8b70U, 0xc76c51a3U, 0xd192e819U, 0xd6990624U, 0xf40e3585U, 0x106aa070U,
    0x19a4c116U, 0x1e376c08U, 0x2748774cU, 0x34b0bcb5U, 0x391c0cb3U, 0x4ed8aa4aU, 0x5b9cca4fU, 0x682e6ff3U,
    0x748f82eeU, 0x78a5636fU, 0x84c87814U, 0x8cc70208U, 0x90befffaU, 0xa4506cebU, 0xbef9a3f7U, 0xc67178f2U
};

static inline uint32_t rotr32(uint32_t x, uint32_t n) {
    return (x >> n) | (x << (32U - n));
}

typedef struct {
    uint32_t state[8];
    uint64_t bitlen;
    uint8_t  buf[64];
    size_t   buf_len;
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
    ctx->state[0] = 0x6a09e667U; ctx->state[1] = 0xbb67ae85U;
    ctx->state[2] = 0x3c6ef372U; ctx->state[3] = 0xa54ff53aU;
    ctx->state[4] = 0x510e527fU; ctx->state[5] = 0x9b05688cU;
    ctx->state[6] = 0x1f83d9abU; ctx->state[7] = 0x5be0cd19U;
    ctx->bitlen = 0;
    ctx->buf_len = 0;
}

static void sha256_update(sha256_ctx_t *ctx, const uint8_t *data, size_t len) {
    for (size_t i = 0; i < len; ++i) {
        ctx->buf[ctx->buf_len++] = data[i];
        if (ctx->buf_len == 64U) {
            sha256_transform(ctx, ctx->buf);
            ctx->bitlen += 512U;
            ctx->buf_len = 0;
        }
    }
}

static void sha256_final(sha256_ctx_t *ctx, uint8_t out[32]) {
    ctx->bitlen += (uint64_t)ctx->buf_len * 8U;
    ctx->buf[ctx->buf_len++] = 0x80U;
    if (ctx->buf_len > 56U) {
        while (ctx->buf_len < 64U) ctx->buf[ctx->buf_len++] = 0x00U;
        sha256_transform(ctx, ctx->buf);
        ctx->buf_len = 0;
    }
    while (ctx->buf_len < 56U) ctx->buf[ctx->buf_len++] = 0x00U;
    for (int i = 7; i >= 0; --i) {
        ctx->buf[ctx->buf_len++] = (uint8_t)((ctx->bitlen >> (i * 8)) & 0xFFU);
    }
    sha256_transform(ctx, ctx->buf);
    for (int i = 0; i < 8; ++i) {
        out[i * 4]     = (uint8_t)((ctx->state[i] >> 24) & 0xFFU);
        out[i * 4 + 1] = (uint8_t)((ctx->state[i] >> 16) & 0xFFU);
        out[i * 4 + 2] = (uint8_t)((ctx->state[i] >> 8) & 0xFFU);
        out[i * 4 + 3] = (uint8_t)(ctx->state[i] & 0xFFU);
    }
}

void findtag_sha256(const uint8_t *data, size_t len, uint8_t out_digest[32]) {
    sha256_ctx_t ctx;
    sha256_init(&ctx);
    if (len > 0U) {
        sha256_update(&ctx, data, len);
    }
    sha256_final(&ctx, out_digest);
}

void findtag_hmac_sha256(
    const uint8_t *key, size_t key_len,
    const uint8_t *msg, size_t msg_len,
    uint8_t out_mac[32]
) {
    uint8_t k_block[64];
    memset(k_block, 0, sizeof(k_block));
    if (key_len > 64U) {
        findtag_sha256(key, key_len, k_block);
    } else if (key_len > 0U) {
        memcpy(k_block, key, key_len);
    }

    uint8_t ipad[64];
    uint8_t opad[64];
    for (size_t i = 0; i < 64U; ++i) {
        ipad[i] = k_block[i] ^ 0x36U;
        opad[i] = k_block[i] ^ 0x5CU;
    }

    uint8_t inner_hash[32];
    sha256_ctx_t ctx;
    sha256_init(&ctx);
    sha256_update(&ctx, ipad, 64U);
    if (msg_len > 0U) {
        sha256_update(&ctx, msg, msg_len);
    }
    sha256_final(&ctx, inner_hash);

    sha256_init(&ctx);
    sha256_update(&ctx, opad, 64U);
    sha256_update(&ctx, inner_hash, 32U);
    sha256_final(&ctx, out_mac);
}

void findtag_hkdf_sha256(
    const uint8_t *salt, size_t salt_len,
    const uint8_t *ikm, size_t ikm_len,
    const uint8_t *info, size_t info_len,
    uint8_t *okm, size_t okm_len
) {
    uint8_t zero_salt[32];
    memset(zero_salt, 0, sizeof(zero_salt));
    if (salt == NULL || salt_len == 0U) {
        salt = zero_salt;
        salt_len = sizeof(zero_salt);
    }

    uint8_t prk[32];
    findtag_hmac_sha256(salt, salt_len, ikm, ikm_len, prk);

    uint8_t t[32];
    size_t t_len = 0U;
    size_t produced = 0U;
    uint8_t counter = 1U;

    while (produced < okm_len) {
        uint8_t buf[32 + 128 + 1];
        size_t safe_info = info_len > 128U ? 128U : info_len;
        size_t pos = 0U;
        if (t_len > 0U) {
            memcpy(buf + pos, t, t_len);
            pos += t_len;
        }
        if (safe_info > 0U && info != NULL) {
            memcpy(buf + pos, info, safe_info);
            pos += safe_info;
        }
        buf[pos++] = counter++;
        findtag_hmac_sha256(prk, sizeof(prk), buf, pos, t);
        t_len = 32U;

        size_t take = (okm_len - produced) < 32U ? (okm_len - produced) : 32U;
        memcpy(okm + produced, t, take);
        produced += take;
    }
}

bool findtag_ct_memcmp(const uint8_t *a, const uint8_t *b, size_t len) {
    uint8_t diff = 0U;
    for (size_t i = 0; i < len; ++i) {
        diff |= (uint8_t)(a[i] ^ b[i]);
    }
    return diff == 0U;
}

static void encode_u64_be(uint64_t val, uint8_t out[8]) {
    for (int i = 0; i < 8; ++i) {
        out[i] = (uint8_t)((val >> ((7 - i) * 8)) & 0xFFU);
    }
}

void findtag_derive_epoch_identity(
    const uint8_t master_key[FINDTAG_KEY_LEN],
    uint64_t epoch,
    findtag_epoch_identity_t *out
) {
    uint8_t salt[8];
    encode_u64_be(epoch, salt);
    out->epoch = epoch;

    /* 1. Derive 32-byte per-epoch key */
    const uint8_t info_key[] = "findtag-epoch-key-v1";
    findtag_hkdf_sha256(salt, sizeof(salt), master_key, FINDTAG_KEY_LEN,
                        info_key, sizeof(info_key) - 1U, out->epoch_key, FINDTAG_KEY_LEN);

    /* 2. Derive 6-byte Bluetooth Resolvable Private Address (top 2 bits = 01) */
    const uint8_t info_mac[] = "findtag-mac-v1";
    findtag_hkdf_sha256(salt, sizeof(salt), master_key, FINDTAG_KEY_LEN,
                        info_mac, sizeof(info_mac) - 1U, out->mac, FINDTAG_MAC_LEN);
    out->mac[0] = (uint8_t)((out->mac[0] & 0x3FU) | 0x40U);
    /* Ensure lower 46 bits are not all 0 or all 1 per Bluetooth Core Spec */
    if ((out->mac[0] & 0x3FU) == 0U && out->mac[1] == 0U && out->mac[2] == 0U &&
        out->mac[3] == 0U && out->mac[4] == 0U && out->mac[5] == 0U) {
        out->mac[5] = 0x01U;
    }

    /* 3. Derive 8-byte ephemeral rotating advertising tag token */
    const uint8_t info_adv[] = "findtag-adv-v1";
    findtag_hkdf_sha256(salt, sizeof(salt), master_key, FINDTAG_KEY_LEN,
                        info_adv, sizeof(info_adv) - 1U, out->tag_token, FINDTAG_TAG_TOKEN_LEN);
}

void findtag_compute_adv_auth(
    const uint8_t epoch_key[FINDTAG_KEY_LEN],
    const uint8_t *header_and_token,
    size_t len,
    uint8_t out_auth[2]
) {
    uint8_t full_mac[32];
    findtag_hmac_sha256(epoch_key, FINDTAG_KEY_LEN, header_and_token, len, full_mac);
    out_auth[0] = full_mac[0];
    out_auth[1] = full_mac[1];
}

bool findtag_verify_owner_token(
    const uint8_t master_key[FINDTAG_KEY_LEN],
    uint64_t center_epoch,
    uint32_t window_epochs,
    const uint8_t observed_token[FINDTAG_TAG_TOKEN_LEN],
    uint64_t *out_matched_epoch
) {
    uint64_t start = center_epoch > window_epochs ? (center_epoch - window_epochs) : 0U;
    uint64_t end = center_epoch + window_epochs;
    for (uint64_t e = start; e <= end; ++e) {
        findtag_epoch_identity_t cand;
        findtag_derive_epoch_identity(master_key, e, &cand);
        if (findtag_ct_memcmp(cand.tag_token, observed_token, FINDTAG_TAG_TOKEN_LEN)) {
            if (out_matched_epoch != NULL) {
                *out_matched_epoch = e;
            }
            return true;
        }
    }
    return false;
}
