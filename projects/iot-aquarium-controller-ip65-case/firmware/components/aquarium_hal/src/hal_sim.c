#define AQUA_HOST_SIM 1
#include "aquarium_hal.h"

#include <stddef.h>
#include <string.h>

/* Simulated hardware state for unit tests & host HTTP simulator */
static bool s_heater_on = false;
static bool s_pump_on = false;
static uint16_t s_led_duty = 0;
static uint16_t s_servo_us = 0;
static bool s_status_leds[AQUA_LED_COUNT] = {false};
static bool s_buzzer_on = false;
static bool s_user_btn = false;
static uint32_t s_ph_mv = 1650U;
static uint32_t s_pump_isense_mv = 620U; /* ~620 mA nominal DC pump */
static uint64_t s_uptime_ms = 0;

/* Simulated DS18B20 1-Wire slave scratchpad */
static bool s_ow_connected = true;
static bool s_ow_corrupt_crc = false;
static int16_t s_ow_raw_temp = (int16_t)(25 * 16); /* 25.00 C */
static uint8_t s_ow_scratchpad[9];
static size_t s_ow_read_idx = 0;

static uint8_t sim_crc8(const uint8_t *data, size_t len)
{
    uint8_t crc = 0;
    for (size_t i = 0; i < len; ++i) {
        uint8_t in = data[i];
        for (int b = 0; b < 8; ++b) {
            uint8_t mix = (crc ^ in) & 0x01U;
            crc >>= 1;
            if (mix) {
                crc ^= 0x8CU;
            }
            in >>= 1;
        }
    }
    return crc;
}

static void sim_refresh_scratchpad(void)
{
    s_ow_scratchpad[0] = (uint8_t)(s_ow_raw_temp & 0xFF);
    s_ow_scratchpad[1] = (uint8_t)(((uint16_t)s_ow_raw_temp >> 8) & 0xFF);
    s_ow_scratchpad[2] = 0x4B; /* TH */
    s_ow_scratchpad[3] = 0x46; /* TL */
    s_ow_scratchpad[4] = 0x7F; /* 12-bit config */
    s_ow_scratchpad[5] = 0xFF;
    s_ow_scratchpad[6] = 0x0C;
    s_ow_scratchpad[7] = 0x10;
    uint8_t crc = sim_crc8(s_ow_scratchpad, 8);
    s_ow_scratchpad[8] = s_ow_corrupt_crc ? (uint8_t)(crc ^ 0xFFU) : crc;
}

aqua_err_t aqua_hal_init(void)
{
    s_heater_on = false;
    s_pump_on = false;
    s_led_duty = 0;
    s_servo_us = 0;
    memset(s_status_leds, 0, sizeof(s_status_leds));
    s_buzzer_on = false;
    sim_refresh_scratchpad();
    return AQUA_OK;
}

void aqua_hal_set_heater_relay(bool on) { s_heater_on = on; }
void aqua_hal_set_pump_relay(bool on) { s_pump_on = on; }
bool aqua_hal_get_heater_relay(void) { return s_heater_on; }
bool aqua_hal_get_pump_relay(void) { return s_pump_on; }

void aqua_hal_set_led_pwm(uint16_t duty_12bit)
{
    s_led_duty = (duty_12bit > 4095U) ? 4095U : duty_12bit;
}
uint16_t aqua_hal_get_led_pwm(void) { return s_led_duty; }

void aqua_hal_set_servo_pulse_us(uint16_t pulse_us)
{
    if (pulse_us > 0U) {
        if (pulse_us < 500U) {
            pulse_us = 500U;
        }
        if (pulse_us > 2500U) {
            pulse_us = 2500U;
        }
    }
    s_servo_us = pulse_us;
}
uint16_t aqua_hal_get_servo_pulse_us(void) { return s_servo_us; }

void aqua_hal_set_status_led(aqua_status_led_t led, bool on)
{
    if (led < AQUA_LED_COUNT) {
        s_status_leds[led] = on;
    }
}

void aqua_hal_set_buzzer(bool on) { s_buzzer_on = on; }
bool aqua_hal_read_user_button(void) { return s_user_btn; }

aqua_err_t aqua_hal_read_ph_mv(uint32_t *out_mv)
{
    if (out_mv == NULL) {
        return AQUA_ERR_INVALID_ARG;
    }
    *out_mv = s_ph_mv;
    return AQUA_OK;
}

aqua_err_t aqua_hal_read_pump_isense_mv(uint32_t *out_mv)
{
    if (out_mv == NULL) {
        return AQUA_ERR_INVALID_ARG;
    }
    *out_mv = s_pump_isense_mv;
    return AQUA_OK;
}

bool aqua_hal_ow_reset(void)
{
    s_ow_read_idx = 0;
    return s_ow_connected;
}

void aqua_hal_ow_write_byte(uint8_t byte)
{
    if (byte == 0xBEU) { /* READ SCRATCHPAD */
        sim_refresh_scratchpad();
        s_ow_read_idx = 0;
    }
}

uint8_t aqua_hal_ow_read_byte(void)
{
    if (!s_ow_connected) {
        return 0xFFU;
    }
    if (s_ow_read_idx < sizeof(s_ow_scratchpad)) {
        return s_ow_scratchpad[s_ow_read_idx++];
    }
    return 0xFFU;
}

uint64_t aqua_hal_uptime_ms(void) { return s_uptime_ms; }
void aqua_hal_delay_ms(uint32_t ms) { s_uptime_ms += ms; }

/* Simulation control hooks */
void aqua_sim_set_ds18b20_raw(int16_t raw_temp_16th_c, bool connected, bool corrupt_crc)
{
    s_ow_raw_temp = raw_temp_16th_c;
    s_ow_connected = connected;
    s_ow_corrupt_crc = corrupt_crc;
    sim_refresh_scratchpad();
}

void aqua_sim_set_ph_mv(uint32_t mv) { s_ph_mv = mv; }
void aqua_sim_set_pump_isense_mv(uint32_t mv) { s_pump_isense_mv = mv; }
void aqua_sim_set_user_button(bool pressed) { s_user_btn = pressed; }
void aqua_sim_advance_time_ms(uint64_t delta_ms) { s_uptime_ms += delta_ms; }
void aqua_sim_set_time_ms(uint64_t now_ms) { s_uptime_ms = now_ms; }

bool aqua_sim_get_status_led(aqua_status_led_t led)
{
    return (led < AQUA_LED_COUNT) ? s_status_leds[led] : false;
}

bool aqua_sim_get_buzzer(void) { return s_buzzer_on; }
