/**
 * @file remote_ctrl.h
 * @brief Unified virtual joystick / command parser, failsafe watchdog,
 *        and NimBLE GATT server for WiFi + BLE mobile remote control.
 */
#ifndef R150_REMOTE_CTRL_H
#define R150_REMOTE_CTRL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    REMOTE_CMD_NONE = 0,
    REMOTE_CMD_JOYSTICK,
    REMOTE_CMD_SET_MODE,
    REMOTE_CMD_SET_PID,
    REMOTE_CMD_ESTOP,
    REMOTE_CMD_ODOM_RESET
} remote_cmd_type_t;

typedef struct {
    remote_cmd_type_t type;
    float joy_x;       /* [-1.0, +1.0] (+right, -left) */
    float joy_y;       /* [-1.0, +1.0] (+forward, -reverse) */
    float speed_limit; /* [0.1, 1.0] */
    int mode;          /* 0=IDLE, 1=MANUAL, 2=OBSTACLE_AVOID, 3=LINE_FOLLOW */
    float kp;
    float ki;
    float kd;
} remote_cmd_t;

typedef struct {
    float deadzone;
    float expo;
    uint32_t timeout_ms;
    float max_linear_mps;
    float max_omega_radps;

    /* Live joystick state */
    float last_x;
    float last_y;
    float speed_scale;
    uint32_t last_rx_ms;
    bool active;
} remote_state_t;

/* Pure-C protocol parser & joystick shaping */
void remote_state_init(remote_state_t *st, uint32_t timeout_ms, float max_linear_mps, float max_omega_radps);

/**
 * @brief Parse either compact ASCII ("J:0.25,-0.50", "M:2", "STOP", "RST")
 *        or JSON ({"type":"joy","x":0.2,"y":0.8,"speed":0.7}) into remote_cmd_t.
 */
bool remote_parse_packet(const char *buf, size_t len, remote_cmd_t *out_cmd);

void remote_apply_joystick(remote_state_t *st, float x, float y, float speed_limit, uint32_t now_ms);

/**
 * @brief Compute shaped (v_linear, omega) from latest joystick state;
 *        returns false (and zeroes output) if watchdog timed out.
 */
bool remote_get_twist(remote_state_t *st, uint32_t now_ms, float *out_v_mps, float *out_omega_radps);

/* BLE GATT Server callback & lifecycle (ESP-IDF NimBLE) */
typedef void (*ble_rx_callback_t)(const char *data, size_t len);
int ble_remote_init(const char *device_name, ble_rx_callback_t on_rx);
int ble_remote_notify_telemetry(const char *json_str, size_t len);
bool ble_remote_is_connected(void);

#ifdef __cplusplus
}
#endif

#endif /* R150_REMOTE_CTRL_H */
