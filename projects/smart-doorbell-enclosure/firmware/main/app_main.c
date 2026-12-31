#include "audio_intercom.h"
#include "aw9523_io.h"
#include "board_config.h"
#include "camera_mgr.h"
#include "doorbell_fsm.h"
#include "notify_mgr.h"
#include "ring_led.h"
#include "sd_storage.h"
#include "web_server.h"
#include "wifi_prov.h"

#include "driver/gpio.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "nvs_flash.h"
#include "sdkconfig.h"

#include <stdio.h>
#include <string.h>

static const char *TAG = "doorbell_main";

#ifndef CONFIG_DOORBELL_PIR_COOLDOWN_SEC
#define CONFIG_DOORBELL_PIR_COOLDOWN_SEC 15
#endif
#ifndef CONFIG_DOORBELL_DEFAULT_SPEAKER_VOL
#define CONFIG_DOORBELL_DEFAULT_SPEAKER_VOL 75
#endif
#ifndef CONFIG_DOORBELL_DEFAULT_LED_BRIGHTNESS
#define CONFIG_DOORBELL_DEFAULT_LED_BRIGHTNESS 140
#endif

static SemaphoreHandle_t           s_state_lock = NULL;
static doorbell_fsm_t              s_fsm;
static doorbell_runtime_settings_t s_settings = {
    .pir_enabled          = true,
    .pir_cooldown_s       = CONFIG_DOORBELL_PIR_COOLDOWN_SEC,
    .flash_pct            = 0,
    .led_brightness       = CONFIG_DOORBELL_DEFAULT_LED_BRIGHTNESS,
    .speaker_volume       = CONFIG_DOORBELL_DEFAULT_SPEAKER_VOL,
    .intercom_half_duplex = true,
};

static ring_pattern_t s_led_override       = RING_PATTERN_OFF;
static uint64_t       s_led_override_until = 0;

static uint64_t now_ms(void)
{
    return (uint64_t)(esp_timer_get_time() / 1000LL);
}

static void set_led_override(ring_pattern_t pattern, uint32_t duration_ms)
{
    xSemaphoreTake(s_state_lock, portMAX_DELAY);
    s_led_override       = pattern;
    s_led_override_until = now_ms() + duration_ms;
    xSemaphoreGive(s_state_lock);
}

static ring_pattern_t compute_active_led_pattern(uint64_t t_ms)
{
    wifi_prov_status_t w;
    wifi_prov_get_status(&w);
    if (w.state == WIFI_STATE_PROVISIONING_AP) {
        return RING_PATTERN_WIFI_PROV;
    }
    if (audio_intercom_is_active()) {
        return RING_PATTERN_INTERCOM;
    }
    ring_pattern_t p = RING_PATTERN_IDLE_BREATHE;
    xSemaphoreTake(s_state_lock, portMAX_DELAY);
    if (s_led_override != RING_PATTERN_OFF && t_ms < s_led_override_until) {
        p = s_led_override;
    }
    xSemaphoreGive(s_state_lock);
    return p;
}

static ring_pattern_t hook_get_led_pattern(void)
{
    return compute_active_led_pattern(now_ms());
}

static esp_err_t handle_visitor_capture(visitor_event_type_t type,
                                        const char *note,
                                        visitor_record_t *out_rec)
{
    bool use_flash = (s_settings.flash_pct > 0U);
    camera_fb_t *fb = camera_mgr_fb_get(use_flash);
    if (!fb) {
        return ESP_FAIL;
    }

    visitor_record_t rec;
    esp_err_t err = sd_storage_save_event(type, fb->buf, fb->len, note, &rec);
    camera_mgr_fb_return(fb);

    if (out_rec) {
        *out_rec = rec;
    }

    /* Broadcast real-time event to connected Web UI clients */
    char evt_json[512];
    if (visitor_record_to_json(&rec, evt_json, sizeof(evt_json)) > 0) {
        web_server_broadcast_event(evt_json);
    }

    /* Enqueue async push notification for button / PIR events */
    if (type == VISITOR_EVT_BUTTON || type == VISITOR_EVT_PIR) {
        wifi_prov_status_t w;
        wifi_prov_get_status(&w);
        (void)notify_mgr_enqueue(&rec, w.ip_addr);
    }
    return (err == ESP_ERR_INVALID_STATE) ? ESP_OK : err;
}

static esp_err_t hook_trigger_chime(void)
{
    set_led_override(RING_PATTERN_DOORBELL_RING, 2800U);
    return audio_intercom_play_chime();
}

static void hook_get_settings(doorbell_runtime_settings_t *out)
{
    xSemaphoreTake(s_state_lock, portMAX_DELAY);
    *out = s_settings;
    xSemaphoreGive(s_state_lock);
}

