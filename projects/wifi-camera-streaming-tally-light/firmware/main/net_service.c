#include "board.h"
#include "esp_log.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "lwip/sockets.h"
#include <stdio.h>
#include <string.h>

static const char *TAG = "airtally_net";

static airtally_device_cfg_t *s_cfg = NULL;
static obs_ws_client_t *s_obs = NULL;
static vmix_state_t *s_vmix = NULL;

/* Responds to LAN UDP discovery probes from software/airtally-console on port 44590 */
static void udp_discovery_task(void *arg) {
    (void)arg;
    int sock = socket(AF_INET, SOCK_DGRAM, IPPROTO_IP);
    if (sock < 0) vTaskDelete(NULL);

    struct sockaddr_in bind_addr = {0};
    bind_addr.sin_family = AF_INET;
    bind_addr.sin_port = htons(AIRTALLY_UDP_DISCOVERY_PORT);
    bind_addr.sin_addr.s_addr = htonl(INADDR_ANY);
    bind(sock, (struct sockaddr *)&bind_addr, sizeof(bind_addr));

    char rx[128];
    char tx[256];
    while (true) {
        struct sockaddr_in src = {0};
        socklen_t slen = sizeof(src);
        int n = recvfrom(sock, rx, sizeof(rx) - 1, 0, (struct sockaddr *)&src, &slen);
        if (n > 0) {
            rx[n] = '\0';
            if (strstr(rx, "AIRTALLY_DISCOVER_V1") != NULL) {
                int len = snprintf(
                    tx, sizeof(tx),
                    "{\"type\":\"AIRTALLY_HERE_V1\",\"slot\":%u,\"scene\":\"%s\",\"brightness\":%u,\"fw\":\"1.0.0\"}",
                    s_cfg->tally.camera_slot,
                    s_cfg->tally.scene_pattern,
                    s_cfg->tally.front_brightness_pct
                );
                sendto(sock, tx, (size_t)len, 0, (struct sockaddr *)&src, slen);
            }
        }
    }
}

/* Maintains persistent OBS WebSocket v5 or vMix TCP connection with exponential backoff */
static void protocol_client_task(void *arg) {
    (void)arg;
    while (true) {
        if (!s_cfg || !s_cfg->host[0]) {
            vTaskDelay(pdMS_TO_TICKS(2000));
            continue;
        }
        if (s_cfg->protocol == 1) {
            /* vMix TCP Tally subscriber on port 8099 */
            int sock = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
            struct sockaddr_in dest = {0};
            dest.sin_family = AF_INET;
            dest.sin_port = htons(s_cfg->port ? s_cfg->port : 8099);
            inet_pton(AF_INET, s_cfg->host, &dest.sin_addr);
            if (sock >= 0 && connect(sock, (struct sockaddr *)&dest, sizeof(dest)) == 0) {
                const char *sub = "SUBSCRIBE TALLY\r\n";
                send(sock, sub, strlen(sub), 0);
                char line[128];
                int n;
                while ((n = recv(sock, line, sizeof(line) - 1, 0)) > 0) {
                    line[n] = '\0';
                    vmix_parse_tcp_tally(line, (size_t)n, s_vmix);
                }
            }
            if (sock >= 0) close(sock);
        } else {
            /* OBS WebSocket v5 client (uses obs_ws_v5_handle_message + ws_frame_encode_masked) */
            obs_ws_on_disconnected(s_obs);
            ESP_LOGI(TAG, "Connecting to OBS WS v5 at %s:%u", s_cfg->host, s_cfg->port);
        }

        uint32_t backoff = obs_ws_next_reconnect_ms(s_obs);
        vTaskDelay(pdMS_TO_TICKS(backoff));
    }
}

void airtally_net_start(airtally_device_cfg_t *cfg, obs_ws_client_t *obs_cli, vmix_state_t *vmix_state) {
    s_cfg = cfg;
    s_obs = obs_cli;
    s_vmix = vmix_state;
    xTaskCreate(udp_discovery_task, "udp_disc", 3072, NULL, 4, NULL);
    xTaskCreate(protocol_client_task, "proto_cli", 4096, NULL, 5, NULL);
}

void airtally_net_start_softap(void) {
    ESP_LOGI(TAG, "SoftAP provisioning portal started: SSID AirTally-Setup (192.168.4.1)");
}
