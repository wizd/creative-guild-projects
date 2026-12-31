/**
 * @file main.c
 * @brief R150 Modular Robot Chassis — ESP-IDF 5.x Main Application.
 *
 * Orchestrates:
 *  - Dual DC motor driver (DRV8833 / L298N) + hardware PCNT quadrature encoders
 *  - 50 Hz closed-loop velocity PID + differential-drive odometry
 *  - HC-SR04 ultrasonic ranger + PCF8574T 5-ch IR line & side obstacle sensors
 *  - WiFi SoftAP(+STA) HTTP/WebSocket Web Control Panel + NimBLE GATT remote
 *  - Modular I2C0 / SPI3 / UART2 expansion buses + 2S battery ADC monitoring
 */
#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "nvs_flash.h"

#include "app_types.h"
#include "board_config.h"
#include "encoder.h"
#include "expansion_bus.h"
#include "ir_line.h"
#include "kinematics.h"
#include "motor_driver.h"
#include "pid_controller.h"
#include "remote_ctrl.h"
#include "ultrasonic.h"
#include "web_panel.h"

static const char *TAG = "r150_main";

/* Kconfig defaults fallback for standalone syntax verification */
#ifndef CONFIG_R150_ENCODER_TICKS_PER_REV
#define CONFIG_R150_ENCODER_TICKS_PER_REV R150_DEFAULT_TICKS_PER_REV
#endif
#ifndef CONFIG_R150_MAX_LINEAR_SPEED_MM_S
#define CONFIG_R150_MAX_LINEAR_SPEED_MM_S 450
#endif
#ifndef CONFIG_R150_MAX_ANGULAR_SPEED_MDEG_S
#define CONFIG_R150_MAX_ANGULAR_SPEED_MDEG_S 3000
#endif
#ifndef CONFIG_R150_WATCHDOG_TIMEOUT_MS
#define CONFIG_R150_WATCHDOG_TIMEOUT_MS 500
#endif
#ifndef CONFIG_R150_WIFI_AP_SSID
#define CONFIG_R150_WIFI_AP_SSID "R150-Robot"
#endif
#ifndef CONFIG_R150_WIFI_AP_PASSWORD
#define CONFIG_R150_WIFI_AP_PASSWORD "r150maker32"
#endif
#ifndef CONFIG_R150_BLE_DEVICE_NAME
#define CONFIG_R150_BLE_DEVICE_NAME "R150-Bot"
#endif

static SemaphoreHandle_t s_state_mtx = NULL;
static r150_telemetry_t s_telem;
static diff_drive_t s_drive;
static pid_ctrl_t s_pid_l;
static pid_ctrl_t s_pid_r;
static remote_state_t s_remote;
static sonar_filter_t s_sonar_filter;
static avoid_fsm_t s_avoid_fsm;
static line_follower_t s_line_follower;
static volatile float s_latest_sonar_cm = SONAR_MAX_CM;
static bool s_prev_mode_btn = false;

static uint32_t millis(void) {
    return (uint32_t)(esp_timer_get_time() / 1000LL);
}

