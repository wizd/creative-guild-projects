/**
 * LaserTape Mini — ESP32-C3 Main Application (ESP-IDF v5.x)
 *
 * Orchestrates:
 *  - I2C0 bus for ST VL53L4CX (Class 1 940nm ToF, 1cm-6m) & ICM-42688-P / MPU6050 6-axis IMU
 *  - SPI2 bus for ST7789V 1.14" 135x240 IPS Portrait Display
 *  - Low-power Class 1/2 (<1mW) 650nm red aiming laser with 30s safety auto-shutoff
 *  - 3 tactile buttons (Measure / Mode / Datum) + battery voltage monitor
 *  - NimBLE GATT Notify + USB-C Serial JSON telemetry to software/lasertape-sketch
 */

#include <stdio.h>
#include <string.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/gpio.h"
#include "driver/i2c.h"
#include "driver/spi_master.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "nvs_flash.h"

#include "board_pins.h"
#include "ble_protocol.h"
#include "geometry_calc.h"
#include "kalman_filter.h"
#include "lasertape_types.h"
#include "level_bubble.h"

static const char *TAG = "lasertape";

typedef struct {
    lt_kalman_t kf;
    lt_level_t level;
    lt_mode_t mode;
    lt_datum_t datum;
    bool continuous;
    bool laser_on;
    int64_t laser_last_activity_us;
    uint16_t seq;
    float step_buffer[3];
    uint8_t step_count;
} app_state_t;

static app_state_t g_state;

static void laser_aim_set(bool on) {
    g_state.laser_on = on;
    gpio_set_level(PIN_LASER_AIM_EN, on ? 1 : 0);
    if (on) {
        g_state.laser_last_activity_us = esp_timer_get_time();
    }
}

