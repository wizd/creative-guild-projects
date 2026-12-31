#ifndef ZV_VAULT_H
#define ZV_VAULT_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "zv_config.h"
#include "zv_totp.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint16_t version;
    uint8_t  kdf_id;
    uint8_t  flags;
    uint32_t kdf_param1;
    uint32_t kdf_param2;
    uint32_t kdf_param3;
    uint8_t  salt[ZV_SALT_SIZE];
    uint8_t  nonce[ZV_NONCE_SIZE];
    uint32_t ciphertext_len;
    uint32_t entry_count;
} zv_vault_header_t;

typedef struct {
    char           label[ZV_MAX_LABEL_LEN + 1];
    char           username[ZV_MAX_USER_LEN + 1];
    char           password[ZV_MAX_PASS_LEN + 1];
    uint8_t        totp_secret[ZV_MAX_TOTP_KEY_LEN];
    uint16_t       totp_secret_len;
    uint8_t        totp_digits;
    uint8_t        totp_period;
    zv_totp_algo_t totp_algo;
    uint8_t        flags;
    char           notes[ZV_MAX_NOTES_LEN + 1];
} zv_entry_t;

typedef struct {
    zv_entry_t entries[ZV_MAX_ENTRIES];
    uint32_t   count;
} zv_vault_t;

/* Persistent Anti-Brute-Force Lockout State */
typedef struct {
    uint32_t failed_attempts;
    uint32_t max_attempts;
    uint64_t lockout_until_epoch;
    uint8_t  auto_wipe;
    uint8_t  wiped;
} zv_lockout_state_t;

typedef void (*zv_wipe_fn)(void *ctx);

/* Lockout State Management */
void zv_lockout_init(zv_lockout_state_t *st, uint32_t max_attempts, bool auto_wipe);
zv_status_t zv_lockout_check(const zv_lockout_state_t *st, uint64_t now_epoch, uint64_t *wait_sec_out);
zv_status_t zv_lockout_record_failure(zv_lockout_state_t *st, uint64_t now_epoch,
                                      zv_wipe_fn wipe_cb, void *wipe_ctx,
                                      uint64_t *wait_sec_out);
void zv_lockout_record_success(zv_lockout_state_t *st);

/* Header Parse & Serialize */
zv_status_t zv_vault_parse_header(const uint8_t *blob, size_t blob_len, zv_vault_header_t *hdr);

/* Encrypt a vault struct into ZeroVault v1 binary image */
zv_status_t zv_vault_seal(const zv_vault_t *vault,
                          const uint8_t *pin, size_t pin_len,
                          uint8_t kdf_id,
                          uint32_t kdf_p1, uint32_t kdf_p2, uint32_t kdf_p3,
                          uint8_t flags,
                          const uint8_t salt[ZV_SALT_SIZE],
                          const uint8_t nonce[ZV_NONCE_SIZE],
                          uint8_t *out_blob, size_t out_cap, size_t *out_len);

/* Decrypt & authenticate a ZeroVault v1 binary image */
zv_status_t zv_vault_open(const uint8_t *blob, size_t blob_len,
                          const uint8_t *pin, size_t pin_len,
                          zv_vault_t *out_vault);

/* Full Zero-Trust Unlock: combines lockout check, KDF+GCM auth, backoff, and optional self-destruct */
zv_status_t zv_vault_unlock_guarded(uint8_t *blob, size_t blob_len,
                                    const uint8_t *pin, size_t pin_len,
                                    uint64_t now_epoch,
                                    zv_lockout_state_t *lockout,
                                    zv_vault_t *out_vault,
                                    uint64_t *wait_sec_out);

/* Securely clear decrypted vault from RAM */
void zv_vault_zero(zv_vault_t *vault);

#ifdef __cplusplus
}
#endif

#endif /* ZV_VAULT_H */
