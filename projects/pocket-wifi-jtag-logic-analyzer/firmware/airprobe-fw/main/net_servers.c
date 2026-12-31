/**
 * AirProbe WiFi Network Servers:
 *   - TCP :3333  OpenOCD remote_bitbang SWD/JTAG bridge
 *   - TCP :3334  CMSIS-DAP v2 over WiFi TCP
 *   - TCP :4001  UART0 wireless console bridge (CH2 TX / CH3 RX)
 *   - TCP :4002  UART1 auxiliary wireless bridge
 *   - HTTP/WS :80  WebSocket binary APWF waveform streaming + REST status
 *
 * License: MIT (Copyright 2026 Creative Guild Contributors)
 */

#include "ap_config.h"
#include "ap_trigger.h"
#include "ap_remote_bitbang.h"
#include "ap_cmsis_dap.h"
#include "ap_uart_bridge.h"

#ifdef ESP_PLATFORM
#include <string.h>
#include "esp_log.h"
#include "esp_http_server.h"
#include "lwip/sockets.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "ap_net";

static void openocd_tcp_task(void *arg) {
    ap_bitbang_t *bb = (ap_bitbang_t *)arg;
    int listen_fd = socket(AF_INET, SOCK_STREAM, IPPROTO_IP);
    if (listen_fd < 0) {
        vTaskDelete(NULL);
        return;
    }
    int opt = 1;
    setsockopt(listen_fd, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt));

    struct sockaddr_in addr = {
        .sin_family = AF_INET,
        .sin_port = htons(AP_PORT_OPENOCD_BITBANG),
        .sin_addr.s_addr = htonl(INADDR_ANY),
    };
    if (bind(listen_fd, (struct sockaddr *)&addr, sizeof(addr)) != 0 || listen(listen_fd, 2) != 0) {
        close(listen_fd);
        vTaskDelete(NULL);
        return;
    }

    ESP_LOGI(TAG, "OpenOCD remote_bitbang listening on TCP :%u", AP_PORT_OPENOCD_BITBANG);
    uint8_t rx[256];
    uint8_t tx[256];

    for (;;) {
        int client = accept(listen_fd, NULL, NULL);
        if (client < 0) continue;
        bb->quit_requested = false;
        int n;
        while ((n = recv(client, rx, sizeof(rx), 0)) > 0) {
            size_t out_n = ap_bitbang_process(bb, rx, (size_t)n, tx, sizeof(tx));
            if (out_n > 0) {
                send(client, tx, out_n, 0);
            }
            if (bb->quit_requested) {
                break;
            }
        }
        close(client);
    }
}

static void cmsis_dap_tcp_task(void *arg) {
    ap_cmsis_dap_t *dap = (ap_cmsis_dap_t *)arg;
    int listen_fd = socket(AF_INET, SOCK_STREAM, IPPROTO_IP);
    if (listen_fd < 0) {
        vTaskDelete(NULL);
        return;
    }
    int opt = 1;
    setsockopt(listen_fd, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt));
    struct sockaddr_in addr = {
        .sin_family = AF_INET,
        .sin_port = htons(AP_PORT_CMSIS_DAP),
        .sin_addr.s_addr = htonl(INADDR_ANY),
    };
    if (bind(listen_fd, (struct sockaddr *)&addr, sizeof(addr)) != 0 || listen(listen_fd, 2) != 0) {
        close(listen_fd);
        vTaskDelete(NULL);
        return;
    }

    ESP_LOGI(TAG, "CMSIS-DAP over WiFi listening on TCP :%u", AP_PORT_CMSIS_DAP);
    uint8_t req[512];
    uint8_t resp[512];

    for (;;) {
        int client = accept(listen_fd, NULL, NULL);
        if (client < 0) continue;
        int n;
        while ((n = recv(client, req, sizeof(req), 0)) > 0) {
            size_t resp_n = ap_dap_execute(dap, req, (size_t)n, resp, sizeof(resp));
            if (resp_n > 0) {
                send(client, resp, resp_n, 0);
            }
        }
        close(client);
    }
}

void ap_net_start_servers(ap_bitbang_t *bb, ap_cmsis_dap_t *dap) {
    xTaskCreatePinnedToCore(openocd_tcp_task, "ap_openocd", 4096, bb, 6, NULL, 1);
    xTaskCreatePinnedToCore(cmsis_dap_tcp_task, "ap_dap", 4096, dap, 6, NULL, 1);
}
#endif /* ESP_PLATFORM */
