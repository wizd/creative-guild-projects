#include "web_server.h"
#include "audio_dsp.h"
#include "audio_intercom.h"
#include "aw9523_io.h"
#include "board_config.h"
#include "camera_mgr.h"
#include "notify_mgr.h"
#include "sd_storage.h"
#include "wifi_prov.h"

#include "cJSON.h"
#include "esp_http_server.h"
#include "esp_log.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *TAG = "web_server";

/* Embedded web/index.html linked via main/CMakeLists.txt EMBED_TXTFILES */
extern const uint8_t index_html_start[] asm("_binary_index_html_start");
extern const uint8_t index_html_end[]   asm("_binary_index_html_end");

#define STREAM_BOUNDARY "frame"
#define STREAM_CT       "multipart/x-mixed-replace;boundary=" STREAM_BOUNDARY
#define STREAM_PART_HDR "\r\n--" STREAM_BOUNDARY "\r\nContent-Type: image/jpeg\r\nContent-Length: %u\r\n\r\n"

static httpd_handle_t     s_ctrl_httpd   = NULL;
static httpd_handle_t     s_stream_httpd = NULL;
static web_server_hooks_t s_hooks;

static int s_event_ws_fds[4] = { -1, -1, -1, -1 };
static int s_audio_ws_fd     = -1;

static char *read_req_body(httpd_req_t *req, size_t max_bytes)
{
    if (req->content_len == 0 || req->content_len > max_bytes) {
        return NULL;
    }
    char *buf = (char *)malloc(req->content_len + 1U);
    if (!buf) {
        return NULL;
    }
    size_t got = 0;
    while (got < req->content_len) {
        int r = httpd_req_recv(req, buf + got, req->content_len - got);
        if (r <= 0) {
            free(buf);
            return NULL;
        }
        got += (size_t)r;
    }
    buf[got] = '\0';
    return buf;
}

static esp_err_t send_json_obj(httpd_req_t *req, cJSON *root)
{
    char *txt = cJSON_PrintUnformatted(root);
    cJSON_Delete(root);
    if (!txt) {
        return httpd_resp_send_500(req);
    }
    httpd_resp_set_type(req, "application/json");
    esp_err_t err = httpd_resp_sendstr(req, txt);
    free(txt);
    return err;
}

/* GET / — embedded single-page Web Dashboard */
static esp_err_t index_get_handler(httpd_req_t *req)
{
    size_t html_len = (size_t)(index_html_end - index_html_start);
    if (html_len > 0 && index_html_start[html_len - 1] == '\0') {
        html_len--;
    }
    httpd_resp_set_type(req, "text/html; charset=utf-8");
    return httpd_resp_send(req, (const char *)index_html_start, (ssize_t)html_len);
}

/* GET /api/status */
static esp_err_t status_get_handler(httpd_req_t *req)
{
    wifi_prov_status_t w;
    wifi_prov_get_status(&w);
    sd_storage_stats_t sd;
    sd_storage_get_stats(&sd);
    doorbell_runtime_settings_t st;
    memset(&st, 0, sizeof(st));
    if (s_hooks.get_settings) {
        s_hooks.get_settings(&st);
    }

    cJSON *root = cJSON_CreateObject();
    cJSON_AddStringToObject(root, "board",
#if defined(CONFIG_DOORBELL_BOARD_ESP32S3_CAM)
                            "ESP32-S3-CAM"
#else
                            "AI-Thinker ESP32-CAM"
#endif
    );
    cJSON_AddNumberToObject(root, "uptime_s", (double)(esp_timer_get_time() / 1000000LL));
    cJSON_AddNumberToObject(root, "free_heap", (double)esp_get_free_heap_size());
    cJSON_AddBoolToObject(root, "camera_ready", camera_mgr_is_ready());
    cJSON_AddBoolToObject(root, "io_expander_ready", aw9523_io_is_present());
    cJSON_AddBoolToObject(root, "intercom_active", audio_intercom_is_active());
    cJSON_AddStringToObject(root, "led_pattern",
                            s_hooks.get_led_pattern ? ring_pattern_str(s_hooks.get_led_pattern()) : "idle");

    cJSON *wifi = cJSON_AddObjectToObject(root, "wifi");
    const char *wmode = (w.state == WIFI_STATE_CONNECTED) ? "sta" :
                        (w.state == WIFI_STATE_PROVISIONING_AP) ? "ap" : "connecting";
    cJSON_AddStringToObject(wifi, "mode", wmode);
    cJSON_AddStringToObject(wifi, "ssid", w.ssid);
    cJSON_AddStringToObject(wifi, "ap_ssid", w.ap_ssid);
    cJSON_AddStringToObject(wifi, "ip", w.ip_addr);
    cJSON_AddNumberToObject(wifi, "rssi", w.rssi);

    cJSON *sdo = cJSON_AddObjectToObject(root, "sd");
    cJSON_AddBoolToObject(sdo, "mounted", sd.mounted);
    cJSON_AddNumberToObject(sdo, "total_mb", (double)sd.total_mb);
    cJSON_AddNumberToObject(sdo, "free_mb", (double)sd.free_mb);
    cJSON_AddNumberToObject(sdo, "events", (double)sd.event_count);

    cJSON_AddNumberToObject(root, "stream_port", DOORBELL_STREAM_PORT);
    return send_json_obj(req, root);
}

