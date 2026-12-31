#ifndef ZV_CONFIG_H
#define ZV_CONFIG_H

#include <stdint.h>

/* ============================================================================
 * ZeroVault USB — Hardware Pinout & Security Policy Configuration
 * Single Source of Truth matching hardware/kicad/zerovault-usb.kicad_sch
 * ============================================================================ */

/* I2C0 Bus (shared by 0.96" SSD1306 OLED @ 0x3C and DS3231MZ+ RTC @ 0x68) */
#define ZV_PIN_I2C0_SDA       4u
#define ZV_PIN_I2C0_SCL       5u
#define ZV_I2C0_BAUDRATE      400000u
#define ZV_OLED_I2C_ADDR      0x3Cu
#define ZV_RTC_I2C_ADDR       0x68u
#define ZV_PIN_RTC_INT        6u

/* 5-Way Navigation Switch (Active-Low with internal pull-up) */
#define ZV_PIN_NAV_UP         8u
#define ZV_PIN_NAV_DOWN       9u
#define ZV_PIN_NAV_LEFT       10u
#define ZV_PIN_NAV_RIGHT      11u
#define ZV_PIN_NAV_CENTER     12u

/* Dedicated Hardware Physical Confirm Switch (Gates ALL USB-HID output) */
#define ZV_PIN_BTN_CONFIRM    13u

/* Status LED (Active-High via 330 Ohm) */
#define ZV_PIN_LED_STAT       14u

/* QSPI 4MB Flash Partition Map (W25Q32JVSSIQ) */
#define ZV_FLASH_TOTAL_BYTES  (4u * 1024u * 1024u)
#define ZV_VAULT_A_OFFSET     0x00100000u  /* 1 MB offset, 128 KB slot A */
#define ZV_VAULT_B_OFFSET     0x00120000u  /* 1.125 MB offset, 128 KB slot B */
#define ZV_VAULT_MAX_SIZE     (128u * 1024u)
#define ZV_LOCKOUT_OFFSET     0x00140000u  /* 4 KB dedicated lockout state sector */

/* ZeroVault Binary Format v1 Constants */
#define ZV_VAULT_MAGIC        "ZVAULT01"
#define ZV_VAULT_VERSION      0x0001u
#define ZV_HEADER_SIZE        64u
#define ZV_SALT_SIZE          16u
#define ZV_NONCE_SIZE         12u
#define ZV_TAG_SIZE           16u
#define ZV_KEY_SIZE           32u
#define ZV_PAYLOAD_MAGIC      0x5A565031u  /* "ZVP1" */

/* KDF Identifiers */
#define ZV_KDF_PBKDF2_SHA256  0x01u
#define ZV_KDF_ARGON2ID       0x02u

/* Vault Flags */
#define ZV_FLAG_AUTO_WIPE     0x01u

/* Anti-Brute-Force Lockout Policy */
#define ZV_LOCKOUT_FREE_TRIES 4u    /* Attempts 1..4: 0s backoff; 5th strike triggers 30s */
#define ZV_LOCKOUT_BASE_SEC   30u   /* 5th=30s, 6th=60s, 7th=120s, 8th=240s, 9th=480s */
#define ZV_LOCKOUT_MAX_TRIES  10u   /* 10th strike triggers optional self-destruct wipe */

/* Entry Limits */
#define ZV_MAX_ENTRIES        128u
#define ZV_MAX_LABEL_LEN      64u
#define ZV_MAX_USER_LEN       128u
#define ZV_MAX_PASS_LEN       128u
#define ZV_MAX_TOTP_KEY_LEN   64u
#define ZV_MAX_NOTES_LEN      256u

/* Error Codes */
typedef enum {
    ZV_OK = 0,
    ZV_ERR_INVALID_ARG = -1,
    ZV_ERR_BAD_MAGIC = -2,
    ZV_ERR_UNSUPPORTED_VERSION = -3,
    ZV_ERR_UNSUPPORTED_KDF = -4,
    ZV_ERR_AUTH_FAILED = -5,
    ZV_ERR_LOCKED_OUT = -6,
    ZV_ERR_WIPED = -7,
    ZV_ERR_BUFFER_TOO_SMALL = -8,
    ZV_ERR_CORRUPT_PAYLOAD = -9,
    ZV_ERR_CONFIRM_REQUIRED = -10,
    ZV_ERR_UNSUPPORTED_CHAR = -11,
    ZV_ERR_OOM = -12
} zv_status_t;

#endif /* ZV_CONFIG_H */
