#include "pocketmeter_core.hpp"

#include <cassert>
#include <cmath>
#include <cstdio>
#include <iostream>
#include <string>

using namespace pocketmeter;

static int g_passed = 0;

#define CHECK(cond)                                                                      \
    do {                                                                                 \
        if (!(cond)) {                                                                   \
            std::cerr << "FAIL at " << __FILE__ << ":" << __LINE__ << " -> " #cond "\n"; \
            return 1;                                                                    \
        }                                                                                \
    } while (0)

#define CHECK_NEAR(actual, expected, tol)                                                \
    do {                                                                                 \
        const double _a = (actual);                                                      \
        const double _e = (expected);                                                    \
        if (std::abs(_a - _e) > (tol)) {                                                 \
            std::cerr << "FAIL at " << __FILE__ << ":" << __LINE__                       \
                      << " actual=" << _a << " expected=" << _e << " tol=" << (tol) << "\n"; \
            return 1;                                                                    \
        }                                                                                \
    } while (0)

static int test_voltage_autorange_hysteresis() {
    PocketMeterEngine eng;
    eng.set_mode(MeterMode::DCV);
    // Start safe on 36V range, drop down to 3.3V after 3 ticks < 2.85V
    CHECK(eng.voltage_range() == VoltageRange::V_36V);
    for (int i = 0; i < 3; ++i) {
        RawSampleInput in{};
        in.ts_ms = static_cast<uint32_t>(i * 10);
        in.adc_volts = 2.50 / kDividerRatio36V;
        eng.step(in);
    }
    CHECK(eng.voltage_range() == VoltageRange::V_3V3);

    // Oscillate inside deadband (2.90V..3.10V) for 50 samples — must NOT chatter
    for (int i = 0; i < 50; ++i) {
        RawSampleInput in{};
        in.ts_ms = static_cast<uint32_t>(100 + i * 10);
        in.adc_volts = (i % 2 == 0) ? 2.90 : 3.12;
        eng.step(in);
        CHECK(eng.voltage_range() == VoltageRange::V_3V3);
    }

    // Exceed 3.15V for 2 consecutive samples -> switches up to 36V
    for (int i = 0; i < 2; ++i) {
        RawSampleInput in{};
        in.ts_ms = static_cast<uint32_t>(700 + i * 10);
        in.adc_volts = 3.20;
        eng.step(in);
    }
    CHECK(eng.voltage_range() == VoltageRange::V_36V);

    // Hover at 2.95V (above 2.85V hysteresis floor) -> stays on 36V
    for (int i = 0; i < 10; ++i) {
        RawSampleInput in{};
        in.ts_ms = static_cast<uint32_t>(800 + i * 10);
        in.adc_volts = 2.95 / kDividerRatio36V;
        eng.step(in);
        CHECK(eng.voltage_range() == VoltageRange::V_36V);
    }

    // Immediate protective up-range if spiking to 3.28V from 3.3V range
    eng.set_manual_range(0);
    eng.set_auto_range(true);
    CHECK(eng.voltage_range() == VoltageRange::V_3V3);
    RawSampleInput spike{};
    spike.ts_ms = 950;
    spike.adc_volts = 3.28;
    eng.step(spike);
    CHECK(eng.voltage_range() == VoltageRange::V_36V);

    ++g_passed;
    return 0;
}

static int test_calibration_coefficients() {
    PocketMeterEngine eng;
    // Reject absurd calibration values
    CHECK(!eng.calibration().set_voltage_cal(VoltageRange::V_36V, {1.50, 0.0}));
    CHECK(!eng.calibration().set_voltage_cal(VoltageRange::V_36V, {1.00, 5.0}));
    // Apply realistic 0.5% gain & -12mV offset correction
    CHECK(eng.calibration().set_voltage_cal(VoltageRange::V_36V, {1.005, -0.012}));
    CHECK(eng.calibration().set_current_cal(CurrentRange::I_2A, {0.992, 0.004}));

    eng.set_mode(MeterMode::DCV);
    eng.set_manual_range(1);  // 36V
    RawSampleInput in{};
    in.ts_ms = 10;
    in.adc_volts = 12.000 / kDividerRatio36V;
    auto f = eng.step(in);
    CHECK_NEAR(f.value, 12.000 * 1.005 - 0.012, 1e-4);

    eng.set_mode(MeterMode::DCA);
    eng.set_manual_range(1);  // 2A
    in.shunt_amp_volts = 2.000;  // 1.000A across 0.1R * 20V/V
    auto fi = eng.step(in);
    CHECK_NEAR(fi.value, 1.000 * 0.992 + 0.004, 1e-4);

    ++g_passed;
    return 0;
}

