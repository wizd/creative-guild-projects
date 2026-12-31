#include "zv_vault.h"
#include "zv_crypto.h"

#include <stdlib.h>
#include <string.h>

static inline uint16_t rd_be16(const uint8_t *p) {
    return (uint16_t)(((uint16_t)p[0] << 8) | (uint16_t)p[1]);
}

static inline uint32_t rd_be32(const uint8_t *p) {
    return ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16) |
           ((uint32_t)p[2] << 8)  | ((uint32_t)p[3]);
}

static inline void wr_be16(uint8_t *p, uint16_t v) {
    p[0] = (uint8_t)(v >> 8);
    p[1] = (uint8_t)(v);
}

static inline void wr_be32(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)(v >> 24);
    p[1] = (uint8_t)(v >> 16);
    p[2] = (uint8_t)(v >> 8);
    p[3] = (uint8_t)(v);
}

/* ============================================================================
 * Anti-Brute-Force Lockout & Self-Destruct State Machine
 * ============================================================================ */

void zv_lockout_init(zv_lockout_state_t *st, uint32_t max_attempts, bool auto_wipe) {
    if (!st) return;
    st->failed_attempts = 0;
    st->max_attempts = (max_attempts >= 5u) ? max_attempts : ZV_LOCKOUT_MAX_TRIES;
    st->lockout_until_epoch = 0;
    st->auto_wipe = auto_wipe ? 1u : 0u;
    st->wiped = 0;
}

zv_status_t zv_lockout_check(const zv_lockout_state_t *st, uint64_t now_epoch, uint64_t *wait_sec_out) {
    if (!st) return ZV_ERR_INVALID_ARG;
    if (wait_sec_out) *wait_sec_out = 0;
    if (st->wiped) return ZV_ERR_WIPED;
    if (st->lockout_until_epoch > now_epoch) {
        if (wait_sec_out) *wait_sec_out = st->lockout_until_epoch - now_epoch;
        return ZV_ERR_LOCKED_OUT;
    }
    return ZV_OK;
}

zv_status_t zv_lockout_record_failure(zv_lockout_state_t *st, uint64_t now_epoch,
                                      zv_wipe_fn wipe_cb, void *wipe_ctx,
                                      uint64_t *wait_sec_out) {
    if (!st) return ZV_ERR_INVALID_ARG;
    if (wait_sec_out) *wait_sec_out = 0;
    if (st->wiped) return ZV_ERR_WIPED;

    st->failed_attempts++;

    if (st->auto_wipe && st->failed_attempts >= st->max_attempts) {
        st->wiped = 1;
        st->lockout_until_epoch = UINT64_MAX;
        if (wipe_cb) wipe_cb(wipe_ctx);
        return ZV_ERR_WIPED;
    }

    if (st->failed_attempts > ZV_LOCKOUT_FREE_TRIES) {
        uint32_t exp = st->failed_attempts - (ZV_LOCKOUT_FREE_TRIES + 1u);
        if (exp > 16u) exp = 16u; /* cap overflow (~22 days) */
        uint64_t delay = (uint64_t)ZV_LOCKOUT_BASE_SEC << exp;
        st->lockout_until_epoch = now_epoch + delay;
        if (wait_sec_out) *wait_sec_out = delay;
        return ZV_ERR_LOCKED_OUT;
    }
    return ZV_ERR_AUTH_FAILED;
}

void zv_lockout_record_success(zv_lockout_state_t *st) {
    if (!st) return;
    st->failed_attempts = 0;
    st->lockout_until_epoch = 0;
}

/* ============================================================================
 * ZeroVault v1 Binary Header & Key Derivation
 * ============================================================================ */

