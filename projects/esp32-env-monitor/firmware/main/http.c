#include "http.h"
#include <math.h>
#include <string.h>
#include <sys/socket.h>
#include "esp_app_desc.h"
#include "esp_app_format.h"
#include "esp_http_server.h"
#include "esp_log.h"
#include "esp_ota_ops.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "mqtt.h"
#include "net.h"
#include "settings.h"
#include "state.h"

static const char *TAG = "http";

/* ---------- helpers ---------- */
static esp_err_t send_json(httpd_req_t *r, const char *status, const char *body, ssize_t len)
{
    httpd_resp_set_status(r, status);
    httpd_resp_set_type(r, "application/json");
    httpd_resp_set_hdr(r, "Cache-Control", "no-store");
    return httpd_resp_send(r, body, len);
}

static esp_err_t send_error(httpd_req_t *r, const char *status, const char *msg)
{
    char m[160];
    sbuf_t b;
    sb_init(&b, m, sizeof m);
    sb_printf(&b, "{\"error\":");
    sb_json_str(&b, msg);
    sb_printf(&b, "}");
    return send_json(r, status, m, b.len);
}

/* Reject a request that may still have an unread body. Sends Connection: close + FIN so the client
 * receives the error cleanly without TCP RST, then drains up to a bounded cap in 4 KB chunks rather
 * than letting httpd_req_delete() stall the server in its 32-byte purge loop. */
static esp_err_t send_error_unread(httpd_req_t *r, const char *status, const char *msg, size_t unread)
{
    if (!unread) return send_error(r, status, msg);
    httpd_resp_set_hdr(r, "Connection", "close");
    send_error(r, status, msg);
    int fd = httpd_req_to_sockfd(r);
    if (fd >= 0) shutdown(fd, SHUT_WR);

    char small[256];
    char *heap = unread > sizeof small ? malloc(4096) : NULL;
    char *sink = heap ? heap : small;
    size_t chunk = heap ? 4096 : sizeof small;
    size_t left = unread < 4 * 1024 * 1024 ? unread : 4 * 1024 * 1024;
    int64_t deadline = esp_timer_get_time() + 10 * 1000000LL;
    while (left && esp_timer_get_time() < deadline) {
        int k = httpd_req_recv(r, sink, left < chunk ? left : chunk);
        if (k <= 0) break;
        left -= (size_t)k;
    }
    free(heap);
    return ESP_FAIL; /* close the socket and skip httpd_req_delete()'s 32-byte purge */
}

static void do_restart(void *arg) { esp_restart(); }

static void restart_soon(void)
{
    static esp_timer_handle_t t;
    const esp_timer_create_args_t a = {.callback = do_restart, .name = "restart"};
    if (!t && esp_timer_create(&a, &t) == ESP_OK) esp_timer_start_once(t, 1000000); /* let the response leave first */
}

/* Writes need the code from the OLED in a custom header. Browsers cannot send that header
 * cross-site without a CORS preflight, which this server never grants, so CSRF is covered too. */
static bool authorised(httpd_req_t *r, esp_err_t *err)
{
    static int fails;
    static int64_t locked_until;
    int64_t now = esp_timer_get_time();
    if (now < locked_until) {
        *err = send_error_unread(r, "429 Too Many Requests", "too many wrong codes, wait a minute", r->content_len);
        return false;
    }
    char v[16] = "";
    uint8_t diff = 1;
    if (httpd_req_get_hdr_value_str(r, "X-Admin-Code", v, sizeof v) == ESP_OK && strlen(v) == 8) {
        diff = 0;
        for (int i = 0; i < 8; i++) diff |= (uint8_t)(v[i] ^ admin_code[i]);
    }
    if (!diff) {
        fails = 0;
        return true;
    }
    if (v[0] && ++fails >= 5) {
        fails = 0;
        locked_until = now + 60 * 1000000LL;
        ESP_LOGW(TAG, "admin code locked for 60 s");
    }
    *err = send_error_unread(r, "401 Unauthorized", "wrong or missing admin code", r->content_len);
    return false;
}

