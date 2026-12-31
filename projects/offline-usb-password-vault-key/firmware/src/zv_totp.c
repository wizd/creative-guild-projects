#include "zv_totp.h"
#include "zv_crypto.h"

#include <stdio.h>
#include <string.h>

/* ============================================================================
 * SHA-1 (FIPS 180-4) & SHA-512 (FIPS 180-4) for RFC 6238 TOTP
 * ============================================================================ */

static inline uint32_t rotl32(uint32_t x, unsigned n) {
    return (x << n) | (x >> (32u - n));
}

static inline uint64_t rotr64_t(uint64_t x, unsigned n) {
    return (x >> n) | (x << (64u - n));
}

static void sha1_compute(const uint8_t *data, size_t len, uint8_t out[20]) {
    uint32_t h0 = 0x67452301u, h1 = 0xEFCDAB89u, h2 = 0x98BADCFEu,
             h3 = 0x10325476u, h4 = 0xC3D2E1F0u;

    size_t padded_len = ((len + 9u + 63u) / 64u) * 64u;
    uint8_t blk[64];
    uint64_t bitlen = (uint64_t)len * 8ULL;

    for (size_t off = 0; off < padded_len; off += 64) {
        memset(blk, 0, 64);
        for (size_t i = 0; i < 64; i++) {
            size_t pos = off + i;
            if (pos < len) blk[i] = data[pos];
            else if (pos == len) blk[i] = 0x80u;
            else if (pos >= padded_len - 8) {
                blk[i] = (uint8_t)(bitlen >> (8 * (padded_len - 1 - pos)));
            }
        }
        uint32_t w[80];
        for (int i = 0; i < 16; i++) {
            w[i] = ((uint32_t)blk[i * 4] << 24) | ((uint32_t)blk[i * 4 + 1] << 16) |
                   ((uint32_t)blk[i * 4 + 2] << 8) | ((uint32_t)blk[i * 4 + 3]);
        }
        for (int i = 16; i < 80; i++) {
            w[i] = rotl32(w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16], 1);
        }

        uint32_t a = h0, b = h1, c = h2, d = h3, e = h4;
        for (int i = 0; i < 80; i++) {
            uint32_t f, k;
            if (i < 20)      { f = (b & c) | ((~b) & d);          k = 0x5A827999u; }
            else if (i < 40) { f = b ^ c ^ d;                     k = 0x6ED9EBA1u; }
            else if (i < 60) { f = (b & c) | (b & d) | (c & d);   k = 0x8F1BBCDCu; }
            else             { f = b ^ c ^ d;                     k = 0xCA62C1D6u; }
            uint32_t tmp = rotl32(a, 5) + f + e + k + w[i];
            e = d; d = c; c = rotl32(b, 30); b = a; a = tmp;
        }
        h0 += a; h1 += b; h2 += c; h3 += d; h4 += e;
    }

    uint32_t hs[5] = { h0, h1, h2, h3, h4 };
    for (int i = 0; i < 5; i++) {
        out[i * 4 + 0] = (uint8_t)(hs[i] >> 24);
        out[i * 4 + 1] = (uint8_t)(hs[i] >> 16);
        out[i * 4 + 2] = (uint8_t)(hs[i] >> 8);
        out[i * 4 + 3] = (uint8_t)(hs[i]);
    }
}

static void hmac_sha1(const uint8_t *key, size_t key_len,
                      const uint8_t *msg, size_t msg_len,
                      uint8_t out[20]) {
    uint8_t k[64];
    memset(k, 0, sizeof(k));
    if (key_len > 64) sha1_compute(key, key_len, k);
    else memcpy(k, key, key_len);

    uint8_t ibuf[64 + 8]; /* msg_len is 8 bytes for HOTP/TOTP counter */
    uint8_t obuf[64 + 20];
    for (int i = 0; i < 64; i++) {
        ibuf[i] = k[i] ^ 0x36u;
        obuf[i] = k[i] ^ 0x5cu;
    }
    memcpy(ibuf + 64, msg, msg_len);
    sha1_compute(ibuf, 64 + msg_len, obuf + 64);
    sha1_compute(obuf, 64 + 20, out);

    zv_secure_zero(k, sizeof(k));
    zv_secure_zero(ibuf, sizeof(ibuf));
    zv_secure_zero(obuf, sizeof(obuf));
}

