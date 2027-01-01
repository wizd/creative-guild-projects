#include <array>

#include "drivers.hpp"
#include "power_allocator.hpp"
#include "thermal_manager.hpp"
#include "trickle_monitor.hpp"

#ifdef ESP_PLATFORM
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#endif

namespace {

constexpr const char* kTag = "DockPower140";

void run_control_loop() {
    dockpower::hal::HardwareBus bus;
    dockpower::hal::DisplayUi display;
    dockpower::hal::RotaryEncoder encoder;
    dockpower::hal::TelemetryClient uplink("http://dockpower-dashboard.local:3000/api/telemetry/ingest");

    bus.init();
    display.init();
    encoder.init();

    dockpower::PowerAllocator allocator;
    dockpower::ThermalManager thermal_mgr;
    dockpower::TrickleMonitor trickle_mon;

    std::array<dockpower::PortPolicy, dockpower::kPortCount> policies{};
    int selected_menu = 0;

    for (;;) {
        dockpower::hal::TelemetryFrame frame{};
        bus.read_ina3221_all(frame.input_voltage_v, frame.ports);
        const auto thermal_in = bus.read_thermal_sensors(1000);
        frame.fan_rpm = thermal_in.fan_rpm;

        const auto enc_ev = encoder.poll();
        if (enc_ev == dockpower::hal::EncoderEvent::CW_STEP) {
            selected_menu = (selected_menu + 1) % 3;
            allocator.set_mode(static_cast<dockpower::AllocationMode>(selected_menu));
        } else if (enc_ev == dockpower::hal::EncoderEvent::CCW_STEP) {
            selected_menu = (selected_menu + 2) % 3;
            allocator.set_mode(static_cast<dockpower::AllocationMode>(selected_menu));
        } else if (enc_ev == dockpower::hal::EncoderEvent::LONG_PRESS) {
            allocator.set_mode(dockpower::AllocationMode::NIGHT_QUIET);
            selected_menu = 2;
        }

        frame.mode = allocator.mode();
        frame.thermal = thermal_mgr.update(thermal_in, frame.mode);

        std::array<bool, dockpower::kPortCount> cutoffs{};
        for (int i = 0; i < dockpower::kPortCount; ++i) {
            frame.trickle[i] = trickle_mon.update_port(i, frame.ports[i], policies[i], 1);
            cutoffs[i] = frame.trickle[i].cutoff_requested;
        }

        frame.allocation = allocator.compute(
            frame.input_voltage_v, frame.thermal, policies, frame.ports, cutoffs);

        bus.apply_sw3518s_limits(frame.allocation);
        bus.set_fan_pwm(frame.thermal.fan_pwm_pct);
        bus.set_port_leds(frame.trickle, frame.allocation);
        display.render(frame, selected_menu);
        uplink.post_frame(frame);

#ifdef ESP_PLATFORM
        ESP_LOGI(kTag, "Mode=%u Stage=%u Budget=%.1fW Fan=%.0f%%",
                 static_cast<unsigned>(frame.mode),
                 static_cast<unsigned>(frame.thermal.stage),
                 frame.allocation.effective_total_cap_w,
                 frame.thermal.fan_pwm_pct);
        vTaskDelay(pdMS_TO_TICKS(1000));
#else
        (void)kTag;
        break;
#endif
    }
}

} // namespace

extern "C" void app_main(void) {
    run_control_loop();
}
