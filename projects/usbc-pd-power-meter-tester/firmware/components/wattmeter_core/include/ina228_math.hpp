#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

namespace wattmeter {

enum class FlowDirection : uint8_t {
    IDLE = 0,
    FORWARD = 1,  // J1 (Plug) -> J2 (Receptacle)
    REVERSE = 2,  // J2 (Receptacle) -> J1 (Plug)
};

enum class AdcRange : uint8_t {
    RANGE_163_84MV = 0,  // 312.5 nV/LSB (up to +/-16.384 A across 10mOhm)
    RANGE_40_96MV = 1,   // 78.125 nV/LSB (up to +/-4.096 A across 10mOhm)
};

struct Ina228Sample {
    uint32_t vbus_uv = 0;         // Bus voltage in microvolts
    int32_t current_ua = 0;       // Signed current in microamps (+ forward, - reverse)
    uint32_t power_mw = 0;        // Absolute instantaneous power in milliwatts
    int16_t die_temp_c_x10 = 0;   // Die temperature in 0.1 C
    FlowDirection direction = FlowDirection::IDLE;
};

struct AccumulatorStats {
    uint32_t ripple_mvpp_x10 = 0;  // Peak-to-peak VBUS ripple in 0.1 mV units
    uint32_t energy_mwh = 0;       // Integrated energy in mWh
    uint32_t charge_mah_x10 = 0;   // Integrated charge in 0.1 mAh units
    uint32_t peak_vbus_uv = 0;
    uint32_t peak_current_ua = 0;
    uint32_t peak_power_mw = 0;
};

// TI INA228 exact register conversion helpers (20-bit ADC)
int32_t sign_extend_20bit(uint32_t raw20);
uint32_t ina228_raw24_to_vbus_uv(uint32_t raw24);
int32_t ina228_raw24_to_shunt_nv(uint32_t raw24, AdcRange range);
int32_t ina228_raw24_to_current_ua(uint32_t raw24_shunt, uint32_t shunt_uohm, AdcRange range);
int16_t ina228_raw16_to_temp_c_x10(uint16_t raw16);
FlowDirection classify_flow_direction(int32_t current_ua, int32_t deadband_ua = 5000);

Ina228Sample decode_ina228_registers(
    uint32_t raw24_vbus,
    uint32_t raw24_vshunt,
    uint16_t raw16_temp,
    uint32_t shunt_uohm = 10000,
    AdcRange range = AdcRange::RANGE_163_84MV
);

// Estimate total cable + contact loop resistance in milliohms: R = (V_noload - V_load) / I
uint16_t estimate_cable_resistance_mohm(uint32_t v_noload_uv, uint32_t v_load_uv, int32_t current_ua);

// Real-time sliding-window VBUS ripple & Wh/mAh trapezoidal integrator
class PowerAccumulator {
public:
    static constexpr size_t kRippleWindow = 64;

    void reset();
    void push_sample(uint32_t timestamp_ms, const Ina228Sample& sample);
    AccumulatorStats stats() const;

private:
    std::array<uint32_t, kRippleWindow> vbus_ring_{};
    size_t ring_head_ = 0;
    size_t ring_count_ = 0;

    bool has_prev_ = false;
    uint32_t prev_ts_ms_ = 0;
    uint32_t prev_power_mw_ = 0;
    uint32_t prev_abs_current_ua_ = 0;

    double energy_mwh_acc_ = 0.0;
    double charge_mah_acc_ = 0.0;

    uint32_t peak_vbus_uv_ = 0;
    uint32_t peak_current_ua_ = 0;
    uint32_t peak_power_mw_ = 0;
};

}  // namespace wattmeter
