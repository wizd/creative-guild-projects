#include "motor_driver.h"
#include "driver/gpio.h"
#include "driver/ledc.h"
#include "esp_err.h"
#include "esp_log.h"

static const char *TAG = "motor_driver";

static motor_driver_cfg_t s_cfg;
static bool s_inited = false;
static bool s_enabled = false;

static void configure_ledc_ch(ledc_channel_t ch, int gpio_num) {
    ledc_channel_config_t ch_cfg = {
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .channel = ch,
        .timer_sel = LEDC_TIMER_0,
        .intr_type = LEDC_INTR_DISABLE,
        .gpio_num = gpio_num,
        .duty = 0,
        .hpoint = 0,
    };
    ESP_ERROR_CHECK(ledc_channel_config(&ch_cfg));
}

int motor_driver_init(const motor_driver_cfg_t *cfg) {
    if (!cfg) return -1;
    s_cfg = *cfg;

    ledc_timer_config_t timer_cfg = {
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .duty_resolution = LEDC_TIMER_10_BIT,
        .timer_num = LEDC_TIMER_0,
        .freq_hz = s_cfg.pwm_freq_hz,
        .clk_cfg = LEDC_AUTO_CLK,
    };
    ESP_ERROR_CHECK(ledc_timer_config(&timer_cfg));

    if (s_cfg.type == MOTOR_DRIVER_DRV8833) {
        configure_ledc_ch(LEDC_CHANNEL_0, s_cfg.pin_l_in1);
        configure_ledc_ch(LEDC_CHANNEL_1, s_cfg.pin_l_in2);
        configure_ledc_ch(LEDC_CHANNEL_2, s_cfg.pin_r_in1);
        configure_ledc_ch(LEDC_CHANNEL_3, s_cfg.pin_r_in2);

        if (s_cfg.pin_nsleep >= 0) {
            gpio_config_t slp_cfg = {
                .pin_bit_mask = (1ULL << s_cfg.pin_nsleep),
                .mode = GPIO_MODE_OUTPUT,
                .pull_up_en = GPIO_PULLUP_DISABLE,
                .pull_down_en = GPIO_PULLDOWN_ENABLE,
                .intr_type = GPIO_INTR_DISABLE,
            };
            ESP_ERROR_CHECK(gpio_config(&slp_cfg));
            gpio_set_level((gpio_num_t)s_cfg.pin_nsleep, 0);
        }

        if (s_cfg.pin_nfault >= 0) {
            gpio_config_t flt_cfg = {
                .pin_bit_mask = (1ULL << s_cfg.pin_nfault),
                .mode = GPIO_MODE_INPUT,
                .pull_up_en = GPIO_PULLUP_DISABLE, /* External 10k PU on GPIO39 */
                .pull_down_en = GPIO_PULLDOWN_DISABLE,
                .intr_type = GPIO_INTR_DISABLE,
            };
            ESP_ERROR_CHECK(gpio_config(&flt_cfg));
        }
    } else {
        /* L298N: IN1/IN2 digital outputs + ENA/ENB LEDC PWM */
        uint64_t mask = (1ULL << s_cfg.pin_l_in1) | (1ULL << s_cfg.pin_l_in2) |
                        (1ULL << s_cfg.pin_r_in1) | (1ULL << s_cfg.pin_r_in2);
        gpio_config_t dir_cfg = {
            .pin_bit_mask = mask,
            .mode = GPIO_MODE_OUTPUT,
            .pull_up_en = GPIO_PULLUP_DISABLE,
            .pull_down_en = GPIO_PULLDOWN_DISABLE,
            .intr_type = GPIO_INTR_DISABLE,
        };
        ESP_ERROR_CHECK(gpio_config(&dir_cfg));
        configure_ledc_ch(LEDC_CHANNEL_0, s_cfg.pin_nsleep);    /* ENA */
        configure_ledc_ch(LEDC_CHANNEL_1, s_cfg.pin_l298n_enb); /* ENB */
    }

    s_inited = true;
    s_enabled = false;
    motor_driver_coast_all();
    ESP_LOGI(TAG, "Motor driver initialized (%s @ %lu Hz)",
             s_cfg.type == MOTOR_DRIVER_DRV8833 ? "DRV8833" : "L298N",
             (unsigned long)s_cfg.pwm_freq_hz);
    return 0;
}