static const uint64_t SHA512_K[80] = {
    0x428a2f98d728ae22ULL, 0x7137449123ef65cdULL, 0xb5c0fbcfec4d3b2fULL, 0xe9b5dba58189dbbcULL,
    0x3956c25bf348b538ULL, 0x59f111f1b605d019ULL, 0x923f82a4af194f9bULL, 0xab1c5ed5da6d8118ULL,
    0xd807aa98a3030242ULL, 0x12835b0145706fbeULL, 0x243185be4ee4b28cULL, 0x550c7dc3d5ffb4e2ULL,
    0x72be5d74f27b896fULL, 0x80deb1fe3b1696b1ULL, 0x9bdc06a725c71235ULL, 0xc19bf174cf692694ULL,
    0xe49b69c19ef14ad2ULL, 0xefbe4786384f25e3ULL, 0x0fc19dc68b8cd5b5ULL, 0x240ca1cc77ac9c65ULL,
    0x2de92c6f592b0275ULL, 0x4a7484aa6ea6e483ULL, 0x5cb0a9dcbd41fbd4ULL, 0x76f988da831153b5ULL,
    0x983e5152ee66dfabULL, 0xa831c66d2db43210ULL, 0xb00327c898fb213fULL, 0xbf597fc7beef0ee4ULL,
    0xc6e00bf33da88fc2ULL, 0xd5a79147930aa725ULL, 0x06ca6351e003826fULL, 0x142929670a0e6e70ULL,
    0x27b70a8546d22ffcULL, 0x2e1b21385c26c926ULL, 0x4d2c6dfc5ac42aedULL, 0x53380d139d95b3dfULL,
    0x650a73548baf63deULL, 0x766a0abb3c77b2a8ULL, 0x81c2c92e47edaee6ULL, 0x92722c851482353bULL,
    0xa2bfe8a14cf10364ULL, 0xa81a664bbc423001ULL, 0xc24b8b70d0f89791ULL, 0xc76c51a30654be30ULL,
    0xd192e819d6ef5218ULL, 0xd69906245565a910ULL, 0xf40e35855771202aULL, 0x106aa07032bbd1b8ULL,
    0x19a4c116b8d2d0c8ULL, 0x1e376c085141ab53ULL, 0x2748774cdf8eeb99ULL, 0x34b0bcb5e19b48a8ULL,
    0x391c0cb3c5c95a63ULL, 0x4ed8aa4ae3418acbULL, 0x5b9cca4f7763e373ULL, 0x682e6ff3d6b2b8a3ULL,
    0x748f82ee5defb2fcULL, 0x78a5636f43172f60ULL, 0x84c87814a1f0ab72ULL, 0x8cc702081a6439ecULL,
    0x90befffa23631e28ULL, 0xa4506cebde82bde9ULL, 0xbef9a3f7b2c67915ULL, 0xc67178f2e372532bULL,
    0xca273eceea26619cULL, 0xd186b8c721c0c207ULL, 0xeada7dd6cde0eb1eULL, 0xf57d4f7fee6ed178ULL,
    0x06f067aa72176fbaULL, 0x0a637dc5a2c898a6ULL, 0x113f9804bef90daeULL, 0x1b710b35131c471bULL,
    0x28db77f523047d84ULL, 0x32caab7b40c72493ULL, 0x3c9ebe0a15c9bebcULL, 0x431d67c49c100d4cULL,
    0x4cc5d4becb3e42b6ULL, 0x597f299cfc657e2aULL, 0x5fcb6fab3ad6faecULL, 0x6c44198c4a475817ULL
};