/* POST /api/capture */
static esp_err_t capture_post_handler(httpd_req_t *req)
{
    if (!s_hooks.trigger_capture) {
        return httpd_resp_send_500(req);
    }
    visitor_record_t rec;
    esp_err_t err = s_hooks.trigger_capture(VISITOR_EVT_MANUAL, "Web panel capture", &rec);
    if (err != ESP_OK) {
        httpd_resp_set_status(req, "503 Service Unavailable");
        return httpd_resp_sendstr(req, "{\"error\":\"capture_failed\"}");
    }
    char json[512];
    if (visitor_record_to_json(&rec, json, sizeof(json)) < 0) {
        return httpd_resp_send_500(req);
    }
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_sendstr(req, json);
}

/* GET /api/events */
static esp_err_t events_get_handler(httpd_req_t *req)
{
    visitor_record_t list[32];
    size_t n = sd_storage_list_events(list, 0, 32);

    cJSON *root = cJSON_CreateObject();
    cJSON *arr  = cJSON_AddArrayToObject(root, "events");
    for (size_t i = 0; i < n; ++i) {
        cJSON *it = cJSON_CreateObject();
        cJSON_AddStringToObject(it, "id", list[i].id);
        cJSON_AddStringToObject(it, "type", visitor_event_type_str(list[i].type));
        cJSON_AddNumberToObject(it, "ts", (double)list[i].timestamp_s);
        cJSON_AddNumberToObject(it, "bytes", (double)list[i].image_bytes);
        cJSON_AddStringToObject(it, "file", list[i].filename);
        cJSON_AddBoolToObject(it, "notified", list[i].notified);
        cJSON_AddStringToObject(it, "note", list[i].note);
        cJSON_AddItemToArray(arr, it);
    }
    return send_json_obj(req, root);
}

/* GET /api/events/<id>/photo  and  DELETE /api/events/<id> */
static bool extract_event_id_from_uri(const char *uri, char *id_out, size_t cap, bool *is_photo)
{
    const char *prefix = "/api/events/";
    size_t plen = strlen(prefix);
    if (strncmp(uri, prefix, plen) != 0) {
        return false;
    }
    const char *rest = uri + plen;
    const char *slash = strchr(rest, '/');
    size_t id_len = slash ? (size_t)(slash - rest) : strlen(rest);
    if (id_len == 0 || id_len >= cap) {
        return false;
    }
    memcpy(id_out, rest, id_len);
    id_out[id_len] = '\0';
    if (is_photo) {
        *is_photo = (slash && strcmp(slash, "/photo") == 0);
    }
    return visitor_id_is_safe(id_out);
}

static esp_err_t event_photo_get_handler(httpd_req_t *req)
{
    char id[VISITOR_ID_MAX_LEN];
    bool is_photo = false;
    if (!extract_event_id_from_uri(req->uri, id, sizeof(id), &is_photo) || !is_photo) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid event photo URI");
        return ESP_FAIL;
    }
    char path[128];
    if (sd_storage_get_photo_path(id, path, sizeof(path)) != ESP_OK) {
        httpd_resp_send_err(req, HTTPD_404_NOT_FOUND, "Photo not found");
        return ESP_FAIL;
    }
    FILE *fp = fopen(path, "rb");
    if (!fp) {
        httpd_resp_send_err(req, HTTPD_404_NOT_FOUND, "Cannot open photo");
        return ESP_FAIL;
    }
    httpd_resp_set_type(req, "image/jpeg");
    httpd_resp_set_hdr(req, "Cache-Control", "max-age=86400");
    char chunk[2048];
    size_t n = 0;
    while ((n = fread(chunk, 1, sizeof(chunk), fp)) > 0) {
        if (httpd_resp_send_chunk(req, chunk, (ssize_t)n) != ESP_OK) {
            fclose(fp);
            return ESP_FAIL;
        }
    }
    fclose(fp);
    return httpd_resp_send_chunk(req, NULL, 0);
}

