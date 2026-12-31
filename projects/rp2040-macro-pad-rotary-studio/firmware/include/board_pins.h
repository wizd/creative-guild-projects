#ifndef MACRODECK_BOARD_PINS_H
#define MACRODECK_BOARD_PINS_H

/* MacroDeck v1.0 RP2040 GPIO Pinout (synced with hardware/kicad/macrodeck.kicad_sch) */
#define MD_NUM_ROWS        3
#define MD_NUM_COLS        4
#define MD_NUM_KEYS        (MD_NUM_ROWS * MD_NUM_COLS)
#define MD_NUM_ENCODERS    2
#define MD_NUM_LAYERS      4
#define MD_NUM_MACROS      16
#define MD_MACRO_MAX_LEN   48

/* 3x4 Switch Matrix (1N4148W cathode -> ROW, active-low scan) */
#define MD_PIN_ROW0        2
#define MD_PIN_ROW1        3
#define MD_PIN_ROW2        4

#define MD_PIN_COL0        5
#define MD_PIN_COL1        6
#define MD_PIN_COL2        7
#define MD_PIN_COL3        8

/* Dual EC11 Rotary Encoders with Push Switch (active-low w/ pull-up) */
#define MD_PIN_ENC1_A      9
#define MD_PIN_ENC1_B      10
#define MD_PIN_ENC1_SW     11

#define MD_PIN_ENC2_A      12
#define MD_PIN_ENC2_B      13
#define MD_PIN_ENC2_SW     14

/* SK6812MINI-E / WS2812B 12-LED Daisy Chain (PIO0 SM0) */
#define MD_PIN_LED_DIN     15
#define MD_NUM_LEDS        12

/* 0.91-inch 128x32 SSD1306 I2C OLED Display (I2C0 @ 400kHz) */
#define MD_PIN_I2C_SDA     16
#define MD_PIN_I2C_SCL     17
#define MD_OLED_I2C_ADDR   0x3C
#define MD_OLED_WIDTH      128
#define MD_OLED_HEIGHT     32

/* USB HID Identity (Raspberry Pi RP2040 VID + MacroDeck Open PID) */
#define MD_USB_VID         0x2E8A
#define MD_USB_PID         0x4D44
#define MD_WEBHID_USAGE_PG 0xFF60
#define MD_WEBHID_USAGE    0x61
#define MD_WEBHID_PKT_SIZE 64

#endif /* MACRODECK_BOARD_PINS_H */
