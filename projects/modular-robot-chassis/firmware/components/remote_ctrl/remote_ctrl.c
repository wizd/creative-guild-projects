#include "remote_ctrl.h"
#include <ctype.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

static inline float clampf(float v, float lo, float hi) {
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
}

static float shape_axis(float raw, float deadzone, float expo) {
    raw = clampf(raw, -1.0f, 1.0f);
    const float mag = fabsf(raw);
    if (mag <= deadzone) return 0.0f;
    const float rescaled = (mag - deadzone) / (1.0f - deadzone);
    const float curved = (1.0f - expo) * rescaled + expo * rescaled * rescaled * rescaled;
    return (raw >= 0.0f) ? curved : -curved;
}

static bool json_find_float(const char *json, const char *key, float *out) {
    char pattern[32];
    size_t klen = strlen(key);
    if (klen + 3 >= sizeof(pattern)) return false;
    pattern[0] = '"';
    memcpy(pattern + 1, key, klen);
    pattern[klen + 1] = '"';
    pattern[klen + 2] = '\0';

    const char *p = strstr(json, pattern);
    if (!p) return false;
    p += klen + 2;
    while (*p && (*p == ' ' || *p == '\t' || *p == ':')) p++;
    if (!*p) return false;
    char *endptr = NULL;
    float val = strtof(p, &endptr);
    if (endptr == p) return false;
    *out = val;
    return true;
}

static bool json_find_string(const char *json, const char *key, char *out, size_t out_sz) {
    char pattern[32];
    size_t klen = strlen(key);
    if (klen + 3 >= sizeof(pattern) || out_sz < 2) return false;
    pattern[0] = '"';
    memcpy(pattern + 1, key, klen);
    pattern[klen + 1] = '"';
    pattern[klen + 2] = '\0';

    const char *p = strstr(json, pattern);
    if (!p) return false;
    p += klen + 2;
    while (*p && (*p == ' ' || *p == '\t' || *p == ':')) p++;
    if (*p != '"') return false;
    p++;
    size_t i = 0;
    while (*p && *p != '"' && i + 1 < out_sz) {
        out[i++] = *p++;
    }
    out[i] = '\0';
    return i > 0;
}

static int parse_mode_name(const char *s) {
    if (!s) return -1;
    if (isdigit((unsigned char)s[0])) {
        int m = atoi(s);
        return (m >= 0 && m <= 3) ? m : -1;
    }
    if (strcmp(s, "IDLE") == 0)           return 0;
    if (strcmp(s, "MANUAL") == 0)         return 1;
    if (strcmp(s, "OBSTACLE_AVOID") == 0) return 2;
    if (strcmp(s, "LINE_FOLLOW") == 0)    return 3;
    return -1;
}

void remote_state_init(remote_state_t *st, uint32_t timeout_ms, float max_linear_mps, float max_omega_radps) {
    if (!st) return;
    st->deadzone = 0.06f;
    st->expo = 0.35f;
    st->timeout_ms = (timeout_ms > 50) ? timeout_ms : 500;
    st->max_linear_mps = max_linear_mps;
    st->max_omega_radps = max_omega_radps;
    st->last_x = 0.0f;
    st->last_y = 0.0f;
    st->speed_scale = 0.75f;
    st->last_rx_ms = 0;
    st->active = false;
}

