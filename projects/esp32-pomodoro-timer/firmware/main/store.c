#include "store.h"

#include <stdio.h>
#include <string.h>

#include "esp_log.h"
#include "esp_random.h"
#include "nvs.h"
#include "nvs_flash.h"

#define KEY_SETTINGS "settings_v1" // bump when settings_t changes layout

static const char *TAG = "store";
static nvs_handle_t nvs;

void store_init(void)
{
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        err = nvs_flash_init();
    }
    ESP_ERROR_CHECK(err);
    ESP_ERROR_CHECK(nvs_open("pomodoro", NVS_READWRITE, &nvs));
}

void store_load(settings_t *s)
{
    size_t size = sizeof *s;
    if (nvs_get_blob(nvs, KEY_SETTINGS, s, &size) != ESP_OK || size != sizeof *s || !settings_valid(s)) {
        ESP_LOGI(TAG, "no stored settings, using defaults");
        settings_defaults(s);
    }
}

void store_save(const settings_t *s)
{
    esp_err_t err = nvs_set_blob(nvs, KEY_SETTINGS, s, sizeof *s);
    if (err == ESP_OK)
        err = nvs_commit(nvs);
    if (err != ESP_OK)
        ESP_LOGE(TAG, "saving settings: %s", esp_err_to_name(err));
}

void store_ap_password(char out[9])
{
    size_t size = 9;
    if (nvs_get_str(nvs, "ap_pass", out, &size) == ESP_OK && strlen(out) == 8)
        return;
    snprintf(out, 9, "%08lu", (unsigned long)(esp_random() % 100000000));
    nvs_set_str(nvs, "ap_pass", out);
    nvs_commit(nvs);
}
