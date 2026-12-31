/**
 * AirProbe ESP32-S3 Main Application Entrypoint.
 *
 * Orchestrates:
 *   - Hardware safety bring-up (TXS0108E OE held LOW until VREF ADC validated)
 *   - Target VREF periodic monitor (GPIO1 / ADC1_CH0)
 *   - LED status indicators (Power D1, WiFi D2, Trigger D3)
 *   - Trigger / WiFi SoftAP Pair button (SW1 on GPIO14)
 *   - Mutual-exclusion state machine between Logic Analyzer & SWD/JTAG Debug
 *   - OpenOCD remote_bitbang (:3333), CMSIS-DAP (:3334), Dual UART (:4001/:4002), WebSocket (:80)
 *
 * License: MIT (Copyright 2026 Creative Guild Contributors)
 */

#include "ap_config.h"
#include "ap_trigger.h"
#include "ap_remote_bitbang.h"
#include "ap_cmsis_dap.h"
#include "ap_uart_bridge.h"
#include "ap_vref_monitor.h"

#ifdef ESP_PLATFORM
#include "driver/gpio.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "nvs_flash.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

extern void ap_net_start_servers(ap_bitbang_t *bb, ap_cmsis_dap_t *dap);

static const char *TAG = "airprobe_main";
static ap_op_mode_t s_mode = AP_MODE_IDLE;
static ap_bitbang_t s_bitbang;
static ap_cmsis_dap_t s_dap;

static void hal_jtag_write(void *ctx, int tck, int tms, int tdi) {
    (void)ctx;
    gpio_set_level(AP_GPIO_CH1, tck);
    gpio_set_level(AP_GPIO_CH0, tms);
    gpio_set_level(AP_GPIO_CH4, tdi);
}

static void hal_reset_write(void *ctx, int trst, int srst) {
    (void)ctx;
    (void)trst;
    gpio_set_level(AP_GPIO_CH6, srst ? 0 : 1);
}

static int hal_tdo_read(void *ctx) {
    (void)ctx;
    return gpio_get_level(AP_GPIO_CH5);
}

static void hal_trig_led(void *ctx, int on) {
    (void)ctx;
    gpio_set_level(AP_GPIO_LED_TRIG, on ? 1 : 0);
}

void app_main(void) {
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ESP_ERROR_CHECK(nvs_flash_init());
    }

    /* Hold TXS0108E OE LOW during boot until VREF is confirmed safe */
    gpio_set_direction(AP_GPIO_TXS_OE, GPIO_MODE_OUTPUT);
    gpio_set_level(AP_GPIO_TXS_OE, 0);

    gpio_set_direction(AP_GPIO_LED_PWR, GPIO_MODE_OUTPUT);
    gpio_set_direction(AP_GPIO_LED_WIFI, GPIO_MODE_OUTPUT);
    gpio_set_direction(AP_GPIO_LED_TRIG, GPIO_MODE_OUTPUT);
    gpio_set_level(AP_GPIO_LED_PWR, 1);

    ap_bitbang_hal_t bb_hal = {
        .write_jtag = hal_jtag_write,
        .write_reset = hal_reset_write,
        .read_tdo = hal_tdo_read,
        .set_led = hal_trig_led,
        .swd_write_bit = NULL,
        .swd_read_bit = NULL,
        .ctx = NULL,
    };
    ap_bitbang_init(&s_bitbang, &bb_hal);
    ap_dap_init(&s_dap, NULL);

    /* Read target VREF via ADC1_CH0 (GPIO1) */
    adc_oneshot_unit_handle_t adc_handle = NULL;
    adc_oneshot_unit_init_cfg_t adc_cfg = {.unit_id = ADC_UNIT_1};
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&adc_cfg, &adc_handle));
    adc_oneshot_chan_cfg_t chan_cfg = {.bitwidth = ADC_BITWIDTH_12, .atten = ADC_ATTEN_DB_12};
    ESP_ERROR_CHECK(adc_oneshot_config_channel(adc_handle, ADC_CHANNEL_0, &chan_cfg));

    int raw = 0;
    ESP_ERROR_CHECK(adc_oneshot_read(adc_handle, ADC_CHANNEL_0, &raw));
    uint16_t pin_mv = ap_vref_raw12_to_pin_mv((uint16_t)raw, 3100U);
    ap_vref_status_t vref = ap_vref_evaluate(pin_mv);

    ESP_LOGI(TAG, "AirProbe v%s booted | VREF=%umV (%s) | OE=%s",
             AP_FW_VERSION_STR, vref.target_vref_mv, ap_vref_domain_str(vref.domain),
             vref.safe_for_oe ? "SAFE" : "LOCKED");

    if (ap_mode_transition_allowed(s_mode, AP_MODE_LOGIC_ANALYZER, vref.safe_for_oe)) {
        s_mode = AP_MODE_LOGIC_ANALYZER;
        gpio_set_level(AP_GPIO_TXS_OE, 1);
    }

    ap_net_start_servers(&s_bitbang, &s_dap);

    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}
#endif /* ESP_PLATFORM */
