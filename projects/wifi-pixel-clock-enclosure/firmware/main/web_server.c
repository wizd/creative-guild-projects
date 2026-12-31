#include "web_server.h"

#include "app_state.h"
#include "config_codec.h"
#include "custom_pattern.h"
#include "esp_http_server.h"
#include "esp_log.h"
#include "esp_system.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "ntp_service.h"
#include "ota_service.h"
#include "wifi_manager.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *TAG = "web_srv";
static httpd_handle_t s_server = NULL;

/* Embedded offline Web UI assets (via EMBED_TXTFILES in main/CMakeLists.txt) */
extern const uint8_t index_html_start[] asm("_binary_index_html_start");
extern const uint8_t index_html_end[]   asm("_binary_index_html_end");
extern const uint8_t portal_html_start[] asm("_binary_portal_html_start");
extern const uint8_t portal_html_end[]   asm("_binary_portal_html_end");

static esp_err_t read_req_body(httpd_req_t *req, char *buf, size_t cap, size_t *out_len)
{
    if (req->content_len == 0 || req->content_len >= cap) {
        return ESP_ERR_INVALID_SIZE;
    }
    size_t got = 0u;
    while (got < req->content_len) {
        int r = httpd_req_recv(req, buf + got, req->content_len - got);
        if (r == HTTPD_SOCK_ERR_TIMEOUT) {
            continue;
        }
        if (r <= 0) {
            return ESP_FAIL;
        }
        got += (size_t)r;
    }
    buf[got] = '\0';
    if (out_len) {
        *out_len = got;
    }
    return ESP_OK;
}

static esp_err_t send_embedded_html(httpd_req_t *req, const uint8_t *start, const uint8_t *end)
{
    httpd_resp_set_type(req, "text/html; charset=utf-8");
    httpd_resp_set_hdr(req, "Cache-Control", "no-store");
    size_t len = (end > start) ? (size_t)(end - start) : 0u;
    if (len > 0u && start[len - 1u] == '\0') {
        len--;
    }
    return httpd_resp_send(req, (const char *)start, (ssize_t)len);
}

static esp_err_t handle_root(httpd_req_t *req)
{
    runtime_status_t st;
    app_state_get_status(&st);
    if (st.wifi_ap_mode) {
        return send_embedded_html(req, portal_html_start, portal_html_end);
    }
    return send_embedded_html(req, index_html_start, index_html_end);
}

static esp_err_t handle_portal(httpd_req_t *req)
{
    return send_embedded_html(req, portal_html_start, portal_html_end);
}

static esp_err_t handle_control_ui(httpd_req_t *req)
{
    return send_embedded_html(req, index_html_start, index_html_end);
}

static esp_err_t handle_captive_redirect(httpd_req_t *req)
{
    httpd_resp_set_status(req, "302 Found");
    httpd_resp_set_hdr(req, "Location", "http://192.168.4.1/portal");
    return httpd_resp_send(req, NULL, 0);
}

static esp_err_t handle_get_status(httpd_req_t *req)
{
    runtime_status_t st;
    clock_config_t cfg;
    clock_time_t now;
    app_state_get_status(&st);
    app_state_get_config(&cfg);
    ntp_service_get_time(&now);

    char slot[16];
    char ver[32];
    ota_service_get_info(slot, sizeof(slot), ver, sizeof(ver));

    char json[640];
    int n = snprintf(
        json, sizeof(json),
        "{"
        "\"firmware_version\":\"%s\","
        "\"ota_slot\":\"%s\","
        "\"wifi_ap_mode\":%s,"
        "\"wifi_connected\":%s,"
        "\"wifi_rssi\":%d,"
        "\"ip_addr\":\"%s\","
        "\"ap_ssid\":\"%s\","
        "\"ntp_synced\":%s,"
        "\"time_str\":\"%02u:%02u:%02u\","
        "\"estimated_ma\":%u,"
        "\"raw_ma\":%u,"
        "\"max_current_ma\":%u,"
        "\"power_capped\":%s,"
        "\"ota_in_progress\":%s,"
        "\"ota_progress_pct\":%u"
        "}",
        ver, slot,
        st.wifi_ap_mode ? "true" : "false",
        st.wifi_connected ? "true" : "false",
        (int)st.wifi_rssi,
        st.ip_addr,
        st.ap_ssid,
        (st.ntp_synced || now.time_valid) ? "true" : "false",
        (unsigned)now.hour, (unsigned)now.minute, (unsigned)now.second,
        (unsigned)st.estimated_ma,
        (unsigned)st.raw_ma,
        (unsigned)cfg.max_current_ma,
        st.power_capped ? "true" : "false",
        st.ota_in_progress ? "true" : "false",
        (unsigned)st.ota_progress_pct
    );

    httpd_resp_set_type(req, "application/json");
    return httpd_resp_send(req, json, n);
}

