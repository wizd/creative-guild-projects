#include "board.h"
#include "display.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_ota_ops.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "http.h"
#include "i2c_bus.h"
#include "mdns.h"
#include "mqtt.h"
#include "net.h"
#include "sensors.h"
#include "settings.h"
#include "state.h"

static const char *TAG = "envmon";
#define CONFIRM_TIMEOUT_S 300

static void start_mdns(void)
{
    /* not fatal: the device stays reachable by IP address */
    if (mdns_init() != ESP_OK || mdns_hostname_set(settings.hostname) != ESP_OK) {
        ESP_LOGE(TAG, "mDNS failed");
        return;
    }
    mdns_instance_name_set(device_id);
    mdns_txt_item_t txt[] = {{"path", "/"}, {"id", device_id}};
    mdns_service_add(NULL, "_http", "_tcp", 80, txt, 2);
}

/* After an OTA the bootloader falls back to the old image unless the new one proves that it
 * samples, serves HTTP and can be reached again for the next update. */
static void confirm_update(void)
{
    esp_ota_img_states_t st;
    if (esp_ota_get_state_partition(esp_ota_get_running_partition(), &st) != ESP_OK || st != ESP_OTA_IMG_PENDING_VERIFY) return;
    ESP_LOGW(TAG, "new firmware on probation");
    while (uptime_s() < CONFIRM_TIMEOUT_S) {
        if (state_get().cycles >= 10 && (net_up() || net_ap_active())) {
            ESP_ERROR_CHECK(esp_ota_mark_app_valid_cancel_rollback());
            ESP_LOGI(TAG, "firmware confirmed");
            return;
        }
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
    ESP_LOGE(TAG, "self-test failed, rolling back");
    esp_ota_mark_app_invalid_rollback_and_reboot();
}

void app_main(void)
{
    settings_load();
    state_init();
#ifndef CONFIG_ENVMON_SIM
    ESP_ERROR_CHECK(i2c_bus_init(PIN_I2C_SDA, PIN_I2C_SCL));
#endif
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    sensors_start();
    net_start();
    start_mdns();
    ESP_ERROR_CHECK(http_start());
    mqtt_start();
#ifndef CONFIG_ENVMON_SIM
    display_start();
#endif
    confirm_update();
}