zv_status_t zv_vault_parse_header(const uint8_t *blob, size_t blob_len, zv_vault_header_t *hdr) {
    if (!blob || !hdr || blob_len < ZV_HEADER_SIZE + ZV_TAG_SIZE) {
        return ZV_ERR_INVALID_ARG;
    }
    if (memcmp(blob, ZV_VAULT_MAGIC, 8) != 0) {
        return ZV_ERR_BAD_MAGIC;
    }
    hdr->version = rd_be16(blob + 8);
    if (hdr->version != ZV_VAULT_VERSION) {
        return ZV_ERR_UNSUPPORTED_VERSION;
    }
    hdr->kdf_id = blob[10];
    if (hdr->kdf_id != ZV_KDF_PBKDF2_SHA256 && hdr->kdf_id != ZV_KDF_ARGON2ID) {
        return ZV_ERR_UNSUPPORTED_KDF;
    }
    hdr->flags          = blob[11];
    hdr->kdf_param1     = rd_be32(blob + 12);
    hdr->kdf_param2     = rd_be32(blob + 16);
    hdr->kdf_param3     = rd_be32(blob + 20);
    memcpy(hdr->salt,  blob + 24, ZV_SALT_SIZE);
    memcpy(hdr->nonce, blob + 40, ZV_NONCE_SIZE);
    hdr->ciphertext_len = rd_be32(blob + 52);
    hdr->entry_count    = rd_be32(blob + 56);
    uint32_t reserved   = rd_be32(blob + 60);
    if (reserved != 0u) return ZV_ERR_CORRUPT_PAYLOAD;

    if (blob_len < (size_t)ZV_HEADER_SIZE + (size_t)hdr->ciphertext_len + ZV_TAG_SIZE) {
        return ZV_ERR_CORRUPT_PAYLOAD;
    }
    return ZV_OK;
}

static zv_status_t derive_key(const zv_vault_header_t *hdr,
                              const uint8_t *pin, size_t pin_len,
                              uint8_t out_key[32]) {
    if (hdr->kdf_id == ZV_KDF_PBKDF2_SHA256) {
        return zv_pbkdf2_hmac_sha256(pin, pin_len, hdr->salt, ZV_SALT_SIZE,
                                     hdr->kdf_param1, out_key, 32);
    }
    if (hdr->kdf_id == ZV_KDF_ARGON2ID) {
        return zv_argon2id(pin, pin_len, hdr->salt, ZV_SALT_SIZE,
                           hdr->kdf_param1, hdr->kdf_param2, hdr->kdf_param3,
                           out_key, 32);
    }
    return ZV_ERR_UNSUPPORTED_KDF;
}

/* ============================================================================
 * Plaintext Payload Serialization / Deserialization (ZVP1)
 * ============================================================================ */

static zv_status_t encode_str(uint8_t *buf, size_t cap, size_t *pos, const char *s, size_t max_len) {
    size_t slen = strlen(s);
    if (slen > max_len) return ZV_ERR_INVALID_ARG;
    if (*pos + 2 + slen > cap) return ZV_ERR_BUFFER_TOO_SMALL;
    wr_be16(buf + *pos, (uint16_t)slen);
    *pos += 2;
    if (slen > 0) {
        memcpy(buf + *pos, s, slen);
        *pos += slen;
    }
    return ZV_OK;
}

static zv_status_t decode_str(const uint8_t *buf, size_t len, size_t *pos, char *out, size_t max_len) {
    if (*pos + 2 > len) return ZV_ERR_CORRUPT_PAYLOAD;
    uint16_t slen = rd_be16(buf + *pos);
    *pos += 2;
    if (slen > max_len || *pos + slen > len) return ZV_ERR_CORRUPT_PAYLOAD;
    if (slen > 0) memcpy(out, buf + *pos, slen);
    out[slen] = '\0';
    *pos += slen;
    return ZV_OK;
}

