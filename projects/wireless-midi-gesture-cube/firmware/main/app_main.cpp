#include "icm42688.hpp"
#include "led_halo.hpp"
#include "pinout.hpp"
#include "transports.hpp"

#include "pipo/ahrs.hpp"
#include "pipo/gesture.hpp"
#include "pipo/mapper.hpp"

#include "driver/gpio.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "esp_sleep.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"

namespace {
constexpr const char* kTag = "pipocube_main";
constexpr float kLoopHz = 200.0f;
}  // namespace

extern "C" void app_main(void) {
    ESP_ERROR_CHECK(nvs_flash_init());
    ESP_LOGI(kTag, "PipoCube Phase 2 Firmware booting (200Hz Madgwick AHRS + BLE/USB MIDI + OSC)");

    // Configure side tactile mode/power button (SW1) and charger status input
    gpio_config_t btn_cfg{};
    btn_cfg.pin_bit_mask = (1ULL << pipo::pins::kBtnMode) | (1ULL << pipo::pins::kChgStat);
    btn_cfg.mode = GPIO_MODE_INPUT;
    btn_cfg.pull_up_en = GPIO_PULLUP_ENABLE;
    gpio_config(&btn_cfg);

    // Configure ADC1 for FSR (GPIO4 / CH3) and VBAT (GPIO5 / CH4)
    adc_oneshot_unit_handle_t adc_handle = nullptr;
    adc_oneshot_unit_init_cfg_t unit_cfg{};
    unit_cfg.unit_id = ADC_UNIT_1;
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&unit_cfg, &adc_handle));
    adc_oneshot_chan_cfg_t chan_cfg{};
    chan_cfg.bitwidth = ADC_BITWIDTH_12;
    chan_cfg.atten = ADC_ATTEN_DB_12;
    ESP_ERROR_CHECK(adc_oneshot_config_channel(adc_handle, ADC_CHANNEL_3, &chan_cfg));
    ESP_ERROR_CHECK(adc_oneshot_config_channel(adc_handle, ADC_CHANNEL_4, &chan_cfg));

    pipo::Icm42688Driver imu;
    if (imu.init()) {
        imu.calibrateGyroBias(150);
    }

    pipo::LedHalo halo;
    halo.init();

    pipo::TransportManager transports;
    transports.init(pipo::TransportConfig{});

    pipo::MadgwickAhrs ahrs(kLoopHz, 0.08f);
    pipo::GestureEngine gesture(pipo::GestureConfig{});

    // Default 5-axis performance mapping (Pitch->CC74 Filter, Roll->CC1 Mod, Yaw->CC10 Pan, Shake->CC71 Res, FSR->CC11 Expr)
    pipo::AxisMapper pitch_map({true, true, -75.0f, 75.0f, 0.06f, pipo::CurveShape::SCurve, 2.0f, 8, false, 0, 74, 0, 127, 1, "/pipo/pitch"});
    pipo::AxisMapper roll_map({true, true, -75.0f, 75.0f, 0.06f, pipo::CurveShape::Linear, 1.0f, 8, false, 0, 1, 0, 127, 1, "/pipo/roll"});
    pipo::AxisMapper yaw_map({true, true, -120.0f, 120.0f, 0.08f, pipo::CurveShape::Linear, 1.0f, 8, false, 0, 10, 0, 127, 1, "/pipo/yaw"});
    pipo::AxisMapper shake_map({true, false, 0.0f, 1.0f, 0.05f, pipo::CurveShape::Exponential, 1.4f, 8, false, 0, 71, 0, 127, 1, "/pipo/shake"});
    pipo::AxisMapper fsr_map({true, false, 0.0f, 1.0f, 0.04f, pipo::CurveShape::Exponential, 0.75f, 8, false, 0, 11, 0, 127, 1, "/pipo/fsr"});

    uint8_t preset_idx = 0;
    uint32_t btn_hold_ticks = 0;
    uint32_t tick_count = 0;
    TickType_t last_wake = xTaskGetTickCount();

    while (true) {
        vTaskDelayUntil(&last_wake, pdMS_TO_TICKS(5));  // Deterministic 200 Hz
        const uint32_t now_ms = static_cast<uint32_t>(esp_timer_get_time() / 1000ULL);
        ++tick_count;

        // Side button handling: short press cycles preset, 2.5s hold enters deep sleep
        if (gpio_get_level(static_cast<gpio_num_t>(pipo::pins::kBtnMode)) == 0) {
            ++btn_hold_ticks;
            if (btn_hold_ticks >= 500) {
                ESP_LOGI(kTag, "Entering deep sleep (wake on SW1 GPIO7)");
                esp_deep_sleep_start();
            }
        } else {
            if (btn_hold_ticks >= 6 && btn_hold_ticks < 200) {
                preset_idx = static_cast<uint8_t>((preset_idx + 1) % 4);
                ahrs.reset();
            }
            btn_hold_ticks = 0;
        }

        pipo::ImuSample sample{};
        if (!imu.readSample(sample)) {
            continue;
        }

        int fsr_raw = 0;
        adc_oneshot_read(adc_handle, ADC_CHANNEL_3, &fsr_raw);

        ahrs.update(sample.gyro_rads.x, sample.gyro_rads.y, sample.gyro_rads.z,
                    sample.accel_g.x, sample.accel_g.y, sample.accel_g.z);
        const auto euler = ahrs.eulerDeg();
        const auto gstate = gesture.update(sample.accel_g, ahrs.quaternion(), static_cast<uint16_t>(fsr_raw), now_ms);

        // Map continuous axes -> MIDI CC batch
        std::vector<pipo::MidiMessage> batch;
        batch.reserve(8);
        auto emitCc = [&](pipo::AxisMapper& mapper, float val) {
            const auto out = mapper.process(val);
            if (out.midi_changed) {
                batch.push_back(pipo::MidiMessage::controlChange(
                    mapper.config().midi_channel, mapper.config().midi_cc, out.midi_cc_val));
            }
            return out.normalized;
        };

        const float n_pitch = emitCc(pitch_map, euler.pitch_deg);
        const float n_roll  = emitCc(roll_map, euler.roll_deg);
        const float n_yaw   = emitCc(yaw_map, euler.yaw_deg);
        const float n_shake = emitCc(shake_map, gstate.shake_level);
        const float n_fsr   = emitCc(fsr_map, gstate.fsr_pressure);

        // Discrete pad & flick MIDI notes
        constexpr uint8_t kPadBaseNote[4] = {60, 62, 64, 67};
        if (gstate.pad_note_on) {
            batch.push_back(pipo::MidiMessage::noteOn(0, kPadBaseNote[preset_idx], gstate.pad_velocity));
        } else if (gstate.pad_note_off) {
            batch.push_back(pipo::MidiMessage::noteOff(0, kPadBaseNote[preset_idx], 0));
        }
        if (gstate.flick_triggered) {
            batch.push_back(pipo::MidiMessage::noteOn(0, 72, 110));
        }

        if (!batch.empty()) {
            transports.sendMidiBatch(batch, now_ms);
        }

        // Stream OSC bundle at 100 Hz (every 2nd tick) to keep Wi-Fi UDP traffic snappy
        if ((tick_count % 2) == 0) {
            const auto& q = ahrs.quaternion();
            transports.sendOscBundle({
                {"/pipo/pitch", {n_pitch}},
                {"/pipo/roll",  {n_roll}},
                {"/pipo/yaw",   {n_yaw}},
                {"/pipo/shake", {n_shake}},
                {"/pipo/fsr",   {n_fsr}},
                {"/pipo/quat",  {q.w, q.x, q.y, q.z}},
            });
        }

        // Update 4x side-emitting RGB halo at 50 Hz
        if ((tick_count % 4) == 0) {
            const bool charging = (gpio_get_level(static_cast<gpio_num_t>(pipo::pins::kChgStat)) == 0);
            halo.render(euler, gstate.fsr_pressure, gstate.shake_level, preset_idx, charging);
        }
    }
}