static esp_err_t handle_get_config(httpd_req_t *req)
{
    clock_config_t cfg;
    app_state_get_config(&cfg);
    char json[1024];
    size_t n = config_codec_to_json(&cfg, json, sizeof(json));
    if (n == 0u) {
        return httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "Serialize failed");
    }
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_send(req, json, (ssize_t)n);
}

static esp_err_t handle_post_config(httpd_req_t *req)
{
    char body[1024];
    size_t len = 0u;
    if (read_req_body(req, body, sizeof(body), &len) != ESP_OK) {
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid config payload");
    }

    clock_config_t cfg;
    app_state_get_config(&cfg);
    if (!config_codec_apply_json_patch(&cfg, body, len)) {
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Malformed JSON");
    }

    (void)app_state_set_config(&cfg, true);
    ntp_service_apply_config(&cfg);

    char out[1024];
    size_t n = config_codec_to_json(&cfg, out, sizeof(out));
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_send(req, out, (ssize_t)n);
}

static esp_err_t handle_get_pattern(httpd_req_t *req)
{
    clock_frame_t pat;
    app_state_get_pattern(&pat);

    char *resp = malloc(2048);
    if (!resp) {
        return httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "OOM");
    }
    char hex[CLOCK_HEX_FRAME_LEN + 1u];
    custom_pattern_encode_hex(&pat, hex, sizeof(hex));

    int n = snprintf(
        resp, 2048,
        "{\"hex\":\"%s\",\"presets\":[\"guild16\",\"smiley\",\"invader\",\"rocket\",\"heart\",\"coffee\"]}",
        hex
    );
    httpd_resp_set_type(req, "application/json");
    esp_err_t err = httpd_resp_send(req, resp, n);
    free(resp);
    return err;
}

static esp_err_t handle_post_pattern(httpd_req_t *req)
{
    char *body = malloc(2048);
    if (!body) {
        return httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "OOM");
    }
    size_t len = 0u;
    if (read_req_body(req, body, 2048, &len) != ESP_OK) {
        free(body);
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid pattern payload");
    }

    char preset_name[32];
    char color_str[16];
    int32_t px = 0, py = 0;

    if (config_codec_json_get_string(body, len, "preset", preset_name, sizeof(preset_name))) {
        pattern_preset_t preset = PATTERN_PRESET_GUILD16;
        if (!custom_pattern_preset_from_name(preset_name, &preset)) {
            free(body);
            return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Unknown preset");
        }
        clock_frame_t pat;
        custom_pattern_load_preset(&pat, preset);
        (void)app_state_set_pattern(&pat, true);
    } else if (config_codec_json_get_int(body, len, "x", &px) &&
               config_codec_json_get_int(body, len, "y", &py) &&
               config_codec_json_get_string(body, len, "color", color_str, sizeof(color_str))) {
        clock_rgb_t col;
        if (px < 0 || px >= 16 || py < 0 || py >= 16 || !clock_parse_hex_color(color_str, &col)) {
            free(body);
            return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid pixel coordinates/color");
        }
        (void)app_state_set_pattern_pixel((uint8_t)px, (uint8_t)py, col, true);
    } else {
        char *hex = malloc(CLOCK_HEX_FRAME_LEN + 16u);
        if (!hex) {
            free(body);
            return httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "OOM");
        }
        bool ok = config_codec_json_get_string(body, len, "hex", hex, CLOCK_HEX_FRAME_LEN + 16u);
        clock_frame_t pat;
        if (!ok || !custom_pattern_decode_hex(hex, strlen(hex), &pat)) {
            free(hex);
            free(body);
            return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid 1536-char hex pattern");
        }
        free(hex);
        (void)app_state_set_pattern(&pat, true);
    }

    free(body);
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_sendstr(req, "{\"ok\":true}");
}