zv_status_t zv_vault_seal(const zv_vault_t *vault,
                          const uint8_t *pin, size_t pin_len,
                          uint8_t kdf_id,
                          uint32_t kdf_p1, uint32_t kdf_p2, uint32_t kdf_p3,
                          uint8_t flags,
                          const uint8_t salt[ZV_SALT_SIZE],
                          const uint8_t nonce[ZV_NONCE_SIZE],
                          uint8_t *out_blob, size_t out_cap, size_t *out_len) {
    if (!vault || !pin || pin_len == 0 || !salt || !nonce || !out_blob || !out_len) {
        return ZV_ERR_INVALID_ARG;
    }
    if (vault->count > ZV_MAX_ENTRIES) return ZV_ERR_INVALID_ARG;

    /* Allocate plaintext staging buffer */
    size_t pt_cap = 8 + (size_t)vault->count * 700u;
    uint8_t *pt = (uint8_t *)malloc(pt_cap);
    if (!pt) return ZV_ERR_OOM;

    size_t pos = 0;
    wr_be32(pt + pos, ZV_PAYLOAD_MAGIC); pos += 4;
    wr_be32(pt + pos, vault->count);     pos += 4;

    zv_status_t st = ZV_OK;
    for (uint32_t i = 0; i < vault->count; i++) {
        const zv_entry_t *e = &vault->entries[i];
        if ((st = encode_str(pt, pt_cap, &pos, e->label, ZV_MAX_LABEL_LEN)) != ZV_OK) break;
        if ((st = encode_str(pt, pt_cap, &pos, e->username, ZV_MAX_USER_LEN)) != ZV_OK) break;
        if ((st = encode_str(pt, pt_cap, &pos, e->password, ZV_MAX_PASS_LEN)) != ZV_OK) break;
        if (e->totp_secret_len > ZV_MAX_TOTP_KEY_LEN || pos + 2 + e->totp_secret_len + 4 > pt_cap) {
            st = ZV_ERR_INVALID_ARG;
            break;
        }
        wr_be16(pt + pos, e->totp_secret_len); pos += 2;
        if (e->totp_secret_len > 0) {
            memcpy(pt + pos, e->totp_secret, e->totp_secret_len);
            pos += e->totp_secret_len;
        }
        pt[pos++] = e->totp_digits ? e->totp_digits : 6u;
        pt[pos++] = e->totp_period ? e->totp_period : 30u;
        pt[pos++] = (uint8_t)e->totp_algo;
        pt[pos++] = e->flags;
        if ((st = encode_str(pt, pt_cap, &pos, e->notes, ZV_MAX_NOTES_LEN)) != ZV_OK) break;
    }

    if (st != ZV_OK) {
        zv_secure_zero(pt, pt_cap);
        free(pt);
        return st;
    }

    size_t total_needed = ZV_HEADER_SIZE + pos + ZV_TAG_SIZE;
    if (out_cap < total_needed) {
        zv_secure_zero(pt, pt_cap);
        free(pt);
        return ZV_ERR_BUFFER_TOO_SMALL;
    }

    /* Populate 64-byte header (used verbatim as AES-GCM AAD) */
    memset(out_blob, 0, ZV_HEADER_SIZE);
    memcpy(out_blob, ZV_VAULT_MAGIC, 8);
    wr_be16(out_blob + 8, ZV_VAULT_VERSION);
    out_blob[10] = kdf_id;
    out_blob[11] = flags;
    wr_be32(out_blob + 12, kdf_p1);
    wr_be32(out_blob + 16, kdf_p2);
    wr_be32(out_blob + 20, kdf_p3);
    memcpy(out_blob + 24, salt, ZV_SALT_SIZE);
    memcpy(out_blob + 40, nonce, ZV_NONCE_SIZE);
    wr_be32(out_blob + 52, (uint32_t)pos);
    wr_be32(out_blob + 56, vault->count);
    wr_be32(out_blob + 60, 0u);

    zv_vault_header_t hdr;
    st = zv_vault_parse_header(out_blob, total_needed, &hdr);
    uint8_t key[32];
    if (st == ZV_OK) st = derive_key(&hdr, pin, pin_len, key);
    if (st == ZV_OK) {
        st = zv_aes256_gcm_encrypt(key, nonce,
                                   out_blob, ZV_HEADER_SIZE,
                                   pt, pos,
                                   out_blob + ZV_HEADER_SIZE,
                                   out_blob + ZV_HEADER_SIZE + pos);
    }

    zv_secure_zero(key, sizeof(key));
    zv_secure_zero(pt, pt_cap);
    free(pt);
    if (st == ZV_OK) *out_len = total_needed;
    return st;
}

