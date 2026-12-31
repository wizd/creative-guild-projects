#include "web_server.h"
#include "web_dashboard_html.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static bool extract_json_str(const char *json, const char *key, char *out, size_t out_cap)
{
    if (json == NULL || key == NULL || out == NULL || out_cap == 0U) {
        return false;
    }
    char pat[48];
    snprintf(pat, sizeof(pat), "\"%s\"", key);
    const char *p = strstr(json, pat);
    if (p == NULL) {
        return false;
    }
    p += strlen(pat);
    while (*p != '\0' && (*p == ' ' || *p == '\t' || *p == ':')) {
        ++p;
    }
    if (*p != '"') {
        return false;
    }
    ++p;
    size_t i = 0;
    while (*p != '\0' && *p != '"' && i + 1U < out_cap) {
        if (*p == '\\' && p[1] != '\0') {
            ++p;
        }
        out[i++] = *p++;
    }
    out[i] = '\0';
    return true;
}

static bool extract_json_float(const char *json, const char *key, float *out)
{
    char pat[48];
    snprintf(pat, sizeof(pat), "\"%s\"", key);
    const char *p = strstr(json, pat);
    if (p == NULL) {
        return false;
    }
    p += strlen(pat);
    while (*p != '\0' && (*p == ' ' || *p == '\t' || *p == ':')) {
        ++p;
    }
    char *endp = NULL;
    float v = strtof(p, &endp);
    if (endp == p) {
        return false;
    }
    *out = v;
    return true;
}

static bool extract_json_int(const char *json, const char *key, int *out)
{
    char pat[48];
    snprintf(pat, sizeof(pat), "\"%s\"", key);
    const char *p = strstr(json, pat);
    if (p == NULL) {
        return false;
    }
    p += strlen(pat);
    while (*p != '\0' && (*p == ' ' || *p == '\t' || *p == ':')) {
        ++p;
    }
    char *endp = NULL;
    long v = strtol(p, &endp, 10);
    if (endp == p) {
        return false;
    }
    *out = (int)v;
    return true;
}

