/**
 * @file board_config.h
 * @brief Single-source pinout and R150 mechanical constants for ESP32-WROOM-32E.
 *
 * Synchronized 1:1 with hardware/kicad/r150_motor_board.kicad_sch and
 * upstream R150 CAD parameters (20261231-7bbf3f43/cad_source.py).
 */
#ifndef R150_BOARD_CONFIG_H
#define R150_BOARD_CONFIG_H

#ifdef __cplusplus
extern "C" {
#endif

/* --------------------------------------------------------------------------
 * R150 Chassis Mechanical Constants (SI units: meters, radians)
 * -------------------------------------------------------------------------- */
#define R150_WHEEL_DIAMETER_M        0.065f   /* PARAMS['tire_od'] = 65.0 mm */
#define R150_WHEEL_RADIUS_M          0.0325f
#define R150_WHEELBASE_M             0.1828f  /* Effective track width from R150 QA */
#define R150_DEFAULT_TICKS_PER_REV   2800     /* N20 7 PPR * 100:1 * 4x quadrature */
#define R150_CONTROL_HZ              50       /* 20 ms main control loop */
#define R150_CONTROL_DT_S            0.02f
#define R150_TELEMETRY_HZ            15       /* WebSocket telemetry push rate */

/* --------------------------------------------------------------------------
 * Dual Motor Driver (DRV8833 primary on-board; L298N supported via Kconfig)
 * -------------------------------------------------------------------------- */
#define PIN_MOTOR_L_IN1              25
#define PIN_MOTOR_L_IN2              26
#define PIN_MOTOR_R_IN1              27
#define PIN_MOTOR_R_IN2              14
#define PIN_MOTOR_NSLEEP             13       /* 10k external pulldown: OFF at reset */
#define PIN_MOTOR_NFAULT             39       /* VN input-only, 10k pull-up to 3V3 */

/* Optional L298N dedicated ENA/ENB mapping when Kconfig selects L298N */
#define PIN_L298N_ENA                13
#define PIN_L298N_ENB                12

#define MOTOR_PWM_FREQ_HZ            20000    /* 20 kHz ultrasonic-silent PWM */
#define MOTOR_PWM_RES_BITS           10       /* 0..1023 duty */
#define MOTOR_PWM_MAX_DUTY           1023

/* --------------------------------------------------------------------------
 * Dual Quadrature Hall Encoders (Hardware PCNT Units 0 & 1)
 * -------------------------------------------------------------------------- */
#define PIN_ENC_L_A                  32
#define PIN_ENC_L_B                  33
#define PIN_ENC_R_A                  34       /* Input-only, external 10k pull-up */
#define PIN_ENC_R_B                  35       /* Input-only, external 10k pull-up */

/* --------------------------------------------------------------------------
 * Ultrasonic Sensor (HC-SR04, ECHO level-shifted 5V->3.3V via 10k/20k)
 * -------------------------------------------------------------------------- */
#define PIN_SONAR_TRIG               15
#define PIN_SONAR_ECHO               4

/* --------------------------------------------------------------------------
 * Battery Voltage Monitor (2S 18650 via 100k/47k divider on ADC1_CH0)
 * -------------------------------------------------------------------------- */
#define PIN_VBAT_ADC                 36       /* VP, ADC1_CH0 (WiFi safe) */
#define VBAT_DIVIDER_R_TOP_OHM       100000.0f
#define VBAT_DIVIDER_R_BOT_OHM       47000.0f
#define VBAT_SCALE_FACTOR            ((VBAT_DIVIDER_R_TOP_OHM + VBAT_DIVIDER_R_BOT_OHM) / VBAT_DIVIDER_R_BOT_OHM)
#define VBAT_EMPTY_V                 6.40f
#define VBAT_FULL_V                  8.40f

/* --------------------------------------------------------------------------
 * Modular Expansion Buses (Dedicated native ESP32 peripherals)
 * -------------------------------------------------------------------------- */
/* I2C0: shared with on-board U5 (PCF8574T @ 0x20) + J_I2C Qwiic/2.54mm */
#define PIN_I2C_SDA                  21
#define PIN_I2C_SCL                  22
#define I2C_BUS_FREQ_HZ              400000
#define PCF8574_I2C_ADDR             0x20

/* PCF8574T Bit Assignments (U5) */
#define PCF_BIT_IR_LINE_0            0        /* Far Left */
#define PCF_BIT_IR_LINE_1            1        /* Mid Left */
#define PCF_BIT_IR_LINE_2            2        /* Center */
#define PCF_BIT_IR_LINE_3            3        /* Mid Right */
#define PCF_BIT_IR_LINE_4            4        /* Far Right */
#define PCF_BIT_IR_OBS_L             5        /* Left Side IR Obstacle (R150 ir_L) */
#define PCF_BIT_IR_OBS_R             6        /* Right Side IR Obstacle (R150 ir_R) */
#define PCF_BIT_MODE_BTN             7        /* On-board Mode Cycle Button */

/* SPI3 (VSPI): J_SPI 6-pin expansion header */
#define PIN_SPI_SCK                  18
#define PIN_SPI_MISO                 19
#define PIN_SPI_MOSI                 23
#define PIN_SPI_CS                   5

/* UART2: J_UART 4-pin expansion header */
#define PIN_UART_EXP_TX              17
#define PIN_UART_EXP_RX              16
#define UART_EXP_BAUD                115200

/* Status LED & Piezo Buzzer */
#define PIN_STATUS_LED               2        /* LOW at boot (1k to LED to GND) */
#define PIN_BUZZER_DRV               12       /* LOW at boot (NPN + 10k pulldown) */

#ifdef __cplusplus
}
#endif

#endif /* R150_BOARD_CONFIG_H */
