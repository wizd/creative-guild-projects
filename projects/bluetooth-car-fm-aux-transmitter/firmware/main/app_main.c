/**
 * FM-Link Car — ESP-IDF v5.x Application Entrypoint (ESP32-WROOM-32E)
 *
 * Bridges Classic Bluetooth A2DP Sink + AVRCP 1.6 -> I2S PCM5102A DAC ->
 *   1. Galvanically Isolated 3.5mm AUX Line-Out (auto-detect on GPIO34)
 *   2. QN8027 / KT0803L Compliant Micro-Power Stereo FM + RDS Transmitter (I2C0)
 * Plus 12V/24V Battery Voltage ADC Monitor (GPIO35), 1.3" SH1106 OLED (I2C0),
 * Blind-Operation EC11 Rotary Encoder (GPIO32/33/27), and USB-C WebSerial Config.
 *
 * License: MIT (Copyright 2026 Creative Guild Contributors)
 */

#include <stdio.h>
#include <string.h>

#include "driver/gpio.h"
#include "driver/i2c.h"
#include "driver/i2s_std.h"
#include "driver/uart.h"
#include "esp_a2dp_api.h"
#include "esp_avrc_api.h"
#include "esp_bt.h"
#include "esp_bt_device.h"
#include "esp_bt_main.h"
#include "esp_gap_bt_api.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs.h"
#include "nvs_flash.h"

#include "fmlink_core.h"

#define TAG "FM_LINK_CAR"

/* Hardware Pinout (Matches hardware/kicad/fm-link-car.kicad_sch Rev 1.0) */
#define PIN_I2S_BCK   GPIO_NUM_26
#define PIN_I2S_LCK   GPIO_NUM_25
#define PIN_I2S_DIN   GPIO_NUM_22
#define PIN_I2C_SDA   GPIO_NUM_18
#define PIN_I2C_SCL   GPIO_NUM_19
#define PIN_AUX_DET   GPIO_NUM_34
#define PIN_VBAT_ADC  GPIO_NUM_35
#define PIN_ENC_A     GPIO_NUM_32
#define PIN_ENC_B     GPIO_NUM_33
#define PIN_ENC_SW    GPIO_NUM_27

#define QN8027_I2C_ADDR  0x2C
#define OLED_I2C_ADDR    0x3C

static fmlink_device_state_t g_dev;
static i2s_chan_handle_t g_i2s_tx = NULL;

static esp_err_t i2c_write_reg(uint8_t addr, uint8_t reg, uint8_t val) {
    uint8_t buf[2] = {reg, val};
    return i2c_master_write_to_device(I2C_NUM_0, addr, buf, sizeof(buf), pdMS_TO_TICKS(50));
}

static void qn8027_apply_state(const fmlink_device_state_t *dev) {
    qn8027_regs_t r;
    if (!qn8027_calc_regs(dev->store.current_freq_khz,
                          QN8027_PAC_MAX_SAFE,
                          dev->store.stereo,
                          dev->store.preemphasis_us,
                          &r)) {
        return;
    }
    /* Mute FM carrier when AUX is inserted in AUTO_AUX or AUX_ONLY mode */
    bool mute_fm = (dev->store.output_mode == OUTPUT_AUX_ONLY) ||
                   (dev->store.output_mode == OUTPUT_AUTO_AUX && dev->aux_plugged);
    uint8_t sys_val = mute_fm ? (uint8_t)(r.reg_system_00 & ~0x20U) : r.reg_system_00;

    i2c_write_reg(QN8027_I2C_ADDR, 0x00, sys_val);
    i2c_write_reg(QN8027_I2C_ADDR, 0x01, r.reg_ch1_01);
    i2c_write_reg(QN8027_I2C_ADDR, 0x02, r.reg_gplt_02);
    i2c_write_reg(QN8027_I2C_ADDR, 0x04, r.reg_pac_04);
    ESP_LOGI(TAG, "QN8027 tuned %.1f MHz (CH=%u, PAC=0x%02X, FM=%s)",
             r.freq_khz / 1000.0, r.ch, r.reg_pac_04, mute_fm ? "MUTED/AUX" : "TX");
}