/* ---------- static files ---------- */
#define ASSET(sym) extern const uint8_t sym##_start[] asm("_binary_" #sym "_start"), sym##_end[] asm("_binary_" #sym "_end")
ASSET(index_html_gz);
ASSET(app_js_gz);
ASSET(style_css_gz);

typedef struct { const uint8_t *start, *end; const char *type; } asset_t;

static esp_err_t get_asset(httpd_req_t *r)
{
    const asset_t *a = r->user_ctx;
    httpd_resp_set_type(r, a->type);
    httpd_resp_set_hdr(r, "Content-Encoding", "gzip");
    httpd_resp_set_hdr(r, "Cache-Control", "no-cache");
    httpd_resp_set_hdr(r, "Content-Security-Policy",
                       "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'");
    httpd_resp_set_hdr(r, "X-Content-Type-Options", "nosniff");
    return httpd_resp_send(r, (const char *)a->start, a->end - a->start);
}

/* ---------- read-only API ---------- */
static esp_err_t get_now(httpd_req_t *r)
{
    state_t s = state_get();
    char m[640];
    sbuf_t b;
    sb_init(&b, m, sizeof m);
    sb_printf(&b, "{");
    payload_sample_fields(&b, &s.sample, settings.aqi_us ? AQI_US : AQI_CN);
    sb_printf(&b, ",\"sensors\":{\"bme280\":%s,\"bh1750\":%s,\"pms5003\":%s},\"mqtt\":%s,\"rssi\":%d,\"uptime\":%lu}",
              s.bme_ok ? "true" : "false", s.lux_ok ? "true" : "false", s.pm_ok ? "true" : "false",
              !settings.mqtt_uri[0] ? "null" : mqtt_up() ? "true" : "false", net_rssi(), (unsigned long)uptime_s());
    if (!b.ok) return send_error(r, "500 Internal Server Error", "response too long");
    return send_json(r, "200 OK", m, b.len);
}

static esp_err_t get_history(httpd_req_t *r)
{
    history_t *h = malloc(sizeof *h); /* copy, so that a slow client never blocks the sensor task */
    if (!h) return send_error(r, "503 Service Unavailable", "out of memory");
    *h = *history_lock();
    history_unlock();

    httpd_resp_set_type(r, "application/json");
    httpd_resp_set_hdr(r, "Cache-Control", "no-store");
    char m[512];
    sbuf_t b;
    sb_init(&b, m, sizeof m);
    /* age = seconds since the newest point; the browser turns that into wall-clock time */
    sb_printf(&b, "{\"step\":%d,\"count\":%u,\"age\":%lu", HIST_STEP_S, h->count, (unsigned long)(h->last_add_s - h->last_close_s));
    esp_err_t e = ESP_OK;
    for (int c = 0; c < CH_COUNT && e == ESP_OK; c++) {
        sb_printf(&b, ",\"%s\":[", channel_key[c]);
        for (int i = 0; i < h->count && e == ESP_OK; i++) {
            float v = history_get(h, c, i);
            if (isnan(v)) sb_printf(&b, i ? ",null" : "null");
            else sb_printf(&b, i ? ",%.*f" : "%.*f", c == CH_PM25 ? 1 : channel_decimals[c], v);
            if (b.len > sizeof m - 48) {
                e = httpd_resp_send_chunk(r, m, b.len);
                sb_init(&b, m, sizeof m);
            }
        }
        sb_printf(&b, "]");
    }
    free(h);
    if (e == ESP_OK) {
        sb_printf(&b, "}");
        e = httpd_resp_send_chunk(r, m, b.len);
    }
    if (e == ESP_OK) e = httpd_resp_send_chunk(r, NULL, 0);
    return e;
}