static void handle_remote_cmd(const remote_cmd_t *cmd) {
    if (!cmd || !s_state_mtx) return;
    xSemaphoreTake(s_state_mtx, portMAX_DELAY);

    switch (cmd->type) {
        case REMOTE_CMD_JOYSTICK:
            remote_apply_joystick(&s_remote, cmd->joy_x, cmd->joy_y, cmd->speed_limit, millis());
            break;

        case REMOTE_CMD_SET_MODE:
            if (cmd->mode >= 0 && cmd->mode < R150_MODE_MAX) {
                s_telem.mode = (r150_mode_t)cmd->mode;
                pid_reset(&s_pid_l);
                pid_reset(&s_pid_r);
                avoid_fsm_reset(&s_avoid_fsm);
                line_follower_reset(&s_line_follower);
                motor_driver_enable(s_telem.mode != R150_MODE_IDLE);
                ESP_LOGI(TAG, "Mode switched -> %s", r150_mode_to_str(s_telem.mode));
            }
            break;

        case REMOTE_CMD_SET_PID:
            s_telem.speed_pid.kp = cmd->kp;
            s_telem.speed_pid.ki = cmd->ki;
            s_telem.speed_pid.kd = cmd->kd;
            pid_set_gains(&s_pid_l, cmd->kp, cmd->ki, cmd->kd);
            pid_set_gains(&s_pid_r, cmd->kp, cmd->ki, cmd->kd);
            ESP_LOGI(TAG, "Speed PID updated: Kp=%.3f Ki=%.3f Kd=%.3f", cmd->kp, cmd->ki, cmd->kd);
            break;

        case REMOTE_CMD_ESTOP:
            s_telem.mode = R150_MODE_IDLE;
            s_remote.active = false;
            motor_driver_enable(false);
            motor_driver_coast_all();
            pid_reset(&s_pid_l);
            pid_reset(&s_pid_r);
            ESP_LOGW(TAG, "E-STOP triggered!");
            break;

        case REMOTE_CMD_ODOM_RESET:
            diff_drive_reset_odometry(&s_drive);
            encoder_reset();
            ESP_LOGI(TAG, "Odometry reset to (0, 0, 0)");
            break;

        default:
            break;
    }

    xSemaphoreGive(s_state_mtx);
}

static void on_ble_rx(const char *data, size_t len) {
    remote_cmd_t cmd;
    if (remote_parse_packet(data, len, &cmd)) {
        handle_remote_cmd(&cmd);
    }
}

static size_t format_telemetry_json(char *buf, size_t max_len) {
    r150_telemetry_t snap;
    xSemaphoreTake(s_state_mtx, portMAX_DELAY);
    snap = s_telem;
    xSemaphoreGive(s_state_mtx);

    char i2c_json[96] = "[";
    size_t pos = 1;
    for (uint8_t i = 0; i < snap.i2c_count && pos + 8 < sizeof(i2c_json); ++i) {
        pos += (size_t)snprintf(i2c_json + pos, sizeof(i2c_json) - pos,
                                "%s\"0x%02X\"", (i > 0 ? "," : ""), snap.i2c_addrs[i]);
    }
    snprintf(i2c_json + pos, sizeof(i2c_json) - pos, "]");

    int n = snprintf(
        buf, max_len,
        "{\"type\":\"telemetry\",\"ts\":%lu,\"mode\":\"%s\",\"vbat\":%.2f,\"batt_pct\":%u,"
        "\"fault\":%s,\"sonar_cm\":%.1f,\"obs_l\":%s,\"obs_r\":%s,"
        "\"line\":[%u,%u,%u,%u,%u],\"line_err\":%.2f,"
        "\"wl_rpm\":%.1f,\"wr_rpm\":%.1f,\"wl_tgt\":%.1f,\"wr_tgt\":%.1f,"
        "\"odom\":{\"x\":%.3f,\"y\":%.3f,\"theta\":%.3f,\"v\":%.3f,\"w\":%.3f},"
        "\"pid\":{\"kp\":%.3f,\"ki\":%.3f,\"kd\":%.3f},\"i2c\":%s}",
        (unsigned long)snap.timestamp_ms,
        r150_mode_to_str(snap.mode),
        snap.vbat_v,
        (unsigned)snap.batt_pct,
        snap.motor_fault ? "true" : "false",
        snap.sonar_cm,
        snap.obs_left ? "true" : "false",
        snap.obs_right ? "true" : "false",
        (unsigned)((snap.line_bits >> 0) & 1U),
        (unsigned)((snap.line_bits >> 1) & 1U),
        (unsigned)((snap.line_bits >> 2) & 1U),
        (unsigned)((snap.line_bits >> 3) & 1U),
        (unsigned)((snap.line_bits >> 4) & 1U),
        snap.line_error,
        snap.wheel_l_rpm,
        snap.wheel_r_rpm,
        snap.wheel_l_target_rpm,
        snap.wheel_r_target_rpm,
        snap.odom.x_m,
        snap.odom.y_m,
        snap.odom.theta_rad,
        snap.odom.v_linear_mps,
        snap.odom.omega_radps,
        snap.speed_pid.kp,
        snap.speed_pid.ki,
        snap.speed_pid.kd,
        i2c_json
    );
    return (n > 0 && (size_t)n < max_len) ? (size_t)n : 0;
}