static void qn8027_broadcast_rds_cycle(const fmlink_rds_config_t *rds) {
    if (!rds->enabled) {
        return;
    }
    fmlink_rds_group_t grp;
    for (uint8_t seg = 0; seg < 4U; seg++) {
        if (fmlink_rds_build_group_0a(rds, seg, &grp)) {
            for (uint8_t b = 0; b < 8U; b++) {
                i2c_write_reg(QN8027_I2C_ADDR, (uint8_t)(0x08U + b), grp.bytes[b]);
            }
        }
    }
}

static void a2dp_data_cb(const uint8_t *data, uint32_t len) {
    if (g_i2s_tx != NULL && data != NULL && len > 0U) {
        size_t written = 0;
        i2s_channel_write(g_i2s_tx, data, len, &written, pdMS_TO_TICKS(20));
    }
}

static void avrc_ct_cb(esp_avrc_ct_cb_event_t event, esp_avrc_ct_cb_param_t *param) {
    if (event == ESP_AVRC_CT_METADATA_RSP_EVT && param->meta_rsp.attr_id == ESP_AVRC_MD_ATTR_TITLE) {
        size_t copy_len = param->meta_rsp.attr_length;
        if (copy_len >= sizeof(g_dev.avrcp_track)) {
            copy_len = sizeof(g_dev.avrcp_track) - 1U;
        }
        memcpy(g_dev.avrcp_track, param->meta_rsp.attr_text, copy_len);
        g_dev.avrcp_track[copy_len] = '\0';
        if (g_dev.rds.mirror_avrcp) {
            fmlink_rds_sanitize_rt(g_dev.avrcp_track, g_dev.rds.rt);
        }
        ESP_LOGI(TAG, "AVRCP Track: %s", g_dev.avrcp_track);
    }
}

static void a2dp_event_cb(esp_a2d_cb_event_t event, esp_a2d_cb_param_t *param) {
    if (event == ESP_A2D_CONNECTION_STATE_EVT) {
        uint32_t now_ms = (uint32_t)(esp_timer_get_time() / 1000ULL);
        if (param->conn_stat.state == ESP_A2D_CONNECTION_STATE_CONNECTED) {
            fmlink_bt_on_connect(&g_dev.bt, param->conn_stat.remote_bda);
            nvs_handle_t h;
            if (nvs_open("fmlink", NVS_READWRITE, &h) == ESP_OK) {
                nvs_set_blob(h, "last_mac", param->conn_stat.remote_bda, 6);
                nvs_commit(h);
                nvs_close(h);
            }
            ESP_LOGI(TAG, "Bluetooth A2DP connected");
        } else if (param->conn_stat.state == ESP_A2D_CONNECTION_STATE_DISCONNECTED) {
            fmlink_bt_on_disconnect(&g_dev.bt, now_ms);
            ESP_LOGW(TAG, "Bluetooth A2DP disconnected, auto-reconnect armed");
        }
    }
}

static void serial_config_task(void *arg) {
    (void)arg;
    char rx_line[256];
    char tx_resp[384];
    size_t pos = 0;
    while (1) {
        uint8_t ch = 0;
        int n = uart_read_bytes(UART_NUM_0, &ch, 1, pdMS_TO_TICKS(100));
        if (n > 0) {
            if (ch == '\n' || ch == '\r') {
                if (pos > 0) {
                    rx_line[pos] = '\0';
                    if (fmlink_serial_handle_line(&g_dev, rx_line, tx_resp, sizeof(tx_resp))) {
                        qn8027_apply_state(&g_dev);
                    }
                    uart_write_bytes(UART_NUM_0, tx_resp, strlen(tx_resp));
                    pos = 0;
                }
            } else if (pos + 1 < sizeof(rx_line)) {
                rx_line[pos++] = (char)ch;
            }
        }
    }
}

static void system_supervisor_task(void *arg) {
    (void)arg;
    while (1) {
        uint32_t now_ms = (uint32_t)(esp_timer_get_time() / 1000ULL);
        bool aux_now = (gpio_get_level(PIN_AUX_DET) == 0);
        if (aux_now != g_dev.aux_plugged) {
            g_dev.aux_plugged = aux_now;
            qn8027_apply_state(&g_dev);
        }
        if (fmlink_bt_tick(&g_dev.bt, now_ms) && g_dev.bt.has_last_mac) {
            ESP_LOGI(TAG, "Auto-reconnecting to last paired Bluetooth device (attempt %u)", g_dev.bt.retry_count);
            esp_a2d_sink_connect(g_dev.bt.last_mac);
        }
        qn8027_broadcast_rds_cycle(&g_dev.rds);
        vTaskDelay(pdMS_TO_TICKS(500));
    }
}

