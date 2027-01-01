#ifndef KVM_CONFIG_H
#define KVM_CONFIG_H

#include <stdint.h>

/* RP2040 GPIO Pinout (100% aligned with hardware/kicad/kvm_switch_2c.kicad_sch) */
#define KVM_PIN_MUX_SEL      2u   /* 0 = Host A, 1 = Host B (TS3USB30E & HD3SS3212 SEL) */
#define KVM_PIN_MUX_OE_N     3u   /* Active-low output enable (0 = enabled, 1 = Hi-Z isolated) */
#define KVM_PIN_HUB_RST_N    4u   /* Active-low FE1.1s / USB2514B Hub reset */
#define KVM_PIN_VBUS_EN      5u   /* Active-high SY6280AAC downstream 5V VBUS load switch enable */
#define KVM_PIN_OC_FAULT_N   6u   /* Active-low overcurrent fault feedback from downstream rail */

#define KVM_PIN_I2C0_SDA     8u   /* 0.91" SSD1306 OLED I2C0 SDA */
#define KVM_PIN_I2C0_SCL     9u   /* 0.91" SSD1306 OLED I2C0 SCL */
#define KVM_OLED_I2C_ADDR    0x3Cu

#define KVM_PIN_BTN_MAIN     10u  /* Onboard mechanical switch SW1 (active-low w/ pull-up) */
#define KVM_PIN_BTN_EXT      11u  /* 3.5mm TRS external desktop wired remote (active-low) */

#define KVM_PIN_LED_HOST_A   12u  /* Amber LED for Host A */
#define KVM_PIN_LED_HOST_B   13u  /* Cyan LED for Host B */
#define KVM_PIN_LED_FAULT    14u  /* Red LED for Overcurrent / Fault */

/* Safe Power-Down -> Discharge -> Switch -> Re-Enumerate Timing Defaults (ms) */
#define KVM_DEFAULT_VBUS_OFF_MS    80u
#define KVM_DEFAULT_DISCHARGE_MS   120u
#define KVM_DEFAULT_SETTLE_MS      40u
#define KVM_DEFAULT_REENUM_MS      60u

#define KVM_MIN_TIMING_MS          20u
#define KVM_MAX_TIMING_MS          500u

/* Debounce & Long-Press Configuration (ms) */
#define KVM_DEBOUNCE_MS            25u
#define KVM_LONG_PRESS_MS          1500u

/* Protocol & UI Limits */
#define KVM_ALIAS_MAX_LEN          24u
#define KVM_CDC_LINE_MAX           128u
#define KVM_OLED_WIDTH             128u
#define KVM_OLED_HEIGHT            32u
#define KVM_OLED_PAGES             (KVM_OLED_HEIGHT / 8u)
#define KVM_OLED_BUF_SIZE          (KVM_OLED_WIDTH * KVM_OLED_PAGES)

#endif /* KVM_CONFIG_H */