static void sha512_compute(const uint8_t *data, size_t len, uint8_t out[64]) {
    uint64_t H[8] = {
        0x6a09e667f3bcc908ULL, 0xbb67ae8584caa73bULL,
        0x3c6ef372fe94f82bULL, 0xa54ff53a5f1d36f1ULL,
        0x510e527fade682d1ULL, 0x9b05688c2b3e6c1fULL,
        0x1f83d9abfb41bd6bULL, 0x5be0cd19137e2179ULL
    };
    size_t padded_len = ((len + 17u + 127u) / 128u) * 128u;
    uint8_t blk[128];
    uint64_t bitlen = (uint64_t)len * 8ULL;

    for (size_t off = 0; off < padded_len; off += 128) {
        memset(blk, 0, 128);
        for (size_t i = 0; i < 128; i++) {
            size_t pos = off + i;
            if (pos < len) blk[i] = data[pos];
            else if (pos == len) blk[i] = 0x80u;
            else if (pos >= padded_len - 8) {
                blk[i] = (uint8_t)(bitlen >> (8 * (padded_len - 1 - pos)));
            }
        }
        uint64_t w[80];
        for (int i = 0; i < 16; i++) {
            w[i] = 0;
            for (int b = 0; b < 8; b++) w[i] = (w[i] << 8) | blk[i * 8 + b];
        }
        for (int i = 16; i < 80; i++) {
            uint64_t s0 = rotr64_t(w[i - 15], 1) ^ rotr64_t(w[i - 15], 8) ^ (w[i - 15] >> 7);
            uint64_t s1 = rotr64_t(w[i - 2], 19) ^ rotr64_t(w[i - 2], 61) ^ (w[i - 2] >> 6);
            w[i] = w[i - 16] + s0 + w[i - 7] + s1;
        }
        uint64_t a = H[0], b = H[1], c = H[2], d = H[3],
                 e = H[4], f = H[5], g = H[6], h = H[7];
        for (int i = 0; i < 80; i++) {
            uint64_t S1 = rotr64_t(e, 14) ^ rotr64_t(e, 18) ^ rotr64_t(e, 41);
            uint64_t ch = (e & f) ^ ((~e) & g);
            uint64_t t1 = h + S1 + ch + SHA512_K[i] + w[i];
            uint64_t S0 = rotr64_t(a, 28) ^ rotr64_t(a, 34) ^ rotr64_t(a, 39);
            uint64_t maj = (a & b) ^ (a & c) ^ (b & c);
            uint64_t t2 = S0 + maj;
            h = g; g = f; f = e; e = d + t1;
            d = c; c = b; b = a; a = t1 + t2;
        }
        H[0] += a; H[1] += b; H[2] += c; H[3] += d;
        H[4] += e; H[5] += f; H[6] += g; H[7] += h;
    }
    for (int i = 0; i < 8; i++) {
        for (int b = 0; b < 8; b++) {
            out[i * 8 + b] = (uint8_t)(H[i] >> (56 - b * 8));
        }
    }
}

static void hmac_sha512(const uint8_t *key, size_t key_len,
                        const uint8_t *msg, size_t msg_len,
                        uint8_t out[64]) {
    uint8_t k[128];
    memset(k, 0, sizeof(k));
    if (key_len > 128) sha512_compute(key, key_len, k);
    else memcpy(k, key, key_len);

    uint8_t ibuf[128 + 8];
    uint8_t obuf[128 + 64];
    for (int i = 0; i < 128; i++) {
        ibuf[i] = k[i] ^ 0x36u;
        obuf[i] = k[i] ^ 0x5cu;
    }
    memcpy(ibuf + 128, msg, msg_len);
    sha512_compute(ibuf, 128 + msg_len, obuf + 128);
    sha512_compute(obuf, 128 + 64, out);

    zv_secure_zero(k, sizeof(k));
    zv_secure_zero(ibuf, sizeof(ibuf));
    zv_secure_zero(obuf, sizeof(obuf));
}

/* ============================================================================
 * RFC 4648 Base32 Decoder
 * ============================================================================ */

