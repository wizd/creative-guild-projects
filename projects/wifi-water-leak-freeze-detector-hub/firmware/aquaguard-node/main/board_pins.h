#ifndef AQUAGUARD_BOARD_PINS_H
#define AQUAGUARD_BOARD_PINS_H

/* Pin mapping 100% aligned with hardware/aquaguard-sensor-pcb Rev B schematic */
#define AG_PIN_VBAT_ADC       0   /* ADC1_CH0: Switched 200k/200k battery divider */
#define AG_PIN_PROBE_DRIVE    1   /* Active probe verify / alternating polarity */
#define AG_PIN_LEAK_WAKE_N    2   /* RTC_GPIO2: TLV3691 comparator active-low IRQ */
#define AG_PIN_TOUCH_WAKE     3   /* RTC_GPIO3: TTP223 capacitive test/mute pad */
#define AG_PIN_I2C_SDA        4   /* SHT40 SDA */
#define AG_PIN_I2C_SCL        5   /* SHT40 SCL */
#define AG_PIN_BUZZER_PWM     6   /* PAM8904 DIN (4 kHz resonant piezo drive) */
#define AG_PIN_BUZZER_EN      7   /* PAM8904 EN (charge-pump shutdown when low) */
#define AG_PIN_VBAT_MEAS_EN   8   /* High-side P-MOSFET Q2 gate (active-low) */
#define AG_PIN_BOOT_LED       9   /* Status LED / boot strap */
#define AG_PIN_DRIP_SENSE     10  /* Top drip probe secondary sense */

#define AG_BUZZER_FREQ_HZ     4000U
#define AG_FW_VERSION         "1.0.0-revB"

#endif /* AQUAGUARD_BOARD_PINS_H */