static int test_continuity_under_20ms() {
    ContinuityDetector det;
    // Open circuit
    auto s0 = det.update(10000.0, 0);
    CHECK(!s0.active);
    // Probe touches 22 Ohm trace at t=100ms, polled every 5ms
    auto s1 = det.update(22.0, 100);
    CHECK(!s1.active);
    auto s2 = det.update(22.0, 105);
    CHECK(s2.active);
    CHECK(s2.detect_latency_ms < 20);
    // Hysteresis: 52 Ohm stays latched ON (< 55 Ohm release)
    auto s3 = det.update(52.0, 115);
    CHECK(s3.active);
    // Releases above 55 Ohm
    auto s4 = det.update(58.0, 125);
    CHECK(!s4.active);

    // Dead short (< 15 Ohm) latches immediately (<1ms)
    auto s5 = det.update(1.2, 200);
    CHECK(s5.active);
    CHECK(s5.detect_latency_ms < 20);

    ++g_passed;
    return 0;
}

static int test_true_rms_waveform_stats() {
    // 1. 10 Vpk pure sine wave over 64 samples -> True-RMS = AC-RMS = 7.07106V, DC = 0V
    TrueRmsAccumulator acc(64);
    for (int i = 0; i < 64; ++i) {
        const double theta = (2.0 * M_PI * i) / 64.0;
        acc.push(10.0 * std::sin(theta));
    }
    auto ws = acc.compute();
    CHECK_NEAR(ws.dc_mean, 0.0, 1e-6);
    CHECK_NEAR(ws.true_rms, 10.0 / std::sqrt(2.0), 1e-4);
    CHECK_NEAR(ws.ac_rms, 10.0 / std::sqrt(2.0), 1e-4);
    CHECK_NEAR(ws.vpp, 20.0, 1e-3);
    CHECK_NEAR(ws.crest_factor, std::sqrt(2.0), 1e-3);

    // 2. 5.0V 25% duty unipolar PWM -> DC = 1.25V, True-RMS = 5*sqrt(0.25) = 2.50V, AC-RMS = sqrt(6.25 - 1.5625) = 2.16506V
    acc.reset();
    for (int i = 0; i < 64; ++i) {
        acc.push((i < 16) ? 5.0 : 0.0);
    }
    auto wp = acc.compute();
    CHECK_NEAR(wp.dc_mean, 1.25, 1e-6);
    CHECK_NEAR(wp.true_rms, 2.50, 1e-6);
    CHECK_NEAR(wp.ac_rms, std::sqrt(4.6875), 1e-4);

    ++g_passed;
    return 0;
}

static int test_resistance_and_diode() {
    PocketMeterEngine eng;
    eng.set_mode(MeterMode::OHM);
    eng.set_manual_range(2);  // 20k range (R_ref = 10k)
    // 10k DUT -> V_adc = V_ref * (10k / (10k + 10k)) = 1.500V
    RawSampleInput in{};
    in.ts_ms = 10;
    in.vref_volts = 3.000;
    in.adc_volts = 1.500;
    auto f = eng.step(in);
    CHECK_NEAR(f.value, 10000.0, 1e-2);
    CHECK(!f.overload);

    // Auto-range up to 1M range on 470k resistor
    eng.set_auto_range(true);
    for (int i = 0; i < 8; ++i) {
        const double rref = PocketMeterEngine::rref_for_range(eng.resistance_range());
        in.ts_ms = static_cast<uint32_t>(20 + i * 10);
        in.adc_volts = 3.000 * (470000.0 / (rref + 470000.0));
        f = eng.step(in);
    }
    CHECK(eng.resistance_range() == ResistanceRange::R_1M);
    CHECK_NEAR(f.value, 470000.0, 10.0);

    // Diode Vf = 0.682V
    eng.set_mode(MeterMode::DIODE);
    in.adc_volts = 0.682;
    auto fd = eng.step(in);
    CHECK_NEAR(fd.value, 0.682, 1e-4);
    CHECK(!fd.overload);

    // Reverse biased diode -> OL
    in.adc_volts = 2.98;
    auto fdol = eng.step(in);
    CHECK(fdol.overload);

    ++g_passed;
    return 0;
}