void app_main(void) {
    ESP_ERROR_CHECK(nvs_flash_init());
    fmlink_device_init(&g_dev);

    /* Restore last paired Bluetooth MAC and 3-slot presets from NVS if valid */
    nvs_handle_t h;
    if (nvs_open("fmlink", NVS_READONLY, &h) == ESP_OK) {
        fmlink_preset_store_t saved;
        size_t sz = sizeof(saved);
        if (nvs_get_blob(h, "presets", &saved, &sz) == ESP_OK && fmlink_presets_validate(&saved)) {
            g_dev.store = saved;
        }
        uint8_t mac[6];
        size_t mac_sz = sizeof(mac);
        if (nvs_get_blob(h, "last_mac", mac, &mac_sz) == ESP_OK && mac_sz == 6) {
            fmlink_bt_init(&g_dev.bt, mac, true);
        }
        nvs_close(h);
    }

    /* Configure I2C0 for QN8027 FM TX & 1.3" SH1106 OLED */
    i2c_config_t i2c_cfg = {
        .mode = I2C_MODE_MASTER,
        .sda_io_num = PIN_I2C_SDA,
        .scl_io_num = PIN_I2C_SCL,
        .sda_pullup_en = GPIO_PULLUP_ENABLE,
        .scl_pullup_en = GPIO_PULLUP_ENABLE,
        .master.clk_speed = 400000,
    };
    ESP_ERROR_CHECK(i2c_param_config(I2C_NUM_0, &i2c_cfg));
    ESP_ERROR_CHECK(i2c_driver_install(I2C_NUM_0, I2C_MODE_MASTER, 0, 0, 0));

    /* Configure I2S Standard Master for PCM5102A Audio DAC (44.1kHz 16-bit Stereo) */
    i2s_chan_config_t chan_cfg = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
    ESP_ERROR_CHECK(i2s_new_channel(&chan_cfg, &g_i2s_tx, NULL));
    i2s_std_config_t std_cfg = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(44100),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO),
        .gpio_cfg = {.mclk = I2S_GPIO_UNUSED, .bclk = PIN_I2S_BCK, .ws = PIN_I2S_LCK, .dout = PIN_I2S_DIN, .din = I2S_GPIO_UNUSED},
    };
    ESP_ERROR_CHECK(i2s_channel_init_std_mode(g_i2s_tx, &std_cfg));
    ESP_ERROR_CHECK(i2s_channel_enable(g_i2s_tx));

    /* Initialize Classic Bluetooth A2DP Sink + AVRCP Controller */
    esp_bt_controller_config_t bt_cfg = BT_CONTROLLER_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_bt_controller_init(&bt_cfg));
    ESP_ERROR_CHECK(esp_bt_controller_enable(ESP_BT_MODE_CLASSIC_BT));
    ESP_ERROR_CHECK(esp_bluedroid_init());
    ESP_ERROR_CHECK(esp_bluedroid_enable());
    esp_bt_dev_set_device_name("FM-Link Car");
    esp_avrc_ct_init();
    esp_avrc_ct_register_callback(avrc_ct_cb);
    esp_a2d_register_callback(a2dp_event_cb);
    esp_a2d_sink_register_data_callback(a2dp_data_cb);
    esp_a2d_sink_init();
    esp_bt_gap_set_scan_mode(ESP_BT_CONNECTABLE, ESP_BT_GENERAL_DISCOVERABLE);

    qn8027_apply_state(&g_dev);

    xTaskCreate(serial_config_task, "serial_cfg", 4096, NULL, 5, NULL);
    xTaskCreate(system_supervisor_task, "supervisor", 4096, NULL, 4, NULL);
    ESP_LOGI(TAG, "FM-Link Car ready (FW v1.0, MIT Open-Source)");
}
