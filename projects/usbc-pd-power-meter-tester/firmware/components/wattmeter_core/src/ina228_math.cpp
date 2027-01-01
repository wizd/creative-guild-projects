#include "ina228_math.hpp"

#include <algorithm>
#include <cmath>
#include <cstdlib>

namespace wattmeter {

int32_t sign_extend_20bit(uint32_t raw20) {
    raw20 &= 0xFFFFFu;
    if (raw20 & 0x80000u) {
        return static_cast<int32_t>(raw20 | 0xFFF00000u);
    }
    return static_cast<int32_t>(raw20);
}

uint32_t ina228_raw24_to_vbus_uv(uint32_t raw24) {
    // INA228 VBUS register is 24-bit left-aligned 20-bit unsigned: LSB = 195.3125 uV = 3125 / 16 uV
    const uint64_t code20 = (raw24 >> 4) & 0xFFFFFu;
    const uint64_t uv = (code20 * 3125ULL + 8ULL) / 16ULL;
    return static_cast<uint32_t>(uv);
}

int32_t ina228_raw24_to_shunt_nv(uint32_t raw24, AdcRange range) {
    // INA228 VSHUNT is 24-bit left-aligned 20-bit signed:
    // ADCRANGE=0: 312.5 nV/LSB (625/2 nV), ADCRANGE=1: 78.125 nV/LSB (625/8 nV)
    const int64_t code20 = sign_extend_20bit(raw24 >> 4);
    if (range == AdcRange::RANGE_163_84MV) {
        return static_cast<int32_t>((code20 * 625LL) / 2LL);
    }
    return static_cast<int32_t>((code20 * 625LL) / 8LL);
}

int32_t ina228_raw24_to_current_ua(uint32_t raw24_shunt, uint32_t shunt_uohm, AdcRange range) {
    if (shunt_uohm == 0) {
        return 0;
    }
    // I (uA) = Vshunt (nV) * 1000 / Rshunt (uOhm)
    const int64_t vshunt_nv = ina228_raw24_to_shunt_nv(raw24_shunt, range);
    const int64_t scaled = vshunt_nv * 1000LL;
    const int64_t half = static_cast<int64_t>(shunt_uohm / 2);
    if (scaled >= 0) {
        return static_cast<int32_t>((scaled + half) / static_cast<int64_t>(shunt_uohm));
    }
    return static_cast<int32_t>((scaled - half) / static_cast<int64_t>(shunt_uohm));
}

int16_t ina228_raw16_to_temp_c_x10(uint16_t raw16) {
    // INA228 DIETEMP is 16-bit signed, 7.8125 mC/LSB = 1/128 C/LSB -> * 10 / 128 for 0.1 C
    const int32_t s = static_cast<int16_t>(raw16);
    return static_cast<int16_t>((s * 10) / 128);
}

FlowDirection classify_flow_direction(int32_t current_ua, int32_t deadband_ua) {
    if (current_ua > deadband_ua) {
        return FlowDirection::FORWARD;
    }
    if (current_ua < -deadband_ua) {
        return FlowDirection::REVERSE;
    }
    return FlowDirection::IDLE;
}

Ina228Sample decode_ina228_registers(
    uint32_t raw24_vbus,
    uint32_t raw24_vshunt,
    uint16_t raw16_temp,
    uint32_t shunt_uohm,
    AdcRange range
) {
    Ina228Sample s{};
    s.vbus_uv = ina228_raw24_to_vbus_uv(raw24_vbus);
    s.current_ua = ina228_raw24_to_current_ua(raw24_vshunt, shunt_uohm, range);
    s.direction = classify_flow_direction(s.current_ua);
    const uint64_t abs_ua = static_cast<uint64_t>(std::llabs(static_cast<long long>(s.current_ua)));
    // P (mW) = V (uV) * I (uA) / 1e9
    s.power_mw = static_cast<uint32_t>((static_cast<uint64_t>(s.vbus_uv) * abs_ua + 500000000ULL) / 1000000000ULL);
    s.die_temp_c_x10 = ina228_raw16_to_temp_c_x10(raw16_temp);
    return s;
}

uint16_t estimate_cable_resistance_mohm(uint32_t v_noload_uv, uint32_t v_load_uv, int32_t current_ua) {
    const uint64_t abs_ua = static_cast<uint64_t>(std::llabs(static_cast<long long>(current_ua)));
    if (abs_ua < 200000ULL || v_noload_uv <= v_load_uv) {
        return 0;  // Require >= 200 mA load and positive drop for reliable estimation
    }
    const uint64_t dv_uv = static_cast<uint64_t>(v_noload_uv - v_load_uv);
    // R (mOhm) = (dV_uV * 1000) / I_uA
    const uint64_t mohm = (dv_uv * 1000ULL + abs_ua / 2ULL) / abs_ua;
    return static_cast<uint16_t>(std::min<uint64_t>(mohm, 65535ULL));
}

void PowerAccumulator::reset() {
    vbus_ring_.fill(0);
    ring_head_ = 0;
    ring_count_ = 0;
    has_prev_ = false;
    prev_ts_ms_ = 0;
    prev_power_mw_ = 0;
    prev_abs_current_ua_ = 0;
    energy_mwh_acc_ = 0.0;
    charge_mah_acc_ = 0.0;
    peak_vbus_uv_ = 0;
    peak_current_ua_ = 0;
    peak_power_mw_ = 0;
}

void PowerAccumulator::push_sample(uint32_t timestamp_ms, const Ina228Sample& sample) {
    vbus_ring_[ring_head_] = sample.vbus_uv;
    ring_head_ = (ring_head_ + 1) % kRippleWindow;
    if (ring_count_ < kRippleWindow) {
        ++ring_count_;
    }

    const uint32_t abs_ua = static_cast<uint32_t>(std::llabs(static_cast<long long>(sample.current_ua)));
    peak_vbus_uv_ = std::max(peak_vbus_uv_, sample.vbus_uv);
    peak_current_ua_ = std::max(peak_current_ua_, abs_ua);
    peak_power_mw_ = std::max(peak_power_mw_, sample.power_mw);

    if (has_prev_ && timestamp_ms > prev_ts_ms_) {
        const double dt_hours = static_cast<double>(timestamp_ms - prev_ts_ms_) / 3600000.0;
        const double avg_mw = 0.5 * (static_cast<double>(prev_power_mw_) + static_cast<double>(sample.power_mw));
        const double avg_ma = 0.5 * (static_cast<double>(prev_abs_current_ua_) + static_cast<double>(abs_ua)) / 1000.0;
        energy_mwh_acc_ += avg_mw * dt_hours;
        charge_mah_acc_ += avg_ma * dt_hours;
    }

    has_prev_ = true;
    prev_ts_ms_ = timestamp_ms;
    prev_power_mw_ = sample.power_mw;
    prev_abs_current_ua_ = abs_ua;
}

AccumulatorStats PowerAccumulator::stats() const {
    AccumulatorStats out{};
    if (ring_count_ > 0) {
        uint32_t v_min = vbus_ring_[0];
        uint32_t v_max = vbus_ring_[0];
        for (size_t i = 1; i < ring_count_; ++i) {
            v_min = std::min(v_min, vbus_ring_[i]);
            v_max = std::max(v_max, vbus_ring_[i]);
        }
        // Convert uV peak-to-peak to 0.1 mV units (100 uV per unit)
        out.ripple_mvpp_x10 = (v_max - v_min + 50u) / 100u;
    }
    out.energy_mwh = static_cast<uint32_t>(std::llround(energy_mwh_acc_));
    out.charge_mah_x10 = static_cast<uint32_t>(std::llround(charge_mah_acc_ * 10.0));
    out.peak_vbus_uv = peak_vbus_uv_;
    out.peak_current_ua = peak_current_ua_;
    out.peak_power_mw = peak_power_mw_;
    return out;
}

}  // namespace wattmeter