void motor_driver_enable(bool enable) {
    if (!s_inited) return;
    s_enabled = enable;
    if (s_cfg.type == MOTOR_DRIVER_DRV8833 && s_cfg.pin_nsleep >= 0) {
        gpio_set_level((gpio_num_t)s_cfg.pin_nsleep, enable ? 1 : 0);
    }
    if (!enable) {
        motor_driver_coast_all();
    }
}

void motor_driver_set_channel(motor_channel_t ch, float norm_cmd) {
    if (!s_inited) return;
    if (!s_enabled) norm_cmd = 0.0f;

    if (ch == MOTOR_CH_LEFT && s_cfg.invert_left)   norm_cmd = -norm_cmd;
    if (ch == MOTOR_CH_RIGHT && s_cfg.invert_right) norm_cmd = -norm_cmd;

    const motor_pwm_cmd_t cmd = motor_compute_pwm(s_cfg.type, norm_cmd, s_cfg.max_duty, s_enabled);

    if (s_cfg.type == MOTOR_DRIVER_DRV8833) {
        const ledc_channel_t c1 = (ch == MOTOR_CH_LEFT) ? LEDC_CHANNEL_0 : LEDC_CHANNEL_2;
        const ledc_channel_t c2 = (ch == MOTOR_CH_LEFT) ? LEDC_CHANNEL_1 : LEDC_CHANNEL_3;
        ledc_set_duty(LEDC_LOW_SPEED_MODE, c1, cmd.in1_duty);
        ledc_update_duty(LEDC_LOW_SPEED_MODE, c1);
        ledc_set_duty(LEDC_LOW_SPEED_MODE, c2, cmd.in2_duty);
        ledc_update_duty(LEDC_LOW_SPEED_MODE, c2);
    } else {
        const int p1 = (ch == MOTOR_CH_LEFT) ? s_cfg.pin_l_in1 : s_cfg.pin_r_in1;
        const int p2 = (ch == MOTOR_CH_LEFT) ? s_cfg.pin_l_in2 : s_cfg.pin_r_in2;
        const ledc_channel_t en_ch = (ch == MOTOR_CH_LEFT) ? LEDC_CHANNEL_0 : LEDC_CHANNEL_1;
        gpio_set_level((gpio_num_t)p1, cmd.in1_duty ? 1 : 0);
        gpio_set_level((gpio_num_t)p2, cmd.in2_duty ? 1 : 0);
        ledc_set_duty(LEDC_LOW_SPEED_MODE, en_ch, cmd.en_duty);
        ledc_update_duty(LEDC_LOW_SPEED_MODE, en_ch);
    }
}

void motor_driver_set_dual(float left_norm, float right_norm) {
    motor_driver_set_channel(MOTOR_CH_LEFT, left_norm);
    motor_driver_set_channel(MOTOR_CH_RIGHT, right_norm);
}

void motor_driver_brake_all(void) {
    if (!s_inited) return;
    if (s_cfg.type == MOTOR_DRIVER_DRV8833) {
        for (int i = 0; i < 4; ++i) {
            ledc_set_duty(LEDC_LOW_SPEED_MODE, (ledc_channel_t)i, s_cfg.max_duty);
            ledc_update_duty(LEDC_LOW_SPEED_MODE, (ledc_channel_t)i);
        }
    } else {
        motor_driver_coast_all();
    }
}

void motor_driver_coast_all(void) {
    if (!s_inited) return;
    if (s_cfg.type == MOTOR_DRIVER_DRV8833) {
        for (int i = 0; i < 4; ++i) {
            ledc_set_duty(LEDC_LOW_SPEED_MODE, (ledc_channel_t)i, 0);
            ledc_update_duty(LEDC_LOW_SPEED_MODE, (ledc_channel_t)i);
        }
    } else {
        gpio_set_level((gpio_num_t)s_cfg.pin_l_in1, 0);
        gpio_set_level((gpio_num_t)s_cfg.pin_l_in2, 0);
        gpio_set_level((gpio_num_t)s_cfg.pin_r_in1, 0);
        gpio_set_level((gpio_num_t)s_cfg.pin_r_in2, 0);
        ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, 0);
        ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
        ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_1, 0);
        ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_1);
    }
}

bool motor_driver_is_fault(void) {
    if (!s_inited || s_cfg.type != MOTOR_DRIVER_DRV8833 || s_cfg.pin_nfault < 0) {
        return false;
    }
    return gpio_get_level((gpio_num_t)s_cfg.pin_nfault) == 0;
}
