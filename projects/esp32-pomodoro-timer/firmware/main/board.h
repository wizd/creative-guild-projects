// Pin map (see hardware/pomodoro.kicad_sch) and the small on-board peripherals.
#pragma once
#include <stdbool.h>
#include <stdint.h>

#define PIN_VBAT 0       // ADC1_CH0, 1:1 divider
#define PIN_LED_EN 1     // high = LED ring powered
#define PIN_ENC_A 3
#define PIN_ENC_B 4
#define PIN_ENC_SW 5     // RTC domain: wakes the chip from deep sleep
#define PIN_I2C_SDA 6
#define PIN_I2C_SCL 7
#define PIN_BUZZER 10
#define PIN_LED_DATA 20

void board_init(void);

int board_take_knob(void); // detents since the last call, clockwise positive
bool board_button(void);   // true while pressed

void board_tone(uint16_t hz, uint8_t volume_pct); // hz 0 = silent

int board_battery_mv(void); // -1 if there is no plausible reading
int board_battery_pct(int mv);

void board_deep_sleep(void) __attribute__((noreturn)); // until the knob is pressed
