#include <cmath>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

#include "board_pins.h"
#include "driver/gpio.h"
#include "esp_http_server.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "led_pwm.hpp"
#include "nvs_flash.h"
#include "stepper_driver.hpp"
#include "zensand/config.hpp"
#include "zensand/homing.hpp"
#include "zensand/kinematics.hpp"
#include "zensand/motion_planner.hpp"
#include "zensand/patterns.hpp"
#include "zensand/thr_parser.hpp"

namespace {

constexpr const char* kTag = "zensand_mini";

struct RuntimeState {
    zensand::MachineConfig cfg{};
    zensand::PolarKinematics kin{cfg};
    zensand::MotionPlanner planner{cfg};
    zensand::HomingController homing{cfg};
    zensand_hw::StepperDriver stepper{};
    zensand_hw::LedPwmDimmer dimmer{};

    bool homed = false;
    bool paused = false;
    bool estop = false;
    double speed_scale = 1.0;
    std::string active_pattern = "archimedes_spiral";
    float progress = 0.0f;
};

RuntimeState g_state;

void init_hall_inputs() {
    gpio_config_t cfg{};
    cfg.pin_bit_mask = (1ULL << PIN_HALL_THETA) | (1ULL << PIN_HALL_RHO);
    cfg.mode = GPIO_MODE_INPUT;
    cfg.pull_up_en = GPIO_PULLUP_ENABLE;
    cfg.pull_down_en = GPIO_PULLDOWN_DISABLE;
    cfg.intr_type = GPIO_INTR_DISABLE;
    gpio_config(&cfg);
}

bool read_hall_theta_active() {
    return gpio_get_level(static_cast<gpio_num_t>(PIN_HALL_THETA)) == 0;
}

bool read_hall_rho_active() {
    return gpio_get_level(static_cast<gpio_num_t>(PIN_HALL_RHO)) == 0;
}

bool execute_homing_sequence() {
    ESP_LOGI(kTag, "Starting dual Hall homing sequence (rho first, then theta)...");
    g_state.homing.start();
    const double dt_s = 0.005;  // 200 Hz control tick
    double rho_step_accum = 0.0;
    double theta_step_accum = 0.0;

    while (true) {
        if (g_state.estop) {
            g_state.homing.abort();
            g_state.stepper.release_coils();
            return false;
        }
        const auto cmd = g_state.homing.tick(dt_s, read_hall_theta_active(), read_hall_rho_active());
        if (cmd.zero_rho_counter) {
            g_state.stepper.set_rho_steps(
                static_cast<int64_t>(std::llround(g_state.cfg.rho_home_offset_mm * g_state.cfg.rho_steps_per_mm())));
        }
        if (cmd.zero_theta_counter) {
            g_state.stepper.set_theta_steps(
                static_cast<int64_t>(std::llround(g_state.cfg.theta_home_offset_rad * g_state.cfg.theta_steps_per_rad())));
        }
        if (cmd.faulted) {
            ESP_LOGE(kTag, "Homing fault: %s", g_state.homing.fault_reason().c_str());
            g_state.stepper.release_coils();
            return false;
        }
        if (cmd.finished) {
            g_state.homed = true;
            ESP_LOGI(kTag, "Dual Hall homing complete.");
            return true;
        }

        rho_step_accum += cmd.rho_vel_mm_s * dt_s * g_state.cfg.rho_steps_per_mm();
        while (rho_step_accum >= 1.0) {
            g_state.stepper.step_rho(1);
            rho_step_accum -= 1.0;
        }
        while (rho_step_accum <= -1.0) {
            g_state.stepper.step_rho(-1);
            rho_step_accum += 1.0;
        }

        theta_step_accum += cmd.theta_vel_rad_s * dt_s * g_state.cfg.theta_steps_per_rad();
        while (theta_step_accum >= 1.0) {
            g_state.stepper.step_theta(1);
            theta_step_accum -= 1.0;
        }
        while (theta_step_accum <= -1.0) {
            g_state.stepper.step_theta(-1);
            theta_step_accum += 1.0;
        }

        vTaskDelay(pdMS_TO_TICKS(5));
    }
}

void execute_pattern(zensand::PatternId id) {
    const auto pts = zensand::PatternLibrary::generate_default(id);
    const auto cur_pose = g_state.kin.steps_to_pose(
        {g_state.stepper.theta_steps(), g_state.stepper.rho_steps()});
    const auto moves = g_state.planner.plan_trajectory(pts, cur_pose, g_state.speed_scale);

    const size_t total = moves.size();
    for (size_t i = 0; i < total; ++i) {
        if (g_state.estop) {
            g_state.stepper.release_coils();
            return;
        }
        while (g_state.paused && !g_state.estop) {
            g_state.stepper.release_coils();
            vTaskDelay(pdMS_TO_TICKS(25));
        }

        const uint64_t move_start_us = static_cast<uint64_t>(esp_timer_get_time());
        const auto events = g_state.planner.generate_step_events(moves[i], move_start_us);
        for (const auto& ev : events) {
            if (g_state.estop) break;
            while (static_cast<uint64_t>(esp_timer_get_time()) < ev.timestamp_us) {
                taskYIELD();
            }
            if (ev.theta_dir != 0) g_state.stepper.step_theta(ev.theta_dir);
            if (ev.rho_dir != 0) g_state.stepper.step_rho(ev.rho_dir);
        }
        g_state.progress = static_cast<float>(i + 1) / static_cast<float>(std::max<size_t>(1, total));
    }
    g_state.stepper.release_coils();
}

esp_err_t api_status_handler(httpd_req_t* req) {
    const auto pose = g_state.kin.steps_to_pose(
        {g_state.stepper.theta_steps(), g_state.stepper.rho_steps()});
    char buf[384];
    std::snprintf(buf, sizeof(buf),
                  "{\"state\":\"%s\",\"homed\":%s,\"theta_rad\":%.4f,\"rho_mm\":%.2f,"
                  "\"pattern_id\":\"%s\",\"progress\":%.4f,\"speed_scale\":%.2f,"
                  "\"led_brightness\":%u,\"led_enabled\":%s}",
                  g_state.estop ? "estop" : (g_state.paused ? "paused" : "running"),
                  g_state.homed ? "true" : "false",
                  pose.theta_rad, pose.rho_mm,
                  g_state.active_pattern.c_str(), g_state.progress, g_state.speed_scale,
                  static_cast<unsigned>(g_state.dimmer.brightness()),
                  g_state.dimmer.enabled() ? "true" : "false");
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_sendstr(req, buf);
}

void start_http_server() {
    httpd_config_t config = HTTPD_DEFAULT_CONFIG();
    httpd_handle_t server = nullptr;
    if (httpd_start(&server, &config) == ESP_OK) {
        httpd_uri_t status_uri = {"/api/status", HTTP_GET, api_status_handler, nullptr};
        httpd_register_uri_handler(server, &status_uri);
        ESP_LOGI(kTag, "Embedded HTTP REST API listening on port %d", config.server_port);
    }
}

void motion_task(void*) {
    if (!execute_homing_sequence()) {
        ESP_LOGW(kTag, "Homing did not complete; waiting for manual reset.");
        vTaskDelete(nullptr);
        return;
    }

    const auto& catalog = zensand::PatternLibrary::list();
    size_t idx = 0;
    while (!g_state.estop) {
        g_state.active_pattern = catalog[idx].slug;
        ESP_LOGI(kTag, "Drawing pattern: %s", g_state.active_pattern.c_str());
        execute_pattern(catalog[idx].id);
        idx = (idx + 1) % catalog.size();
        vTaskDelay(pdMS_TO_TICKS(1500));
    }
    vTaskDelete(nullptr);
}

}  // namespace

extern "C" void app_main(void) {
    ESP_ERROR_CHECK(nvs_flash_init());
    g_state.stepper.init();
    g_state.dimmer.init();
    init_hall_inputs();
    start_http_server();

    xTaskCreate(motion_task, "zensand_motion", 8192, nullptr, 5, nullptr);
}
