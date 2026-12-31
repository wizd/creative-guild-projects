#ifndef AQUARIUM_HAL_H
#define AQUARIUM_HAL_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* =========================================================================
 * Pin Mapping (1:1 synchronized with hardware/kicad/aquarium_controller.kicad_sch)
 * MCU: ESP32-WROOM-32E-N4
 * ========================================================================= */
#define AQUA_PIN_PH_ADC         34  /* ADC1_CH6 - MCP6002 pH front-end */
#define AQUA_PIN_PUMP_ISENSE    35  /* ADC1_CH7 - INA180A1 pump shunt current */
#define AQUA_PIN_ONEWIRE_DQ     4   /* DS18B20 1-Wire DQ (4.7k pull-up) */
#define AQUA_PIN_RELAY_HEATER   25  /* R1 Heater relay driver (active high) */
#define AQUA_PIN_RELAY_PUMP     26  /* R2 Pump relay driver (active high) */
#define AQUA_PIN_LED_PWM        27  /* R3 LED strip N-MOSFET PWM (1kHz 12-bit) */
#define AQUA_PIN_SERVO_PWM      17  /* R4 Feeder servo PWM (50Hz 500-2500us) */
#define AQUA_PIN_BUZZER         16  /* BZ1 piezo buzzer driver */
#define AQUA_PIN_LED_WIFI       18  /* Top status LED2 (Blue) */
#define AQUA_PIN_LED_HEATER     19  /* Top status LED3 (Orange) */
#define AQUA_PIN_LED_PUMP       21  /* Top status LED4 (Cyan/Green) */
#define AQUA_PIN_LED_LIGHT      22  /* Top status LED5 (Yellow) */
#define AQUA_PIN_LED_ALARM      23  /* Top status LED6 (Red) */
#define AQUA_PIN_BTN_USER       33  /* SW3 Manual feed / WiFi reset button (active low) */

typedef enum {
    AQUA_LED_WIFI = 0,
    AQUA_LED_HEATER,
    AQUA_LED_PUMP,
    AQUA_LED_LIGHT,
    AQUA_LED_ALARM,
    AQUA_LED_COUNT
} aqua_status_led_t;

typedef enum {
    AQUA_OK = 0,
    AQUA_ERR_INVALID_ARG = -1,
    AQUA_ERR_TIMEOUT = -2,
    AQUA_ERR_CRC = -3,
    AQUA_ERR_NO_DEVICE = -4,
    AQUA_ERR_HW = -5
} aqua_err_t;

/* Lifecycle */
aqua_err_t aqua_hal_init(void);

/* Relays (active high: true = energized / closed NO contact) */
void aqua_hal_set_heater_relay(bool on);
void aqua_hal_set_pump_relay(bool on);
bool aqua_hal_get_heater_relay(void);
bool aqua_hal_get_pump_relay(void);

/* LED Strip PWM (0..4095 = 0..100% 12-bit duty) */
void aqua_hal_set_led_pwm(uint16_t duty_12bit);
uint16_t aqua_hal_get_led_pwm(void);

/* Feeder Servo PWM (pulse width in microseconds: 0 = detach/idle, 500..2500us active) */
void aqua_hal_set_servo_pulse_us(uint16_t pulse_us);
uint16_t aqua_hal_get_servo_pulse_us(void);

/* Status LEDs & Buzzer */
void aqua_hal_set_status_led(aqua_status_led_t led, bool on);
void aqua_hal_set_buzzer(bool on);
bool aqua_hal_read_user_button(void);

/* Analog Inputs (calibrated millivolts, 0..3300 mV) */
aqua_err_t aqua_hal_read_ph_mv(uint32_t *out_mv);
aqua_err_t aqua_hal_read_pump_isense_mv(uint32_t *out_mv);

/* 1-Wire Low-Level Bus Primitives (used by ds18b20 component) */
bool aqua_hal_ow_reset(void);
void aqua_hal_ow_write_byte(uint8_t byte);
uint8_t aqua_hal_ow_read_byte(void);

/* Time Primitives */
uint64_t aqua_hal_uptime_ms(void);
void aqua_hal_delay_ms(uint32_t ms);

#ifdef AQUA_HOST_SIM
/* Simulation hooks exposed only in host tests & simulator binary */
void aqua_sim_set_ds18b20_raw(int16_t raw_temp_16th_c, bool connected, bool corrupt_crc);
void aqua_sim_set_ph_mv(uint32_t mv);
void aqua_sim_set_pump_isense_mv(uint32_t mv);
void aqua_sim_set_user_button(bool pressed);
void aqua_sim_advance_time_ms(uint64_t delta_ms);
void aqua_sim_set_time_ms(uint64_t now_ms);
bool aqua_sim_get_status_led(aqua_status_led_t led);
bool aqua_sim_get_buzzer(void);
#endif

#ifdef __cplusplus
}
#endif

#endif /* AQUARIUM_HAL_H */
