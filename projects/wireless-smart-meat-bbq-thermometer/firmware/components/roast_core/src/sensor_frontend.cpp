#include "sensor_frontend.hpp"

#include <cmath>

namespace roast {

namespace {
// IEC 60751 platinum RTD Callendar-Van Dusen constants (T >= 0°C)
constexpr double kCvdA = 3.9083e-3;
constexpr double kCvdB = -5.775e-7;
constexpr double kCvdC = -4.183e-12;  // Used below 0°C
}  // namespace

float pt1000_celsius_to_resistance(float temp_c, float r0_ohm) {
    const double t = static_cast<double>(temp_c);
    if (t >= 0.0) {
        return static_cast<float>(r0_ohm * (1.0 + kCvdA * t + kCvdB * t * t));
    }
    return static_cast<float>(r0_ohm * (1.0 + kCvdA * t + kCvdB * t * t + kCvdC * (t - 100.0) * t * t * t));
}

float pt1000_resistance_to_celsius(float resistance_ohm, float r0_ohm) {
    const double ratio = static_cast<double>(resistance_ohm) / static_cast<double>(r0_ohm);
    if (ratio >= 1.0) {
        // Exact analytical solution for T >= 0°C: B*T^2 + A*T + (1 - R/R0) = 0
        const double disc = kCvdA * kCvdA - 4.0 * kCvdB * (1.0 - ratio);
        if (disc < 0.0) {
            return 999.0f;
        }
        return static_cast<float>((-kCvdA + std::sqrt(disc)) / (2.0 * kCvdB));
    }
    // Below 0°C: Newton-Raphson refinement from linear estimate (converges to <0.001°C in 4 iterations)
    double t = (ratio - 1.0) / kCvdA;
    for (int i = 0; i < 6; ++i) {
        const double f = (1.0 + kCvdA * t + kCvdB * t * t + kCvdC * (t - 100.0) * t * t * t) - ratio;
        const double df = kCvdA + 2.0 * kCvdB * t + kCvdC * (4.0 * t * t * t - 300.0 * t * t);
        t -= f / df;
    }
    return static_cast<float>(t);
}

ProbeSample decode_pt1000_voltage(float probe_voltage_v, const Pt1000Config& cfg) {
    ProbeSample s{};
    if (!std::isfinite(probe_voltage_v)) {
        s.fault = ProbeFault::OPEN_CIRCUIT;
        return s;
    }
    if (probe_voltage_v <= 0.06f) {
        s.fault = ProbeFault::SHORT_GND;
        return s;
    }
    if (probe_voltage_v >= cfg.vref_v - 0.12f) {
        s.fault = ProbeFault::OPEN_CIRCUIT;
        return s;
    }

    const float denom = cfg.vref_v - probe_voltage_v;
    const float r_pt = cfg.r_top_ohm * probe_voltage_v / denom;
    s.resistance_ohm = r_pt;

    if (r_pt < 100.0f) {
        s.fault = ProbeFault::SHORT_GND;
        return s;
    }
    if (r_pt > 2500.0f) {
        s.fault = ProbeFault::OPEN_CIRCUIT;
        return s;
    }

    s.temp_c = pt1000_resistance_to_celsius(r_pt, cfg.r0_ohm);
    if (s.temp_c < cfg.min_valid_temp_c || s.temp_c > cfg.max_valid_temp_c) {
        s.fault = ProbeFault::OUT_OF_RANGE;
        return s;
    }
    s.fault = ProbeFault::OK;
    return s;
}

ProbeSample decode_max31855_raw(uint32_t raw_word) {
    ProbeSample s{};

    // Extract 12-bit signed internal cold-junction temperature (D15..D4, 0.0625°C/LSB)
    int32_t cj_raw = static_cast<int32_t>((raw_word >> 4) & 0x0FFF);
    if (cj_raw & 0x0800) {
        cj_raw |= ~0x0FFF;  // sign-extend 12-bit
    }
    s.cold_junction_c = static_cast<float>(cj_raw) * 0.0625f;

    // Hardware fault bit D16 + detailed fault flags D2(SCV), D1(SCG), D0(OC)
    const bool fault_flag = (raw_word & (1u << 16)) != 0;
    const bool scv = (raw_word & (1u << 2)) != 0;
    const bool scg = (raw_word & (1u << 1)) != 0;
    const bool oc = (raw_word & (1u << 0)) != 0;

    if (fault_flag || scv || scg || oc) {
        if (oc) {
            s.fault = ProbeFault::OPEN_CIRCUIT;
        } else if (scg) {
            s.fault = ProbeFault::SHORT_GND;
        } else if (scv) {
            s.fault = ProbeFault::SHORT_VCC;
        } else {
            s.fault = ProbeFault::OPEN_CIRCUIT;
        }
        return s;
    }

    // Extract 14-bit signed thermocouple temperature (D31..D18, 0.25°C/LSB)
    int32_t tc_raw = static_cast<int32_t>((raw_word >> 18) & 0x3FFF);
    if (tc_raw & 0x2000) {
        tc_raw |= ~0x3FFF;  // sign-extend 14-bit
    }
    s.temp_c = static_cast<float>(tc_raw) * 0.25f;

    if (s.temp_c < -20.0f || s.temp_c > 320.0f) {
        s.fault = ProbeFault::OUT_OF_RANGE;
        return s;
    }
    s.fault = ProbeFault::OK;
    return s;
}

ProbeHealthMonitor::ProbeHealthMonitor(float max_slew_c_per_sec, uint8_t fault_confirm_count)
    : max_slew_c_per_sec_(max_slew_c_per_sec), fault_confirm_count_(fault_confirm_count) {}

void ProbeHealthMonitor::reset() {
    has_last_valid_ = false;
    last_valid_temp_c_ = 25.0f;
    consecutive_spikes_ = 0;
    consecutive_hw_faults_ = 0;
}

ProbeSample ProbeHealthMonitor::filter(const ProbeSample& raw, float dt_sec) {
    if (!raw.valid()) {
        if (consecutive_hw_faults_ < 255) {
            ++consecutive_hw_faults_;
        }
        return raw;
    }
    consecutive_hw_faults_ = 0;

    if (!has_last_valid_ || dt_sec <= 0.0f) {
        has_last_valid_ = true;
        last_valid_temp_c_ = raw.temp_c;
        consecutive_spikes_ = 0;
        return raw;
    }

    const float slew = std::fabs(raw.temp_c - last_valid_temp_c_) / dt_sec;
    if (slew > max_slew_c_per_sec_) {
        ++consecutive_spikes_;
        if (consecutive_spikes_ >= fault_confirm_count_) {
            ProbeSample faulted = raw;
            faulted.fault = ProbeFault::DISCONTINUITY;
            return faulted;
        }
        // Hold last valid value during brief transient glitch
        ProbeSample held = raw;
        held.temp_c = last_valid_temp_c_;
        return held;
    }

    consecutive_spikes_ = 0;
    last_valid_temp_c_ = raw.temp_c;
    return raw;
}

}  // namespace roast
