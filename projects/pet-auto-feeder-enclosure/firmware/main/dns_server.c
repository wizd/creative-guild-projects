#include "dns_server.h"

#include <stdbool.h>
#include <string.h>
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "lwip/sockets.h"

static const char *TAG = "dns_server";

#define DNS_PORT         53
#define DNS_MAX_PKT_LEN  256

static volatile bool s_running = false;
static int           s_sock = -1;
static uint32_t      s_redirect_ip_be = 0;
static TaskHandle_t  s_task = NULL;

size_t dns_server_build_reply(const uint8_t *req, size_t req_len,
                              uint8_t *resp, size_t resp_cap,
                              uint32_t ipv4_be)
{
    /* DNS header is 12 bytes; minimum query includes header + 1 root label + QTYPE(2) + QCLASS(2) */
    if (!req || !resp || req_len < 17 || req_len > DNS_MAX_PKT_LEN) {
        return 0;
    }

    /* Validate question section QNAME bounds */
    size_t idx = 12;
    while (idx < req_len && req[idx] != 0) {
        uint8_t label_len = req[idx];
        if ((label_len & 0xC0U) != 0) {
            return 0; /* Reject compressed pointer in question */
        }
        idx += (size_t)label_len + 1U;
        if (idx >= req_len) {
            return 0;
        }
    }
    if (idx + 5U > req_len) {
        return 0; /* Missing NUL terminator + QTYPE(2) + QCLASS(2) */
    }
    size_t question_end = idx + 5U;

    /* Answer RR = 16 bytes (pointer 0xC00C + TYPE A + CLASS IN + TTL 60 + RDLENGTH 4 + IPv4) */
    size_t out_len = question_end + 16U;
    if (out_len > resp_cap) {
        return 0;
    }

    memcpy(resp, req, question_end);
    /* Flags: QR=1 (response), AA=1 (authoritative), RD copied, RA=0, RCODE=0 */
    resp[2] = (uint8_t)(0x84U | (req[2] & 0x01U));
    resp[3] = 0x00U;
    /* QDCOUNT = 1, ANCOUNT = 1, NSCOUNT = 0, ARCOUNT = 0 */
    resp[4] = 0x00; resp[5] = 0x01;
    resp[6] = 0x00; resp[7] = 0x01;
    resp[8] = 0x00; resp[9] = 0x00;
    resp[10] = 0x00; resp[11] = 0x00;

    uint8_t *ans = resp + question_end;
    ans[0] = 0xC0; ans[1] = 0x0C; /* Pointer to QNAME at offset 12 */
    ans[2] = 0x00; ans[3] = 0x01; /* TYPE A */
    ans[4] = 0x00; ans[5] = 0x01; /* CLASS IN */
    ans[6] = 0x00; ans[7] = 0x00; ans[8] = 0x00; ans[9] = 0x3C; /* TTL 60s */
    ans[10] = 0x00; ans[11] = 0x04; /* RDLENGTH 4 */
    memcpy(ans + 12, &ipv4_be, 4);

    return out_len;
}

static void dns_server_task(void *arg)
{
    (void)arg;
    uint8_t rx_buf[DNS_MAX_PKT_LEN];
    uint8_t tx_buf[DNS_MAX_PKT_LEN + 32];

    while (s_running) {
        struct sockaddr_in client_addr;
        socklen_t addr_len = sizeof(client_addr);
        ssize_t n = recvfrom(s_sock, rx_buf, sizeof(rx_buf), 0,
                             (struct sockaddr *)&client_addr, &addr_len);
        if (n <= 0) {
            if (!s_running) {
                break;
            }
            vTaskDelay(pdMS_TO_TICKS(20));
            continue;
        }
        size_t resp_len = dns_server_build_reply(rx_buf, (size_t)n,
                                                 tx_buf, sizeof(tx_buf),
                                                 s_redirect_ip_be);
        if (resp_len > 0) {
            (void)sendto(s_sock, tx_buf, resp_len, 0,
                         (const struct sockaddr *)&client_addr, addr_len);
        }
    }

    s_task = NULL;
    vTaskDelete(NULL);
}

esp_err_t dns_server_start(uint32_t redirect_ipv4_be)
{
    if (s_running) {
        return ESP_OK;
    }

    int sock = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
    if (sock < 0) {
        ESP_LOGE(TAG, "Failed to create UDP socket");
        return ESP_FAIL;
    }

    struct timeval tv = { .tv_sec = 1, .tv_usec = 0 };
    (void)setsockopt(sock, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));

    struct sockaddr_in bind_addr;
    memset(&bind_addr, 0, sizeof(bind_addr));
    bind_addr.sin_family = AF_INET;
    bind_addr.sin_addr.s_addr = htonl(INADDR_ANY);
    bind_addr.sin_port = htons(DNS_PORT);

    if (bind(sock, (struct sockaddr *)&bind_addr, sizeof(bind_addr)) < 0) {
        ESP_LOGE(TAG, "Failed to bind UDP port 53");
        close(sock);
        return ESP_FAIL;
    }

    s_sock = sock;
    s_redirect_ip_be = redirect_ipv4_be;
    s_running = true;

    BaseType_t ok = xTaskCreate(dns_server_task, "dns_portal", 3072, NULL, 4, &s_task);
    if (ok != pdPASS) {
        s_running = false;
        close(s_sock);
        s_sock = -1;
        return ESP_ERR_NO_MEM;
    }

    ESP_LOGI(TAG, "Captive Portal DNS server started on UDP:53");
    return ESP_OK;
}

void dns_server_stop(void)
{
    if (!s_running) {
        return;
    }
    s_running = false;
    if (s_sock >= 0) {
        close(s_sock);
        s_sock = -1;
    }
    ESP_LOGI(TAG, "Captive Portal DNS server stopped");
}