static esp_err_t handle_get_preview(httpd_req_t *req)
{
    clock_frame_t frame;
    uint32_t raw_ma = 0, est_ma = 0;
    bool capped = false;
    app_state_get_preview(&frame, &raw_ma, &est_ma, &capped);

    char *resp = malloc(2048);
    if (!resp) {
        return httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "OOM");
    }
    char hex[CLOCK_HEX_FRAME_LEN + 1u];
    custom_pattern_encode_hex(&frame, hex, sizeof(hex));

    int n = snprintf(
        resp, 2048,
        "{\"hex\":\"%s\",\"raw_ma\":%u,\"estimated_ma\":%u,\"capped\":%s}",
        hex, (unsigned)raw_ma, (unsigned)est_ma, capped ? "true" : "false"
    );
    httpd_resp_set_type(req, "application/json");
    esp_err_t err = httpd_resp_send(req, resp, n);
    free(resp);
    return err;
}

static esp_err_t handle_wifi_scan(httpd_req_t *req)
{
    wifi_scan_item_t items[16];
    size_t count = 0u;
    esp_err_t err = wifi_manager_scan(items, 16u, &count);
    if (err != ESP_OK) {
        return httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "WiFi scan failed");
    }

    char *resp = malloc(2048);
    if (!resp) {
        return httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "OOM");
    }
    size_t pos = (size_t)snprintf(resp, 2048, "{\"networks\":[");
    for (size_t i = 0; i < count && pos + 96u < 2048u; ++i) {
        if (i > 0u) {
            resp[pos++] = ',';
        }
        pos += (size_t)snprintf(
            resp + pos, 2048u - pos,
            "{\"ssid\":\"%s\",\"rssi\":%d,\"open\":%s}",
            items[i].ssid, (int)items[i].rssi, items[i].authmode == 0u ? "true" : "false"
        );
    }
    pos += (size_t)snprintf(resp + pos, 2048u - pos, "]}");

    httpd_resp_set_type(req, "application/json");
    esp_err_t res = httpd_resp_send(req, resp, (ssize_t)pos);
    free(resp);
    return res;
}

static esp_err_t handle_wifi_connect(httpd_req_t *req)
{
    char body[256];
    size_t len = 0u;
    if (read_req_body(req, body, sizeof(body), &len) != ESP_OK) {
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid WiFi payload");
    }
    char ssid[WIFI_SSID_MAX_LEN] = {0};
    char pass[WIFI_PASS_MAX_LEN] = {0};
    if (!config_codec_json_get_string(body, len, "ssid", ssid, sizeof(ssid)) || ssid[0] == '\0') {
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "SSID required");
    }
    (void)config_codec_json_get_string(body, len, "password", pass, sizeof(pass));

    if (wifi_manager_provision_and_reboot(ssid, pass) != ESP_OK) {
        return httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "Failed saving credentials");
    }
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_sendstr(req, "{\"ok\":true,\"rebooting\":true}");
}

static esp_err_t handle_wifi_reset(httpd_req_t *req)
{
    (void)wifi_manager_factory_reset_and_reboot();
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_sendstr(req, "{\"ok\":true,\"rebooting\":true}");
}

static esp_err_t handle_ntp_sync(httpd_req_t *req)
{
    ntp_service_force_sync();
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_sendstr(req, "{\"ok\":true}");
}

