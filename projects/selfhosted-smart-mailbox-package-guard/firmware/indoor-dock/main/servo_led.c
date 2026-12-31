#include "servo_led.h"
#include "board_pins.h"

#include "driver/gpio.h"
#include "driver/ledc.h"

#define SERVO_PWM_TIMER     LEDC_TIMER_0
#define SERVO_PWM_CHANNEL   LEDC_CHANNEL_0
#define LED_PWM_TIMER       LEDC_TIMER_1
#define LED_WW_CHANNEL      LEDC_CHANNEL_1
#define LED_GRN_CHANNEL     LEDC_CHANNEL_2

void mg_servo_led_init(void) {
    gpio_config_t btn_cfg = {
        .pin_bit_mask = (1ULL << MG_DOCK_PIN_BTN_RESET),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
    };
    gpio_config(&btn_cfg);

    gpio_config_t pwr_cfg = {
        .pin_bit_mask = (1ULL << MG_DOCK_PIN_SERVO_PWR_EN),
        .mode = GPIO_MODE_OUTPUT,
    };
    gpio_config(&pwr_cfg);
    gpio_set_level(MG_DOCK_PIN_SERVO_PWR_EN, 0);

    /* 50 Hz servo PWM timer (14-bit resolution -> 1.22 us/tick) */
    ledc_timer_config_t servo_timer = {
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .duty_resolution = LEDC_TIMER_14_BIT,
        .timer_num = SERVO_PWM_TIMER,
        .freq_hz = 50,
        .clk_cfg = LEDC_AUTO_CLK,
    };
    ledc_timer_config(&servo_timer);

    ledc_channel_config_t servo_ch = {
        .gpio_num = MG_DOCK_PIN_SERVO_PWM,
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .channel = SERVO_PWM_CHANNEL,
        .timer_sel = SERVO_PWM_TIMER,
        .duty = 0,
    };
    ledc_channel_config(&servo_ch);

    /* 1 kHz 8-bit LED breathing PWM timer */
    ledc_timer_config_t led_timer = {
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .duty_resolution = LEDC_TIMER_8_BIT,
        .timer_num = LED_PWM_TIMER,
        .freq_hz = 1000,
        .clk_cfg = LEDC_AUTO_CLK,
    };
    ledc_timer_config(&led_timer);

    ledc_channel_config_t ww_ch = {
        .gpio_num = MG_DOCK_PIN_LED_WW_PWM,
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .channel = LED_WW_CHANNEL,
        .timer_sel = LED_PWM_TIMER,
        .duty = 0,
    };
    ledc_channel_config(&ww_ch);

    ledc_channel_config_t grn_ch = {
        .gpio_num = MG_DOCK_PIN_LED_GRN_PWM,
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .channel = LED_GRN_CHANNEL,
        .timer_sel = LED_PWM_TIMER,
        .duty = 0,
    };
    ledc_channel_config(&grn_ch);
}

void mg_servo_led_apply(const mg_dock_state_t *st) {
    if (!st) return;

    gpio_set_level(MG_DOCK_PIN_SERVO_PWR_EN, st->servo_power_on ? 1 : 0);
    if (st->servo_power_on) {
        uint16_t pulse_us = mg_dock_angle_to_pwm_us(st->current_angle_deg);
        uint32_t duty = ((uint32_t)pulse_us * 16384u) / 20000u;
        ledc_set_duty(LEDC_LOW_SPEED_MODE, SERVO_PWM_CHANNEL, duty);
        ledc_update_duty(LEDC_LOW_SPEED_MODE, SERVO_PWM_CHANNEL);
    } else {
        ledc_set_duty(LEDC_LOW_SPEED_MODE, SERVO_PWM_CHANNEL, 0);
        ledc_update_duty(LEDC_LOW_SPEED_MODE, SERVO_PWM_CHANNEL);
    }

    ledc_set_duty(LEDC_LOW_SPEED_MODE, LED_WW_CHANNEL, st->led_ww_duty);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LED_WW_CHANNEL);
    ledc_set_duty(LEDC_LOW_SPEED_MODE, LED_GRN_CHANNEL, st->led_grn_duty);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LED_GRN_CHANNEL);
}

bool mg_reset_button_is_pressed(void) {
    return gpio_get_level(MG_DOCK_PIN_BTN_RESET) == 0;
}
