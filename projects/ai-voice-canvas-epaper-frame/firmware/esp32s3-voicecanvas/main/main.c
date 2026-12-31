#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "board_config.h"
#include "epd_7in3_spectra6.h"
#include "http_client.h"
#include "i2s_recorder.h"
#include "pcf8563_rtc.h"
#include "voicecanvas_protocol.h"

#include "driver/gpio.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_event.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_sleep.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "nvs_flash.h"

static const char *TAG = "voicecanvas";
static RTC_DATA_ATTR char s_last_etag[80] = {0};

#define WIFI_CONNECTED_BIT BIT0
#define WIFI_FAIL_BIT      BIT1
static EventGroupHandle_t s_wifi_events;
static int s_wifi_retries = 0;

static void wifi_event_handler(void *arg, esp_event_base_t base, int32_t id, void *data) {
    (void)arg;
    (void)data;
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START) {
        esp_wifi_connect();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        if (s_wifi_retries++ < 4) {
            esp_wifi_connect();
        } else {
            xEventGroupSetBits(s_wifi_events, WIFI_FAIL_BIT);
        }
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        xEventGroupSetBits(s_wifi_events, WIFI_CONNECTED_BIT);
    }
}

static esp_err_t wifi_connect_once(int *out_rssi) {
    s_wifi_events = xEventGroupCreate();
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    esp_netif_create_default_wifi_sta();

    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, &wifi_event_handler, NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, &wifi_event_handler, NULL));

    wifi_config_t wcfg = {0};
    strncpy((char *)wcfg.sta.ssid, CONFIG_VC_WIFI_SSID, sizeof(wcfg.sta.ssid) - 1);
    strncpy((char *)wcfg.sta.password, CONFIG_VC_WIFI_PASSWORD, sizeof(wcfg.sta.password) - 1);
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &wcfg));
    ESP_ERROR_CHECK(esp_wifi_start());

    EventBits_t bits = xEventGroupWaitBits(s_wifi_events, WIFI_CONNECTED_BIT | WIFI_FAIL_BIT,
                                           pdFALSE, pdFALSE, pdMS_TO_TICKS(15000));
    if ((bits & WIFI_CONNECTED_BIT) == 0) {
        ESP_LOGE(TAG, "Wi-Fi connection failed");
        return ESP_FAIL;
    }

    wifi_ap_record_t ap = {0};
    if (esp_wifi_sta_get_ap_info(&ap) == ESP_OK && out_rssi) {
        *out_rssi = ap.rssi;
    }
    return ESP_OK;
}

static uint16_t read_battery_mv(void) {
    adc_oneshot_unit_handle_t adc = NULL;
    adc_oneshot_unit_init_cfg_t unit_cfg = { .unit_id = ADC_UNIT_1 };
    if (adc_oneshot_new_unit(&unit_cfg, &adc) != ESP_OK) return 3850;

    adc_oneshot_chan_cfg_t chan_cfg = {
        .bitwidth = ADC_BITWIDTH_12,
        .atten = ADC_ATTEN_DB_12,
    };
    adc_oneshot_config_channel(adc, ADC_CHANNEL_0, &chan_cfg);

    int raw = 0;
    adc_oneshot_read(adc, ADC_CHANNEL_0, &raw);
    adc_oneshot_del_unit(adc);

    /* 12-bit ADC (~3100mV full scale) x 2.0 (1M/1M divider) */
    return (uint16_t)((raw * 3100U * 2U) / 4095U);
}

static void enter_ultra_low_power_sleep(uint32_t sleep_seconds) {
    esp_wifi_stop();
    gpio_set_level(VC_PIN_LED_STAT, 0);

    /* Program external PCF8563 hardware timer (0.25 uA) + fallback internal timer */
    pcf8563_schedule_wakeup(sleep_seconds);
    esp_sleep_enable_timer_wakeup((uint64_t)sleep_seconds * 1000000ULL);

    /* Enable EXT1 wake on EITHER PTT button (GPIO5 LOW) OR PCF8563 /INT (GPIO4 LOW) */
    uint64_t wake_mask = (1ULL << VC_PIN_PTT_BTN) | (1ULL << VC_PIN_RTC_INT);
    esp_sleep_enable_ext1_wakeup(wake_mask, ESP_EXT1_WAKEUP_ANY_LOW);

    ESP_LOGI(TAG, "Entering deep sleep for %lu s (wake: PTT GPIO%d or RTC GPIO%d)",
             (unsigned long)sleep_seconds, VC_PIN_PTT_BTN, VC_PIN_RTC_INT);
    esp_deep_sleep_start();
}

