#ifndef FINDTAG_CONFIG_H
#define FINDTAG_CONFIG_H

#include <stdint.h>

/* nRF52840-QIAA Hardware Pin Mapping (matches hardware/kicad/findtag-ble.kicad_sch) */
#define FINDTAG_PIN_VBAT_AIN      2U   /* P0.02 / AIN0: SAADC battery monitor */
#define FINDTAG_PIN_BUZZ_PWM      6U   /* P0.06: 4.0kHz PWM to Q2 MMBT3904 + L4 4.7mH boost */
#define FINDTAG_PIN_BTN_USER      11U  /* P0.11: Active-low tactile switch SW1 */
#define FINDTAG_PIN_LED_STAT      13U  /* P0.13: Micro status LED D1 via R2 1.0k */
#define FINDTAG_PIN_NRESET        18U  /* P0.18: nRESET */

/* BLE Protocol Constants */
#define FINDTAG_PROTO_VERSION     0x01U
#define FINDTAG_SERVICE_UUID16    0xFD7AU
#define FINDTAG_MAX_ADV_LEN       31U
#define FINDTAG_ADV_PAYLOAD_LEN   27U
#define FINDTAG_EPOCH_SECONDS     900U /* 15-minute anti-tracking MAC & token rotation */
#define FINDTAG_DEFAULT_TX_PWR    (-59) /* Calibrated RSSI (dBm) at 1.0 meter */

/* Status Flags Bitmask */
#define FINDTAG_FLAG_RINGING      (1U << 0)
#define FINDTAG_FLAG_LED_BLINK    (1U << 1)
#define FINDTAG_FLAG_LOST_MODE    (1U << 2)
#define FINDTAG_FLAG_LOW_BATTERY  (1U << 3)
#define FINDTAG_FLAG_BUTTON_ALERT (1U << 4)

/* Power & Battery Thresholds (CR2032 3.0V nominal, 225 mAh) */
#define FINDTAG_CR2032_NOMINAL_MV 3000U
#define FINDTAG_LOW_BATT_MV       2400U
#define FINDTAG_LOW_BATT_PCT      15U
#define FINDTAG_BUZZER_FREQ_HZ    4000U
#define FINDTAG_MAX_RING_SEC      60U

/* Advertising Interval Profiles (ms) */
typedef enum {
    FINDTAG_ADV_NORMAL   = 0, /* 2000 ms (~380+ days CR2032 life) */
    FINDTAG_ADV_FAST     = 1, /* 250 ms  (active proximity finding) */
    FINDTAG_ADV_LOST     = 2, /* 1000 ms (lost mode beacon) */
    FINDTAG_ADV_LOW_BATT = 3  /* 5000 ms (ultra-low power preservation) */
} findtag_adv_mode_t;

#endif /* FINDTAG_CONFIG_H */
