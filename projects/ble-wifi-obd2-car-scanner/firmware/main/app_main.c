#include "can_types.h"
#include "elm327.h"
#include "obd2_pid.h"

#include "driver/gpio.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "nvs_flash.h"

#include <stdint.h>

#define AUTOSCAN_LED_CAN_GPIO GPIO_NUM_7
#define AUTOSCAN_LED_BLE_GPIO GPIO_NUM_8

extern bool autoscan_twai_configure(void *ctx, uint32_t baudrate, bool is_extended);
extern bool autoscan_twai_tx(void *ctx, const can_frame_t *frame, uint32_t timeout_ms);
extern bool autoscan_twai_rx(void *ctx, can_frame_t *frame, uint32_t timeout_ms);
extern uint32_t autoscan_now_ms(void *ctx);
extern void autoscan_bridge_start(elm327_t *elm);

static const char *TAG = "autoscan_main";
static adc_oneshot_unit_handle_t s_adc_handle = NULL;
static elm327_t s_elm;

static uint32_t read_vbat_mv(void *ctx) {
    (void)ctx;
    if (!s_adc_handle) {
        return 12600u;
    }
    int raw = 0;
    if (adc_oneshot_read(s_adc_handle, ADC_CHANNEL_0, &raw) != ESP_OK) {
        return 0u;
    }
    /* ESP32-C3 12-bit ADC at 11dB attenuation (~0..2500mV) */
    uint32_t adc_mv = (uint32_t)(((uint64_t)raw * 2500u) / 4095u);
    return obd2_vbat_mv_from_adc_mv(adc_mv);
}

static void init_gpio_and_adc(void) {
    gpio_config_t io_conf = {
        .pin_bit_mask = (1ULL << AUTOSCAN_LED_CAN_GPIO) | (1ULL << AUTOSCAN_LED_BLE_GPIO),
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    ESP_ERROR_CHECK(gpio_config(&io_conf));
    gpio_set_level(AUTOSCAN_LED_CAN_GPIO, 0);
    gpio_set_level(AUTOSCAN_LED_BLE_GPIO, 0);

    adc_oneshot_unit_init_cfg_t unit_cfg = {.unit_id = ADC_UNIT_1};
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&unit_cfg, &s_adc_handle));
    adc_oneshot_chan_cfg_t ch_cfg = {.bitwidth = ADC_BITWIDTH_12, .atten = ADC_ATTEN_DB_12};
    ESP_ERROR_CHECK(adc_oneshot_config_channel(s_adc_handle, ADC_CHANNEL_0, &ch_cfg));
}

void app_main(void) {
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ESP_ERROR_CHECK(nvs_flash_init());
    }

    init_gpio_and_adc();

    obd2_hal_t hal = {
        .ctx = NULL,
        .can_tx = autoscan_twai_tx,
        .can_rx = autoscan_twai_rx,
        .can_configure = autoscan_twai_configure,
        .read_vbat_mv = read_vbat_mv,
        .now_ms = autoscan_now_ms,
    };

    elm327_init(&s_elm, &hal);
    (void)autoscan_twai_configure(NULL, 500000u, false);

    uint32_t vbat = read_vbat_mv(NULL);
    ESP_LOGI(TAG, "AutoScan OBD2 booted | VBAT=%u.%02uV | CAN=500kbps",
             (unsigned)(vbat / 1000u), (unsigned)((vbat % 1000u) / 10u));

    autoscan_bridge_start(&s_elm);
}
