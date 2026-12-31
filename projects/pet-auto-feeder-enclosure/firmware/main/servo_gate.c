#include "servo_gate.h"

#include <string.h>
#include "driver/ledc.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"

static const char *TAG = "servo_gate";

#define SERVO_LEDC_MODE         LEDC_LOW_SPEED_MODE
#define SERVO_LEDC_TIMER        LEDC_TIMER_0
#define SERVO_LEDC_CHANNEL      LEDC_CHANNEL_0
#define SERVO_LEDC_FREQ_HZ      50U
#define SERVO_LEDC_PERIOD_US    20000U
#define SERVO_LEDC_DUTY_RES     LEDC_TIMER_14_BIT
#define SERVO_LEDC_DUTY_BITS    14U
#define SERVO_SETTLE_MS         320U
#define SERVO_STEP_DEG          10U
#define SERVO_STEP_DELAY_MS     25U

static SemaphoreHandle_t s_servo_mtx = NULL;
static feeder_settings_t s_cfg;
static servo_status_t    s_status;
static bool              s_initialized = false;

uint32_t servo_gate_angle_to_us(uint16_t angle_deg)
{
    if (angle_deg > 180U) {
        angle_deg = 180U;
    }
    return FEEDER_SERVO_MIN_US +
           ((uint32_t)angle_deg * (FEEDER_SERVO_MAX_US - FEEDER_SERVO_MIN_US)) / 180U;
}

uint32_t servo_gate_us_to_duty(uint32_t pulse_us, uint8_t duty_bits)
{
    if (duty_bits == 0 || duty_bits > 20) {
        return 0;
    }
    if (pulse_us > SERVO_LEDC_PERIOD_US) {
        pulse_us = SERVO_LEDC_PERIOD_US;
    }
    uint32_t max_duty = (1UL << duty_bits) - 1UL;
    return (uint32_t)(((uint64_t)pulse_us * max_duty + (SERVO_LEDC_PERIOD_US / 2U)) /
                      SERVO_LEDC_PERIOD_US);
}

uint16_t servo_gate_calc_hold_ms(uint8_t portions, uint16_t portion_ms)
{
    if (portions < FEEDER_MIN_PORTIONS) {
        portions = FEEDER_MIN_PORTIONS;
    } else if (portions > FEEDER_MAX_PORTIONS) {
        portions = FEEDER_MAX_PORTIONS;
    }
    if (portion_ms < 150U) {
        portion_ms = 150U;
    }
    uint32_t total = (uint32_t)portions * (uint32_t)portion_ms;
    if (total > FEEDER_MAX_OPEN_MS) {
        total = FEEDER_MAX_OPEN_MS;
    }
    return (uint16_t)total;
}

static esp_err_t write_angle_raw(uint16_t angle_deg)
{
    if (angle_deg > FEEDER_SERVO_MAX_DEG) {
        angle_deg = FEEDER_SERVO_MAX_DEG;
    }
    uint32_t us = servo_gate_angle_to_us(angle_deg);
    uint32_t duty = servo_gate_us_to_duty(us, SERVO_LEDC_DUTY_BITS);

    esp_err_t err = ledc_set_duty(SERVO_LEDC_MODE, SERVO_LEDC_CHANNEL, duty);
    if (err != ESP_OK) {
        return err;
    }
    err = ledc_update_duty(SERVO_LEDC_MODE, SERVO_LEDC_CHANNEL);
    if (err == ESP_OK) {
        s_status.current_deg = angle_deg;
        s_status.pwm_attached = true;
    }
    return err;
}

static void detach_pwm(void)
{
    (void)ledc_set_duty(SERVO_LEDC_MODE, SERVO_LEDC_CHANNEL, 0);
    (void)ledc_update_duty(SERVO_LEDC_MODE, SERVO_LEDC_CHANNEL);
    s_status.pwm_attached = false;
}

static esp_err_t move_smooth(uint16_t target_deg)
{
    if (target_deg > FEEDER_SERVO_MAX_DEG) {
        target_deg = FEEDER_SERVO_MAX_DEG;
    }
    uint16_t cur = s_status.current_deg;
    while (cur != target_deg) {
        if (cur < target_deg) {
            uint16_t next = (uint16_t)(cur + SERVO_STEP_DEG);
            cur = (next > target_deg) ? target_deg : next;
        } else {
            cur = (cur > target_deg + SERVO_STEP_DEG) ? (uint16_t)(cur - SERVO_STEP_DEG) : target_deg;
        }
        esp_err_t err = write_angle_raw(cur);
        if (err != ESP_OK) {
            return err;
        }
        vTaskDelay(pdMS_TO_TICKS(SERVO_STEP_DELAY_MS));
    }
    return ESP_OK;
}

