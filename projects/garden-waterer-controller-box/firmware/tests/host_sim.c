/* Host-native HTTP simulator running the real C irrigation firmware + main/web/ SPA */
#define _POSIX_C_SOURCE 200809L

#include "api_router.h"
#include "board_pins.h"
#include "config_store.h"
#include "esp_mocks.h"
#include "irrigation_engine.h"
#include "ntp_sync.h"
#include "soil_sensor.h"
#include "wifi_mgr.h"

#include <arpa/inet.h>
#include <errno.h>
#include <netinet/in.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/select.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

static volatile sig_atomic_t s_running = 1;
static irrigation_ctx_t s_ctx;
static char s_web_dir[512] = "main/web";

static void handle_sig(int sig) {
    (void)sig;
    s_running = 0;
}

static void sim_sample_now(irrigation_ctx_t *ctx) {
    soil_reading_t r[GROW02_MAX_ZONES];
    uint16_t vbat_mv = 0;
    uint8_t vbat_pct = 0;
    bool rain = false;
    soil_sensor_read_all(&ctx->cfg, r, &vbat_mv, &vbat_pct, &rain);
    irrigation_apply_sensor_readings(ctx, r, vbat_mv, vbat_pct, rain);
}

static char *read_file_alloc(const char *path, size_t *out_len) {
    FILE *f = fopen(path, "rb");
    if (!f) return NULL;
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    if (sz < 0) { fclose(f); return NULL; }
    fseek(f, 0, SEEK_SET);
    char *buf = malloc((size_t)sz + 1);
    if (!buf) { fclose(f); return NULL; }
    size_t n = fread(buf, 1, (size_t)sz, f);
    buf[n] = '\0';
    fclose(f);
    if (out_len) *out_len = n;
    return buf;
}

static void send_http(int fd, int code, const char *mime, const char *body, size_t len) {
    const char *reason = (code == 200) ? "OK" : (code == 400 ? "Bad Request" : (code == 404 ? "Not Found" : "Error"));
    char hdr[512];
    int hlen = snprintf(hdr, sizeof(hdr),
                        "HTTP/1.1 %d %s\r\n"
                        "Content-Type: %s\r\n"
                        "Content-Length: %zu\r\n"
                        "Cache-Control: no-store\r\n"
                        "Connection: close\r\n\r\n",
                        code, reason, mime, len);
    (void)write(fd, hdr, (size_t)hlen);
    if (body && len > 0) (void)write(fd, body, len);
}

static void serve_static_file(int fd, const char *filename, const char *mime) {
    char full[768];
    snprintf(full, sizeof(full), "%s/%s", s_web_dir, filename);
    size_t len = 0;
    char *data = read_file_alloc(full, &len);
    if (!data) {
        const char *nf = "Not Found";
        send_http(fd, 404, "text/plain", nf, strlen(nf));
        return;
    }
    send_http(fd, 200, mime, data, len);
    free(data);
}

static void handle_client(int fd) {
    char req[8192];
    ssize_t n = read(fd, req, sizeof(req) - 1);
    if (n <= 0) return;
    req[n] = '\0';

    /* Ensure full body read if Content-Length exceeds first packet */
    char *hdr_end = strstr(req, "\r\n\r\n");
    if (hdr_end) {
        char *cl = strstr(req, "Content-Length:");
        if (!cl) cl = strstr(req, "content-length:");
        if (cl && cl < hdr_end) {
            int expected = atoi(cl + 15);
            int have = (int)(n - (hdr_end + 4 - req));
            while (have < expected && n < (ssize_t)sizeof(req) - 1) {
                ssize_t r = read(fd, req + n, sizeof(req) - 1 - (size_t)n);
                if (r <= 0) break;
                n += r;
                req[n] = '\0';
                have = (int)(n - (hdr_end + 4 - req));
            }
        }
    }

    char method[16] = {0}, path[256] = {0};
    if (sscanf(req, "%15s %255s", method, path) != 2) {
        send_http(fd, 400, "text/plain", "Bad Request", 11);
        return;
    }
    char *q = strchr(path, '?');
    if (q) *q = '\0';

    if (strcmp(method, "GET") == 0 && strcmp(path, "/") == 0) {
        serve_static_file(fd, "index.html", "text/html; charset=utf-8");
        return;
    }
    if (strcmp(method, "GET") == 0 && strcmp(path, "/style.css") == 0) {
        serve_static_file(fd, "style.css", "text/css; charset=utf-8");
        return;
    }
    if (strcmp(method, "GET") == 0 && strcmp(path, "/app.js") == 0) {
        serve_static_file(fd, "app.js", "application/javascript; charset=utf-8");
        return;
    }

    const char *body = hdr_end ? (hdr_end + 4) : "";
    const api_callbacks_t cbs = {
        .on_sample_now = sim_sample_now,
        .on_wifi_reconfig = NULL,
        .on_http_activity = NULL
    };
    api_response_t resp = api_router_dispatch(&s_ctx, method, path, body, &cbs);
    send_http(fd, resp.status_code, "application/json; charset=utf-8",
              resp.json_body ? resp.json_body : "{}", resp.json_body ? strlen(resp.json_body) : 2);
    free(resp.json_body);
}