static esp_err_t event_delete_handler(httpd_req_t *req)
{
    char id[VISITOR_ID_MAX_LEN];
    if (!extract_event_id_from_uri(req->uri, id, sizeof(id), NULL)) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid event ID");
        return ESP_FAIL;
    }
    if (sd_storage_delete_event(id) != ESP_OK) {
        httpd_resp_send_err(req, HTTPD_404_NOT_FOUND, "Event not found");
        return ESP_FAIL;
    }
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_sendstr(req, "{\"ok\":true}");
}

/* GET & POST /api/settings */
static esp_err_t settings_get_handler(httpd_req_t *req)
{
    doorbell_runtime_settings_t st;
    memset(&st, 0, sizeof(st));
    if (s_hooks.get_settings) {
        s_hooks.get_settings(&st);
    }
    notify_config_t ncfg;
    notify_mgr_get_config(&ncfg, true);

    cJSON *root = cJSON_CreateObject();
    cJSON_AddBoolToObject(root, "pir_enabled", st.pir_enabled);
    cJSON_AddNumberToObject(root, "pir_cooldown_s", st.pir_cooldown_s);
    cJSON_AddNumberToObject(root, "flash_pct", st.flash_pct);
    cJSON_AddNumberToObject(root, "led_brightness", st.led_brightness);
    cJSON_AddNumberToObject(root, "speaker_volume", st.speaker_volume);
    cJSON_AddBoolToObject(root, "intercom_half_duplex", st.intercom_half_duplex);

    cJSON *no = cJSON_AddObjectToObject(root, "notify");
    cJSON_AddStringToObject(no, "provider", notify_provider_str(ncfg.provider));
    cJSON_AddStringToObject(no, "endpoint_url", ncfg.endpoint_url);
    cJSON_AddStringToObject(no, "chat_id", ncfg.chat_id);
    cJSON_AddStringToObject(no, "auth_token", ncfg.auth_token);
    cJSON_AddStringToObject(no, "device_name", ncfg.device_name);
    cJSON_AddBoolToObject(no, "notify_on_button", ncfg.notify_on_button);
    cJSON_AddBoolToObject(no, "notify_on_pir", ncfg.notify_on_pir);

    return send_json_obj(req, root);
}

