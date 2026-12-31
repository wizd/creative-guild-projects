#include "app_state.h"
#include "display_task.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"
#include "ota_service.h"
#include "sdkconfig.h"
#include "web_server.h"
#include "wifi_manager.h"

static const char *TAG = "guild16";

static void clear_boot_counter_task(void *arg)
{
    (void)arg;
    /* If device stays powered for >= 5 seconds, clear rapid power-cycle counter */
    vTaskDelay(pdMS_TO_TICKS(5000));
    app_state_clear_boot_counter();
    /* Confirm OTA firmware healthy once all subsystems have survived 5s uptime */
    ota_service_mark_app_valid();
    vTaskDelete(NULL);
}

void app_main(void)
{
    ESP_LOGI(TAG, "=== GUILD 16 WiFi Pixel Clock (ESP32-S3, ESP-IDF 5.x) ===");

    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);

    ESP_ERROR_CHECK(app_state_init());

    bool force_ap = false;
#ifdef CONFIG_GUILD16_RAPID_POWERCYCLE_RESET
    uint8_t boot_cnt = app_state_bump_boot_counter();
    if (boot_cnt >= 3u) {
        ESP_LOGW(TAG, "3x rapid power-cycle detected: forcing AP provisioning mode");
        force_ap = true;
        app_state_clear_boot_counter();
    }
#endif

    ESP_ERROR_CHECK(display_task_start());
    ESP_ERROR_CHECK(wifi_manager_start(force_ap));
    ESP_ERROR_CHECK(web_server_start());

    xTaskCreate(clear_boot_counter_task, "boot_guard", 2048, NULL, 2, NULL);
}