static void wifi_init_softap(void) {
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    esp_netif_create_default_wifi_ap();

    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));

    wifi_config_t ap_cfg;
    memset(&ap_cfg, 0, sizeof(ap_cfg));
    strncpy((char *)ap_cfg.ap.ssid, CONFIG_R150_WIFI_AP_SSID, sizeof(ap_cfg.ap.ssid) - 1);
    ap_cfg.ap.ssid_len = (uint8_t)strlen(CONFIG_R150_WIFI_AP_SSID);
    strncpy((char *)ap_cfg.ap.password, CONFIG_R150_WIFI_AP_PASSWORD, sizeof(ap_cfg.ap.password) - 1);
    ap_cfg.ap.channel = 6;
    ap_cfg.ap.max_connection = 4;
    ap_cfg.ap.authmode = (strlen(CONFIG_R150_WIFI_AP_PASSWORD) >= 8) ? WIFI_AUTH_WPA2_PSK : WIFI_AUTH_OPEN;

    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_AP));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &ap_cfg));
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_LOGI(TAG, "WiFi SoftAP started (SSID=%s, IP=192.168.4.1)", CONFIG_R150_WIFI_AP_SSID);
}

static void sonar_task(void *arg) {
    (void)arg;
    while (1) {
        const float raw_cm = ultrasonic_hw_measure_cm();
        s_latest_sonar_cm = sonar_filter_push(&s_sonar_filter, raw_cm);
        vTaskDelay(pdMS_TO_TICKS(55)); /* ~18 Hz, avoids acoustic echo overlap */
    }
}

