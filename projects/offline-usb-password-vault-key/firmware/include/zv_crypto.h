#ifndef ZV_CRYPTO_H
#define ZV_CRYPTO_H

#include <stddef.h>
#include <stdint.h>
#include "zv_config.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Constant-time memory zeroization (cannot be optimized out by compiler) */
void zv_secure_zero(void *ptr, size_t len);

/* Constant-time byte comparison: returns 0 if equal, non-zero otherwise */
int zv_ct_memcmp(const uint8_t *a, const uint8_t *b, size_t len);

/* SHA-256 (FIPS 180-4) */
void zv_sha256(const uint8_t *data, size_t len, uint8_t out[32]);

/* HMAC-SHA256 (RFC 2104) */
void zv_hmac_sha256(const uint8_t *key, size_t key_len,
                    const uint8_t *msg, size_t msg_len,
                    uint8_t out[32]);

/* PBKDF2-HMAC-SHA256 (RFC 8018) */
zv_status_t zv_pbkdf2_hmac_sha256(const uint8_t *password, size_t password_len,
                                  const uint8_t *salt, size_t salt_len,
                                  uint32_t iterations,
                                  uint8_t *out_key, size_t out_len);

/* BLAKE2b (RFC 7693) — used internally by Argon2id */
void zv_blake2b(const uint8_t *data, size_t data_len, uint8_t *out, size_t out_len);

/* Argon2id (RFC 9106, v=0x13) */
zv_status_t zv_argon2id(const uint8_t *password, size_t password_len,
                        const uint8_t *salt, size_t salt_len,
                        uint32_t t_cost, uint32_t m_cost_kib, uint32_t parallelism,
                        uint8_t *out_key, size_t out_len);

/* AES-256-GCM (NIST SP 800-38D) */
zv_status_t zv_aes256_gcm_encrypt(const uint8_t key[32],
                                  const uint8_t nonce[12],
                                  const uint8_t *aad, size_t aad_len,
                                  const uint8_t *plaintext, size_t pt_len,
                                  uint8_t *ciphertext,
                                  uint8_t tag[16]);

zv_status_t zv_aes256_gcm_decrypt(const uint8_t key[32],
                                  const uint8_t nonce[12],
                                  const uint8_t *aad, size_t aad_len,
                                  const uint8_t *ciphertext, size_t ct_len,
                                  const uint8_t tag[16],
                                  uint8_t *plaintext);

#ifdef __cplusplus
}
#endif

#endif /* ZV_CRYPTO_H */