static esp_err_t get_info(httpd_req_t *r)
{
    const esp_app_desc_t *d = esp_app_get_description();
    char m[640];
    sbuf_t b;
    sb_init(&b, m, sizeof m);
    sb_printf(&b, "{\"device\":\"%s\",\"hostname\":\"%s\",\"version\":\"%s\",\"built\":\"%s %s\",\"idf\":\"%s\",\"partition\":\"%s\","
                  "\"ip\":\"%s\",\"setup_ap\":%s,\"heap_free\":%lu,\"heap_min\":%lu,\"reset_reason\":%d,\"simulated\":%s,\"ssid\":",
              device_id, settings.hostname, d->version, d->date, d->time, d->idf_ver, esp_ota_get_running_partition()->label, net_ip(),
              net_ap_active() ? "true" : "false", (unsigned long)esp_get_free_heap_size(),
              (unsigned long)esp_get_minimum_free_heap_size(), esp_reset_reason(),
#ifdef CONFIG_ENVMON_SIM
              "true"
#else
              "false"
#endif
    );
    sb_json_str(&b, net_ssid());
    sb_printf(&b, "}");
    if (!b.ok) return send_error(r, "500 Internal Server Error", "response too long");
    return send_json(r, "200 OK", m, b.len);
}

/* ---------- protected API ---------- */
static esp_err_t get_config(httpd_req_t *r)
{
    esp_err_t ae;
    if (!authorised(r, &ae)) return ae;
    char m[1024];
    sbuf_t b;
    sb_init(&b, m, sizeof m);
    settings_to_json(&b);
    if (!b.ok) return send_error(r, "500 Internal Server Error", "response too long");
    return send_json(r, "200 OK", m, b.len);
}

/* Reads exactly n bytes, tolerating a few receive timeouts. */
static bool recv_full(httpd_req_t *r, char *buf, size_t n)
{
    int timeouts = 0;
    while (n) {
        int k = httpd_req_recv(r, buf, n);
        if (k == HTTPD_SOCK_ERR_TIMEOUT && ++timeouts < 5) continue;
        if (k <= 0) return false;
        buf += k;
        n -= (size_t)k;
        timeouts = 0;
    }
    return true;
}

static esp_err_t post_config(httpd_req_t *r)
{
    esp_err_t ae;
    if (!authorised(r, &ae)) return ae;
    if (r->content_len == 0 || r->content_len > 2048)
        return send_error_unread(r, "413 Content Too Large", "body must be 1..2048 bytes", r->content_len);
    char *body = malloc(r->content_len + 1);
    if (!body) return send_error_unread(r, "503 Service Unavailable", "out of memory", r->content_len);
    if (!recv_full(r, body, r->content_len)) {
        free(body);
        return ESP_FAIL;
    }
    body[r->content_len] = 0;
    const char *err = settings_from_json(body);
    free(body);
    if (err) return send_error(r, "400 Bad Request", err);
    restart_soon();
    return send_json(r, "200 OK", "{\"ok\":true,\"restarting\":true}", HTTPD_RESP_USE_STRLEN);
}

static esp_err_t post_restart(httpd_req_t *r)
{
    esp_err_t ae;
    if (!authorised(r, &ae)) return ae;
    restart_soon();
    return send_json(r, "200 OK", "{\"ok\":true,\"restarting\":true}", HTTPD_RESP_USE_STRLEN);
}

#define OTA_CHUNK 4096
#define OTA_DESC_OFF (sizeof(esp_image_header_t) + sizeof(esp_image_segment_header_t))

