#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <limits>
#include <string>

#include "ble_protocol.hpp"
#include "roast_presets.hpp"
#include "sensor_frontend.hpp"
#include "thermal_predictor.hpp"

namespace {

int g_passed = 0;
int g_failed = 0;

void expect_true(bool cond, const char* expr, const char* file, int line) {
    if (cond) {
        ++g_passed;
    } else {
        ++g_failed;
        std::cerr << "[FAIL] " << file << ":" << line << " -> " << expr << "\n";
    }
}

void expect_near(double actual, double expected, double tol, const char* label, const char* file, int line) {
    if (std::fabs(actual - expected) <= tol) {
        ++g_passed;
    } else {
        ++g_failed;
        std::cerr << "[FAIL] " << file << ":" << line << " -> " << label
                  << " actual=" << actual << " expected=" << expected << " tol=" << tol << "\n";
    }
}

#define EXPECT_TRUE(x) expect_true((x), #x, __FILE__, __LINE__)
#define EXPECT_NEAR(a, e, t) expect_near((a), (e), (t), #a " ~= " #e, __FILE__, __LINE__)

void test_usda_presets() {
    size_t count = 0;
    const auto* all = roast::get_all_presets(count);
    EXPECT_TRUE(count == roast::kPresetCount);
    EXPECT_TRUE(all != nullptr);

    const auto& mr = roast::get_preset(roast::PresetId::STEAK_MEDIUM_RARE);
    EXPECT_NEAR(mr.target_temp_c, 57.0, 0.01);
    EXPECT_NEAR(mr.carryover_margin_c, 3.0, 0.01);

    const auto& chicken = roast::get_preset(roast::PresetId::ROAST_CHICKEN);
    EXPECT_NEAR(chicken.target_temp_c, 74.0, 0.01);
    EXPECT_TRUE(chicken.usda_minimum_met);

    const auto& pork = roast::get_preset(roast::PresetId::PORK_SHOULDER_BBQ);
    EXPECT_NEAR(pork.target_temp_c, 93.0, 0.01);

    const auto& sv = roast::get_preset(roast::PresetId::SOUS_VIDE_STEAK);
    EXPECT_NEAR(sv.target_temp_c, 55.0, 0.01);
    EXPECT_NEAR(sv.carryover_margin_c, 0.5, 0.01);

    // Preset cycling wraps cleanly
    roast::PresetId cur = roast::PresetId::STEAK_RARE;
    for (size_t i = 0; i < roast::kPresetCount; ++i) {
        cur = roast::next_preset(cur);
    }
    EXPECT_TRUE(cur == roast::PresetId::STEAK_RARE);

    // Clamping bounds
    EXPECT_NEAR(roast::clamp_custom_target(10.0f), 30.0, 0.01);
    EXPECT_NEAR(roast::clamp_custom_target(400.0f), 280.0, 0.01);
    EXPECT_NEAR(roast::clamp_carryover_margin(-2.0f), 0.0, 0.01);
    EXPECT_NEAR(roast::clamp_carryover_margin(15.0f), 10.0, 0.01);
}

void test_pt1000_conversion_and_faults() {
    roast::Pt1000Config cfg{};
    // Verify < 0.02°C inversion accuracy across the full 0..300°C cooking range
    const float test_temps[] = {0.0f, 20.0f, 54.0f, 63.0f, 74.0f, 100.0f, 180.0f, 250.0f, 300.0f};
    for (float t : test_temps) {
        const float r = roast::pt1000_celsius_to_resistance(t);
        const float v = cfg.vref_v * r / (cfg.r_top_ohm + r);
        const auto s = roast::decode_pt1000_voltage(v, cfg);
        EXPECT_TRUE(s.valid());
        EXPECT_NEAR(s.temp_c, t, 0.02);
    }

    // Open-circuit probe (unplugged -> pulled up to Vref 2.50V)
    const auto open_s = roast::decode_pt1000_voltage(2.48f, cfg);
    EXPECT_TRUE(open_s.fault == roast::ProbeFault::OPEN_CIRCUIT);

    // Short-to-GND probe (0.02V)
    const auto short_s = roast::decode_pt1000_voltage(0.02f, cfg);
    EXPECT_TRUE(short_s.fault == roast::ProbeFault::SHORT_GND);

    // NaN voltage -> fault
    const auto nan_s = roast::decode_pt1000_voltage(std::numeric_limits<float>::quiet_NaN(), cfg);
    EXPECT_TRUE(!nan_s.valid());

    // Out-of-range (340°C exceeds 315°C probe/food-line limit)
    const float r_hot = roast::pt1000_celsius_to_resistance(340.0f);
    const float v_hot = cfg.vref_v * r_hot / (cfg.r_top_ohm + r_hot);
    const auto hot_s = roast::decode_pt1000_voltage(v_hot, cfg);
    EXPECT_TRUE(hot_s.fault == roast::ProbeFault::OUT_OF_RANGE);
}

void test_max31855_decoder_and_faults() {
    // Construct valid MAX31855 word: TC = +215.25°C (861 * 0.25), CJ = +26.5°C (424 * 0.0625)
    const uint32_t valid_word = (static_cast<uint32_t>(861) << 18) | (static_cast<uint32_t>(424) << 4);
    const auto s = roast::decode_max31855_raw(valid_word);
    EXPECT_TRUE(s.valid());
    EXPECT_NEAR(s.temp_c, 215.25, 0.001);
    EXPECT_NEAR(s.cold_junction_c, 26.5, 0.001);

    // Negative temperature (-5.5°C -> -22 in 14-bit two's complement)
    const uint32_t neg_tc = (static_cast<uint32_t>(-22) & 0x3FFF) << 18;
    const auto s_neg = roast::decode_max31855_raw(neg_tc | (400u << 4));
    EXPECT_TRUE(s_neg.valid());
    EXPECT_NEAR(s_neg.temp_c, -5.5, 0.001);

    // Open-circuit fault (D16 | D0)
    const auto s_oc = roast::decode_max31855_raw((1u << 16) | (1u << 0));
    EXPECT_TRUE(s_oc.fault == roast::ProbeFault::OPEN_CIRCUIT);

    // Short-to-GND fault (D16 | D1)
    const auto s_scg = roast::decode_max31855_raw((1u << 16) | (1u << 1));
    EXPECT_TRUE(s_scg.fault == roast::ProbeFault::SHORT_GND);

    // Short-to-VCC fault (D16 | D2)
    const auto s_scv = roast::decode_max31855_raw((1u << 16) | (1u << 2));
    EXPECT_TRUE(s_scv.fault == roast::ProbeFault::SHORT_VCC);
}

void test_probe_discontinuity_watchdog() {
    roast::ProbeHealthMonitor mon(40.0f, 3);
    roast::ProbeSample good{};
    good.temp_c = 52.0f;
    EXPECT_TRUE(mon.filter(good, 1.0f).valid());

    // Single brief EMI glitch (jump to 160°C for 1 sample) is rejected/held, NOT latched as fault
    roast::ProbeSample glitch{};
    glitch.temp_c = 160.0f;
    const auto held1 = mon.filter(glitch, 1.0f);
    EXPECT_TRUE(held1.valid());
    EXPECT_NEAR(held1.temp_c, 52.0, 0.01);

    // Sustained unphysical jump for 3 consecutive samples -> DISCONTINUITY fault
    (void)mon.filter(glitch, 1.0f);
    const auto faulted = mon.filter(glitch, 1.0f);
    EXPECT_TRUE(faulted.fault == roast::ProbeFault::DISCONTINUITY);
}

void test_thermal_eta_and_carryover_3c_alert() {
    // Simulate Newton's Law of Heating for a thick ribeye steak in a 205°C oven:
    // T_core(t) = T_amb - (T_amb - T0) * exp(-t / tau), T0 = 15°C, T_amb = 205°C, tau = 3600s
    // Target = 57.0°C (Medium-Rare), Carryover margin = 3.0°C -> Pull alert must fire at 54.0°C!
    roast::ThermalPredictor pred;
    pred.apply_preset(roast::PresetId::STEAK_MEDIUM_RARE);

    const double t_amb = 205.0;
    const double t0 = 15.0;
    const double tau = 3600.0;
    const double true_pull_time = -tau * std::log((t_amb - 54.0) / (t_amb - t0));  // ~827.7 s

    bool saw_cooking_eta = false;
    bool saw_carryover = false;
    bool saw_target = false;
    double carryover_trigger_temp = 0.0;
    int32_t eta_at_400s = -1;

    for (int sec = 0; sec <= 1200; sec += 5) {
        const double core_t = t_amb - (t_amb - t0) * std::exp(-static_cast<double>(sec) / tau);
        roast::ProbeSample pa{};
        pa.temp_c = static_cast<float>(core_t);
        roast::ProbeSample pb{};
        pb.temp_c = static_cast<float>(t_amb);

        const auto out = pred.update(static_cast<double>(sec), pa, pb);

        if (sec == 400) {
            eta_at_400s = out.eta_seconds;
            saw_cooking_eta = (out.state == roast::CookState::COOKING && out.eta_seconds > 0);
        }
        if (!saw_carryover && out.state == roast::CookState::CARRYOVER_ALERT) {
            saw_carryover = true;
            carryover_trigger_temp = out.core_filtered_c;
            EXPECT_TRUE(out.buzzer_active);
            EXPECT_TRUE(out.eta_seconds == 0);
        }
        if (out.state == roast::CookState::TARGET_REACHED) {
            saw_target = true;
            EXPECT_TRUE(out.buzzer_active);
            break;
        }
    }

    EXPECT_TRUE(saw_cooking_eta);
    // At t=400s, true remaining time to 54°C is ~428s; Newton+linear predictor should be within +/-15%
    const double true_rem_400 = true_pull_time - 400.0;
    EXPECT_NEAR(static_cast<double>(eta_at_400s), true_rem_400, true_rem_400 * 0.15);

    EXPECT_TRUE(saw_carryover);
    // Carryover alert must fire right at 54.0°C (target 57°C - 3°C) within EMA lag tolerance
    EXPECT_NEAR(carryover_trigger_temp, 54.0, 0.6);
    EXPECT_TRUE(saw_target);

    // Verify mute silences buzzer without clearing state
    pred.set_muted(true);
    roast::ProbeSample pa_done{};
    pa_done.temp_c = 58.0f;
    roast::ProbeSample pb_done{};
    pb_done.temp_c = 205.0f;
    const auto muted_out = pred.update(1205.0, pa_done, pb_done);
    EXPECT_TRUE(muted_out.state == roast::CookState::TARGET_REACHED);
    EXPECT_TRUE(!muted_out.buzzer_active);
}

void test_bbq_stall_and_probe_disconnect_in_cook() {
    roast::ThermalPredictor pred;
    pred.apply_preset(roast::PresetId::PORK_SHOULDER_BBQ);  // Target 93°C

    // Feed 25 samples stuck at 69.0°C in a 120°C smoker -> BBQ stall detected
    roast::PredictorOutput out{};
    for (int i = 0; i < 25; ++i) {
        roast::ProbeSample pa{};
        pa.temp_c = 69.0f;
        roast::ProbeSample pb{};
        pb.temp_c = 120.0f;
        out = pred.update(i * 10.0, pa, pb);
    }
    EXPECT_TRUE(out.stall_detected);
    EXPECT_TRUE(out.eta_seconds == -1);

    // Probe B (Ambient) disconnects -> core monitoring continues with probe_b_warning=true
    roast::ProbeSample pa_ok{};
    pa_ok.temp_c = 70.0f;
    roast::ProbeSample pb_open{};
    pb_open.fault = roast::ProbeFault::OPEN_CIRCUIT;
    const auto out_b_warn = pred.update(260.0, pa_ok, pb_open);
    EXPECT_TRUE(out_b_warn.probe_b_warning);
    EXPECT_TRUE(out_b_warn.state != roast::CookState::FAULT);

    // Probe A (Core) disconnects -> immediate FAULT state and buzzer active
    roast::ProbeSample pa_open{};
    pa_open.fault = roast::ProbeFault::OPEN_CIRCUIT;
    roast::ProbeSample pb_ok{};
    pb_ok.temp_c = 120.0f;
    const auto out_a_fault = pred.update(270.0, pa_open, pb_ok);
    EXPECT_TRUE(out_a_fault.state == roast::CookState::FAULT);
    EXPECT_TRUE(out_a_fault.probe_a_fault == roast::ProbeFault::OPEN_CIRCUIT);
    EXPECT_TRUE(out_a_fault.buzzer_active);
}

void test_ble_telemetry_codec_roundtrip() {
    roast::TelemetryPacket in{};
    in.core_temp_c = 54.12f;
    in.ambient_temp_c = 204.75f;
    in.target_temp_c = 57.00f;
    in.carryover_pull_temp_c = 54.00f;
    in.eta_seconds = 0;
    in.slope_c_per_min = 2.45f;
    in.preset_id = roast::PresetId::STEAK_MEDIUM_RARE;
    in.cook_state = roast::CookState::CARRYOVER_ALERT;
    in.probe_a_fault = roast::ProbeFault::OK;
    in.probe_b_fault = roast::ProbeFault::OK;
    in.buzzer_muted = false;
    in.sensor_ktype = false;
    in.usb_powered = true;

    uint8_t frame[roast::kTelemetryFrameBytes]{};
    roast::encode_telemetry_frame(in, frame);

    roast::TelemetryPacket out{};
    EXPECT_TRUE(roast::decode_telemetry_frame(frame, out));
    EXPECT_NEAR(out.core_temp_c, 54.12, 0.01);
    EXPECT_NEAR(out.ambient_temp_c, 204.75, 0.01);
    EXPECT_NEAR(out.target_temp_c, 57.00, 0.01);
    EXPECT_NEAR(out.carryover_pull_temp_c, 54.00, 0.01);
    EXPECT_NEAR(out.slope_c_per_min, 2.45, 0.01);
    EXPECT_TRUE(out.cook_state == roast::CookState::CARRYOVER_ALERT);
    EXPECT_TRUE(out.preset_id == roast::PresetId::STEAK_MEDIUM_RARE);
    EXPECT_TRUE(out.usb_powered);

    // Corrupt 1 bit -> CRC-8 must reject frame
    frame[5] ^= 0x01;
    EXPECT_TRUE(!roast::decode_telemetry_frame(frame, out));
}

}  // namespace

int main() {
    test_usda_presets();
    test_pt1000_conversion_and_faults();
    test_max31855_decoder_and_faults();
    test_probe_discontinuity_watchdog();
    test_thermal_eta_and_carryover_3c_alert();
    test_bbq_stall_and_probe_disconnect_in_cook();
    test_ble_telemetry_codec_roundtrip();

    std::cout << "RoastProbe BLE C++17 Firmware Core Unit Tests: "
              << g_passed << " passed, " << g_failed << " failed.\n";
    return g_failed == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
