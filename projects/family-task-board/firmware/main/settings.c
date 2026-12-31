#include "settings.h"

#include "nvs.h"
#include "nvs_flash.h"

static nvs_handle_t nvs;

void settings_init(void)
{
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        err = nvs_flash_init();
    }
    ESP_ERROR_CHECK(err);
    ESP_ERROR_CHECK(nvs_open("board", NVS_READWRITE, &nvs));
}

static bool load(const char *key, void *out, size_t size)
{
    size_t len = size;
    // 结构体改了大小，旧数据就作废
    return nvs_get_blob(nvs, key, out, &len) == ESP_OK && len == size;
}

static void save(const char *key, const void *data, size_t size)
{
    ESP_ERROR_CHECK(nvs_set_blob(nvs, key, data, size));
    ESP_ERROR_CHECK(nvs_commit(nvs));
}

bool settings_load(settings_t *out) { return load("config", out, sizeof *out); }
void settings_save(const settings_t *s) { save("config", s, sizeof *s); }
bool settings_load_touch(touch_matrix_t *out) { return load("touch", out, sizeof *out); }
void settings_save_touch(const touch_matrix_t *m) { save("touch", m, sizeof *m); }

void settings_erase(void)
{
    ESP_ERROR_CHECK(nvs_erase_all(nvs));
    ESP_ERROR_CHECK(nvs_commit(nvs));
}