void app_main(void) {
    ESP_ERROR_CHECK(nvs_flash_init());

    gpio_set_direction(VC_PIN_LED_STAT, GPIO_MODE_OUTPUT);
    gpio_set_level(VC_PIN_LED_STAT, 1);
    gpio_set_direction(VC_PIN_PTT_BTN, GPIO_MODE_INPUT);
    gpio_set_pull_mode(VC_PIN_PTT_BTN, GPIO_PULLUP_ONLY);

    pcf8563_init();

    /* Determine wake reason */
    esp_sleep_wakeup_cause_t cause = esp_sleep_get_wakeup_cause();
    uint64_t ext1_status = esp_sleep_get_ext1_wakeup_status();
    bool is_ptt_wake = (cause == ESP_SLEEP_WAKEUP_EXT1) && ((ext1_status & (1ULL << VC_PIN_PTT_BTN)) != 0);
    const char *wake_reason = is_ptt_wake ? "ptt_voice"
                            : (cause == ESP_SLEEP_WAKEUP_EXT1 || cause == ESP_SLEEP_WAKEUP_TIMER) ? "rtc_timer"
                            : "power_on";
    ESP_LOGI(TAG, "VoiceCanvas v%s booted (reason=%s)", VC_FIRMWARE_VERSION, wake_reason);

    /* Step 1: If woken by bottom PTT button, capture voice immediately before Wi-Fi overhead */
    uint8_t *wav_buf = NULL;
    size_t wav_len = 0;
    if (is_ptt_wake) {
        if (i2s_record_ptt_wav(CONFIG_VC_MAX_RECORD_SEC, &wav_buf, &wav_len) != ESP_OK) {
            ESP_LOGW(TAG, "Voice capture failed, falling back to normal frame poll");
        }
    }

    uint16_t bat_mv = read_battery_mv();
    uint8_t bat_pct = vc_lipo_mv_to_percent(bat_mv);
    uint32_t sleep_seconds = CONFIG_VC_DEFAULT_SLEEP_SEC;

    /* Step 2: Connect Wi-Fi and sync with self-hosted VoiceCanvas server */
    int rssi = -60;
    if (wifi_connect_once(&rssi) == ESP_OK) {
        vc_http_post_telemetry(bat_mv, bat_pct, rssi, wake_reason);

        bool need_download = false;
        char next_etag[80] = {0};

        if (wav_buf && wav_len > VC_WAV_HEADER_BYTES) {
            if (vc_http_upload_voice_wav(wav_buf, wav_len, &sleep_seconds) == ESP_OK) {
                need_download = true;
                s_last_etag[0] = '\0'; /* Force fresh pull of newly generated voice artwork */
            }
            free(wav_buf);
            wav_buf = NULL;
        } else {
            vc_poll_result_t poll = {0};
            if (vc_http_poll_next_frame(s_last_etag, &poll) == ESP_OK) {
                sleep_seconds = poll.sleep_seconds;
                need_download = poll.has_update;
                strncpy(next_etag, poll.etag, sizeof(next_etag) - 1);
            }
        }

        /* Step 3: Download 192,016-byte .epd6 bitmap into PSRAM, verify CRC32, and refresh 7.3" E-Ink */
        if (need_download) {
            uint8_t *epd_buf = heap_caps_malloc(VC_EPD_TOTAL_BYTES, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
            if (epd_buf) {
                size_t got = 0;
                if (vc_http_download_epd6(epd_buf, VC_EPD_TOTAL_BYTES, &got) == ESP_OK) {
                    vc_epd6_header_t hdr = {0};
                    vc_proto_err_t perr = vc_epd6_parse_and_verify(epd_buf, got, &hdr);
                    if (perr == VC_PROTO_OK) {
                        ESP_LOGI(TAG, "Verified .epd6 (%ux%u, CRC32=0x%08lx)",
                                 hdr.width, hdr.height, (unsigned long)hdr.payload_crc32);
                        if (epd_init_and_power_on() == ESP_OK) {
                            if (epd_display_packed_frame(epd_buf + VC_EPD_HEADER_BYTES, hdr.payload_bytes) == ESP_OK &&
                                next_etag[0] != '\0') {
                                strncpy(s_last_etag, next_etag, sizeof(s_last_etag) - 1);
                            }
                            epd_deep_sleep_and_power_off();
                        }
                    } else {
                        ESP_LOGE(TAG, ".epd6 validation failed (err=%d, got=%u bytes)", (int)perr, (unsigned)got);
                    }
                }
                free(epd_buf);
            }
        }
    }

    if (wav_buf) free(wav_buf);

    /* Step 4: Cut all peripherals and return to ~18 uA deep sleep */
    enter_ultra_low_power_sleep(sleep_seconds);
}