bool remote_parse_packet(const char *buf, size_t len, remote_cmd_t *out_cmd) {
    if (!buf || len == 0 || !out_cmd) return false;
    memset(out_cmd, 0, sizeof(*out_cmd));
    out_cmd->speed_limit = -1.0f;

    char tmp[256];
    size_t n = (len < sizeof(tmp) - 1) ? len : (sizeof(tmp) - 1);
    memcpy(tmp, buf, n);
    tmp[n] = '\0';

    /* Trim leading whitespace */
    char *s = tmp;
    while (*s && isspace((unsigned char)*s)) s++;
    if (!*s) return false;

    /* Compact ASCII BLE protocol */
    if (strncmp(s, "STOP", 4) == 0) {
        out_cmd->type = REMOTE_CMD_ESTOP;
        return true;
    }
    if (strncmp(s, "RST", 3) == 0) {
        out_cmd->type = REMOTE_CMD_ODOM_RESET;
        return true;
    }
    if (s[0] == 'J' && s[1] == ':') {
        char *p1 = s + 2;
        char *end1 = NULL;
        float x = strtof(p1, &end1);
        if (end1 == p1 || *end1 != ',') return false;
        char *end2 = NULL;
        float y = strtof(end1 + 1, &end2);
        if (end2 == end1 + 1) return false;
        out_cmd->type = REMOTE_CMD_JOYSTICK;
        out_cmd->joy_x = clampf(x, -1.0f, 1.0f);
        out_cmd->joy_y = clampf(y, -1.0f, 1.0f);
        if (*end2 == ',') {
            float spd = strtof(end2 + 1, NULL);
            out_cmd->speed_limit = clampf(spd, 0.1f, 1.0f);
        }
        return true;
    }
    if (s[0] == 'M' && s[1] == ':') {
        int m = parse_mode_name(s + 2);
        if (m < 0) return false;
        out_cmd->type = REMOTE_CMD_SET_MODE;
        out_cmd->mode = m;
        return true;
    }

    /* JSON protocol (shared by WebSocket & BLE) */
    if (s[0] == '{') {
        char type_str[32] = {0};
        if (!json_find_string(s, "type", type_str, sizeof(type_str))) {
            /* Fallback: accept REST payloads without "type" */
            char mode_str[32] = {0};
            if (json_find_string(s, "mode", mode_str, sizeof(mode_str))) {
                int m = parse_mode_name(mode_str);
                if (m >= 0) {
                    out_cmd->type = REMOTE_CMD_SET_MODE;
                    out_cmd->mode = m;
                    return true;
                }
            }
            float kp, ki, kd;
            if (json_find_float(s, "kp", &kp) && json_find_float(s, "ki", &ki) && json_find_float(s, "kd", &kd)) {
                out_cmd->type = REMOTE_CMD_SET_PID;
                out_cmd->kp = kp;
                out_cmd->ki = ki;
                out_cmd->kd = kd;
                return true;
            }
            return false;
        }

        if (strcmp(type_str, "joy") == 0) {
            float x = 0.0f, y = 0.0f, spd = -1.0f;
            if (!json_find_float(s, "x", &x) || !json_find_float(s, "y", &y)) return false;
            out_cmd->type = REMOTE_CMD_JOYSTICK;
            out_cmd->joy_x = clampf(x, -1.0f, 1.0f);
            out_cmd->joy_y = clampf(y, -1.0f, 1.0f);
            if (json_find_float(s, "speed", &spd)) {
                out_cmd->speed_limit = clampf(spd, 0.1f, 1.0f);
            }
            return true;
        }
        if (strcmp(type_str, "mode") == 0) {
            char mode_str[32] = {0};
            if (json_find_string(s, "mode", mode_str, sizeof(mode_str))) {
                int m = parse_mode_name(mode_str);
                if (m >= 0) {
                    out_cmd->type = REMOTE_CMD_SET_MODE;
                    out_cmd->mode = m;
                    return true;
                }
            }
            float m_num = -1.0f;
            if (json_find_float(s, "mode", &m_num) && m_num >= 0.0f && m_num <= 3.0f) {
                out_cmd->type = REMOTE_CMD_SET_MODE;
                out_cmd->mode = (int)m_num;
                return true;
            }
            return false;
        }
        if (strcmp(type_str, "pid") == 0) {
            float kp, ki, kd;
            if (!json_find_float(s, "kp", &kp) || !json_find_float(s, "ki", &ki) || !json_find_float(s, "kd", &kd)) {
                return false;
            }
            out_cmd->type = REMOTE_CMD_SET_PID;
            out_cmd->kp = clampf(kp, 0.0f, 50.0f);
            out_cmd->ki = clampf(ki, 0.0f, 50.0f);
            out_cmd->kd = clampf(kd, 0.0f, 10.0f);
            return true;
        }
        if (strcmp(type_str, "estop") == 0) {
            out_cmd->type = REMOTE_CMD_ESTOP;
            return true;
        }
        if (strcmp(type_str, "odom_reset") == 0) {
            out_cmd->type = REMOTE_CMD_ODOM_RESET;
            return true;
        }
    }

    return false;
}

void remote_apply_joystick(remote_state_t *st, float x, float y, float speed_limit, uint32_t now_ms) {
    if (!st) return;
    st->last_x = clampf(x, -1.0f, 1.0f);
    st->last_y = clampf(y, -1.0f, 1.0f);
    if (speed_limit > 0.05f) {
        st->speed_scale = clampf(speed_limit, 0.1f, 1.0f);
    }
    st->last_rx_ms = now_ms;
    st->active = true;
}

bool remote_get_twist(remote_state_t *st, uint32_t now_ms, float *out_v_mps, float *out_omega_radps) {
    if (!st || !out_v_mps || !out_omega_radps) return false;

    if (!st->active || (uint32_t)(now_ms - st->last_rx_ms) > st->timeout_ms) {
        st->active = false;
        st->last_x = 0.0f;
        st->last_y = 0.0f;
        *out_v_mps = 0.0f;
        *out_omega_radps = 0.0f;
        return false;
    }

    const float sx = shape_axis(st->last_x, st->deadzone, st->expo);
    const float sy = shape_axis(st->last_y, st->deadzone, st->expo);

    /* +Y = forward, +X = turn right (negative CCW omega) */
    *out_v_mps = sy * st->max_linear_mps * st->speed_scale;
    *out_omega_radps = -sx * st->max_omega_radps * st->speed_scale;
    return true;
}