static void control_task(void *arg) {
    (void)arg;
    TickType_t last_wake = xTaskGetTickCount();
    uint32_t tick_div = 0;

    while (1) {
        vTaskDelayUntil(&last_wake, pdMS_TO_TICKS(20)); /* 50 Hz deterministic control loop */
        const uint32_t now = millis();

        int32_t dl = 0, dr = 0;
        encoder_read_deltas(&dl, &dr);

        ir_sensor_frame_t ir = {0};
        ir_line_hw_read(&ir);

        const float sonar_cm = s_latest_sonar_cm;
        const bool fault = motor_driver_is_fault();

        xSemaphoreTake(s_state_mtx, portMAX_DELAY);

        /* On-board tactile mode button rising-edge cycle */
        if (ir.mode_btn_pressed && !s_prev_mode_btn) {
            s_telem.mode = (r150_mode_t)((s_telem.mode + 1) % R150_MODE_MAX);
            motor_driver_enable(s_telem.mode != R150_MODE_IDLE);
            pid_reset(&s_pid_l);
            pid_reset(&s_pid_r);
            avoid_fsm_reset(&s_avoid_fsm);
            line_follower_reset(&s_line_follower);
        }
        s_prev_mode_btn = ir.mode_btn_pressed;

        /* Update differential-drive odometry */
        diff_drive_update_from_ticks(&s_drive, dl, dr, R150_CONTROL_DT_S);

        float target_v = 0.0f;
        float target_w = 0.0f;
        float line_err = 0.0f;

        if (fault) {
            s_telem.mode = R150_MODE_IDLE;
            motor_driver_enable(false);
        }

        switch (s_telem.mode) {
            case R150_MODE_IDLE:
                target_v = 0.0f;
                target_w = 0.0f;
                break;

            case R150_MODE_MANUAL:
                remote_get_twist(&s_remote, now, &target_v, &target_w);
                break;

            case R150_MODE_OBSTACLE_AVOID: {
                avoid_cmd_t ac = avoid_fsm_step(&s_avoid_fsm, sonar_cm, ir.obs_left, ir.obs_right, R150_CONTROL_DT_S);
                target_v = ac.v_linear_mps;
                target_w = ac.omega_radps;
                break;
            }

            case R150_MODE_LINE_FOLLOW: {
                line_follow_cmd_t lc = line_follower_step(&s_line_follower, ir.line_bits, sonar_cm, R150_CONTROL_DT_S);
                target_v = lc.v_linear_mps;
                target_w = lc.omega_radps;
                line_err = lc.error;
                break;
            }

            default:
                break;
        }

        float tgt_l_rpm = 0.0f, tgt_r_rpm = 0.0f;
        diff_drive_twist_to_rpm(&s_drive, target_v, target_w, &tgt_l_rpm, &tgt_r_rpm);

        if (s_telem.mode == R150_MODE_IDLE) {
            motor_driver_coast_all();
        } else {
            /* Closed-loop velocity PID outputs normalized PWM [-1, +1] */
            const float u_l = pid_compute(&s_pid_l, tgt_l_rpm, s_drive.left_rpm, R150_CONTROL_DT_S);
            const float u_r = pid_compute(&s_pid_r, tgt_r_rpm, s_drive.right_rpm, R150_CONTROL_DT_S);
            motor_driver_set_dual(u_l, u_r);
        }

        /* Refresh telemetry snapshot */
        s_telem.timestamp_ms = now;
        s_telem.motor_fault = fault;
        s_telem.sonar_cm = sonar_cm;
        s_telem.obs_left = ir.obs_left;
        s_telem.obs_right = ir.obs_right;
        s_telem.line_bits = ir.line_bits;
        s_telem.line_error = line_err;
        s_telem.wheel_l_rpm = s_drive.left_rpm;
        s_telem.wheel_r_rpm = s_drive.right_rpm;
        s_telem.wheel_l_target_rpm = tgt_l_rpm;
        s_telem.wheel_r_target_rpm = tgt_r_rpm;
        s_telem.odom.x_m = s_drive.x_m;
        s_telem.odom.y_m = s_drive.y_m;
        s_telem.odom.theta_rad = s_drive.theta_rad;
        s_telem.odom.v_linear_mps = s_drive.v_linear_mps;
        s_telem.odom.omega_radps = s_drive.omega_radps;

        if ((tick_div % 25U) == 0U) {
            s_telem.vbat_v = expansion_read_vbat(VBAT_SCALE_FACTOR);
            s_telem.batt_pct = expansion_vbat_to_pct(s_telem.vbat_v, VBAT_EMPTY_V, VBAT_FULL_V);
            expansion_set_status_led((tick_div / 25U) % 2U == 0U);
            expansion_set_buzzer(fault || (s_telem.vbat_v > 2.0f && s_telem.vbat_v < 6.5f));
        }

        xSemaphoreGive(s_state_mtx);
        tick_div++;
    }
}

static void telemetry_task(void *arg) {
    (void)arg;
    char json_buf[768];
    while (1) {
        vTaskDelay(pdMS_TO_TICKS(1000 / R150_TELEMETRY_HZ));
        size_t n = format_telemetry_json(json_buf, sizeof(json_buf));
        if (n > 0) {
            web_panel_broadcast_ws(json_buf, n);
            if (ble_remote_is_connected()) {
                ble_remote_notify_telemetry(json_buf, n);
            }
        }
    }
}

