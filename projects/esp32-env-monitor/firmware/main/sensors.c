#include "sensors.h"
#include <math.h>
#include "bh1750.h"
#include "bme280.h"
#include "bme280_math.h"
#include "board.h"
#include "esp_log.h"
#include "esp_task_wdt.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "i2c_bus.h"
#include "mqtt.h"
#include "pm_duty.h"
#include "pms5003.h"
#include "settings.h"
#include "sim.h"
#include "state.h"

#ifndef CONFIG_ENVMON_SIM
static const char *TAG = "sensors";
#endif
#define PERIOD_MS 2000
#define AQI_WINDOW (3600 / HIST_STEP_S) /* AQI uses the PM2.5 mean of the last hour */

static void add_aqi(sample_t *s, const history_t *h)
{
    float mean = isnan(s->v[CH_PM25]) ? NAN : history_recent_mean(h, CH_PM25, AQI_WINDOW);
    if (isnan(mean)) mean = s->v[CH_PM25]; /* first sample after boot */
    int a = aqi_from_pm25(mean, settings.aqi_us ? AQI_US : AQI_CN);
    s->v[CH_AQI] = a < 0 ? NAN : (float)a;
}

#ifndef CONFIG_ENVMON_SIM
static void log_change(const char *name, bool *was, esp_err_t e)
{
    bool ok = e == ESP_OK;
    if (ok != *was) {
        if (ok) ESP_LOGI(TAG, "%s ok", name);
        else ESP_LOGW(TAG, "%s lost: %s", name, esp_err_to_name(e));
    }
    *was = ok;
}

static void acquire(state_t *s, uint32_t now)
{
    static pms_data_t pm;
    static uint32_t pm_time;
    static bool pm_seen, fan = true;
    float t, rh, hpa, lux;

    esp_err_t e1 = bme280_read(&t, &rh, &hpa);
    log_change("BME280", &s->bme_ok, e1);
    float off = settings.temp_offset / 10.0f;
    s->sample.v[CH_TEMP] = e1 == ESP_OK ? t + off : NAN;
    s->sample.v[CH_HUM] = e1 == ESP_OK ? rh_rebase(rh, t, t + off) : NAN;
    s->sample.v[CH_PRES] = e1 == ESP_OK ? hpa : NAN;

    esp_err_t e2 = bh1750_read(&lux);
    log_change("BH1750", &s->lux_ok, e2);
    s->sample.v[CH_LUX] = e2 == ESP_OK ? lux : NAN;
    if (e1 != ESP_OK && e2 != ESP_OK) i2c_bus_recover(); /* a slave may be holding SDA low */

    pm_duty_t duty = pm_duty_at(now, settings.pm_period);
    if (duty.fan_on != fan) pms5003_power(fan = duty.fan_on);
    pms_data_t d;
    if (pms5003_poll(&d) && duty.data_ok) {
        pm = d;
        pm_time = now;
        pm_seen = true;
    }
    /* between duty-cycle runs the last measurement stays valid for one period */
    bool fresh = pm_seen && now - pm_time < 15 + (uint32_t)settings.pm_period * 60;
    if (now > PM_WARMUP_S + 15) log_change("PMS5003", &s->pm_ok, fresh ? ESP_OK : ESP_ERR_TIMEOUT);
    else s->pm_ok = fresh;
    s->sample.v[CH_PM25] = fresh ? pm.pm25 : NAN;
    s->sample.pm1 = fresh ? pm.pm1 : NAN;
    s->sample.pm10 = fresh ? pm.pm10 : NAN;
}
#endif

static void task(void *arg)
{
    state_t s = {0};
    uint32_t last_pub = 0;
    esp_task_wdt_add(NULL);
#ifdef CONFIG_ENVMON_SIM
    uint32_t t0 = 86400; /* simulated clock: fill the last 24 h so the charts have content */
    for (uint32_t t = 0; t <= t0; t += HIST_STEP_S / 2) {
        sim_sample(&s, t);
        const history_t *h = history_lock();
        add_aqi(&s.sample, h);
        history_unlock();
        state_set(&s, t);
        if (t % 6000 == 0) { esp_task_wdt_reset(); vTaskDelay(1); }
    }
#endif
    TickType_t wake = xTaskGetTickCount();
    for (;;) {
        uint32_t now = uptime_s();
#ifdef CONFIG_ENVMON_SIM
        sim_sample(&s, t0 + now);
#else
        acquire(&s, now);
#endif
        const history_t *h = history_lock();
        add_aqi(&s.sample, h);
        history_unlock();
        s.cycles++;
#ifdef CONFIG_ENVMON_SIM
        state_set(&s, t0 + now);
#else
        state_set(&s, now);
#endif
        if (now - last_pub >= (uint32_t)settings.mqtt_interval && mqtt_publish(&s.sample)) last_pub = now;
        esp_task_wdt_reset();
        vTaskDelayUntil(&wake, pdMS_TO_TICKS(PERIOD_MS));
    }
}

void sensors_start(void)
{
#ifndef CONFIG_ENVMON_SIM
    ESP_ERROR_CHECK(pms5003_init(PIN_PMS_TX, PIN_PMS_RX, PIN_PMS_SET, PIN_PMS_RESET));
#endif
    xTaskCreate(task, "sensors", 5120, NULL, 5, NULL);
}