static int test_hold_rel_and_selv_safety() {
    PocketMeterEngine eng;
    eng.set_mode(MeterMode::DCV);
    eng.set_manual_range(1);

    RawSampleInput in{};
    in.ts_ms = 10;
    in.adc_volts = 5.000 / kDividerRatio36V;
    auto f1 = eng.step(in);
    CHECK_NEAR(f1.value, 5.000, 1e-3);

    // Enable REL at 5.000V -> 5.125V reads +0.125V
    eng.toggle_rel();
    in.ts_ms = 20;
    in.adc_volts = 5.125 / kDividerRatio36V;
    auto f2 = eng.step(in);
    CHECK(f2.rel);
    CHECK_NEAR(f2.value, 0.125, 1e-3);

    // Enable HOLD -> freezes 0.125V even as input rises to 12.0V
    eng.toggle_hold();
    in.ts_ms = 30;
    in.adc_volts = 12.000 / kDividerRatio36V;
    auto f3 = eng.step(in);
    CHECK(f3.hold);
    CHECK_NEAR(f3.value, 0.125, 1e-3);
    CHECK(!f3.selv_warn);

    // CRITICAL SAFETY TEST: Even while HOLD is active, >36V MUST assert selv_warn & overload!
    in.ts_ms = 40;
    in.adc_volts = 38.500 / kDividerRatio36V;
    auto f4 = eng.step(in);
    CHECK(f4.hold);
    CHECK(f4.selv_warn);
    CHECK(f4.overload);

    ++g_passed;
    return 0;
}

static int test_ndjson_protocol_and_commands() {
    PocketMeterEngine eng;
    CHECK(eng.process_command("{\"cmd\":\"set_mode\",\"mode\":\"PWM\"}"));
    CHECK(eng.mode() == MeterMode::PWM);

    RawSampleInput in{};
    in.ts_ms = 1234;
    in.freq_hz = 1000.5;
    in.duty_pct = 35.25;
    in.vbat_volts = 3.95;
    auto f = eng.step(in);
    const std::string line = PocketMeterEngine::format_ndjson(f);
    CHECK(line.find("\"mode\":\"PWM\"") != std::string::npos);
    CHECK(line.find("\"freq_hz\":1000.50") != std::string::npos);
    CHECK(line.find("\"duty_pct\":35.25") != std::string::npos);
    CHECK(line.find("\"unit\":\"Hz\"") != std::string::npos);

    CHECK(eng.process_command("{\"cmd\":\"set_mode\",\"mode\":\"DCV\"}"));
    CHECK(eng.process_command("{\"cmd\":\"set_range\",\"auto\":false,\"range_idx\":0}"));
    CHECK(!eng.auto_range());
    CHECK(eng.voltage_range() == VoltageRange::V_3V3);
    CHECK(eng.process_command("{\"cmd\":\"toggle_hold\"}"));
    CHECK(eng.hold());
    CHECK(eng.process_command("{\"cmd\":\"toggle_rel\"}"));
    CHECK(eng.rel());
    CHECK(eng.process_command("{\"cmd\":\"reset_stats\"}"));

    ++g_passed;
    return 0;
}

int main() {
    if (test_voltage_autorange_hysteresis() != 0) return 1;
    if (test_calibration_coefficients() != 0) return 1;
    if (test_continuity_under_20ms() != 0) return 1;
    if (test_true_rms_waveform_stats() != 0) return 1;
    if (test_resistance_and_diode() != 0) return 1;
    if (test_hold_rel_and_selv_safety() != 0) return 1;
    if (test_ndjson_protocol_and_commands() != 0) return 1;
    std::cout << "ALL " << g_passed << " POCKETMETER C++17 FIRMWARE UNIT TEST SUITES PASSED!\n";
    return 0;
}