aqua_http_resp_t aqua_api_handle(aqua_api_ctx_t *ctx,
                                 const char *method,
                                 const char *path,
                                 const char *req_body,
                                 uint64_t now_ms,
                                 uint64_t epoch_s,
                                 uint64_t uptime_s,
                                 char *resp_buf,
                                 size_t resp_cap)
{
    aqua_http_resp_t r = { 500, "application/json", 0 };
    if (ctx == NULL || ctx->engine == NULL || method == NULL || path == NULL || resp_buf == NULL) {
        return r;
    }

    aqua_engine_t *eng = ctx->engine;
    bool is_get = (strcmp(method, "GET") == 0);
    bool is_post = (strcmp(method, "POST") == 0);

    /* Strip query string if present */
    char clean_path[128];
    size_t plen = 0;
    while (path[plen] != '\0' && path[plen] != '?' && plen + 1U < sizeof(clean_path)) {
        clean_path[plen] = path[plen];
        plen++;
    }
    clean_path[plen] = '\0';

    if (is_get && (strcmp(clean_path, "/") == 0 || strcmp(clean_path, "/index.html") == 0)) {
        size_t html_len = strlen(AQUA_WEB_DASHBOARD_HTML);
        size_t copy_len = (html_len < resp_cap) ? html_len : (resp_cap - 1U);
        memcpy(resp_buf, AQUA_WEB_DASHBOARD_HTML, copy_len);
        resp_buf[copy_len] = '\0';
        r.status_code = 200;
        r.content_type = "text/html; charset=utf-8";
        r.body_len = copy_len;
        return r;
    }

    if (is_get && strcmp(clean_path, "/favicon.ico") == 0) {
        r.status_code = 200;
        r.content_type = "image/svg+xml";
        r.body_len = (size_t)snprintf(resp_buf, resp_cap,
                                      "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><circle cx='16' cy='16' r='14' fill='#2a78d6'/></svg>");
        return r;
    }

    if (is_get && strcmp(clean_path, "/health") == 0) {
        r.status_code = 200;
        r.body_len = (size_t)snprintf(resp_buf, resp_cap,
                                      "{\"ok\":true,\"fw\":\"1.0.0\",\"uptime_s\":%llu}",
                                      (unsigned long long)uptime_s);
        return r;
    }

    if (is_get && strcmp(clean_path, "/api/status") == 0) {
        r.status_code = 200;
        r.body_len = aqua_engine_status_json(eng, epoch_s, uptime_s, resp_buf, resp_cap);
        return r;
    }

    if (is_get && strcmp(clean_path, "/api/history") == 0) {
        r.status_code = 200;
        r.body_len = aqua_engine_history_json(eng, resp_buf, resp_cap);
        return r;
    }

    if (strcmp(clean_path, "/api/config") == 0) {
        if (is_get) {
            r.status_code = 200;
            r.body_len = aqua_engine_config_json(eng, resp_buf, resp_cap);
            return r;
        }
        if (is_post) {
            if (req_body != NULL && aqua_engine_apply_config_json(eng, req_body)) {
                if (ctx->on_config_saved != NULL) {
                    ctx->on_config_saved(&eng->cfg);
                }
                r.status_code = 200;
                r.body_len = aqua_engine_config_json(eng, resp_buf, resp_cap);
            } else {
                r.status_code = 400;
                r.body_len = (size_t)snprintf(resp_buf, resp_cap,
                                              "{\"ok\":false,\"error\":\"No valid config fields\"}");
            }
            return r;
        }
    }

    if (is_post && strcmp(clean_path, "/api/feed") == 0) {
        int portions = 1;
        if (req_body != NULL) {
            (void)extract_json_int(req_body, "portions", &portions);
        }
        if (portions < 1) {
            portions = 1;
        }
        if (portions > 3) {
            portions = 3;
        }
        aqua_engine_manual_feed(eng, (uint8_t)portions, now_ms, epoch_s);
        r.status_code = 200;
        r.body_len = (size_t)snprintf(resp_buf, resp_cap,
                                      "{\"ok\":true,\"portions\":%d,\"feeds_today\":%lu}",
                                      portions, (unsigned long)eng->feeder.feeds_today);
        return r;
    }

    if (is_post && strcmp(clean_path, "/api/calibrate/ph") == 0) {
        char point[16] = {0};
        float buf_ph = 6.86f;
        if (req_body == NULL || !extract_json_str(req_body, "point", point, sizeof(point))) {
            r.status_code = 400;
            r.body_len = (size_t)snprintf(resp_buf, resp_cap,
                                          "{\"ok\":false,\"error\":\"Missing point (mid|low|high|reset)\"}");
            return r;
        }
        aqua_err_t err = AQUA_OK;
        if (strcmp(point, "reset") == 0) {
            eng->cfg.ph_cal = ph_sensor_default_cal();
            eng->ph_sensor.cal = eng->cfg.ph_cal;
        } else if (strcmp(point, "mid") == 0) {
            (void)extract_json_float(req_body, "buffer_ph", &buf_ph);
            err = ph_sensor_calibrate_neutral(&eng->ph_sensor, buf_ph, eng->ph_sensor.last_mv);
            if (err == AQUA_OK) {
                eng->cfg.ph_cal = eng->ph_sensor.cal;
            }
        } else if (strcmp(point, "low") == 0 || strcmp(point, "high") == 0) {
            buf_ph = (strcmp(point, "low") == 0) ? 4.01f : 9.18f;
            (void)extract_json_float(req_body, "buffer_ph", &buf_ph);
            float t = eng->temp_valid ? eng->water_temp_c : 25.0f;
            err = ph_sensor_calibrate_slope(&eng->ph_sensor, buf_ph, eng->ph_sensor.last_mv, t);
            if (err == AQUA_OK) {
                eng->cfg.ph_cal = eng->ph_sensor.cal;
            }
        } else {
            err = AQUA_ERR_INVALID_ARG;
        }

        if (err == AQUA_OK) {
            if (ctx->on_config_saved != NULL) {
                ctx->on_config_saved(&eng->cfg);
            }
            r.status_code = 200;
            r.body_len = (size_t)snprintf(
                resp_buf, resp_cap,
                "{\"ok\":true,\"neutral_ph\":%.2f,\"neutral_mv\":%.1f,\"slope_mv\":%.2f}",
                (double)eng->cfg.ph_cal.neutral_ph,
                (double)eng->cfg.ph_cal.neutral_mv,
                (double)eng->cfg.ph_cal.slope_mv_per_ph_25c);
        } else {
            r.status_code = 400;
            r.body_len = (size_t)snprintf(resp_buf, resp_cap,
                                          "{\"ok\":false,\"error\":\"Calibration out of valid range\"}");
        }
        return r;
    }

    if (is_get && strcmp(clean_path, "/api/alarms") == 0) {
        r.status_code = 200;
        r.body_len = aqua_engine_alarms_json(eng, resp_buf, resp_cap);
        return r;
    }

    if (is_post && strcmp(clean_path, "/api/alarms/ack") == 0) {
        aqua_alarm_acknowledge(&eng->alarms);
        r.status_code = 200;
        r.body_len = (size_t)snprintf(resp_buf, resp_cap,
                                      "{\"ok\":true,\"active_mask\":%lu,\"acknowledged_mask\":%lu}",
                                      (unsigned long)eng->alarms.active_mask,
                                      (unsigned long)eng->alarms.acknowledged_mask);
        return r;
    }

    if (strcmp(clean_path, "/api/wifi") == 0) {
        if (is_get) {
            r.status_code = 200;
            r.body_len = (size_t)snprintf(
                resp_buf, resp_cap,
                "{\"connected\":%s,\"ap_mode\":%s,\"ssid\":\"%s\",\"ip\":\"%s\",\"rssi_dbm\":%d,\"ntp_synced\":%s}",
                eng->net.wifi_connected ? "true" : "false",
                eng->net.ap_mode ? "true" : "false",
                eng->net.ssid, eng->net.ip_addr,
                (int)eng->net.rssi_dbm,
                eng->net.ntp_synced ? "true" : "false");
            return r;
        }
        if (is_post) {
            char ssid[33] = {0};
            char pass[65] = {0};
            if (req_body == NULL || !extract_json_str(req_body, "ssid", ssid, sizeof(ssid)) || ssid[0] == '\0') {
                r.status_code = 400;
                r.body_len = (size_t)snprintf(resp_buf, resp_cap, "{\"ok\":false,\"error\":\"Missing ssid\"}");
                return r;
            }
            (void)extract_json_str(req_body, "password", pass, sizeof(pass));
            aqua_err_t err = AQUA_OK;
            if (ctx->on_wifi_save != NULL) {
                err = ctx->on_wifi_save(ssid, pass);
            } else {
                snprintf(eng->net.ssid, sizeof(eng->net.ssid), "%s", ssid);
                eng->net.wifi_connected = true;
                eng->net.ap_mode = false;
            }
            if (err == AQUA_OK) {
                r.status_code = 200;
                r.body_len = (size_t)snprintf(resp_buf, resp_cap,
                                              "{\"ok\":true,\"ssid\":\"%s\"}", ssid);
            } else {
                r.status_code = 400;
                r.body_len = (size_t)snprintf(resp_buf, resp_cap,
                                              "{\"ok\":false,\"error\":\"Failed to save WiFi credentials\"}");
            }
            return r;
        }
    }

    r.status_code = 404;
    r.body_len = (size_t)snprintf(resp_buf, resp_cap, "{\"ok\":false,\"error\":\"Not found\"}");
    return r;
}
