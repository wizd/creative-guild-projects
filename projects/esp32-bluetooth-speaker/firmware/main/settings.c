// SPDX-License-Identifier: MIT
#include "settings.h"

#include <string.h>

#include "esp_log.h"
#include "nvs.h"
#include "nvs_flash.h"
#include "volume.h"

static const char *TAG = "settings";
static nvs_handle_t s_nvs;

void settings_init(void)
{
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_LOGW(TAG, "NVS layout changed, erasing");
        ESP_ERROR_CHECK(nvs_flash_erase());
        err = nvs_flash_init();
    }
    ESP_ERROR_CHECK(err);
    ESP_ERROR_CHECK(nvs_open("speaker", NVS_READWRITE, &s_nvs));
}

static void commit(esp_err_t err, const char *key)
{
    if (err == ESP_OK) {
        err = nvs_commit(s_nvs);
    }
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "saving %s failed: %s", key, esp_err_to_name(err));
    }
}

bool settings_get_peer(uint8_t bda[6])
{
    size_t len = 6;
    return nvs_get_blob(s_nvs, "peer", bda, &len) == ESP_OK && len == 6;
}

void settings_set_peer(const uint8_t bda[6])
{
    uint8_t old[6];
    if (settings_get_peer(old) && memcmp(old, bda, 6) == 0) {
        return;
    }
    commit(nvs_set_blob(s_nvs, "peer", bda, 6), "peer");
}

uint8_t settings_get_volume(void)
{
    uint8_t v = VOLUME_DEFAULT;
    nvs_get_u8(s_nvs, "volume", &v);
    return v > VOLUME_MAX ? VOLUME_MAX : v;
}

void settings_set_volume(uint8_t volume)
{
    if (volume != settings_get_volume()) {
        commit(nvs_set_u8(s_nvs, "volume", volume), "volume");
    }
}
