#pragma once

/**
 * Hardware pin mapping locked 1:1 to ZenSand Mini Controller Rev 1.0 (hardware/kicad/zensand_mini.kicad_sch).
 * MCU: ESP32-C3-MINI-1-N4
 */

// Driver mode selection: 0 = Dual ULN2003A (28BYJ-48 5V default), 1 = Dual TMC2209-LA (STEP/DIR upgrade)
#ifndef ZENSAND_USE_TMC2209
#define ZENSAND_USE_TMC2209 0
#endif

// Theta axis (U3 ULN2003A / U5 TMC2209 via JP1-JP2)
#define PIN_THETA_IN1       0   // GPIO0 -> ULN2003A IN1 / TMC_THETA_STEP
#define PIN_THETA_IN2       1   // GPIO1 -> ULN2003A IN2 / TMC_THETA_DIR
#define PIN_THETA_IN3       2   // GPIO2 -> ULN2003A IN3 (10k pull-up strapping safe)
#define PIN_THETA_IN4       3   // GPIO3 -> ULN2003A IN4

// Rho axis (U4 ULN2003A / U6 TMC2209 via JP3-JP4)
#define PIN_RHO_IN1         4   // GPIO4 -> ULN2003A IN1 / TMC_RHO_STEP
#define PIN_RHO_IN2         5   // GPIO5 -> ULN2003A IN2 / TMC_RHO_DIR
#define PIN_RHO_IN3         6   // GPIO6 -> ULN2003A IN3 / TMC_THETA_UART
#define PIN_RHO_IN4         7   // GPIO7 -> ULN2003A IN4 / TMC_RHO_UART

// Status LED & User Buttons
#define PIN_STATUS_LED      8   // GPIO8 -> Active-low amber status LED (10k pull-up)
#define PIN_BOOT_BTN        9   // GPIO9 -> Tactile BOOT button (active-low)

// Warm-white 5V COB LED PWM (Q1 AO3400A low-side MOSFET)
#define PIN_LED_PWM         10  // GPIO10 -> 20 kHz LEDC PWM (10k pulldown)

// Hall-Effect Homing Sensors (active-low with 10k pull-up + 100nF hardware RC debounce)
#define PIN_HALL_THETA      20  // GPIO20 -> J5 (P09 pedestal at X=-70mm)
#define PIN_HALL_RHO        21  // GPIO21 -> J6 (rotor guide slot via 8-ch slip ring)
