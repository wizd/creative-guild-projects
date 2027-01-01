#pragma once

#include <cstdint>

namespace roast {

enum class SensorType : uint8_t {
    PT1000_ADS1115 = 0,
    KTYPE_MAX31855 = 1
};

enum class ProbeFault : uint8_t {
    OK = 0,
    OPEN_CIRCUIT = 1,
    SHORT_GND = 2,
    SHORT_VCC = 3,
    OUT_OF_RANGE = 4,
    DISCONTINUITY = 5
};

struct ProbeSample {
    float temp_c = 0.0f;
    float cold_junction_c = 25.0f;
    float resistance_ohm = 0.0f;
    ProbeFault fault = ProbeFault::OK;
    bool valid() const { return fault == ProbeFault::OK; }
};

struct Pt1000Config {
    float vref_v = 2.500f;
    float r_top_ohm = 2000.0f;
    float r0_ohm = 1000.0f;
    float min_valid_temp_c = -20.0f;
    float max_valid_temp_c = 315.0f;
};

/// Convert PT1000 resistance (Ohms) to Celsius using IEC 60751 Callendar-Van Dusen equation.
float pt1000_resistance_to_celsius(float resistance_ohm, float r0_ohm = 1000.0f);

/// Forward IEC 60751 model (Celsius -> Ohms), useful for calibration & testing.
float pt1000_celsius_to_resistance(float temp_c, float r0_ohm = 1000.0f);

/// Decode ADS1115 bridge voltage (Volts) into ProbeSample with open/short/range fault checks.
ProbeSample decode_pt1000_voltage(float probe_voltage_v, const Pt1000Config& cfg = Pt1000Config{});

/// Decode raw 32-bit SPI word from MAX31855K (14-bit TC + 12-bit CJ + SCV/SCG/OC faults).
ProbeSample decode_max31855_raw(uint32_t raw_word);

/// Stateful disconnect / intermittent-wire discontinuity watchdog per probe channel.
class ProbeHealthMonitor {
public:
    explicit ProbeHealthMonitor(float max_slew_c_per_sec = 40.0f, uint8_t fault_confirm_count = 3);

    void reset();
    ProbeSample filter(const ProbeSample& raw, float dt_sec);

private:
    float max_slew_c_per_sec_;
    uint8_t fault_confirm_count_;
    bool has_last_valid_ = false;
    float last_valid_temp_c_ = 25.0f;
    uint8_t consecutive_spikes_ = 0;
    uint8_t consecutive_hw_faults_ = 0;
};

}  // namespace roast
