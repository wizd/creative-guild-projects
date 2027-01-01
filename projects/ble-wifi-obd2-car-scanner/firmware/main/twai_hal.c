#include "can_types.h"
#include "driver/gpio.h"
#include "driver/twai.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#define AUTOSCAN_CAN_TX_GPIO GPIO_NUM_4
#define AUTOSCAN_CAN_RX_GPIO GPIO_NUM_5
#define AUTOSCAN_LED_CAN_GPIO GPIO_NUM_7

static const char *TAG = "twai_hal";
static bool s_twai_installed = false;

static void pulse_can_led(bool on) {
    gpio_set_level(AUTOSCAN_LED_CAN_GPIO, on ? 1 : 0);
}

bool autoscan_twai_configure(void *ctx, uint32_t baudrate, bool is_extended) {
    (void)ctx;
    (void)is_extended;

    if (s_twai_installed) {
        (void)twai_stop();
        (void)twai_driver_uninstall();
        s_twai_installed = false;
    }

    twai_general_config_t g_config = TWAI_GENERAL_CONFIG_DEFAULT(
        AUTOSCAN_CAN_TX_GPIO, AUTOSCAN_CAN_RX_GPIO, TWAI_MODE_NORMAL
    );
    g_config.rx_queue_len = 32;
    g_config.tx_queue_len = 16;

    twai_timing_config_t t_config =
        (baudrate == 250000u) ? (twai_timing_config_t)TWAI_TIMING_CONFIG_250KBITS()
                              : (twai_timing_config_t)TWAI_TIMING_CONFIG_500KBITS();
    twai_filter_config_t f_config = TWAI_FILTER_CONFIG_ACCEPT_ALL();

    if (twai_driver_install(&g_config, &t_config, &f_config) != ESP_OK) {
        ESP_LOGE(TAG, "TWAI install failed");
        return false;
    }
    if (twai_start() != ESP_OK) {
        ESP_LOGE(TAG, "TWAI start failed");
        (void)twai_driver_uninstall();
        return false;
    }

    s_twai_installed = true;
    ESP_LOGI(TAG, "TWAI configured: %u bps", (unsigned)baudrate);
    return true;
}

bool autoscan_twai_tx(void *ctx, const can_frame_t *frame, uint32_t timeout_ms) {
    (void)ctx;
    if (!s_twai_installed || !frame) {
        return false;
    }
    twai_message_t msg = {0};
    msg.identifier = frame->id;
    msg.extd = frame->is_extended ? 1 : 0;
    msg.data_length_code = frame->dlc;
    for (uint8_t i = 0; i < frame->dlc && i < 8; ++i) {
        msg.data[i] = frame->data[i];
    }
    pulse_can_led(true);
    esp_err_t err = twai_transmit(&msg, pdMS_TO_TICKS(timeout_ms));
    pulse_can_led(false);
    return err == ESP_OK;
}

bool autoscan_twai_rx(void *ctx, can_frame_t *frame, uint32_t timeout_ms) {
    (void)ctx;
    if (!s_twai_installed || !frame) {
        return false;
    }
    twai_message_t msg = {0};
    if (twai_receive(&msg, pdMS_TO_TICKS(timeout_ms)) != ESP_OK) {
        return false;
    }
    pulse_can_led(true);
    frame->id = msg.identifier;
    frame->is_extended = (msg.extd != 0);
    frame->dlc = msg.data_length_code;
    for (uint8_t i = 0; i < frame->dlc && i < 8; ++i) {
        frame->data[i] = msg.data[i];
    }
    pulse_can_led(false);
    return true;
}

uint32_t autoscan_now_ms(void *ctx) {
    (void)ctx;
    return (uint32_t)(esp_timer_get_time() / 1000LL);
}