int main(int argc, char **argv) {
    int port = 18080;
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--port") == 0 && i + 1 < argc) port = atoi(argv[++i]);
        else if (strcmp(argv[i], "--web-dir") == 0 && i + 1 < argc) snprintf(s_web_dir, sizeof(s_web_dir), "%s", argv[++i]);
    }

    signal(SIGINT, handle_sig);
    signal(SIGTERM, handle_sig);
    signal(SIGPIPE, SIG_IGN);

    mock_reset_all();
    /* Seed realistic telemetry + 2 historical events so dashboard is rich immediately */
    mock_adc_set_mv(GROW02_ADC_CH_SOIL_1, 2170); /* ~32% */
    mock_adc_set_mv(GROW02_ADC_CH_SOIL_2, 1780); /* ~58% */
    mock_adc_set_mv(GROW02_ADC_CH_SOIL_3, 2320); /* ~22% */
    mock_adc_set_mv(GROW02_ADC_CH_SOIL_4, 1525); /* ~75% */
    mock_adc_set_mv(GROW02_ADC_CH_VBAT, 2318);   /* ~12.85V */

    irrigation_init(&s_ctx);
    ntp_sync_apply_timezone(s_ctx.cfg.tz);
    wifi_mgr_get_status(&s_ctx.telemetry);
    sim_sample_now(&s_ctx);

    time_t start_t = time(NULL);
    history_entry_t seed1 = {
        .timestamp = (int64_t)start_t - 7200, .zone_id = 1,
        .trigger = TRIG_HYBRID, .result = HIST_COMPLETED,
        .moisture_before = 28, .moisture_after = 61, .duration_sec = 180, .vbat_mv = 12910
    };
    history_entry_t seed2 = {
        .timestamp = (int64_t)start_t - 6900, .zone_id = 2,
        .trigger = TRIG_HYBRID, .result = HIST_SKIPPED_WET,
        .moisture_before = 58, .moisture_after = 58, .duration_sec = 0, .vbat_mv = 12880
    };
    history_log_append(&s_ctx.history, &seed1);
    history_log_append(&s_ctx.history, &seed2);

    int srv = socket(AF_INET, SOCK_STREAM, 0);
    if (srv < 0) { perror("socket"); return 1; }
    int opt = 1;
    setsockopt(srv, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt));

    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    addr.sin_port = htons((uint16_t)port);
    if (bind(srv, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
        perror("bind");
        close(srv);
        return 1;
    }
    if (listen(srv, 16) < 0) {
        perror("listen");
        close(srv);
        return 1;
    }

    printf("GROW-02 Host Simulator listening on http://127.0.0.1:%d (web=%s)\n", port, s_web_dir);
    fflush(stdout);

    time_t last_tick = start_t;
    while (s_running) {
        fd_set rfds;
        FD_ZERO(&rfds);
        FD_SET(srv, &rfds);
        struct timeval tv = { .tv_sec = 0, .tv_usec = 250000 };
        int ready = select(srv + 1, &rfds, NULL, NULL, &tv);
        if (ready > 0 && FD_ISSET(srv, &rfds)) {
            int cfd = accept(srv, NULL, NULL);
            if (cfd >= 0) {
                handle_client(cfd);
                close(cfd);
            }
        }

        time_t now = time(NULL);
        if (now > last_tick) {
            last_tick = now;
            mock_set_epoch((int64_t)now);
            /* Simulate rising moisture when a valve is actively watering */
            const int chs[GROW02_MAX_ZONES] = {
                GROW02_ADC_CH_SOIL_1, GROW02_ADC_CH_SOIL_2,
                GROW02_ADC_CH_SOIL_3, GROW02_ADC_CH_SOIL_4
            };
            for (int i = 0; i < GROW02_MAX_ZONES; i++) {
                if (s_ctx.zones[i].valve_open) {
                    uint16_t cur = mock_adc_read_mv(chs[i]);
                    if (cur > 1250) mock_adc_set_mv(chs[i], (uint16_t)(cur - 15));
                }
            }
            sim_sample_now(&s_ctx);
            irrigation_tick(&s_ctx, (int64_t)now, (uint32_t)(now - start_t));
        }
    }

    close(srv);
    return 0;
}