static esp_err_t hook_set_settings(const doorbell_runtime_settings_t *in)
{
    xSemaphoreTake(s_state_lock, portMAX_DELAY);
    s_settings = *in;
    if (s_settings.pir_cooldown_s < 3U)   s_settings.pir_cooldown_s = 3U;
    if (s_settings.pir_cooldown_s > 300U) s_settings.pir_cooldown_s = 300U;
    if (s_settings.flash_pct > 100U)      s_settings.flash_pct = 100U;
    if (s_settings.speaker_volume > 100U) s_settings.speaker_volume = 100U;

    doorbell_fsm_cfg_t fcfg;
    doorbell_fsm_default_cfg(&fcfg);
    fcfg.pir_enabled     = s_settings.pir_enabled;
    fcfg.pir_cooldown_ms = s_settings.pir_cooldown_s * 1000U;
    doorbell_fsm_update_cfg(&s_fsm, &fcfg);
    xSemaphoreGive(s_state_lock);

    audio_intercom_set_volume(s_settings.speaker_volume);
    return ESP_OK;
}

static void on_mic_frame(const int16_t *pcm, size_t samples, uint16_t rms, void *ctx)
{
    (void)rms;
    (void)ctx;
    web_server_send_audio_pcm(pcm, samples);
}

static void io_and_led_task(void *arg)
{
    (void)arg;
    uint8_t led_levels[RING_LED_COUNT];

    gpio_config_t stat_cfg = {
        .pin_bit_mask = (1ULL << STAT_LED_GPIO),
        .mode         = GPIO_MODE_OUTPUT,
        .pull_up_en   = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type    = GPIO_INTR_DISABLE,
    };
    (void)gpio_config(&stat_cfg);

    for (;;) {
        uint64_t t = now_ms();
        bool btn_pressed = false;
        bool pir_active  = false;

        if (aw9523_io_is_present()) {
            if (aw9523_io_read_inputs(&btn_pressed, &pir_active) == ESP_OK) {
                xSemaphoreTake(s_state_lock, portMAX_DELAY);
                doorbell_fsm_events_t ev = doorbell_fsm_tick(&s_fsm, t, btn_pressed, pir_active);
                xSemaphoreGive(s_state_lock);

                if (ev.wifi_prov_triggered) {
                    ESP_LOGW(TAG, "Button 5s hold detected — resetting WiFi to SoftAP provisioning");
                    set_led_override(RING_PATTERN_WIFI_PROV, 10000U);
                    (void)wifi_prov_reset_credentials();
                } else if (ev.ring_triggered) {
                    ESP_LOGI(TAG, "Doorbell button pressed — chime + snapshot + push");
                    set_led_override(RING_PATTERN_DOORBELL_RING, 3000U);
                    (void)audio_intercom_play_chime();
                    (void)handle_visitor_capture(VISITOR_EVT_BUTTON, "Doorbell pressed", NULL);
                } else if (ev.pir_triggered) {
                    ESP_LOGI(TAG, "PIR motion triggered — auto snapshot");
                    set_led_override(RING_PATTERN_PIR_MOTION, 2000U);
                    (void)handle_visitor_capture(VISITOR_EVT_PIR, "PIR motion detected", NULL);
                }
            }

            ring_pattern_t pat = compute_active_led_pattern(t);
            ring_led_render(pat, (uint32_t)t, s_settings.led_brightness, led_levels);
            (void)aw9523_io_set_ring_leds(led_levels);
        }

        /* Status LED slow heartbeat (1Hz) */
        int on = ((t / 500U) % 2U == 0U) ? 1 : 0;
        (void)gpio_set_level(STAT_LED_GPIO, STAT_LED_ACTIVE_LOW ? !on : on);

        vTaskDelay(pdMS_TO_TICKS(20));
    }
}

void app_main(void)
{
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);

    s_state_lock = xSemaphoreCreateMutex();
    doorbell_fsm_cfg_t fcfg;
    doorbell_fsm_default_cfg(&fcfg);
    fcfg.pir_cooldown_ms = s_settings.pir_cooldown_s * 1000U;
    doorbell_fsm_init(&s_fsm, &fcfg);

    /* Init order matters: camera_mgr sets up I2C0 SCCB first, then aw9523_io attaches to I2C0 */
    (void)camera_mgr_init();
    (void)aw9523_io_init();
    (void)sd_storage_init();
    (void)audio_intercom_init();
    audio_intercom_set_mic_cb(on_mic_frame, NULL);

    (void)wifi_prov_init();
    (void)notify_mgr_init();

    web_server_hooks_t hooks = {
        .trigger_capture  = handle_visitor_capture,
        .trigger_chime    = hook_trigger_chime,
        .get_settings     = hook_get_settings,
        .set_settings     = hook_set_settings,
        .set_led_override = set_led_override,
        .get_led_pattern  = hook_get_led_pattern,
    };
    (void)web_server_start(&hooks);

    xTaskCreatePinnedToCore(io_and_led_task, "io_led_fsm", 4096, NULL, 5, NULL, 1);
    ESP_LOGI(TAG, "Maker Guild #27 Smart Doorbell firmware started");
}
