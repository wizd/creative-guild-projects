#include "board.h"
#include "nvs.h"
#include "esp_log.h"
#include <string.h>

static const char *TAG = "airtally_nvs";

void airtally_nvs_load(airtally_device_cfg_t *cfg) {
    memset(cfg, 0, sizeof(*cfg));
    tally_config_default(&cfg->tally, 1);
    strncpy(cfg->host, "192.168.1.100", sizeof(cfg->host) - 1);
    cfg->port = 4455;
    cfg->protocol = 0;

    nvs_handle_t h;
    if (nvs_open("airtally", NVS_READONLY, &h) != ESP_OK) {
        ESP_LOGI(TAG, "No saved NVS config; loaded defaults (CAM1, OBS WS v5 :4455)");
        return;
    }
    size_t sz = sizeof(*cfg);
    if (nvs_get_blob(h, "cfg", cfg, &sz) != ESP_OK || sz != sizeof(*cfg)) {
        tally_config_default(&cfg->tally, 1);
    }
    nvs_close(h);
}

void airtally_nvs_save(const airtally_device_cfg_t *cfg) {
    nvs_handle_t h;
    if (nvs_open("airtally", NVS_READWRITE, &h) != ESP_OK) return;
    nvs_set_blob(h, "cfg", cfg, sizeof(*cfg));
    nvs_commit(h);
    nvs_close(h);
}
