#pragma once

#include <array>
#include <cstdint>
#include <string>

#include "dockpower_types.hpp"

namespace dockpower::hal {

struct TelemetryFrame {
    float input_voltage_v = 24.0f;
    std::array<PortReading, kPortCount> ports{};
    ThermalDecision thermal{};
    AllocationDecision allocation{};
    std::array<TrickleStatus, kPortCount> trickle{};
    AllocationMode mode = AllocationMode::AI_DYNAMIC_BALANCE;
    uint16_t fan_rpm = 0;
};

class HardwareBus {
public:
    bool init();
    bool read_ina3221_all(float& input_voltage_v, std::array<PortReading, kPortCount>& ports);
    bool apply_sw3518s_limits(const AllocationDecision& decision);
    ThermalInput read_thermal_sensors(uint32_t dt_ms);
    void set_fan_pwm(float pwm_pct);
    void set_port_leds(const std::array<TrickleStatus, kPortCount>& trickle,
                       const AllocationDecision& decision);
};

class DisplayUi {
public:
    bool init();
    // Renders the 320x240 landscape dashboard: total W gauge, mode badge, 4-port bar chart & thermal bar
    void render(const TelemetryFrame& frame, int selected_menu_idx);
};

enum class EncoderEvent : uint8_t {
    NONE = 0,
    CW_STEP = 1,
    CCW_STEP = 2,
    SHORT_PRESS = 3,
    LONG_PRESS = 4,
};

class RotaryEncoder {
public:
    bool init();
    EncoderEvent poll();
};

class TelemetryClient {
public:
    explicit TelemetryClient(std::string endpoint_url);
    bool post_frame(const TelemetryFrame& frame);

private:
    std::string endpoint_url_;
};

} // namespace dockpower::hal