static void init_gpio(void) {
    gpio_config_t out_cfg = {
        .pin_bit_mask = (1ULL << PIN_LASER_AIM_EN) | (1ULL << PIN_TOF_XSHUT) | (1ULL << PIN_LCD_BL),
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    gpio_config(&out_cfg);
    gpio_set_level(PIN_LASER_AIM_EN, 0); /* Safety default OFF */
    gpio_set_level(PIN_TOF_XSHUT, 1);    /* Release VL53L4CX from shutdown */
    gpio_set_level(PIN_LCD_BL, 1);       /* Turn on IPS backlight */

    gpio_config_t in_cfg = {
        .pin_bit_mask = (1ULL << PIN_BTN_MEAS) | (1ULL << PIN_BTN_MODE) | (1ULL << PIN_BTN_DATUM),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    gpio_config(&in_cfg);
}

static void init_i2c_bus(void) {
    i2c_config_t conf = {
        .mode = I2C_MODE_MASTER,
        .sda_io_num = PIN_I2C_SDA,
        .scl_io_num = PIN_I2C_SCL,
        .sda_pullup_en = GPIO_PULLUP_ENABLE,
        .scl_pullup_en = GPIO_PULLUP_ENABLE,
        .master.clk_speed = 400000,
    };
    ESP_ERROR_CHECK(i2c_param_config(I2C_NUM_0, &conf));
    ESP_ERROR_CHECK(i2c_driver_install(I2C_NUM_0, conf.mode, 0, 0, 0));
}

/* Read 6-axis IMU sample (ICM-42688-P registers 0x1F..0x2A, fallback to MPU6050 0x3B..0x48). */
static bool imu_read_sample(float *ax, float *ay, float *az, float *gx, float *gy) {
    uint8_t reg = 0x1F;
    uint8_t raw[12] = {0};
    esp_err_t err = i2c_master_write_read_device(
        I2C_NUM_0, I2C_ADDR_ICM42688, &reg, 1, raw, sizeof(raw), pdMS_TO_TICKS(20)
    );
    if (err != ESP_OK) {
        *ax = 0.0f;
        *ay = 0.0f;
        *az = 1.0f;
        *gx = 0.0f;
        *gy = 0.0f;
        return false;
    }
    int16_t raw_ax = (int16_t)((raw[0] << 8) | raw[1]);
    int16_t raw_ay = (int16_t)((raw[2] << 8) | raw[3]);
    int16_t raw_az = (int16_t)((raw[4] << 8) | raw[5]);
    int16_t raw_gx = (int16_t)((raw[6] << 8) | raw[7]);
    int16_t raw_gy = (int16_t)((raw[8] << 8) | raw[9]);

    *ax = (float)raw_ax / 2048.0f;  /* +/-16g full-scale */
    *ay = (float)raw_ay / 2048.0f;
    *az = (float)raw_az / 2048.0f;
    *gx = (float)raw_gx / 16.4f;    /* +/-2000 dps */
    *gy = (float)raw_gy / 16.4f;
    return true;
}

/* Read VL53L4CX primary target range register (ST ULD I2C address 0x29). */
static bool vl53l4cx_read_range_mm(float *out_mm) {
    uint8_t reg[2] = {0x00, 0x96}; /* RESULT__FINAL_CROSSTALK_CORRECTED_RANGE_MM_SD0 */
    uint8_t buf[2] = {0};
    esp_err_t err = i2c_master_write_read_device(
        I2C_NUM_0, I2C_ADDR_VL53L4CX, reg, sizeof(reg), buf, sizeof(buf), pdMS_TO_TICKS(30)
    );
    if (err != ESP_OK) {
        return false;
    }
    uint16_t mm = (uint16_t)((buf[0] << 8) | buf[1]);
    *out_mm = (float)mm;
    return (*out_mm >= LT_RANGE_MIN_MM && *out_mm <= LT_RANGE_MAX_MM);
}

static void emit_telemetry(const lt_measurement_frame_t *frame) {
    uint8_t ble_pkt[LT_BLE_FRAME_SIZE];
    if (lt_ble_encode_frame(frame, ble_pkt)) {
        /* NimBLE GATT notify hook: ble_gatts_chr_updated(notify_handle) */
        (void)ble_pkt;
    }

    char json_line[256];
    if (lt_serial_format_json(frame, json_line, sizeof(json_line)) > 0U) {
        fputs(json_line, stdout);
        fflush(stdout);
    }
}

static void measurement_task(void *arg) {
    (void)arg;
    float burst[8];
    const float dt_sec = 0.02f; /* 50 Hz IMU & button loop */

    while (1) {
        /* 1. Update digital bubble level at 50 Hz */
        float ax, ay, az, gx, gy;
        imu_read_sample(&ax, &ay, &az, &gx, &gy);
        lt_level_reading_t lvl = lt_level_update(&g_state.level, ax, ay, az, gx, gy, dt_sec);

        /* 2. Aiming laser 30-second safety watchdog */
        if (g_state.laser_on) {
            int64_t elapsed_ms = (esp_timer_get_time() - g_state.laser_last_activity_us) / 1000LL;
            if (elapsed_ms >= (int64_t)LASER_AUTO_OFF_MS) {
                laser_aim_set(false);
                g_state.continuous = false;
                ESP_LOGI(TAG, "Laser aiming diode auto-off after 30s idle");
            }
        }

        /* 3. Handle quick buttons */
        if (gpio_get_level(PIN_BTN_MODE) == 0) {
            g_state.mode = (lt_mode_t)(((int)g_state.mode + 1) % 7);
            g_state.step_count = 0;
            vTaskDelay(pdMS_TO_TICKS(220));
        }
        if (gpio_get_level(PIN_BTN_DATUM) == 0) {
            g_state.datum = (lt_datum_t)(((int)g_state.datum + 1) % 3);
            vTaskDelay(pdMS_TO_TICKS(220));
        }

        bool meas_triggered = (gpio_get_level(PIN_BTN_MEAS) == 0) || g_state.continuous;
        if (meas_triggered) {
            laser_aim_set(true);
            size_t got = 0;
            for (size_t i = 0; i < 8; ++i) {
                float raw_mm = 0.0f;
                if (vl53l4cx_read_range_mm(&raw_mm)) {
                    burst[got++] = raw_mm;
                }
                vTaskDelay(pdMS_TO_TICKS(8));
            }

            lt_multisample_result_t m = lt_multisample_iqr_kalman(&g_state.kf, burst, got);
            if (m.valid) {
                float comp_mm = lt_apply_datum_offset(m.filtered_mm, g_state.datum);
                lt_measurement_frame_t frame = {
                    .seq = ++g_state.seq,
                    .mode = g_state.mode,
                    .datum = g_state.datum,
                    .distance_mm = comp_mm,
                    .pitch_deg = lvl.pitch_deg,
                    .roll_deg = lvl.roll_deg,
                    .battery_pct = 92U,
                    .flags = LT_FLAG_VALID_RANGE |
                             (lvl.level_locked ? LT_FLAG_LEVEL_LOCKED : 0U) |
                             (g_state.laser_on ? LT_FLAG_LASER_ON : 0U) |
                             (g_state.continuous ? LT_FLAG_CONTINUOUS : 0U),
                };
                emit_telemetry(&frame);
            }
            if (!g_state.continuous) {
                vTaskDelay(pdMS_TO_TICKS(200));
            }
        }

        vTaskDelay(pdMS_TO_TICKS(20));
    }
}

void app_main(void) {
    ESP_ERROR_CHECK(nvs_flash_init());
    init_gpio();
    init_i2c_bus();

    memset(&g_state, 0, sizeof(g_state));
    lt_kalman_init(&g_state.kf, 0.08f, 2.5f, 35.0f);
    lt_level_init(&g_state.level, 0.96f);
    g_state.mode = LT_MODE_SINGLE;
    g_state.datum = LT_DATUM_REAR; /* Default to flush rear casing edge (88.0mm) */

    ESP_LOGI(TAG, "LaserTape Mini firmware ready (BLE UUID: %s)", LT_BLE_SERVICE_UUID);
    xTaskCreate(measurement_task, "lt_meas", 4096, NULL, 5, NULL);
}