static esp_err_t handle_ota_url(httpd_req_t *req)
{
    char body[384];
    size_t len = 0u;
    if (read_req_body(req, body, sizeof(body), &len) != ESP_OK) {
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid OTA URL payload");
    }
    char url[256] = {0};
    if (!config_codec_json_get_string(body, len, "url", url, sizeof(url))) {
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "URL required");
    }
    if (ota_service_start_url_update(url) != ESP_OK) {
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid HTTP/HTTPS URL");
    }
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_sendstr(req, "{\"ok\":true,\"started\":true}");
}

static void reboot_helper_task(void *arg)
{
    (void)arg;
    vTaskDelay(pdMS_TO_TICKS(500));
    esp_restart();
}

static esp_err_t handle_reboot(httpd_req_t *req)
{
    httpd_resp_set_type(req, "application/json");
    esp_err_t err = httpd_resp_sendstr(req, "{\"ok\":true,\"rebooting\":true}");
    xTaskCreate(reboot_helper_task, "reboot_now", 2048, NULL, 5, NULL);
    return err;
}

esp_err_t web_server_start(void)
{
    if (s_server) {
        return ESP_OK;
    }

    httpd_config_t config = HTTPD_DEFAULT_CONFIG();
    config.max_uri_handlers = 24;
    config.stack_size = 8192;
    config.lru_purge_enable = true;

    esp_err_t err = httpd_start(&s_server, &config);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "httpd_start failed: %s", esp_err_to_name(err));
        return err;
    }

    static const httpd_uri_t routes[] = {
        { .uri = "/",                    .method = HTTP_GET,  .handler = handle_root },
        { .uri = "/portal",              .method = HTTP_GET,  .handler = handle_portal },
        { .uri = "/control",             .method = HTTP_GET,  .handler = handle_control_ui },
        { .uri = "/api/status",          .method = HTTP_GET,  .handler = handle_get_status },
        { .uri = "/api/config",          .method = HTTP_GET,  .handler = handle_get_config },
        { .uri = "/api/config",          .method = HTTP_POST, .handler = handle_post_config },
        { .uri = "/api/pattern",         .method = HTTP_GET,  .handler = handle_get_pattern },
        { .uri = "/api/pattern",         .method = HTTP_POST, .handler = handle_post_pattern },
        { .uri = "/api/preview",         .method = HTTP_GET,  .handler = handle_get_preview },
        { .uri = "/api/wifi/scan",       .method = HTTP_GET,  .handler = handle_wifi_scan },
        { .uri = "/api/wifi/connect",    .method = HTTP_POST, .handler = handle_wifi_connect },
        { .uri = "/api/wifi/reset",      .method = HTTP_POST, .handler = handle_wifi_reset },
        { .uri = "/api/ntp/sync",        .method = HTTP_POST, .handler = handle_ntp_sync },
        { .uri = "/api/ota",             .method = HTTP_POST, .handler = ota_service_handle_upload },
        { .uri = "/api/ota/url",         .method = HTTP_POST, .handler = handle_ota_url },
        { .uri = "/api/reboot",          .method = HTTP_POST, .handler = handle_reboot },
        /* Captive Portal OS probe endpoints */
        { .uri = "/generate_204",        .method = HTTP_GET,  .handler = handle_captive_redirect },
        { .uri = "/hotspot-detect.html", .method = HTTP_GET,  .handler = handle_captive_redirect },
        { .uri = "/connecttest.txt",     .method = HTTP_GET,  .handler = handle_captive_redirect },
        { .uri = "/fwlink",              .method = HTTP_GET,  .handler = handle_captive_redirect },
    };

    for (size_t i = 0; i < sizeof(routes) / sizeof(routes[0]); ++i) {
        (void)httpd_register_uri_handler(s_server, &routes[i]);
    }

    ESP_LOGI(TAG, "HTTP Web Control Panel & Captive Portal started on port 80");
    return ESP_OK;
}

void web_server_stop(void)
{
    if (s_server) {
        httpd_stop(s_server);
        s_server = NULL;
    }
}
