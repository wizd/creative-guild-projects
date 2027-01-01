#include <algorithm>
#include <cstdint>

#include "cellcheck_algo.h"
#include "cellcheck_protocol.h"
#include "hal_esp32c3.h"

#ifdef ESP_PLATFORM
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

extern "C" void app_main(void) {
    using namespace cellcheck;

    HalEsp32C3 hal;
    hal.init();

    ChannelController controllers[kNumChannels] = {
        ChannelController(1), ChannelController(2),
        ChannelController(3), ChannelController(4),
    };
    float last_cmd_i[kNumChannels] = {0, 0, 0, 0};

    constexpr uint32_t kLoopDtMs = 100;  // 10 Hz control & integration loop
    uint32_t telemetry_div = 0;
    char cmd_buf[256];
    char tx_buf[1024];

    while (true) {
        // 1. Handle incoming WebSerial commands
        while (hal.read_serial_line(cmd_buf, sizeof(cmd_buf))) {
            HostCommand cmd;
            if (parse_host_command_json(cmd_buf, cmd)) {
                for (int i = 0; i < kNumChannels; ++i) {
                    if (cmd.ch != 0 && cmd.ch != static_cast<uint8_t>(i + 1)) continue;
                    switch (cmd.type) {
                        case HostCmdType::START:
                            controllers[i].start_test(cmd.current_a, cmd.chem);
                            break;
                        case HostCmdType::STOP:
                            controllers[i].stop_test();
                            break;
                        case HostCmdType::IR_SCAN:
                            controllers[i].trigger_ir_only();
                            break;
                        case HostCmdType::SET_CURRENT:
                            controllers[i].set_target_current(cmd.current_a);
                            break;
                        case HostCmdType::RESET:
                            controllers[i].reset();
                            break;
                        default:
                            break;
                    }
                }
            }
        }

        // 2. Sample ADS1115 + NTC and advance each channel FSM
        ChannelSnapshot snaps[kNumChannels];
        float max_temp = 25.0f;
        for (int i = 0; i < kNumChannels; ++i) {
            const float v = hal.read_cell_voltage_v(static_cast<uint8_t>(i));
            const float t = hal.read_ntc_temp_c(static_cast<uint8_t>(i));
            max_temp = std::max(max_temp, t);
            const float next_i = controllers[i].step(v, last_cmd_i[i], t, kLoopDtMs);
            hal.set_load_current_a(static_cast<uint8_t>(i), next_i);
            last_cmd_i[i] = next_i;
            snaps[i] = controllers[i].snapshot();
        }

        // 3. Thermal fan curve + status LEDs + OLED update
        const uint8_t fan_pct = compute_fan_pwm_percent(max_temp);
        hal.set_fan_pwm_percent(fan_pct);
        hal.update_channel_leds(snaps);

        // 4. Emit WebSerial NDJSON telemetry at 2 Hz
        if (++telemetry_div >= 5) {
            telemetry_div = 0;
            hal.render_oled(snaps, fan_pct);
            const uint32_t ts_ms = static_cast<uint32_t>(esp_timer_get_time() / 1000ULL);
            const size_t n = format_telemetry_ndjson(tx_buf, sizeof(tx_buf), ts_ms, fan_pct, snaps);
            if (n > 0) hal.write_serial_line(tx_buf, n);
        }

        vTaskDelay(pdMS_TO_TICKS(kLoopDtMs));
    }
}
#endif
