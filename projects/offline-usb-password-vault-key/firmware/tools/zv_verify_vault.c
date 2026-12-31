/*
 * ZeroVault USB — Native C Firmware Vault Verification Harness
 * Used by Python pytest to verify bit-for-bit cross-language compatibility
 * between `zerovault-cli` generated `.zvault` images and the RP2040 C firmware.
 *
 * Usage: zv_verify_vault <vault.zvault> <pin> <unix_epoch>
 * Outputs JSON metadata + TOTP codes (never prints plaintext passwords!).
 */

#include "zv_vault.h"
#include "zv_totp.h"
#include "zv_crypto.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv) {
    if (argc < 4) {
        fprintf(stderr, "Usage: %s <vault.zvault> <pin> <unix_epoch>\n", argv[0]);
        return 2;
    }

    const char *path = argv[1];
    const char *pin  = argv[2];
    uint64_t epoch   = strtoull(argv[3], NULL, 10);

    FILE *f = fopen(path, "rb");
    if (!f) {
        fprintf(stderr, "Failed to open %s\n", path);
        return 3;
    }
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    if (sz <= 0 || sz > 256 * 1024) {
        fclose(f);
        fprintf(stderr, "Invalid vault file size: %ld\n", sz);
        return 4;
    }

    uint8_t *blob = (uint8_t *)malloc((size_t)sz);
    if (!blob) { fclose(f); return 5; }
    if (fread(blob, 1, (size_t)sz, f) != (size_t)sz) {
        free(blob);
        fclose(f);
        return 6;
    }
    fclose(f);

    zv_vault_header_t hdr;
    zv_status_t st = zv_vault_parse_header(blob, (size_t)sz, &hdr);
    if (st != ZV_OK) {
        free(blob);
        fprintf(stderr, "Header parse failed: %d\n", (int)st);
        return 10;
    }

    zv_vault_t vault;
    st = zv_vault_open(blob, (size_t)sz, (const uint8_t *)pin, strlen(pin), &vault);
    free(blob);
    if (st != ZV_OK) {
        fprintf(stderr, "Vault open failed: %d\n", (int)st);
        return 11;
    }

    printf("{\"ok\":true,\"kdf_id\":%u,\"count\":%u,\"entries\":[", (unsigned)hdr.kdf_id, (unsigned)vault.count);
    for (uint32_t i = 0; i < vault.count; i++) {
        const zv_entry_t *e = &vault.entries[i];
        char totp_str[16] = "";
        if (e->totp_secret_len > 0) {
            zv_totp_format(e->totp_secret, e->totp_secret_len, epoch,
                           e->totp_period, e->totp_digits, e->totp_algo,
                           totp_str, sizeof(totp_str));
        }
        /* Output SHA-256 fingerprint of password (first 8 hex chars) so test can verify without leaking plaintext */
        uint8_t pw_hash[32];
        zv_sha256((const uint8_t *)e->password, strlen(e->password), pw_hash);
        printf("%s{\"label\":\"%s\",\"username\":\"%s\",\"pw_sha256_8\":\"%02x%02x%02x%02x\",\"totp\":\"%s\"}",
               (i > 0) ? "," : "",
               e->label, e->username,
               pw_hash[0], pw_hash[1], pw_hash[2], pw_hash[3],
               totp_str);
    }
    printf("]}\n");

    zv_vault_zero(&vault);
    return 0;
}
