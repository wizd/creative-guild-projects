#ifdef ESP_PLATFORM
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/ringbuf.h"
#include "esp_log.h"
#include "labelsnp_config.h"
#include "escpos_parser.h"
#include "thermal_planner.h"
#include "safety_fsm.h"
#include "hal_tph_spi.h"
#include "ble_gatt_service.h"

static const char *TAG = "labelsnp_main";
static RingbufHandle_t s_rx_ring = NULL;
static ls_escpos_parser_t s_parser;
static ls_thermal_planner_t s_planner;
static ls_safety_fsm_t s_safety;

static void on_ble_rx(const uint8_t *data, size_t len) {
    if (s_rx_ring && len > 0) {
        xRingbufferSend(s_rx_ring, data, len, pdMS_TO_TICKS(50));
    }
}

static void on_printer_init(void *ctx) {
    (void)ctx;
    ls_thermal_planner_reset_history(&s_planner);
}

static void on_raster_line(void *ctx, const uint8_t line[LABELSNP_LINE_BYTES]) {
    (void)ctx;
    ls_sensor_sample_t sample;
    hal_tph_read_sensors(&sample);
    ls_safety_step(&s_safety, &sample);

    if (!s_safety.allow_strobe) {
        hal_tph_set_vh_enable(false);
        hal_motor_enable(false);
        ble_gatt_notify_status(s_safety.state, s_safety.head_temp_cx10, sample.vbat_mv);
        return;
    }

    ls_line_plan_t plan;
    ls_thermal_plan_line(&s_planner, line, sample.vbat_mv, sample.vh_mv, s_safety.head_temp_cx10, &plan);
    hal_tph_set_vh_enable(true);
    hal_motor_enable(true);
    hal_tph_shift_and_latch(line);
    hal_tph_fire_plan(&plan);
    hal_motor_step_dots(1U);
}

static void on_feed_dots(void *ctx, uint16_t dots) {
    (void)ctx;
    ls_sensor_sample_t sample;
    hal_tph_read_sensors(&sample);
    ls_safety_step(&s_safety, &sample);
    if (s_safety.allow_motor && dots > 0U) {
        hal_motor_enable(true);
        hal_motor_step_dots(dots);
        hal_motor_enable(false);
    }
}

static void on_cut_advance(void *ctx, uint8_t mode) {
    (void)mode;
    /* Advance 64 dots (~8 mm) from thermal line Y=-24 to serrated tear bar Y=-40 */
    on_feed_dots(ctx, 64U);
    hal_tph_set_vh_enable(false);
    ls_thermal_planner_reset_history(&s_planner);
}

static void on_heat_config(void *ctx, uint16_t max_dots, uint16_t heat_time_us, uint16_t heat_interval_us) {
    (void)ctx;
    s_planner.cfg.max_dots_nominal = max_dots;
    s_planner.cfg.base_pulse_us = heat_time_us;
    s_planner.cfg.base_cool_us = heat_interval_us;
}

static void print_worker_task(void *arg) {
    (void)arg;
    uint8_t breath = 0U;
    bool up = true;

    while (1) {
        size_t item_size = 0;
        uint8_t *chunk = (uint8_t *)xRingbufferReceive(s_rx_ring, &item_size, pdMS_TO_TICKS(30));
        if (chunk) {
            ls_escpos_feed(&s_parser, chunk, item_size);
            vRingbufferReturnItem(s_rx_ring, chunk);
        } else {
            hal_tph_set_vh_enable(false);
            hal_motor_enable(false);
            /* Gentle breathing LED ring on standby */
            breath = up ? (uint8_t)(breath + 4U) : (uint8_t)(breath - 4U);
            if (breath >= 92U) up = false;
            if (breath <= 8U) up = true;
            hal_led_ring_set_duty(breath);

            if (hal_button_pressed()) {
                on_feed_dots(NULL, 32U);
            }
        }
    }
}

void app_main(void) {
    ESP_LOGI(TAG, "LabelSnap BT Firmware Rev A booting (ESP32-S3, 203 DPI, 384 dots)");
    hal_tph_init();
    ls_thermal_planner_init(&s_planner, NULL);
    ls_safety_init(&s_safety);

    ls_escpos_callbacks_t cbs = {
        .user_ctx = NULL,
        .on_init = on_printer_init,
        .on_raster_line = on_raster_line,
        .on_feed_dots = on_feed_dots,
        .on_cut_advance = on_cut_advance,
        .on_heat_config = on_heat_config,
        .on_error = NULL,
    };
    ls_escpos_init(&s_parser, &cbs);

    s_rx_ring = xRingbufferCreate(16384, RINGBUF_TYPE_BYTEBUF);
    ble_gatt_service_start(on_ble_rx);
    xTaskCreate(print_worker_task, "print_worker", 6144, NULL, 5, NULL);
}
#endif
