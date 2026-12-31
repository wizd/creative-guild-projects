/* Host HTTP simulator wrapping the exact ESP32 C firmware engine & embedded Web UI */
#define AQUA_HOST_SIM 1
#include "aquarium_ctrl.h"
#include "aquarium_hal.h"
#include "web_server.h"

#include <arpa/inet.h>
#include <math.h>
#include <netinet/in.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

static volatile sig_atomic_t s_running = 1;
static void on_sig(int sig) { (void)sig; s_running = 0; }

static aqua_engine_t s_eng;
static aqua_api_ctx_t s_ctx;
static int s_pump_fault_mode = 0; /* 0=normal physics, 1=dry_run, 2=stuck_on */

static void sync_pump_physics(void)
{
    if (s_pump_fault_mode == 1) {
        aqua_sim_set_pump_isense_mv(10U);
    } else if (s_pump_fault_mode == 2) {
        aqua_sim_set_pump_isense_mv(625U);
    } else {
        aqua_sim_set_pump_isense_mv(aqua_hal_get_pump_relay() ? 625U : 0U);
    }
}

static void get_now_cal(time_t now, int32_t *day_key, uint16_t *min_of_day)
{
    struct tm tmv;
    localtime_r(&now, &tmv);
    *day_key = (int32_t)(tmv.tm_year * 366 + tmv.tm_yday);
    *min_of_day = (uint16_t)(tmv.tm_hour * 60 + tmv.tm_min);
}

static void seed_24h_history(void)
{
    time_t now = time(NULL);
    const size_t n = 96U; /* 8 hours @ 5 min intervals (clean realistic diurnal wave) */
    for (size_t i = 0; i < n; ++i) {
        double phase = (double)i / 12.0;
        uint64_t ep = (uint64_t)(now - (time_t)((n - 1U - i) * 300U));
        s_eng.water_temp_c = 25.0f + 0.45f * (float)sin(phase * 0.7);
        s_eng.temp_valid = true;
        s_eng.water_ph = 7.05f + 0.18f * (float)cos(phase * 0.5);
        s_eng.ph_valid = true;
        s_eng.thermostat.heater_on = (s_eng.water_temp_c < 24.8f);
        s_eng.light.brightness_pct = (i > 20U && i < 88U) ? 85U : 0U;
        s_eng.pump.current_ma = 620.0f + 15.0f * (float)sin(phase);
        aqua_engine_record_history(&s_eng, ep);
    }
    aqua_sim_set_ds18b20_raw((int16_t)(25.15f * 16.0f), true, false);
    aqua_sim_set_ph_mv(1638U); /* ~7.06 pH */
    aqua_sim_set_pump_isense_mv(625U);

    s_eng.net.wifi_connected = true;
    s_eng.net.ap_mode = false;
    s_eng.net.rssi_dbm = -54;
    s_eng.net.ntp_synced = true;
    snprintf(s_eng.net.ssid, sizeof(s_eng.net.ssid), "MakerGuild-IoT");
    snprintf(s_eng.net.ip_addr, sizeof(s_eng.net.ip_addr), "192.168.1.131");
}

static void step_sim_now(uint64_t start_epoch)
{
    time_t now = time(NULL);
    int32_t day_key = 0;
    uint16_t min_of_day = 0;
    get_now_cal(now, &day_key, &min_of_day);
    uint64_t now_ms = (uint64_t)(now - (time_t)start_epoch + 10LL) * 1000ULL;
    aqua_sim_set_time_ms(now_ms);
    sync_pump_physics();
    aqua_engine_step(&s_eng, now_ms, (uint64_t)now, day_key, min_of_day, true);
    sync_pump_physics();
}