static esp_err_t settings_post_handler(httpd_req_t *req)
{
    char *body = read_req_body(req, 2048);
    if (!body) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Empty or oversized body");
        return ESP_FAIL;
    }
    cJSON *root = cJSON_Parse(body);
    free(body);
    if (!root) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid JSON");
        return ESP_FAIL;
    }

    doorbell_runtime_settings_t st;
    if (s_hooks.get_settings) {
        s_hooks.get_settings(&st);
    }
    cJSON *v = NULL;
    if ((v = cJSON_GetObjectItem(root, "pir_enabled")) && cJSON_IsBool(v))          st.pir_enabled = cJSON_IsTrue(v);
    if ((v = cJSON_GetObjectItem(root, "pir_cooldown_s")) && cJSON_IsNumber(v))     st.pir_cooldown_s = (uint32_t)v->valueint;
    if ((v = cJSON_GetObjectItem(root, "flash_pct")) && cJSON_IsNumber(v))          st.flash_pct = (uint8_t)v->valueint;
    if ((v = cJSON_GetObjectItem(root, "led_brightness")) && cJSON_IsNumber(v))     st.led_brightness = (uint8_t)v->valueint;
    if ((v = cJSON_GetObjectItem(root, "speaker_volume")) && cJSON_IsNumber(v))     st.speaker_volume = (uint8_t)v->valueint;
    if ((v = cJSON_GetObjectItem(root, "intercom_half_duplex")) && cJSON_IsBool(v)) st.intercom_half_duplex = cJSON_IsTrue(v);

    if (s_hooks.set_settings) {
        (void)s_hooks.set_settings(&st);
    }

    cJSON *no = cJSON_GetObjectItem(root, "notify");
    if (no && cJSON_IsObject(no)) {
        notify_config_t ncfg;
        notify_mgr_get_config(&ncfg, false);
        if ((v = cJSON_GetObjectItem(no, "provider")) && cJSON_IsString(v)) {
            (void)notify_provider_from_str(v->valuestring, &ncfg.provider);
        }
        if ((v = cJSON_GetObjectItem(no, "endpoint_url")) && cJSON_IsString(v)) {
            snprintf(ncfg.endpoint_url, sizeof(ncfg.endpoint_url), "%s", v->valuestring);
        }
        if ((v = cJSON_GetObjectItem(no, "chat_id")) && cJSON_IsString(v)) {
            snprintf(ncfg.chat_id, sizeof(ncfg.chat_id), "%s", v->valuestring);
        }
        if ((v = cJSON_GetObjectItem(no, "auth_token")) && cJSON_IsString(v)) {
            snprintf(ncfg.auth_token, sizeof(ncfg.auth_token), "%s", v->valuestring);
        }
        if ((v = cJSON_GetObjectItem(no, "device_name")) && cJSON_IsString(v)) {
            snprintf(ncfg.device_name, sizeof(ncfg.device_name), "%s", v->valuestring);
        }
        if ((v = cJSON_GetObjectItem(no, "notify_on_button")) && cJSON_IsBool(v)) {
            ncfg.notify_on_button = cJSON_IsTrue(v);
        }
        if ((v = cJSON_GetObjectItem(no, "notify_on_pir")) && cJSON_IsBool(v)) {
            ncfg.notify_on_pir = cJSON_IsTrue(v);
        }
        (void)notify_mgr_set_config(&ncfg);
    }

    cJSON_Delete(root);
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_sendstr(req, "{\"ok\":true}");
}

/* POST /api/chime */
static esp_err_t chime_post_handler(httpd_req_t *req)
{
    if (s_hooks.trigger_chime) {
        (void)s_hooks.trigger_chime();
    }
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_sendstr(req, "{\"ok\":true}");
}

/* GET /api/wifi/scan */
static esp_err_t wifi_scan_get_handler(httpd_req_t *req)
{
    wifi_scan_item_t items[16];
    size_t n = wifi_prov_scan(items, 16);
    cJSON *root = cJSON_CreateObject();
    cJSON *arr  = cJSON_AddArrayToObject(root, "networks");
    for (size_t i = 0; i < n; ++i) {
        cJSON *it = cJSON_CreateObject();
        cJSON_AddStringToObject(it, "ssid", items[i].ssid);
        cJSON_AddNumberToObject(it, "rssi", items[i].rssi);
        cJSON_AddNumberToObject(it, "authmode", items[i].authmode);
        cJSON_AddItemToArray(arr, it);
    }
    return send_json_obj(req, root);
}

/* POST /api/wifi/config */
static esp_err_t wifi_config_post_handler(httpd_req_t *req)
{
    char *body = read_req_body(req, 512);
    if (!body) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Empty body");
        return ESP_FAIL;
    }
    cJSON *root = cJSON_Parse(body);
    free(body);
    if (!root) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid JSON");
        return ESP_FAIL;
    }
    cJSON *ssid = cJSON_GetObjectItem(root, "ssid");
    cJSON *pass = cJSON_GetObjectItem(root, "password");
    if (!ssid || !cJSON_IsString(ssid) || ssid->valuestring[0] == '\0') {
        cJSON_Delete(root);
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Missing ssid");
        return ESP_FAIL;
    }
    esp_err_t err = wifi_prov_save_and_connect(ssid->valuestring,
                                               (pass && cJSON_IsString(pass)) ? pass->valuestring : "");
    cJSON_Delete(root);
    if (err != ESP_OK) {
        return httpd_resp_send_500(req);
    }
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_sendstr(req, "{\"ok\":true,\"reconnecting\":true}");
}

/* POST /api/wifi/reset */
static esp_err_t wifi_reset_post_handler(httpd_req_t *req)
{
    esp_err_t err = wifi_prov_reset_credentials();
    if (err != ESP_OK) {
        return httpd_resp_send_500(req);
    }
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_sendstr(req, "{\"ok\":true,\"mode\":\"ap\"}");
}

