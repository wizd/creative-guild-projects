#ifndef DNS_SERVER_H
#define DNS_SERVER_H

#include <stddef.h>
#include <stdint.h>
#include "esp_err.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Pure RFC1035 A-record reply builder for Captive Portal (host-testable).
 * Redirects any standard query to ipv4_be (network byte order, e.g. 192.168.4.1).
 * Returns response length in bytes, or 0 on malformed request / insufficient buffer. */
size_t dns_server_build_reply(const uint8_t *req, size_t req_len,
                              uint8_t *resp, size_t resp_cap,
                              uint32_t ipv4_be);

esp_err_t dns_server_start(uint32_t redirect_ipv4_be);
void      dns_server_stop(void);

#ifdef __cplusplus
}
#endif

#endif /* DNS_SERVER_H */