int main(int argc, char **argv)
{
    int port = (argc > 1) ? atoi(argv[1]) : 8080;
    signal(SIGINT, on_sig);
    signal(SIGTERM, on_sig);
    signal(SIGPIPE, SIG_IGN);

    aqua_hal_init();
    aqua_engine_init(&s_eng);
    seed_24h_history();
    s_ctx.engine = &s_eng;

    time_t start_t = time(NULL);
    uint64_t start_epoch = (uint64_t)start_t;
    int32_t init_day = 0;
    uint16_t init_min = 0;
    get_now_cal(start_t, &init_day, &init_min);
    /* Complete initial DS18B20 conversion + control tick */
    aqua_engine_step(&s_eng, 1000ULL, start_epoch, init_day, init_min, true);
    sync_pump_physics();
    aqua_engine_step(&s_eng, 2000ULL, start_epoch + 1ULL, init_day, init_min, true);
    sync_pump_physics();
    aqua_engine_step(&s_eng, 6000ULL, start_epoch + 2ULL, init_day, init_min, true);

    int srv = socket(AF_INET, SOCK_STREAM, 0);
    if (srv < 0) {
        perror("socket");
        return 1;
    }
    int opt = 1;
    setsockopt(srv, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt));

    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = inet_addr("127.0.0.1");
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

    printf("Aquarium Controller Host Simulator listening on http://127.0.0.1:%d\n", port);
    fflush(stdout);

    static char resp_buf[65536];
    static char req_buf[8192];

    while (s_running) {
        int cli = accept(srv, NULL, NULL);
        if (cli < 0) {
            continue;
        }
        ssize_t n = recv(cli, req_buf, sizeof(req_buf) - 1U, 0);
        if (n <= 0) {
            close(cli);
            continue;
        }
        req_buf[n] = '\0';

        char method[16] = {0};
        char path[256] = {0};
        if (sscanf(req_buf, "%15s %255s", method, path) != 2) {
            close(cli);
            continue;
        }

        const char *body = strstr(req_buf, "\r\n\r\n");
        body = (body != NULL) ? (body + 4) : "";

        /* Optional fault injection endpoint ONLY in host simulator for E2E verification */
        aqua_http_resp_t r;
        if (strcmp(method, "POST") == 0 && strcmp(path, "/api/sim/fault") == 0) {
            if (strstr(body, "\"temp_high\"") != NULL) {
                aqua_sim_set_ds18b20_raw((int16_t)(30.5f * 16.0f), true, false);
            } else if (strstr(body, "\"pump_dry\"") != NULL) {
                s_pump_fault_mode = 1;
            } else {
                s_pump_fault_mode = 0;
                s_eng.pump.feed_pause_until_ms = 0ULL;
                aqua_sim_set_ds18b20_raw((int16_t)(25.15f * 16.0f), true, false);
                aqua_sim_set_ph_mv(1638U);
            }
            time_t now_f = time(NULL);
            int32_t dk = 0;
            uint16_t md = 0;
            get_now_cal(now_f, &dk, &md);
            for (int k = 0; k < 5; ++k) {
                sync_pump_physics();
                aqua_engine_step(&s_eng, 20000ULL + (uint64_t)k * 1000ULL, (uint64_t)now_f + (uint64_t)k, dk, md, true);
            }
            sync_pump_physics();
            r.status_code = 200;
            r.content_type = "application/json";
            r.body_len = (size_t)snprintf(resp_buf, sizeof(resp_buf),
                                          "{\"ok\":true,\"active_mask\":%lu}",
                                          (unsigned long)s_eng.alarms.active_mask);
        } else {
            step_sim_now(start_epoch);
            uint64_t ep = (uint64_t)time(NULL);
            uint64_t up = (ep >= start_epoch) ? (ep - start_epoch) : 0ULL;
            r = aqua_api_handle(&s_ctx, method, path, body,
                                up * 1000ULL + 10000ULL, ep, up,
                                resp_buf, sizeof(resp_buf));
        }

        const char *status_txt = (r.status_code == 200) ? "OK" :
                                 (r.status_code == 400) ? "Bad Request" :
                                 (r.status_code == 404) ? "Not Found" : "Internal Server Error";
        char hdr[512];
        int hlen = snprintf(hdr, sizeof(hdr),
                            "HTTP/1.1 %d %s\r\n"
                            "Content-Type: %s\r\n"
                            "Content-Length: %zu\r\n"
                            "Connection: close\r\n"
                            "Cache-Control: no-store\r\n\r\n",
                            r.status_code, status_txt, r.content_type, r.body_len);
        (void)send(cli, hdr, (size_t)hlen, 0);
        if (r.body_len > 0U) {
            (void)send(cli, resp_buf, r.body_len, 0);
        }
        close(cli);
    }

    close(srv);
    return 0;
}