esp_err_t servo_gate_init(int gpio_num, const feeder_settings_t *cfg)
{
    if (!cfg) {
        return ESP_ERR_INVALID_ARG;
    }
    s_cfg = *cfg;
    memset(&s_status, 0, sizeof(s_status));

    if (!s_servo_mtx) {
        s_servo_mtx = xSemaphoreCreateMutex();
        if (!s_servo_mtx) {
            return ESP_ERR_NO_MEM;
        }
    }

    ledc_timer_config_t timer_cfg = {
        .speed_mode = SERVO_LEDC_MODE,
        .duty_resolution = SERVO_LEDC_DUTY_RES,
        .timer_num = SERVO_LEDC_TIMER,
        .freq_hz = SERVO_LEDC_FREQ_HZ,
        .clk_cfg = LEDC_AUTO_CLK,
    };
    esp_err_t err = ledc_timer_config(&timer_cfg);
    if (err != ESP_OK) {
        return err;
    }

    ledc_channel_config_t ch_cfg = {
        .gpio_num = gpio_num,
        .speed_mode = SERVO_LEDC_MODE,
        .channel = SERVO_LEDC_CHANNEL,
        .intr_type = LEDC_INTR_DISABLE,
        .timer_sel = SERVO_LEDC_TIMER,
        .duty = 0,
        .hpoint = 0,
    };
    err = ledc_channel_config(&ch_cfg);
    if (err != ESP_OK) {
        return err;
    }

    s_initialized = true;
    /* Move gate to safe closed position on boot, then detach PWM to avoid buzz/heat */
    (void)write_angle_raw(s_cfg.closed_deg);
    vTaskDelay(pdMS_TO_TICKS(SERVO_SETTLE_MS));
    detach_pwm();

    ESP_LOGI(TAG, "SG90 gate ready on GPIO%d (closed=%u deg, open=%u deg)",
             gpio_num, s_cfg.closed_deg, s_cfg.open_deg);
    return ESP_OK;
}

esp_err_t servo_gate_apply_settings(const feeder_settings_t *cfg)
{
    if (!cfg) {
        return ESP_ERR_INVALID_ARG;
    }
    if (s_servo_mtx && xSemaphoreTake(s_servo_mtx, pdMS_TO_TICKS(1000)) == pdTRUE) {
        s_cfg = *cfg;
        xSemaphoreGive(s_servo_mtx);
        return ESP_OK;
    }
    s_cfg = *cfg;
    return ESP_OK;
}

esp_err_t servo_gate_set_angle(uint16_t angle_deg, bool detach_after)
{
    if (!s_initialized || !s_servo_mtx) {
        return ESP_ERR_INVALID_STATE;
    }
    if (angle_deg > FEEDER_SERVO_MAX_DEG) {
        return ESP_ERR_INVALID_ARG;
    }
    if (xSemaphoreTake(s_servo_mtx, pdMS_TO_TICKS(200)) != pdTRUE) {
        return ESP_ERR_TIMEOUT;
    }
    s_status.busy = true;
    esp_err_t err = move_smooth(angle_deg);
    vTaskDelay(pdMS_TO_TICKS(SERVO_SETTLE_MS));
    if (detach_after) {
        detach_pwm();
    }
    s_status.busy = false;
    xSemaphoreGive(s_servo_mtx);
    return err;
}

esp_err_t servo_gate_dispense(uint8_t portions, uint16_t *out_open_ms)
{
    if (!s_initialized || !s_servo_mtx) {
        return ESP_ERR_INVALID_STATE;
    }
    if (xSemaphoreTake(s_servo_mtx, pdMS_TO_TICKS(100)) != pdTRUE) {
        return ESP_ERR_TIMEOUT;
    }

    s_status.busy = true;
    uint16_t hold_ms = servo_gate_calc_hold_ms(portions, s_cfg.portion_ms);
    if (out_open_ms) {
        *out_open_ms = hold_ms;
    }

    ESP_LOGI(TAG, "Dispensing %u portion(s): open %u -> %u deg, hold %u ms",
             portions, s_cfg.closed_deg, s_cfg.open_deg, hold_ms);

    esp_err_t err = move_smooth(s_cfg.open_deg);
    if (err == ESP_OK) {
        if (s_cfg.anti_jam_enabled && hold_ms >= 400U) {
            uint16_t half = hold_ms / 2U;
            vTaskDelay(pdMS_TO_TICKS(half));
            /* Small anti-jam micro-wiggle to dislodge bridged kibble */
            uint16_t wiggle_deg = (s_cfg.open_deg >= 12U)
                                      ? (uint16_t)(s_cfg.open_deg - 10U)
                                      : (uint16_t)(s_cfg.open_deg + 10U);
            (void)write_angle_raw(wiggle_deg);
            vTaskDelay(pdMS_TO_TICKS(90));
            (void)write_angle_raw(s_cfg.open_deg);
            vTaskDelay(pdMS_TO_TICKS(hold_ms - half));
        } else {
            vTaskDelay(pdMS_TO_TICKS(hold_ms));
        }
    }

    /* Fail-safe: ALWAYS return gate to closed angle even if an error occurred */
    esp_err_t close_err = move_smooth(s_cfg.closed_deg);
    vTaskDelay(pdMS_TO_TICKS(SERVO_SETTLE_MS));
    detach_pwm();

    s_status.total_cycles++;
    s_status.busy = false;
    xSemaphoreGive(s_servo_mtx);

    return (err != ESP_OK) ? err : close_err;
}

void servo_gate_get_status(servo_status_t *out)
{
    if (!out) {
        return;
    }
    *out = s_status;
}
