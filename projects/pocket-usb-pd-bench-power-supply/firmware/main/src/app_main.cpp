#ifdef ESP_PLATFORM

#include "energy_meter.hpp"
#include "hal_drivers.hpp"
#include "ina226_codec.hpp"
#include "minipsu_config.hpp"
#include "preset_manager.hpp"
#include "protection_fsm.hpp"
#include "protocol.hpp"

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

extern "C" void app_main(void) {
    using namespace minipsu;

    auto& hal = get_esp32c3_hal();
    hal.init();

    PresetManager presets;
    ProtectionFsm fsm;
    EnergyMeter meter;

    // Safe startup state: Preset 1 (5.0V / 2.0A), output OFF
    const auto& p_init = presets.get(1);
    fsm.set_targets(p_init.voltage_mv, p_init.current_ma, 1);
    hal.configure_buck_boost(p_init.voltage_mv, p_init.current_ma, false);
    hal.set_output_mosfet(false);

    char cmd_buf[128];
    bool prev_estop = false;
    TickType_t last_wake = xTaskGetTickCount();

    while (true) {
        SensorReading reading{};
        hal.read_sensors(reading);

        // Edge-detect physical red OUTPUT ON/OFF safety switch
        const bool estop_now = hal.poll_physical_estop_pressed();
        if (estop_now && !prev_estop) {
            if (fsm.output_enabled()) {
                fsm.trigger_physical_estop();
            } else if (fsm.fault_mask() != kFaultNone) {
                fsm.clear_faults(reading);
            } else {
                fsm.request_output(true);
            }
        }
        prev_estop = estop_now;

        // Parse inbound WebSerial / USB-CDC commands
        if (hal.usb_cdc_read_line(cmd_buf, sizeof(cmd_buf))) {
            const auto cmd = parse_command_line(cmd_buf);
            switch (cmd.type) {
                case CommandType::kPing:
                    hal.usb_cdc_write_line(format_ack_json("PONG", true));
                    break;
                case CommandType::kSet:
                    fsm.set_targets(cmd.voltage_mv, cmd.current_ma, -1);
                    hal.usb_cdc_write_line(format_ack_json("SET", true));
                    break;
                case CommandType::kPreset: {
                    const auto& slot = presets.get(cmd.preset_index);
                    fsm.set_targets(slot.voltage_mv, slot.current_ma, static_cast<int8_t>(cmd.preset_index));
                    hal.usb_cdc_write_line(format_ack_json("PRESET", true));
                    break;
                }
                case CommandType::kOutput: {
                    const bool ok = fsm.request_output(cmd.output_on);
                    hal.usb_cdc_write_line(format_ack_json("OUT", ok, ok ? nullptr : "fault_latched"));
                    break;
                }
                case CommandType::kClearFault: {
                    const bool ok = fsm.clear_faults(reading);
                    hal.usb_cdc_write_line(format_ack_json("CLEAR_FAULT", ok, ok ? nullptr : "unsafe_telemetry"));
                    break;
                }
                case CommandType::kResetEnergy:
                    meter.reset();
                    hal.usb_cdc_write_line(format_ack_json("RESET_ENERGY", true));
                    break;
                case CommandType::kInvalid:
                    hal.usb_cdc_write_line(format_ack_json("ERR", false, cmd.error));
                    break;
            }
        }

        // Run protection FSM & push hardware outputs
        fsm.step(reading);
        const bool out_on = fsm.output_enabled();
        hal.configure_buck_boost(fsm.target_voltage_mv(), fsm.target_current_ma(), out_on);
        hal.set_output_mosfet(out_on);

        meter.update(reading.timestamp_ms, reading.v_out_mv, reading.i_out_ma, out_on);

        TelemetryFrame frame{};
        frame.timestamp_ms = reading.timestamp_ms;
        frame.v_set_mv = fsm.target_voltage_mv();
        frame.v_out_mv = out_on ? reading.v_out_mv : 0;
        frame.i_set_ma = fsm.target_current_ma();
        frame.i_out_ma = out_on ? reading.i_out_ma : 0;
        frame.p_out_mw = ina226::compute_power_mw(frame.v_out_mv, frame.i_out_ma);
        frame.energy_mah = meter.mah();
        frame.energy_wh = meter.wh();
        frame.v_in_mv = reading.v_in_mv;
        frame.temp_deci_c = reading.temp_deci_c;
        frame.mode = fsm.mode();
        frame.fault_mask = fsm.fault_mask();
        frame.output_enabled = out_on;
        frame.active_preset = fsm.active_preset();

        hal.usb_cdc_write_line(format_telemetry_json(frame));
        hal.render_ips_display(frame);

        vTaskDelayUntil(&last_wake, pdMS_TO_TICKS(kTelemetryPeriodMs));
    }
}

#endif
