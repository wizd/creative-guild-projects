#ifndef MOCK_ESP_ERR_H
#define MOCK_ESP_ERR_H

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

typedef int esp_err_t;

#define ESP_OK                     0
#define ESP_FAIL                  -1
#define ESP_ERR_NO_MEM             0x101
#define ESP_ERR_INVALID_ARG        0x102
#define ESP_ERR_INVALID_STATE      0x103
#define ESP_ERR_NOT_FOUND          0x105
#define ESP_ERR_TIMEOUT            0x107
#define ESP_ERR_NVS_NOT_FOUND      0x1102
#define ESP_ERR_NVS_NO_FREE_PAGES  0x110D
#define ESP_ERR_NVS_NEW_VERSION_FOUND 0x1110

static inline const char *esp_err_to_name(esp_err_t err)
{
    switch (err) {
    case ESP_OK: return "ESP_OK";
    case ESP_FAIL: return "ESP_FAIL";
    case ESP_ERR_NO_MEM: return "ESP_ERR_NO_MEM";
    case ESP_ERR_INVALID_ARG: return "ESP_ERR_INVALID_ARG";
    case ESP_ERR_INVALID_STATE: return "ESP_ERR_INVALID_STATE";
    case ESP_ERR_NOT_FOUND: return "ESP_ERR_NOT_FOUND";
    case ESP_ERR_TIMEOUT: return "ESP_ERR_TIMEOUT";
    default: return "ESP_ERR_UNKNOWN";
    }
}

#define ESP_ERROR_CHECK(x) do { \
    esp_err_t _rc = (x); \
    if (_rc != ESP_OK) { \
        fprintf(stderr, "ESP_ERROR_CHECK failed: %d\n", _rc); \
        abort(); \
    } \
} while (0)

#endif
