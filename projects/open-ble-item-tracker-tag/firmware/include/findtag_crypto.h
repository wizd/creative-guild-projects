#ifndef FINDTAG_CRYPTO_H
#define FINDTAG_CRYPTO_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define FINDTAG_KEY_LEN       32U
#define FINDTAG_MAC_LEN       6U
#define FINDTAG_TAG_TOKEN_LEN 8U

typedef struct {
    uint64_t epoch;
    uint8_t  mac[FINDTAG_MAC_LEN];
    uint8_t  tag_token[FINDTAG_TAG_TOKEN_LEN];
    uint8_t  epoch_key[FINDTAG_KEY_LEN];
} findtag_epoch_identity_t;

void findtag_sha256(const uint8_t *data, size_t len, uint8_t out_digest[32]);

void findtag_hmac_sha256(
    const uint8_t *key, size_t key_len,
    const uint8_t *msg, size_t msg_len,
    uint8_t out_mac[32]
);

void findtag_hkdf_sha256(
    const uint8_t *salt, size_t salt_len,
    const uint8_t *ikm, size_t ikm_len,
    const uint8_t *info, size_t info_len,
    uint8_t *okm, size_t okm_len
);

bool findtag_ct_memcmp(const uint8_t *a, const uint8_t *b, size_t len);

/* Derive 15-minute privacy-rotating BLE MAC, 8-byte adv token, and epoch key */
void findtag_derive_epoch_identity(
    const uint8_t master_key[FINDTAG_KEY_LEN],
    uint64_t epoch,
    findtag_epoch_identity_t *out
);

/* Compute 2-byte truncated HMAC authentication tag for BLE advertising frame */
void findtag_compute_adv_auth(
    const uint8_t epoch_key[FINDTAG_KEY_LEN],
    const uint8_t *header_and_token,
    size_t len,
    uint8_t out_auth[2]
);

/* Owner-side verification of a rotating tag token within +/- window_epochs clock drift */
bool findtag_verify_owner_token(
    const uint8_t master_key[FINDTAG_KEY_LEN],
    uint64_t center_epoch,
    uint32_t window_epochs,
    const uint8_t observed_token[FINDTAG_TAG_TOKEN_LEN],
    uint64_t *out_matched_epoch
);

#endif /* FINDTAG_CRYPTO_H */
