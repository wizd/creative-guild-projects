#ifndef AIRTALLY_SHA256_H
#define AIRTALLY_SHA256_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define AIRTALLY_SHA256_DIGEST_LEN 32

typedef struct {
    uint32_t state[8];
    uint64_t bitlen;
    uint8_t data[64];
    size_t datalen;
} airtally_sha256_ctx_t;

void airtally_sha256_init(airtally_sha256_ctx_t *ctx);
void airtally_sha256_update(airtally_sha256_ctx_t *ctx, const uint8_t *data, size_t len);
void airtally_sha256_final(airtally_sha256_ctx_t *ctx, uint8_t hash[AIRTALLY_SHA256_DIGEST_LEN]);
void airtally_sha256(const uint8_t *data, size_t len, uint8_t hash[AIRTALLY_SHA256_DIGEST_LEN]);

/**
 * RFC 4648 Base64 encode.
 * Returns written string length (excluding NUL terminator), or 0 if out_cap is too small.
 */
size_t airtally_base64_encode(const uint8_t *in, size_t in_len, char *out, size_t out_cap);

#ifdef __cplusplus
}
#endif

#endif /* AIRTALLY_SHA256_H */