/* WS /ws/events */
static esp_err_t ws_events_handler(httpd_req_t *req)
{
    if (req->method == HTTP_GET) {
        int fd = httpd_req_to_sockfd(req);
        for (size_t i = 0; i < 4; ++i) {
            if (s_event_ws_fds[i] == -1 || s_event_ws_fds[i] == fd) {
                s_event_ws_fds[i] = fd;
                break;
            }
        }
        return ESP_OK;
    }
    httpd_ws_frame_t frame;
    memset(&frame, 0, sizeof(frame));
    esp_err_t err = httpd_ws_recv_frame(req, &frame, 0);
    if (err == ESP_OK && frame.len > 0 && frame.len <= 256) {
        uint8_t buf[257];
        frame.payload = buf;
        (void)httpd_ws_recv_frame(req, &frame, frame.len);
    }
    return err;
}

/* WS /ws/audio — bidirectional 16kHz PCM16 intercom */
static esp_err_t ws_audio_handler(httpd_req_t *req)
{
    if (req->method == HTTP_GET) {
        s_audio_ws_fd = httpd_req_to_sockfd(req);
        (void)audio_intercom_set_session(true, false);
        return ESP_OK;
    }

    httpd_ws_frame_t frame;
    memset(&frame, 0, sizeof(frame));
    esp_err_t err = httpd_ws_recv_frame(req, &frame, 0);
    if (err != ESP_OK) {
        return err;
    }
    if (frame.type == HTTPD_WS_TYPE_CLOSE) {
        s_audio_ws_fd = -1;
        (void)audio_intercom_set_session(false, false);
        return ESP_OK;
    }
    if (frame.len == 0 || frame.len > 2048) {
        return ESP_OK;
    }

    uint8_t *buf = (uint8_t *)malloc(frame.len + 1U);
    if (!buf) {
        return ESP_ERR_NO_MEM;
    }
    frame.payload = buf;
    err = httpd_ws_recv_frame(req, &frame, frame.len);
    if (err == ESP_OK) {
        if (frame.type == HTTPD_WS_TYPE_BINARY && (frame.len % sizeof(int16_t)) == 0) {
            (void)audio_intercom_feed_speaker((const int16_t *)buf, frame.len / sizeof(int16_t));
        } else if (frame.type == HTTPD_WS_TYPE_TEXT) {
            buf[frame.len] = '\0';
            cJSON *cmd = cJSON_Parse((const char *)buf);
            if (cmd) {
                cJSON *c = cJSON_GetObjectItem(cmd, "cmd");
                cJSON *a = cJSON_GetObjectItem(cmd, "active");
                if (c && cJSON_IsString(c)) {
                    if (strcmp(c->valuestring, "ptt") == 0) {
                        (void)audio_intercom_set_session(true, a && cJSON_IsTrue(a));
                    } else if (strcmp(c->valuestring, "stop") == 0) {
                        (void)audio_intercom_set_session(false, false);
                    }
                }
                cJSON_Delete(cmd);
            }
        }
    }
    free(buf);
    return err;
}

/* Dedicated Port 81: GET /stream (MJPEG over HTTP) */
static esp_err_t mjpeg_stream_handler(httpd_req_t *req)
{
    esp_err_t err = httpd_resp_set_type(req, STREAM_CT);
    if (err != ESP_OK) {
        return err;
    }
    httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
    httpd_resp_set_hdr(req, "X-Framerate", "15");

    char part_hdr[128];
    while (true) {
        camera_fb_t *fb = camera_mgr_fb_get(false);
        if (!fb) {
            vTaskDelay(pdMS_TO_TICKS(50));
            continue;
        }
        int hlen = snprintf(part_hdr, sizeof(part_hdr), STREAM_PART_HDR, (unsigned)fb->len);
        err = httpd_resp_send_chunk(req, part_hdr, hlen);
        if (err == ESP_OK) {
            err = httpd_resp_send_chunk(req, (const char *)fb->buf, (ssize_t)fb->len);
        }
        camera_mgr_fb_return(fb);
        if (err != ESP_OK) {
            break;
        }
        vTaskDelay(pdMS_TO_TICKS(45)); /* ~15-20 fps cap leaves CPU headroom for I2S & WiFi */
    }
    return err;
}

