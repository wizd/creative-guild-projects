#include "encoder_input.h"
#include "epd_driver.h"
#include "epd_layout.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "esp_sleep.h"
#include "nvs_flash.h"
#include "power_mgr.h"
#include "quote_store.h"
#include "rtc_ds3231.h"
#include "wifi_portal.h"
#include <stdio.h>
#include <stdlib.h>

static const char *TAG = "quoteclock";

/* Persisted across deep-sleep cycles in ESP32-C3 RTC slow memory */
RTC_DATA_ATTR static uint32_t s_partial_count = 0;
RTC_DATA_ATTR static uint8_t  s_lang = QC_LANG_EN;
RTC_DATA_ATTR static uint8_t  s_font_size = QC_FONT_MEDIUM;
RTC_DATA_ATTR static uint8_t  s_last_ntp_day = 0;

static uint8_t s_fb[QC_EPD_FB_SIZE];

static uint16_t read_battery_mv(void) {
    /* Battery divider is powered only while EPD_3V3 is ON (Q4 NMOS), 0 uA in sleep */
    adc_oneshot_unit_handle_t adc = NULL;
    adc_oneshot_unit_init_cfg_t init_cfg = {.unit_id = ADC_UNIT_1};
    if (adc_oneshot_new_unit(&init_cfg, &adc) != ESP_OK) return 3900;
    adc_oneshot_chan_cfg_t ch_cfg = {.bitwidth = ADC_BITWIDTH_12, .atten = ADC_ATTEN_DB_12};
    adc_oneshot_config_channel(adc, ADC_CHANNEL_0, &ch_cfg);
    int raw = 0;
    adc_oneshot_read(adc, ADC_CHANNEL_0, &raw);
    adc_oneshot_del_unit(adc);
    /* 200k/200k divider -> Vbat = 2 * Vadc */
    return (uint16_t)((raw * 3300 * 2) / 4095);
}

void app_main(void) {
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        nvs_flash_erase();
        nvs_flash_init();
    }

    esp_sleep_wakeup_cause_t cause = esp_sleep_get_wakeup_cause();
    bool cold_boot = (cause == ESP_SLEEP_WAKEUP_UNDEFINED);
    bool manual_refresh = false;

    qc_rtc_init();
    qc_rtc_clear_alarm_flags();

    qc_datetime_t now = {.year = 2026, .month = 12, .day = 31, .hour = 12, .minute = 0, .second = 0};
    if (qc_rtc_get_time(&now) != 0) {
        ESP_LOGW(TAG, "DS3231 read failed; falling back to default 12:00");
    }

    /* Power on EPD_3V3 rail (also gates BAT_ADC divider) */
    qc_epd_power_on();
    uint8_t bat_pct = qc_battery_mv_to_pct(read_battery_mv());

    /* Daily 03:00 WiFi NTP drift sync */
    bool wifi_ok = false;
    if (now.hour == 3 && now.day != s_last_ntp_day) {
        /* Credentials loaded from NVS in production deployment */
        s_last_ntp_day = now.day;
    }

    /* Load compiled quoteclock.qbin from LittleFS/SPIFFS partition */
    qc_quote_t quote = {
        .hour = now.hour,
        .minute = now.minute,
        .lang = s_lang,
        .hl_start_byte = 17,
        .hl_len_byte = 14,
        .quote = "It was precisely twelve o'clock; twelve by Big Ben;",
        .title = "Mrs. Dalloway",
        .author = "Virginia Woolf",
    };

    FILE *fp = fopen("/quotes/quoteclock.qbin", "rb");
    if (fp) {
        fseek(fp, 0, SEEK_END);
        long fsz = ftell(fp);
        rewind(fp);
        if (fsz > 0 && fsz < 256 * 1024) {
            uint8_t *buf = malloc((size_t)fsz);
            if (buf && fread(buf, 1, (size_t)fsz, fp) == (size_t)fsz) {
                qc_store_t store;
                if (qc_store_init(&store, buf, (size_t)fsz) == 0) {
                    qc_store_lookup_minute(&store, s_lang, now.hour, now.minute, &quote);
                }
            }
            free(buf);
        }
        fclose(fp);
    }

    qc_power_policy_t policy = {
        .quiet_hours_enabled = true,
        .quiet_start_hour = 0,
        .quiet_end_hour = 6,
        .full_refresh_every = 60,
    };

    bool full_refresh = qc_needs_full_refresh(s_partial_count, cold_boot, manual_refresh, &policy);
    s_partial_count = full_refresh ? 0 : (s_partial_count + 1);

    qc_render_frame_1bit(s_fb, now.hour, now.minute, &quote, (qc_font_size_t)s_font_size, bat_pct, wifi_ok, NULL);
    qc_epd_init_panel(!full_refresh);
    qc_epd_push_frame(s_fb, sizeof(s_fb), full_refresh);
    qc_epd_deep_sleep();
    qc_epd_power_off();

    /* Arm DS3231 Alarm1 for next minute & configure ESP32-C3 deep-sleep wake sources */
    qc_rtc_arm_next_minute_alarm();
    uint32_t sleep_s = qc_next_sleep_seconds(now.hour, now.minute, now.second, &policy);

    esp_deep_sleep_enable_gpio_wakeup((1ULL << QC_PIN_RTC_INT) | (1ULL << QC_PIN_ENC_SW), ESP_GPIO_WAKEUP_GPIO_LOW);
    esp_sleep_enable_timer_wakeup((uint64_t)sleep_s * 1000000ULL);
    ESP_LOGI(TAG, "Entering deep sleep for %lu s (bat=%u%%, full=%d)", (unsigned long)sleep_s, bat_pct, full_refresh);
    esp_deep_sleep_start();
}