zv_status_t zv_base32_decode(const char *encoded, uint8_t *out, size_t max_out, size_t *out_len) {
    if (!encoded || !out || !out_len) return ZV_ERR_INVALID_ARG;
    uint32_t buffer = 0;
    int bits_left = 0;
    size_t count = 0;

    for (const char *p = encoded; *p != '\0'; p++) {
        char c = *p;
        if (c == ' ' || c == '-' || c == '=' || c == '\t' || c == '\r' || c == '\n') {
            continue;
        }
        int val;
        if (c >= 'A' && c <= 'Z')      val = c - 'A';
        else if (c >= 'a' && c <= 'z') val = c - 'a';
        else if (c >= '2' && c <= '7') val = (c - '2') + 26;
        else return ZV_ERR_INVALID_ARG;

        buffer = (buffer << 5) | (uint32_t)val;
        bits_left += 5;
        if (bits_left >= 8) {
            if (count >= max_out) return ZV_ERR_BUFFER_TOO_SMALL;
            bits_left -= 8;
            out[count++] = (uint8_t)((buffer >> bits_left) & 0xFFu);
        }
    }
    *out_len = count;
    return ZV_OK;
}

/* ============================================================================
 * RFC 6238 TOTP Implementation
 * ============================================================================ */

zv_status_t zv_totp_compute(const uint8_t *key, size_t key_len,
                            uint64_t unix_time,
                            uint32_t period_sec,
                            uint8_t digits,
                            zv_totp_algo_t algo,
                            uint32_t *out_code) {
    if (!key || key_len == 0 || period_sec == 0 || !out_code || (digits != 6 && digits != 8)) {
        return ZV_ERR_INVALID_ARG;
    }

    uint64_t counter = unix_time / (uint64_t)period_sec;
    uint8_t msg[8];
    for (int i = 7; i >= 0; i--) {
        msg[i] = (uint8_t)(counter & 0xFFu);
        counter >>= 8;
    }

    uint8_t digest[64];
    size_t digest_len = 0;

    switch (algo) {
        case ZV_TOTP_SHA1:
            hmac_sha1(key, key_len, msg, 8, digest);
            digest_len = 20;
            break;
        case ZV_TOTP_SHA256:
            zv_hmac_sha256(key, key_len, msg, 8, digest);
            digest_len = 32;
            break;
        case ZV_TOTP_SHA512:
            hmac_sha512(key, key_len, msg, 8, digest);
            digest_len = 64;
            break;
        default:
            return ZV_ERR_INVALID_ARG;
    }

    uint8_t offset = digest[digest_len - 1] & 0x0Fu;
    uint32_t bin_code = ((uint32_t)(digest[offset] & 0x7Fu) << 24) |
                        ((uint32_t)(digest[offset + 1] & 0xFFu) << 16) |
                        ((uint32_t)(digest[offset + 2] & 0xFFu) << 8) |
                        ((uint32_t)(digest[offset + 3] & 0xFFu));

    uint32_t mod = (digits == 6) ? 1000000u : 100000000u;
    *out_code = bin_code % mod;
    zv_secure_zero(digest, sizeof(digest));
    return ZV_OK;
}

zv_status_t zv_totp_format(const uint8_t *key, size_t key_len,
                           uint64_t unix_time,
                           uint32_t period_sec,
                           uint8_t digits,
                           zv_totp_algo_t algo,
                           char *out_str, size_t out_str_cap) {
    if (!out_str || out_str_cap < (size_t)digits + 1u) return ZV_ERR_BUFFER_TOO_SMALL;
    uint32_t code = 0;
    zv_status_t st = zv_totp_compute(key, key_len, unix_time, period_sec, digits, algo, &code);
    if (st != ZV_OK) return st;
    snprintf(out_str, out_str_cap, "%0*u", (int)digits, code);
    return ZV_OK;
}

uint32_t zv_totp_remaining_sec(uint64_t unix_time, uint32_t period_sec) {
    if (period_sec == 0) return 0;
    return period_sec - (uint32_t)(unix_time % (uint64_t)period_sec);
}