esp_err_t web_server_start(const web_server_hooks_t *hooks)
{
    if (hooks) {
        s_hooks = *hooks;
    }

    httpd_config_t ctrl_cfg = HTTPD_DEFAULT_CONFIG();
    ctrl_cfg.server_port      = DOORBELL_HTTP_PORT;
    ctrl_cfg.ctrl_port        = 32768;
    ctrl_cfg.max_uri_handlers = 16;
    ctrl_cfg.uri_match_fn     = httpd_uri_match_wildcard;
    ctrl_cfg.stack_size       = 6144;

    esp_err_t err = httpd_start(&s_ctrl_httpd, &ctrl_cfg);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "Control httpd start failed: %s", esp_err_to_name(err));
        return err;
    }

    const httpd_uri_t uris[] = {
        { .uri = "/",                  .method = HTTP_GET,    .handler = index_get_handler },
        { .uri = "/api/status",        .method = HTTP_GET,    .handler = status_get_handler },
        { .uri = "/api/capture",       .method = HTTP_POST,   .handler = capture_post_handler },
        { .uri = "/api/events",        .method = HTTP_GET,    .handler = events_get_handler },
        { .uri = "/api/events/*/photo",.method = HTTP_GET,    .handler = event_photo_get_handler },
        { .uri = "/api/events/*",      .method = HTTP_DELETE, .handler = event_delete_handler },
        { .uri = "/api/settings",      .method = HTTP_GET,    .handler = settings_get_handler },
        { .uri = "/api/settings",      .method = HTTP_POST,   .handler = settings_post_handler },
        { .uri = "/api/chime",         .method = HTTP_POST,   .handler = chime_post_handler },
        { .uri = "/api/wifi/scan",     .method = HTTP_GET,    .handler = wifi_scan_get_handler },
        { .uri = "/api/wifi/config",   .method = HTTP_POST,   .handler = wifi_config_post_handler },
        { .uri = "/api/wifi/reset",    .method = HTTP_POST,   .handler = wifi_reset_post_handler },
        { .uri = "/ws/events",         .method = HTTP_GET,    .handler = ws_events_handler, .is_websocket = true },
        { .uri = "/ws/audio",          .method = HTTP_GET,    .handler = ws_audio_handler,  .is_websocket = true },
    };
    for (size_t i = 0; i < sizeof(uris) / sizeof(uris[0]); ++i) {
        (void)httpd_register_uri_handler(s_ctrl_httpd, &uris[i]);
    }

    httpd_config_t stream_cfg = HTTPD_DEFAULT_CONFIG();
    stream_cfg.server_port    = DOORBELL_STREAM_PORT;
    stream_cfg.ctrl_port      = 32769;
    stream_cfg.stack_size     = 5120;
    if (httpd_start(&s_stream_httpd, &stream_cfg) == ESP_OK) {
        const httpd_uri_t stream_uri = {
            .uri = "/stream", .method = HTTP_GET, .handler = mjpeg_stream_handler
        };
        (void)httpd_register_uri_handler(s_stream_httpd, &stream_uri);
    }

    ESP_LOGI(TAG, "Web server listening on :%d (UI/API/WS) and :%d (/stream)",
             DOORBELL_HTTP_PORT, DOORBELL_STREAM_PORT);
    return ESP_OK;
}

void web_server_broadcast_event(const char *json_payload)
{
    if (!s_ctrl_httpd || !json_payload) {
        return;
    }
    httpd_ws_frame_t frame;
    memset(&frame, 0, sizeof(frame));
    frame.type    = HTTPD_WS_TYPE_TEXT;
    frame.payload = (uint8_t *)json_payload;
    frame.len     = strlen(json_payload);

    for (size_t i = 0; i < 4; ++i) {
        if (s_event_ws_fds[i] >= 0) {
            if (httpd_ws_send_frame_async(s_ctrl_httpd, s_event_ws_fds[i], &frame) != ESP_OK) {
                s_event_ws_fds[i] = -1;
            }
        }
    }
}

void web_server_send_audio_pcm(const int16_t *pcm, size_t samples)
{
    if (!s_ctrl_httpd || s_audio_ws_fd < 0 || !pcm || samples == 0) {
        return;
    }
    httpd_ws_frame_t frame;
    memset(&frame, 0, sizeof(frame));
    frame.type    = HTTPD_WS_TYPE_BINARY;
    frame.payload = (uint8_t *)pcm;
    frame.len     = samples * sizeof(int16_t);

    if (httpd_ws_send_frame_async(s_ctrl_httpd, s_audio_ws_fd, &frame) != ESP_OK) {
        s_audio_ws_fd = -1;
    }
}
