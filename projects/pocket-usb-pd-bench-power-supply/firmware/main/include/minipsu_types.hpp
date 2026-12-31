#pragma once

#include <cstdint>

namespace minipsu {

enum class OperatingMode : uint8_t {
    kOff = 0,
    kCv = 1,
    kCc = 2,
    kFault = 3,
};

enum FaultFlag : uint8_t {
    kFaultNone       = 0x00,
    kFaultOvp        = 0x01,
    kFaultOcp        = 0x02,
    kFaultOtp        = 0x04,
    kFaultUvlo       = 0x08,
    kFaultRevCurrent = 0x10,
    kFaultEstop      = 0x20,
};

struct PresetSlot {
    const char* name;
    uint16_t voltage_mv;
    uint16_t current_ma;
};

struct SensorReading {
    uint32_t timestamp_ms = 0;
    uint16_t v_out_mv = 0;
    int16_t  i_out_ma = 0;     // Signed to detect reverse backfeed current
    uint16_t v_in_mv = 20000;
    int16_t  temp_deci_c = 250; // 25.0 C
    bool     hw_cc_active = false;
};

struct TelemetryFrame {
    uint32_t timestamp_ms = 0;
    uint16_t v_set_mv = 5000;
    uint16_t v_out_mv = 0;
    uint16_t i_set_ma = 2000;
    int16_t  i_out_ma = 0;
    uint32_t p_out_mw = 0;
    double   energy_mah = 0.0;
    double   energy_wh = 0.0;
    uint16_t v_in_mv = 20000;
    int16_t  temp_deci_c = 250;
    OperatingMode mode = OperatingMode::kOff;
    uint8_t  fault_mask = kFaultNone;
    bool     output_enabled = false;
    int8_t   active_preset = 1;
};

constexpr const char* mode_to_string(OperatingMode mode) {
    switch (mode) {
        case OperatingMode::kOff:   return "OFF";
        case OperatingMode::kCv:    return "CV";
        case OperatingMode::kCc:    return "CC";
        case OperatingMode::kFault: return "FAULT";
    }
    return "OFF";
}

}  // namespace minipsu
