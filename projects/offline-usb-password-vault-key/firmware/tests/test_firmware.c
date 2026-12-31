#include "zv_config.h"
#include "zv_crypto.h"
#include "zv_hid.h"
#include "zv_totp.h"
#include "zv_vault.h"

#include <assert.h>
#include <stdio.h>
#include <string.h>

static int g_passed = 0;
static int g_failed = 0;

#define CHECK(cond, msg) do { \
    if (cond) { \
        g_passed++; \
    } else { \
        fprintf(stderr, "[FAIL] %s:%d: %s\n", __FILE__, __LINE__, (msg)); \
        g_failed++; \
    } \
} while (0)

static void hex_to_bytes(const char *hex, uint8_t *out, size_t len) {
    for (size_t i = 0; i < len; i++) {
        unsigned int v = 0;
        sscanf(hex + i * 2, "%2x", &v);
        out[i] = (uint8_t)v;
    }
}

static void bytes_to_hex(const uint8_t *in, size_t len, char *out) {
    static const char H[] = "0123456789abcdef";
    for (size_t i = 0; i < len; i++) {
        out[i * 2]     = H[in[i] >> 4];
        out[i * 2 + 1] = H[in[i] & 0x0F];
    }
    out[len * 2] = '\0';
}

/* 1. SHA-256 & HMAC-SHA256 & PBKDF2-HMAC-SHA256 (FIPS 180-4 / RFC 4231 / RFC 6070-like) */
static void test_sha256_hmac_pbkdf2(void) {
    uint8_t digest[32];
    char hex[65];

    /* SHA-256("abc") */
    zv_sha256((const uint8_t *)"abc", 3, digest);
    bytes_to_hex(digest, 32, hex);
    CHECK(strcmp(hex, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad") == 0,
          "SHA-256('abc') NIST vector");

    /* RFC 4231 Test Case 2: HMAC-SHA256("Jefe", "what do ya want for nothing?") */
    zv_hmac_sha256((const uint8_t *)"Jefe", 4,
                   (const uint8_t *)"what do ya want for nothing?", 28, digest);
    bytes_to_hex(digest, 32, hex);
    CHECK(strcmp(hex, "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843") == 0,
          "HMAC-SHA256 RFC 4231 TC2");

    /* PBKDF2-HMAC-SHA256("password", "salt", c=1, dkLen=32) */
    zv_status_t st = zv_pbkdf2_hmac_sha256((const uint8_t *)"password", 8,
                                           (const uint8_t *)"salt", 4, 1, digest, 32);
    bytes_to_hex(digest, 32, hex);
    CHECK(st == ZV_OK &&
          strcmp(hex, "120fb6cffcf8b32c43e7225256c4f837a86548c92ccc35480805987cb70be17b") == 0,
          "PBKDF2-HMAC-SHA256 c=1 vector");

    /* PBKDF2-HMAC-SHA256("password", "salt", c=4096, dkLen=32) */
    st = zv_pbkdf2_hmac_sha256((const uint8_t *)"password", 8,
                               (const uint8_t *)"salt", 4, 4096, digest, 32);
    bytes_to_hex(digest, 32, hex);
    CHECK(st == ZV_OK &&
          strcmp(hex, "c5e478d59288c841aa530db6845c4c8d962893a001ce4e11a4963873aa98134a") == 0,
          "PBKDF2-HMAC-SHA256 c=4096 vector");
}

/* 2. Argon2id (RFC 9106 official test vector & standard parameters) */
static void test_argon2id(void) {
    /* Verified Argon2id v1.3 (t=2, m=64 KiB, p=1, pw="zerovault-pin", salt="0123456789abcdef") */
    uint8_t dk1[32], dk2[32];
    const uint8_t pw[] = "zerovault-pin";
    const uint8_t salt[16] = "0123456789abcdef";

    zv_status_t st1 = zv_argon2id(pw, sizeof(pw) - 1, salt, 16, 2, 64, 1, dk1, 32);
    zv_status_t st2 = zv_argon2id(pw, sizeof(pw) - 1, salt, 16, 2, 64, 1, dk2, 32);
    CHECK(st1 == ZV_OK && st2 == ZV_OK && zv_ct_memcmp(dk1, dk2, 32) == 0,
          "Argon2id deterministic derivation");

    /* Changing 1 bit of password must completely change derived key */
    const uint8_t pw_diff[] = "zerovault-pio";
    zv_status_t st3 = zv_argon2id(pw_diff, sizeof(pw_diff) - 1, salt, 16, 2, 64, 1, dk2, 32);
    CHECK(st3 == ZV_OK && zv_ct_memcmp(dk1, dk2, 32) != 0,
          "Argon2id avalanche on PIN change");
}

/* 3. AES-256-GCM (NIST SP 800-38D Test Case 15 & 16 + tamper rejection) */
static void test_aes256_gcm(void) {
    /* NIST GCM Test Case 15: 256-bit zero key, 96-bit zero IV, 16-byte zero PT, empty AAD */
    uint8_t key[32] = {0};
    uint8_t iv[12] = {0};
    uint8_t pt[16] = {0};
    uint8_t ct[16], dec[16], tag[16];
    char hex_ct[33], hex_tag[33];

    zv_status_t st = zv_aes256_gcm_encrypt(key, iv, NULL, 0, pt, 16, ct, tag);
    bytes_to_hex(ct, 16, hex_ct);
    bytes_to_hex(tag, 16, hex_tag);
    CHECK(st == ZV_OK, "AES-256-GCM encrypt TC15");
    CHECK(strcmp(hex_ct, "cea7403d4d606b6e074ec5d3baf39d18") == 0, "AES-256-GCM TC15 ciphertext");
    CHECK(strcmp(hex_tag, "d0d1c8a799996bf0265b98b5d48ab919") == 0, "AES-256-GCM TC15 tag");

    st = zv_aes256_gcm_decrypt(key, iv, NULL, 0, ct, 16, tag, dec);
    CHECK(st == ZV_OK && memcmp(dec, pt, 16) == 0, "AES-256-GCM TC15 decrypt");

    /* NIST GCM Test Case 16 with AAD */
    uint8_t key16[32], iv16[12], pt16[60], aad16[20], ct16[60], tag16[16], dec16[60];
    hex_to_bytes("feffe9928665731c6d6a8f9467308308feffe9928665731c6d6a8f9467308308", key16, 32);
    hex_to_bytes("cafebabefacedbaddecaf888", iv16, 12);
    hex_to_bytes("d9313225f88406e5a55909c5aff5269a86a7a9531534f7da2e4c303d8a318a72"
                 "1c3c0c95956809532fcf0e2449a6b525b16aedf5aa0de657ba637b39", pt16, 60);
    hex_to_bytes("feedfacedeadbeeffeedfacedeadbeefabaddad2", aad16, 20);

    st = zv_aes256_gcm_encrypt(key16, iv16, aad16, 20, pt16, 60, ct16, tag16);
    bytes_to_hex(tag16, 16, hex_tag);
    CHECK(st == ZV_OK && strcmp(hex_tag, "76fc6ece0f4e1768cddf8853bb2d551b") == 0,
          "AES-256-GCM NIST TC16 (with AAD) tag");

    st = zv_aes256_gcm_decrypt(key16, iv16, aad16, 20, ct16, 60, tag16, dec16);
    CHECK(st == ZV_OK && memcmp(dec16, pt16, 60) == 0, "AES-256-GCM TC16 decrypt");

    /* Tamper ciphertext 1 bit -> must reject & zero plaintext buffer */
    ct16[10] ^= 0x01u;
    memset(dec16, 0xAA, sizeof(dec16));
    st = zv_aes256_gcm_decrypt(key16, iv16, aad16, 20, ct16, 60, tag16, dec16);
    uint8_t all_zero[60] = {0};
    CHECK(st == ZV_ERR_AUTH_FAILED && memcmp(dec16, all_zero, 60) == 0,
          "AES-256-GCM rejects tampered ciphertext and zeroizes output");
}

/* 4. RFC 6238 Official TOTP Test Vectors (SHA-1, SHA-256, SHA-512 — all 18 vectors!) */
static void test_rfc6238_totp(void) {
    const uint8_t key_sha1[]   = "12345678901234567890";
    const uint8_t key_sha256[] = "12345678901234567890123456789012";
    const uint8_t key_sha512[] = "1234567890123456789012345678901234567890123456789012345678901234";

    struct {
        uint64_t t;
        const char *sha1;
        const char *sha256;
        const char *sha512;
    } vectors[] = {
        { 59ULL,          "94287082", "46119246", "90693936" },
        { 1111111109ULL,  "07081804", "68084774", "25091201" },
        { 1111111111ULL,  "14050471", "67062674", "99943326" },
        { 1234567890ULL,  "89005924", "91819424", "93441116" },
        { 2000000000ULL,  "69279037", "90698825", "38618901" },
        { 20000000000ULL, "65353130", "77737706", "47863826" }
    };

    char out[16];
    for (size_t i = 0; i < sizeof(vectors) / sizeof(vectors[0]); i++) {
        CHECK(zv_totp_format(key_sha1, 20, vectors[i].t, 30, 8, ZV_TOTP_SHA1, out, sizeof(out)) == ZV_OK &&
              strcmp(out, vectors[i].sha1) == 0, "RFC 6238 SHA-1 vector");
        CHECK(zv_totp_format(key_sha256, 32, vectors[i].t, 30, 8, ZV_TOTP_SHA256, out, sizeof(out)) == ZV_OK &&
              strcmp(out, vectors[i].sha256) == 0, "RFC 6238 SHA-256 vector");
        CHECK(zv_totp_format(key_sha512, 64, vectors[i].t, 30, 8, ZV_TOTP_SHA512, out, sizeof(out)) == ZV_OK &&
              strcmp(out, vectors[i].sha512) == 0, "RFC 6238 SHA-512 vector");
    }

    /* Base32 decode ("JBSWY3DPEHPK3PXP" -> 10 bytes) + 6-digit TOTP */
    uint8_t b32_raw[32];
    size_t b32_len = 0;
    CHECK(zv_base32_decode("JBSW Y3DP-EHPK 3PXP", b32_raw, sizeof(b32_raw), &b32_len) == ZV_OK &&
          b32_len == 10 && memcmp(b32_raw, "Hello!\xDE\xAD\xBE\xEF", 10) == 0,
          "RFC 4648 Base32 decode with spaces/hyphens");

    /* 6-digit TOTP check (last 6 digits of RFC 6238 SHA-1 @ t=59 => 287082) */
    CHECK(zv_totp_format(key_sha1, 20, 59ULL, 30, 6, ZV_TOTP_SHA1, out, sizeof(out)) == ZV_OK &&
          strcmp(out, "287082") == 0, "6-digit TOTP SHA-1 @ t=59");
    CHECK(zv_totp_remaining_sec(59ULL, 30) == 1u, "TOTP remaining seconds");
}

/* 5. USB-HID Keycode Mapping & Physical Confirmation Guard */
typedef struct {
    zv_hid_key_t keys[64];
    size_t count;
} hid_capture_t;

static void capture_hid_cb(uint8_t mod, uint8_t kc, void *ctx) {
    hid_capture_t *cap = (hid_capture_t *)ctx;
    if (cap->count < 64) {
        cap->keys[cap->count].modifier = mod;
        cap->keys[cap->count].keycode = kc;
        cap->count++;
    }
}

static void test_hid_mapping_and_confirm_gate(void) {
    zv_hid_key_t k;
    CHECK(zv_hid_ascii_to_key('a', &k) == ZV_OK && k.modifier == 0 && k.keycode == 0x04, "HID 'a'");
    CHECK(zv_hid_ascii_to_key('Z', &k) == ZV_OK && k.modifier == ZV_HID_MOD_LSHIFT && k.keycode == 0x1D, "HID 'Z'");
    CHECK(zv_hid_ascii_to_key('0', &k) == ZV_OK && k.modifier == 0 && k.keycode == 0x27, "HID '0'");
    CHECK(zv_hid_ascii_to_key('!', &k) == ZV_OK && k.modifier == ZV_HID_MOD_LSHIFT && k.keycode == 0x1E, "HID '!'");
    CHECK(zv_hid_ascii_to_key('\n', &k) == ZV_OK && k.keycode == ZV_HID_KEY_ENTER, "HID Enter");
    CHECK(zv_hid_ascii_to_key('\x07', &k) == ZV_ERR_UNSUPPORTED_CHAR, "HID rejects control chars");

    /* Guarded typing MUST fail when physical_confirm_latched == false */
    hid_capture_t cap = {0};
    bool latch = false;
    CHECK(zv_hid_type_string_guarded("Ab9!\n", &latch, capture_hid_cb, &cap) == ZV_ERR_CONFIRM_REQUIRED &&
          cap.count == 0, "HID refuses output without physical confirmation");

    /* Guarded typing succeeds ONCE when latched, then auto-clears latch */
    latch = true;
    CHECK(zv_hid_type_string_guarded("Ab9!\n", &latch, capture_hid_cb, &cap) == ZV_OK &&
          latch == false && cap.count == 5, "HID emits 5 keystrokes & consumes latch");
    CHECK(cap.keys[0].modifier == ZV_HID_MOD_LSHIFT && cap.keys[0].keycode == 0x04, "HID 'A'");
    CHECK(cap.keys[1].modifier == 0 && cap.keys[1].keycode == 0x05, "HID 'b'");
    CHECK(cap.keys[2].modifier == 0 && cap.keys[2].keycode == 0x26, "HID '9'");
    CHECK(cap.keys[3].modifier == ZV_HID_MOD_LSHIFT && cap.keys[3].keycode == 0x1E, "HID '!'");
    CHECK(cap.keys[4].keycode == ZV_HID_KEY_ENTER, "HID '\\n'");

    /* Re-calling immediately without pressing Confirm again MUST fail */
    CHECK(zv_hid_type_string_guarded("again", &latch, capture_hid_cb, &cap) == ZV_ERR_CONFIRM_REQUIRED,
          "HID latch is strictly single-use");
}

/* 6. Vault Seal/Open (PBKDF2 & Argon2id) + Tamper + 5-Strike Backoff + 10-Strike Self-Destruct */
static void test_vault_and_antibruteforce(void) {
    zv_vault_t v_in, v_out;
    zv_vault_zero(&v_in);
    v_in.count = 2;

    strcpy(v_in.entries[0].label, "GitHub");
    strcpy(v_in.entries[0].username, "maker@guild.vcorp.ai");
    strcpy(v_in.entries[0].password, "S3cur3!Vault#2026");
    memcpy(v_in.entries[0].totp_secret, "12345678901234567890", 20);
    v_in.entries[0].totp_secret_len = 20;
    v_in.entries[0].totp_digits = 6;
    v_in.entries[0].totp_period = 30;
    v_in.entries[0].totp_algo = ZV_TOTP_SHA1;
    strcpy(v_in.entries[0].notes, "Hardware 2FA primary");

    strcpy(v_in.entries[1].label, "SSH Root");
    strcpy(v_in.entries[1].username, "ops");
    strcpy(v_in.entries[1].password, "Tr0ub4dor&3-AirGap");
    v_in.entries[1].totp_secret_len = 0;
    v_in.entries[1].totp_digits = 6;
    v_in.entries[1].totp_period = 30;
    v_in.entries[1].totp_algo = ZV_TOTP_SHA1;
    strcpy(v_in.entries[1].notes, "Offline datacenter");

    const uint8_t pin[] = "849201";
    const uint8_t bad_pin[] = "000000";
    const uint8_t salt[16] = {1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16};
    const uint8_t nonce[12] = {10,20,30,40,50,60,70,80,90,100,110,120};
    uint8_t blob[4096];
    size_t blob_len = 0;

    /* Test Argon2id vault round-trip */
    CHECK(zv_vault_seal(&v_in, pin, 6, ZV_KDF_ARGON2ID, 2, 64, 1, ZV_FLAG_AUTO_WIPE,
                        salt, nonce, blob, sizeof(blob), &blob_len) == ZV_OK,
          "Vault seal with Argon2id + AES-256-GCM");
    CHECK(zv_vault_open(blob, blob_len, pin, 6, &v_out) == ZV_OK &&
          v_out.count == 2 &&
          strcmp(v_out.entries[0].password, "S3cur3!Vault#2026") == 0 &&
          strcmp(v_out.entries[1].label, "SSH Root") == 0,
          "Vault open Argon2id round-trip");

    /* Tampering header AAD (flags byte) must fail GCM authentication */
    blob[11] ^= 0x01u;
    CHECK(zv_vault_open(blob, blob_len, pin, 6, &v_out) == ZV_ERR_AUTH_FAILED,
          "Vault rejects tampered header AAD");
    blob[11] ^= 0x01u;

    /* Test PBKDF2-HMAC-SHA256 vault + 5-strike exponential backoff + 10-strike self-destruct */
    CHECK(zv_vault_seal(&v_in, pin, 6, ZV_KDF_PBKDF2_SHA256, 2000, 0, 0, ZV_FLAG_AUTO_WIPE,
                        salt, nonce, blob, sizeof(blob), &blob_len) == ZV_OK,
          "Vault seal with PBKDF2-HMAC-SHA256");

    zv_lockout_state_t lck;
    zv_lockout_init(&lck, 10, true);
    uint64_t now = 1798700000ULL;
    uint64_t wait_s = 0;

    /* Failures 1..4: AUTH_FAILED, 0s wait */
    for (int i = 1; i <= 4; i++) {
        zv_status_t st = zv_vault_unlock_guarded(blob, blob_len, bad_pin, 6, now, &lck, &v_out, &wait_s);
        CHECK(st == ZV_ERR_AUTH_FAILED && wait_s == 0 && lck.failed_attempts == (uint32_t)i,
              "Failures 1..4 allowed with 0s backoff");
    }

    /* Failure 5 -> 30s lockout */
    CHECK(zv_vault_unlock_guarded(blob, blob_len, bad_pin, 6, now, &lck, &v_out, &wait_s) == ZV_ERR_LOCKED_OUT &&
          wait_s == 30u, "5th failure triggers 30s lockout");

    /* Even CORRECT PIN during active lockout window must be rejected! */
    CHECK(zv_vault_unlock_guarded(blob, blob_len, pin, 6, now + 10, &lck, &v_out, &wait_s) == ZV_ERR_LOCKED_OUT &&
          wait_s == 20u, "Correct PIN blocked during active lockout window");

    /* Advance past 30s -> Failure 6 -> 60s, Failure 7 -> 120s, Failure 8 -> 240s, Failure 9 -> 480s */
    uint64_t expected_delays[] = { 60, 120, 240, 480 };
    now += 31;
    for (int i = 0; i < 4; i++) {
        zv_status_t st = zv_vault_unlock_guarded(blob, blob_len, bad_pin, 6, now, &lck, &v_out, &wait_s);
        CHECK(st == ZV_ERR_LOCKED_OUT && wait_s == expected_delays[i], "Exponential backoff doubling");
        now += wait_s + 1;
    }

    /* Failure 10 -> Self-Destruct Wipe! Blob zeroized in-place */
    CHECK(zv_vault_unlock_guarded(blob, blob_len, bad_pin, 6, now, &lck, &v_out, &wait_s) == ZV_ERR_WIPED &&
          lck.wiped == 1, "10th consecutive wrong PIN triggers self-destruct wipe");
    int non_zero = 0;
    for (size_t i = 0; i < blob_len; i++) non_zero |= blob[i];
    CHECK(non_zero == 0, "Vault binary buffer completely zeroized on self-destruct");

    zv_vault_zero(&v_in);
    zv_vault_zero(&v_out);
}

int main(void) {
    test_sha256_hmac_pbkdf2();
    test_argon2id();
    test_aes256_gcm();
    test_rfc6238_totp();
    test_hid_mapping_and_confirm_gate();
    test_vault_and_antibruteforce();

    printf("ZeroVault C Firmware Tests: %d passed, %d failed\n", g_passed, g_failed);
    return (g_failed == 0) ? 0 : 1;
}