static esp_err_t post_ota(httpd_req_t *r)
{
    esp_err_t ae;
    if (!authorised(r, &ae)) return ae;
    const esp_partition_t *part = esp_ota_get_next_update_partition(NULL);
    if (!part) return send_error_unread(r, "500 Internal Server Error", "no OTA partition", r->content_len);
    size_t left = r->content_len;
    if (left < OTA_CHUNK || left > part->size)
        return send_error_unread(r, "413 Content Too Large", "image size does not fit the OTA partition", left);
    char *buf = malloc(OTA_CHUNK);
    if (!buf) return send_error_unread(r, "503 Service Unavailable", "out of memory", left);

    esp_ota_handle_t h = 0;
    esp_err_t e = ESP_OK;
    const char *msg = NULL;
    bool first = true;
    while (left && !msg) {
        size_t n = left < OTA_CHUNK ? left : OTA_CHUNK;
        if (!recv_full(r, buf, n)) {
            if (h) esp_ota_abort(h);
            free(buf);
            ESP_LOGW(TAG, "OTA upload interrupted");
            return ESP_FAIL;
        }
        left -= n;
        if (first) { /* refuse foreign images before erasing anything */
            const esp_image_header_t *ih = (const void *)buf;
            esp_app_desc_t d;
            memcpy(&d, buf + OTA_DESC_OFF, sizeof d);
            if (ih->magic != ESP_IMAGE_HEADER_MAGIC || ih->chip_id != CONFIG_IDF_FIRMWARE_CHIP_ID || d.magic_word != ESP_APP_DESC_MAGIC_WORD)
                msg = "not an ESP32-S3 application image";
            else if (strncmp(d.project_name, esp_app_get_description()->project_name, sizeof d.project_name) != 0)
                msg = "image belongs to another project";
            else if (esp_ota_begin(part, OTA_WITH_SEQUENTIAL_WRITES, &h) != ESP_OK)
                msg = "cannot start OTA";
            else ESP_LOGI(TAG, "OTA %.32s -> %s, %u bytes", d.version, part->label, (unsigned)r->content_len);
            first = false;
        }
        if (!msg && (e = esp_ota_write(h, buf, n)) != ESP_OK) msg = "flash write failed";
    }
    free(buf);
    if (!msg) {
        e = esp_ota_end(h); /* verifies the SHA-256 at the end of the image */
        h = 0;
        if (e != ESP_OK) msg = "image checksum is wrong";
        else if (esp_ota_set_boot_partition(part) != ESP_OK) msg = "cannot switch the boot partition";
    }
    if (msg) {
        if (h) esp_ota_abort(h);
        ESP_LOGW(TAG, "OTA rejected: %s", msg);
        return send_error_unread(r, "422 Unprocessable Content", msg, left);
    }
    restart_soon();
    return send_json(r, "200 OK", "{\"ok\":true,\"restarting\":true}", HTTPD_RESP_USE_STRLEN);
}

/* ---------- server ---------- */
esp_err_t http_start(void)
{
    static const asset_t index = {index_html_gz_start, index_html_gz_end, "text/html; charset=utf-8"},
                         js = {app_js_gz_start, app_js_gz_end, "text/javascript; charset=utf-8"},
                         css = {style_css_gz_start, style_css_gz_end, "text/css; charset=utf-8"};
    static const httpd_uri_t routes[] = {
        {"/", HTTP_GET, get_asset, (void *)&index},
        {"/app.js", HTTP_GET, get_asset, (void *)&js},
        {"/style.css", HTTP_GET, get_asset, (void *)&css},
        {"/api/v1/now", HTTP_GET, get_now, NULL},
        {"/api/v1/history", HTTP_GET, get_history, NULL},
        {"/api/v1/info", HTTP_GET, get_info, NULL},
        {"/api/v1/config", HTTP_GET, get_config, NULL},
        {"/api/v1/config", HTTP_POST, post_config, NULL},
        {"/api/v1/ota", HTTP_POST, post_ota, NULL},
        {"/api/v1/restart", HTTP_POST, post_restart, NULL},
    };
    httpd_config_t c = HTTPD_DEFAULT_CONFIG();
    c.stack_size = 8192;
    c.max_uri_handlers = sizeof routes / sizeof *routes;
    c.max_open_sockets = 7;
    c.lru_purge_enable = true;
    httpd_handle_t s;
    esp_err_t e = httpd_start(&s, &c);
    for (size_t i = 0; e == ESP_OK && i < sizeof routes / sizeof *routes; i++) e = httpd_register_uri_handler(s, &routes[i]);
    return e;
}