void app_main(void) {
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ESP_ERROR_CHECK(nvs_flash_init());
    }

    s_state_mtx = xSemaphoreCreateMutex();
    memset(&s_telem, 0, sizeof(s_telem));
    s_telem.mode = R150_MODE_IDLE;
    s_telem.speed_pid.kp = 0.008f;
    s_telem.speed_pid.ki = 0.015f;
    s_telem.speed_pid.kd = 0.0005f;

    /* Core algorithms */
    diff_drive_init(&s_drive, R150_WHEEL_DIAMETER_M, R150_WHEELBASE_M, CONFIG_R150_ENCODER_TICKS_PER_REV);
    pid_init(&s_pid_l, s_telem.speed_pid.kp, s_telem.speed_pid.ki, s_telem.speed_pid.kd, -1.0f, 1.0f);
    pid_init(&s_pid_r, s_telem.speed_pid.kp, s_telem.speed_pid.ki, s_telem.speed_pid.kd, -1.0f, 1.0f);
    pid_set_feedforward(&s_pid_l, 0.0055f); /* ~180 RPM @ full duty N20 6V */
    pid_set_feedforward(&s_pid_r, 0.0055f);
    remote_state_init(&s_remote, CONFIG_R150_WATCHDOG_TIMEOUT_MS,
                      (float)CONFIG_R150_MAX_LINEAR_SPEED_MM_S / 1000.0f,
                      (float)CONFIG_R150_MAX_ANGULAR_SPEED_MDEG_S / 1000.0f);
    sonar_filter_init(&s_sonar_filter);
    avoid_fsm_init(&s_avoid_fsm, 0.25f);
    line_follower_init(&s_line_follower, 0.22f);

    /* Hardware initialization */
    const expansion_bus_cfg_t exp_cfg = {
        .pin_i2c_sda = PIN_I2C_SDA,
        .pin_i2c_scl = PIN_I2C_SCL,
        .pin_spi_sck = PIN_SPI_SCK,
        .pin_spi_miso = PIN_SPI_MISO,
        .pin_spi_mosi = PIN_SPI_MOSI,
        .pin_spi_cs = PIN_SPI_CS,
        .pin_uart_tx = PIN_UART_EXP_TX,
        .pin_uart_rx = PIN_UART_EXP_RX,
        .uart_baud = UART_EXP_BAUD,
        .pin_status_led = PIN_STATUS_LED,
        .pin_buzzer = PIN_BUZZER_DRV,
    };
    expansion_bus_init(&exp_cfg);
    s_telem.i2c_count = expansion_i2c_scan(s_telem.i2c_addrs, 8);

    ir_line_hw_init(expansion_get_i2c_bus(), PCF8574_I2C_ADDR,
#ifdef CONFIG_R150_IR_LINE_ACTIVE_LOW
                    true
#else
                    false
#endif
    );

    const motor_driver_cfg_t mot_cfg = {
#ifdef CONFIG_R150_MOTOR_DRIVER_L298N
        .type = MOTOR_DRIVER_L298N,
        .pin_nsleep = PIN_L298N_ENA,
        .pin_l298n_enb = PIN_L298N_ENB,
#else
        .type = MOTOR_DRIVER_DRV8833,
        .pin_nsleep = PIN_MOTOR_NSLEEP,
        .pin_l298n_enb = -1,
#endif
        .pin_l_in1 = PIN_MOTOR_L_IN1,
        .pin_l_in2 = PIN_MOTOR_L_IN2,
        .pin_r_in1 = PIN_MOTOR_R_IN1,
        .pin_r_in2 = PIN_MOTOR_R_IN2,
        .pin_nfault = PIN_MOTOR_NFAULT,
        .pwm_freq_hz = MOTOR_PWM_FREQ_HZ,
        .max_duty = MOTOR_PWM_MAX_DUTY,
        .invert_left = false,
        .invert_right = true, /* Mirrored right N20 mounting on R150 */
    };
    motor_driver_init(&mot_cfg);

    const encoder_cfg_t enc_cfg = {
        .pin_l_a = PIN_ENC_L_A,
        .pin_l_b = PIN_ENC_L_B,
        .pin_r_a = PIN_ENC_R_A,
        .pin_r_b = PIN_ENC_R_B,
        .invert_left = false,
        .invert_right = true,
        .glitch_filter_ns = 1000,
    };
    encoder_init(&enc_cfg);
    ultrasonic_hw_init(PIN_SONAR_TRIG, PIN_SONAR_ECHO);

    /* Comms: WiFi SoftAP + HTTP/WS Web Control Panel + BLE GATT */
    wifi_init_softap();
    web_panel_start(handle_remote_cmd, format_telemetry_json);
    ble_remote_init(CONFIG_R150_BLE_DEVICE_NAME, on_ble_rx);

    /* Real-time tasks pinned cleanly across dual cores */
    xTaskCreatePinnedToCore(control_task, "r150_ctrl", 4096, NULL, 6, NULL, 1);
    xTaskCreatePinnedToCore(sonar_task, "r150_sonar", 2048, NULL, 4, NULL, 1);
    xTaskCreatePinnedToCore(telemetry_task, "r150_telem", 4096, NULL, 3, NULL, 0);

    ESP_LOGI(TAG, "R150 Modular Robot Firmware booted cleanly.");
}
