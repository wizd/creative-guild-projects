#include "calibrate.h"

#include <stdio.h>

#include "board_ui.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "platform.h"
#include "power.h"

#define STEP_MS 10
#define SAMPLES 16

/** 等一次稳定的按压，取平均；松开后返回 */
static touch_point_t wait_press(void)
{
    touch_point_t sum = {0}, p;
    int count = 0;
    for (int idle = 0; count < SAMPLES; idle += STEP_MS) {
        if (idle > CONFIG_BOARD_SLEEP_AFTER_SECONDS * 1000) power_sleep();
        if (platform_touch_raw(&p)) {
            sum.x += p.x;
            sum.y += p.y;
            count++;
        } else {
            sum = (touch_point_t){0};
            count = 0;
        }
        lv_timer_handler();
        vTaskDelay(pdMS_TO_TICKS(STEP_MS));
    }
    for (int released = 0; released < 20; released++) {
        if (platform_touch_raw(&p)) released = 0;
        vTaskDelay(pdMS_TO_TICKS(STEP_MS));
    }
    return (touch_point_t){sum.x / SAMPLES, sum.y / SAMPLES};
}

void calibrate_run(touch_matrix_t *out)
{
    static const touch_point_t TARGETS[3] = {{40, 40}, {440, 160}, {240, 280}};
    const char *prefix = "用笔尖点红色十字的中心";
    touch_point_t raw[3];
    do {
        for (int i = 0; i < 3; i++) {
            char text[96];
            snprintf(text, sizeof text, "%s（%d/3）", prefix, i + 1);
            board_ui_show_target(TARGETS[i].x, TARGETS[i].y, text);
            raw[i] = wait_press();
            ESP_LOGI("touch", "校准点 %d：%ld, %ld", i + 1, (long)raw[i].x, (long)raw[i].y);
        }
        prefix = "没点准，请再来一遍";
    } while (!touch_calibrate(raw, TARGETS, out));
    board_ui_show_board();
}
