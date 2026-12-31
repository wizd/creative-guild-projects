#include "api_router.h"
#include "board_pins.h"
#include "config_store.h"
#include "irrigation_engine.h"
#include "ntp_sync.h"
#include "power_mgr.h"
#include "soil_sensor.h"
#include "valve_ctrl.h"
#include "web_server.h"
#include "wifi_mgr.h"

#include <stdio.h>
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "grow02_main";
static irrigation_ctx_t s_ctx;
static volatile bool s_wifi_reconfig_pending = false;

static uint32_t get_uptime_sec(void) {
    return (uint32_t)(esp_timer_get_time() / 1000000ULL);
}

static void perform_sensor_sample(irrigation_ctx_t *ctx) {
    soil_reading_t readings[GROW02_MAX_ZONES];
    uint16_t vbat_mv = 0;
    uint8_t vbat_pct = 0;
    bool rain = false;
    if (soil_sensor_read_all(&ctx->cfg, readings, &vbat_mv, &vbat_pct, &rain)) {
        irrigation_apply_sensor_readings(ctx, readings, vbat_mv, vbat_pct, rain);
    }
}

static void on_wifi_reconfig(irrigation_ctx_t *ctx) {
    (void)ctx;
    s_wifi_reconfig_pending = true;
}

static void on_http_activity(irrigation_ctx_t *ctx) {
    /* Keep device awake while user actively interacts with Web UI */
    power_mgr_extend_stay_awake(ctx, ctx->cfg.power.web_window_sec, get_uptime_sec());
}

void app_main(void) {
    grow02_wake_cause_t wake = power_mgr_get_wake_cause();
    ESP_LOGI(TAG, "GROW-02 v%s booting (wake=%s)", GROW02_FW_VERSION,
             power_mgr_wake_cause_str(wake));

    if (!config_store_init()) {
        ESP_LOGE(TAG, "NVS init failed!");
    }

    irrigation_init(&s_ctx);
    snprintf(s_ctx.telemetry.wake_reason, sizeof(s_ctx.telemetry.wake_reason),
             "%s", power_mgr_wake_cause_str(wake));

    soil_sensor_init();
    power_mgr_init_button();
    ntp_sync_apply_timezone(s_ctx.cfg.tz);

    /* Check if physical WAKE/CFG button is held 3 seconds at boot -> force SoftAP */
    bool force_ap = false;
    if (power_mgr_button_is_pressed()) {
        int held_ms = 0;
        while (power_mgr_button_is_pressed() && held_ms < 3000) {
            vTaskDelay(pdMS_TO_TICKS(100));
            held_ms += 100;
        }
        if (held_ms >= 3000) {
            ESP_LOGW(TAG, "Button held 3s: entering WiFi SoftAP provisioning");
            force_ap = true;
        }
    }

    /* Take initial sensor & battery sample immediately on wake */
    perform_sensor_sample(&s_ctx);

    /* Decide whether to bring up WiFi + Web Server on this wake cycle:
       - Always on power_on, button wake, forced AP, deep_sleep disabled, or NTP stale */
    bool need_network = (!s_ctx.cfg.power.deep_sleep_enabled) ||
                        (wake != WAKE_TIMER) ||
                        force_ap ||
                        ntp_sync_needs_resync(s_ctx.cfg.power.wifi_sync_interval_sec);

    if (need_network) {
        if (wake == WAKE_POWER_ON || wake == WAKE_BUTTON || force_ap) {
            power_mgr_extend_stay_awake(&s_ctx, s_ctx.cfg.power.web_window_sec, get_uptime_sec());
        }
        wifi_mgr_init(&s_ctx.cfg, force_ap);
        wifi_mgr_get_status(&s_ctx.telemetry);

        if (s_ctx.telemetry.wifi_connected) {
            ntp_sync_start_and_wait(&s_ctx.cfg, 10000);
        }

        const api_callbacks_t cbs = {
            .on_sample_now = perform_sensor_sample,
            .on_wifi_reconfig = on_wifi_reconfig,
            .on_http_activity = on_http_activity
        };
        web_server_start(&s_ctx, &cbs);
    }

    uint32_t last_sample_sec = get_uptime_sec();
    int btn_hold_ticks = 0;
    bool led_blink = false;

    while (1) {
        uint32_t up = get_uptime_sec();
        int64_t epoch = ntp_sync_get_epoch();

        /* Re-sample soil moisture every 15s while valves run, or every 60s when idle */
        uint32_t sample_period = irrigation_any_active_or_queued(&s_ctx) ? 15 : 60;
        if (up - last_sample_sec >= sample_period) {
            perform_sensor_sample(&s_ctx);
            last_sample_sec = up;
        }

        /* Handle deferred WiFi credential update from Web UI */
        if (s_wifi_reconfig_pending) {
            s_wifi_reconfig_pending = false;
            ESP_LOGI(TAG, "Applying updated WiFi credentials...");
            wifi_mgr_init(&s_ctx.cfg, false);
            wifi_mgr_get_status(&s_ctx.telemetry);
            if (s_ctx.telemetry.wifi_connected) {
                ntp_sync_start_and_wait(&s_ctx.cfg, 10000);
            }
        }

        if (need_network) {
            wifi_mgr_get_status(&s_ctx.telemetry);
        }

        /* Core irrigation control tick */
        irrigation_tick(&s_ctx, epoch, up);

        /* Status LED feedback visible through GROW-02 R1 clear lid:
           Solid ON = watering active; Slow blink = WiFi/AP ready */
        if (valve_ctrl_open_count() > 0) {
            valve_ctrl_set_status_led(true);
        } else {
            led_blink = !led_blink;
            valve_ctrl_set_status_led(led_blink);
        }

        /* Runtime 3-second button hold triggers SoftAP provisioning */
        if (power_mgr_button_is_pressed()) {
            btn_hold_ticks++;
            power_mgr_extend_stay_awake(&s_ctx, s_ctx.cfg.power.web_window_sec, up);
            if (btn_hold_ticks >= 3) {
                btn_hold_ticks = 0;
                wifi_mgr_start_softap();
            }
        } else {
            btn_hold_ticks = 0;
        }

        /* Solar Deep Sleep transition check */
        if (power_mgr_should_enter_deep_sleep(&s_ctx, up)) {
            uint32_t sleep_sec = power_mgr_compute_sleep_sec(&s_ctx, epoch);
            web_server_stop();
            wifi_mgr_stop();
            power_mgr_enter_deep_sleep(sleep_sec);
            /* Never returns on hardware */
        }

        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}