zv_status_t zv_vault_open(const uint8_t *blob, size_t blob_len,
                          const uint8_t *pin, size_t pin_len,
                          zv_vault_t *out_vault) {
    if (!blob || !pin || pin_len == 0 || !out_vault) return ZV_ERR_INVALID_ARG;
    zv_vault_zero(out_vault);

    zv_vault_header_t hdr;
    zv_status_t st = zv_vault_parse_header(blob, blob_len, &hdr);
    if (st != ZV_OK) return st;

    uint8_t key[32];
    st = derive_key(&hdr, pin, pin_len, key);
    if (st != ZV_OK) {
        zv_secure_zero(key, sizeof(key));
        return st;
    }

    uint8_t *pt = (uint8_t *)malloc(hdr.ciphertext_len > 0 ? hdr.ciphertext_len : 1u);
    if (!pt) {
        zv_secure_zero(key, sizeof(key));
        return ZV_ERR_OOM;
    }

    const uint8_t *ct  = blob + ZV_HEADER_SIZE;
    const uint8_t *tag = blob + ZV_HEADER_SIZE + hdr.ciphertext_len;
    st = zv_aes256_gcm_decrypt(key, hdr.nonce, blob, ZV_HEADER_SIZE, ct, hdr.ciphertext_len, tag, pt);
    zv_secure_zero(key, sizeof(key));

    if (st != ZV_OK) {
        zv_secure_zero(pt, hdr.ciphertext_len);
        free(pt);
        return st;
    }

    /* Parse plaintext payload */
    if (hdr.ciphertext_len < 8u) {
        zv_secure_zero(pt, hdr.ciphertext_len);
        free(pt);
        return ZV_ERR_CORRUPT_PAYLOAD;
    }
    uint32_t pmagic = rd_be32(pt);
    uint32_t pcount = rd_be32(pt + 4);
    if (pmagic != ZV_PAYLOAD_MAGIC || pcount != hdr.entry_count || pcount > ZV_MAX_ENTRIES) {
        zv_secure_zero(pt, hdr.ciphertext_len);
        free(pt);
        return ZV_ERR_CORRUPT_PAYLOAD;
    }

    size_t pos = 8;
    for (uint32_t i = 0; i < pcount; i++) {
        zv_entry_t *e = &out_vault->entries[i];
        if ((st = decode_str(pt, hdr.ciphertext_len, &pos, e->label, ZV_MAX_LABEL_LEN)) != ZV_OK) break;
        if ((st = decode_str(pt, hdr.ciphertext_len, &pos, e->username, ZV_MAX_USER_LEN)) != ZV_OK) break;
        if ((st = decode_str(pt, hdr.ciphertext_len, &pos, e->password, ZV_MAX_PASS_LEN)) != ZV_OK) break;
        if (pos + 2 > hdr.ciphertext_len) { st = ZV_ERR_CORRUPT_PAYLOAD; break; }
        uint16_t tlen = rd_be16(pt + pos); pos += 2;
        if (tlen > ZV_MAX_TOTP_KEY_LEN || pos + tlen + 4 > hdr.ciphertext_len) {
            st = ZV_ERR_CORRUPT_PAYLOAD;
            break;
        }
        e->totp_secret_len = tlen;
        if (tlen > 0) {
            memcpy(e->totp_secret, pt + pos, tlen);
            pos += tlen;
        }
        e->totp_digits = pt[pos++];
        e->totp_period = pt[pos++];
        e->totp_algo   = (zv_totp_algo_t)pt[pos++];
        e->flags       = pt[pos++];
        if ((st = decode_str(pt, hdr.ciphertext_len, &pos, e->notes, ZV_MAX_NOTES_LEN)) != ZV_OK) break;
    }

    if (st == ZV_OK && pos != hdr.ciphertext_len) {
        st = ZV_ERR_CORRUPT_PAYLOAD;
    }

    zv_secure_zero(pt, hdr.ciphertext_len);
    free(pt);

    if (st != ZV_OK) {
        zv_vault_zero(out_vault);
        return st;
    }
    out_vault->count = pcount;
    return ZV_OK;
}

typedef struct {
    uint8_t *blob;
    size_t   len;
} blob_wipe_ctx_t;

static void wipe_blob_cb(void *ctx) {
    blob_wipe_ctx_t *w = (blob_wipe_ctx_t *)ctx;
    if (w && w->blob && w->len > 0) {
        zv_secure_zero(w->blob, w->len);
    }
}

zv_status_t zv_vault_unlock_guarded(uint8_t *blob, size_t blob_len,
                                    const uint8_t *pin, size_t pin_len,
                                    uint64_t now_epoch,
                                    zv_lockout_state_t *lockout,
                                    zv_vault_t *out_vault,
                                    uint64_t *wait_sec_out) {
    if (!blob || !pin || !lockout || !out_vault) return ZV_ERR_INVALID_ARG;
    if (wait_sec_out) *wait_sec_out = 0;

    zv_status_t st = zv_lockout_check(lockout, now_epoch, wait_sec_out);
    if (st != ZV_OK) return st;

    st = zv_vault_open(blob, blob_len, pin, pin_len, out_vault);
    if (st == ZV_OK) {
        zv_lockout_record_success(lockout);
        return ZV_OK;
    }

    if (st == ZV_ERR_AUTH_FAILED) {
        blob_wipe_ctx_t wctx = { blob, blob_len };
        return zv_lockout_record_failure(lockout, now_epoch, wipe_blob_cb, &wctx, wait_sec_out);
    }
    return st;
}

void zv_vault_zero(zv_vault_t *vault) {
    if (vault) zv_secure_zero(vault, sizeof(*vault));
}
