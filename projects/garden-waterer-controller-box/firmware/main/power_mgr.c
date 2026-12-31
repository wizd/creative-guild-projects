#include "power_mgr.h"
#include "board_pins.h"
#include "soil_sensor.h"
#include "valve_ctrl.h"

#ifndef GROW02_HOST_TEST
#include "driver/gpio.h"
#include "driver/rtc_io.h"
#include "esp_log.h"
#include "esp_sleep.h"
#include "esp_wifi.h"
#else
#include "esp_mocks.h"
#endif

#ifndef GROW02_HOST_TEST
static const char *TAG = "power_mgr";
#endif

grow02_wake_cause_t power_mgr_get_wake_cause(void) {
#ifdef GROW02_HOST_TEST
    return WAKE_POWER_ON;
#else
    esp_sleep_wakeup_cause_t c = esp_sleep_get_wakeup_cause();
    switch (c) {
        case ESP_SLEEP_WAKEUP_TIMER: return WAKE_TIMER;
        case ESP_SLEEP_WAKEUP_EXT0:  return WAKE_BUTTON;
        case ESP_SLEEP_WAKEUP_UNDEFINED: return WAKE_POWER_ON;
        default: return WAKE_OTHER;
    }
#endif
}

const char *power_mgr_wake_cause_str(grow02_wake_cause_t cause) {
    switch (cause) {
        case WAKE_POWER_ON: return "power_on";
        case WAKE_TIMER:    return "timer";
        case WAKE_BUTTON:   return "button";
        default:            return "other";
    }
}

void power_mgr_init_button(void) {
#ifndef GROW02_HOST_TEST
    gpio_config_t io = {
        .pin_bit_mask = (1ULL << GROW02_PIN_BTN_WAKE_CFG),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE
    };
    gpio_config(&io);
#endif
}

bool power_mgr_button_is_pressed(void) {
#ifdef GROW02_HOST_TEST
    return mock_gpio_get_level(GROW02_PIN_BTN_WAKE_CFG) == 0;
#else
    return gpio_get_level((gpio_num_t)GROW02_PIN_BTN_WAKE_CFG) == 0;
#endif
}

void power_mgr_extend_stay_awake(irrigation_ctx_t *ctx, uint32_t extra_sec, uint32_t uptime_sec) {
    if (!ctx) return;
    uint32_t target = uptime_sec + extra_sec;
    if (target > ctx->telemetry.stay_awake_until_uptime) {
        ctx->telemetry.stay_awake_until_uptime = target;
    }
}

bool power_mgr_should_enter_deep_sleep(const irrigation_ctx_t *ctx, uint32_t uptime_sec) {
    if (!ctx) return false;
    if (!ctx->cfg.power.deep_sleep_enabled) return false;
    if (ctx->telemetry.ap_mode) return false; /* Never sleep during WiFi provisioning */
    if (irrigation_any_active_or_queued(ctx)) return false; /* Never sleep while valves run */
    if (uptime_sec < ctx->telemetry.stay_awake_until_uptime) return false;
    return true;
}

uint32_t power_mgr_compute_sleep_sec(const irrigation_ctx_t *ctx, int64_t now_epoch) {
    if (!ctx) return 1800;

    /* Low-battery survival mode: sleep 1 hour to maximize solar recharge */
    if (ctx->telemetry.vbat_mv > 0 && ctx->telemetry.vbat_mv < ctx->cfg.power.low_bat_cutoff_mv) {
        return 3600;
    }

    uint32_t sleep_sec = ctx->cfg.power.wake_interval_sec;
    if (sleep_sec < 60) sleep_sec = 60;

    /* Wake 10 seconds before the next scheduled watering window so it never misses */
    uint32_t next_sched = irrigation_seconds_until_next_schedule(ctx, now_epoch);
    if (next_sched != UINT32_MAX) {
        uint32_t wake_for_sched = (next_sched > 10) ? (next_sched - 10) : 5;
        if (wake_for_sched < sleep_sec) {
            sleep_sec = wake_for_sched;
        }
    }

    if (sleep_sec < 5) sleep_sec = 5;
    return sleep_sec;
}

void power_mgr_enter_deep_sleep(uint32_t sleep_sec) {
    valve_ctrl_prepare_deep_sleep();
    soil_sensor_deinit_for_sleep();

#ifdef GROW02_HOST_TEST
    mock_record_deep_sleep(sleep_sec);
#else
    ESP_LOGI(TAG, "Entering deep sleep for %u s (EXT0 wake on GPIO%d)",
             (unsigned)sleep_sec, GROW02_PIN_BTN_WAKE_CFG);
    esp_wifi_stop();
    esp_sleep_enable_timer_wakeup((uint64_t)sleep_sec * 1000000ULL);

    /* Configure RTC EXT0 wake on low-level button press */
    rtc_gpio_pullup_en((gpio_num_t)GROW02_PIN_BTN_WAKE_CFG);
    rtc_gpio_pulldown_dis((gpio_num_t)GROW02_PIN_BTN_WAKE_CFG);
    esp_sleep_enable_ext0_wakeup((gpio_num_t)GROW02_PIN_BTN_WAKE_CFG, 0);

    esp_deep_sleep_start();
#endif
}
