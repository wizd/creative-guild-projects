#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>

#include "energy_meter.hpp"
#include "ina226_codec.hpp"
#include "minipsu_config.hpp"
#include "preset_manager.hpp"
#include "protection_fsm.hpp"
#include "protocol.hpp"
#include "tps55288_codec.hpp"

using namespace minipsu;

namespace {

int g_tests_run = 0;
int g_tests_failed = 0;

#define EXPECT_TRUE(cond)                                                              \
    do {                                                                               \
        ++g_tests_run;                                                                 \
        if (!(cond)) {                                                                 \
            ++g_tests_failed;                                                          \
            std::fprintf(stderr, "[FAIL] %s:%d: %s\n", __FILE__, __LINE__, #cond);     \
        }                                                                              \
    } while (0)

#define EXPECT_EQ(a, b) EXPECT_TRUE((a) == (b))
#define EXPECT_NEAR(a, b, eps) EXPECT_TRUE(std::fabs((a) - (b)) <= (eps))

void test_tps55288_codec() {
    // Round-trip key preset voltages: 1.2V, 3.3V, 5.0V, 9.0V, 12.0V, 19.0V, 20.0V
    const uint16_t voltages[] = {1200, 3300, 5000, 9000, 12000, 19000, 20000};
    for (uint16_t v : voltages) {
        const auto [lsb, msb] = tps55288::encode_vout_mv(v);
        const uint16_t dec = tps55288::decode_vout_mv(lsb, msb);
        EXPECT_TRUE(std::abs(static_cast<int>(dec) - static_cast<int>(v)) <= 10);
    }

    // Current limit register round-trip on 20mOhm shunt (25mA/LSB)
    const uint8_t reg_2a = tps55288::encode_iout_limit(2000, 20000);
    EXPECT_TRUE((reg_2a & 0x80u) != 0);  // Current limit enabled bit set
    EXPECT_EQ(tps55288::decode_iout_limit_ma(reg_2a, 20000), 2000u);

    const uint8_t reg_3a = tps55288::encode_iout_limit(3000, 20000);
    EXPECT_EQ(tps55288::decode_iout_limit_ma(reg_3a, 20000), 3000u);

    const auto st = tps55288::decode_status(0x62);  // OCP + OVP + Buck-Boost mode 2
    EXPECT_TRUE(!st.scp);
    EXPECT_TRUE(st.ocp);
    EXPECT_TRUE(st.ovp);
    EXPECT_EQ(st.mode, 2u);
}

void test_ina226_codec() {
    // 10mOhm shunt, 250uA/LSB => CAL = 2048 (0x0800)
    EXPECT_EQ(ina226::compute_calibration(10000, 250), 2048u);

    // Bus voltage: 1.25mV/LSB => 4000 raw = 5000mV, 16000 raw = 20000mV
    EXPECT_EQ(ina226::raw_bus_to_mv(4000), 5000u);
    EXPECT_EQ(ina226::raw_bus_to_mv(16000), 20000u);

    // Shunt voltage: 2.5uV/LSB on 10mOhm => 1 LSB = 0.25mA => 8000 raw = 2000mA
    EXPECT_EQ(ina226::raw_shunt_to_ma(8000, 10000), 2000);
    // Negative reverse backfeed current: -400 raw = -100mA
    EXPECT_EQ(ina226::raw_shunt_to_ma(-400, 10000), -100);

    // Power calculation without overflow: 20V * 3A = 60,000 mW
    EXPECT_EQ(ina226::compute_power_mw(20000, 3000), 60000u);
    EXPECT_EQ(ina226::compute_power_mw(12000, -100), 0u);
}

void test_presets_and_clamping() {
    PresetManager pm;
    EXPECT_EQ(pm.get(0).voltage_mv, 3300u);
    EXPECT_EQ(pm.get(1).voltage_mv, 5000u);
    EXPECT_EQ(pm.get(2).voltage_mv, 9000u);
    EXPECT_EQ(pm.get(3).voltage_mv, 12000u);
    EXPECT_EQ(pm.get(4).voltage_mv, 19000u);

    EXPECT_EQ(PresetManager::clamp_voltage(500), kMinVoltageMv);
    EXPECT_EQ(PresetManager::clamp_voltage(25000), kMaxVoltageMv);
    EXPECT_EQ(PresetManager::clamp_current(10), kMinCurrentMa);
    EXPECT_EQ(PresetManager::clamp_current(5000), kMaxCurrentMa);

    EXPECT_TRUE(pm.update_slot(2, 9500, 2500));
    EXPECT_EQ(pm.get(2).voltage_mv, 9500u);
    EXPECT_TRUE(!pm.update_slot(9, 5000, 1000));
}

void test_energy_meter_integration() {
    EnergyMeter em;
    // Constant 12V @ 2A (24W) for 1800 seconds (0.5 hour) in 1s steps -> 1000 mAh & 12.0 Wh
    for (uint32_t s = 0; s <= 1800; ++s) {
        em.update(s * 1000u, 12000, 2000, true);
    }
    EXPECT_NEAR(em.mah(), 1000.0, 0.01);
    EXPECT_NEAR(em.wh(), 12.0, 0.001);

    // Output OFF should not accumulate energy
    const double before_mah = em.mah();
    em.update(1805000u, 12000, 2000, false);
    em.update(1810000u, 12000, 2000, false);
    EXPECT_NEAR(em.mah(), before_mah, 0.1);

    em.reset();
    EXPECT_NEAR(em.mah(), 0.0, 1e-9);
    EXPECT_NEAR(em.wh(), 0.0, 1e-9);
}

void test_protection_fsm_cv_cc_and_faults() {
    ProtectionFsm fsm;
    fsm.set_targets(5000, 1000, 1);
    EXPECT_EQ(fsm.mode(), OperatingMode::kOff);

    // Enable output -> CV mode under nominal load
    EXPECT_TRUE(fsm.request_output(true));
    SensorReading s{};
    s.v_in_mv = 20000;
    s.v_out_mv = 5000;
    s.i_out_ma = 500;
    s.temp_deci_c = 350;
    fsm.step(s);
    EXPECT_EQ(fsm.mode(), OperatingMode::kCv);
    EXPECT_TRUE(fsm.output_enabled());

    // Enter CC mode when current hits limit & voltage droops
    s.v_out_mv = 4200;
    s.i_out_ma = 995;
    fsm.step(s);
    EXPECT_EQ(fsm.mode(), OperatingMode::kCc);

    // Single transient OVP spike (1 tick) must NOT trip due to 2-tick debounce
    s.v_out_mv = 6200;
    s.i_out_ma = 500;
    fsm.step(s);
    EXPECT_EQ(fsm.fault_mask(), kFaultNone);
    EXPECT_TRUE(fsm.output_enabled());

    // Sustained OVP (2nd tick) MUST trip and latch output OFF
    fsm.step(s);
    EXPECT_TRUE((fsm.fault_mask() & kFaultOvp) != 0);
    EXPECT_EQ(fsm.mode(), OperatingMode::kFault);
    EXPECT_TRUE(!fsm.output_enabled());

    // Refuses to turn ON while fault is latched
    EXPECT_TRUE(!fsm.request_output(true));

    // Safe sensor reading allows clearing fault -> returns to OFF (safe state)
    s.v_out_mv = 0;
    s.i_out_ma = 0;
    EXPECT_TRUE(fsm.clear_faults(s));
    EXPECT_EQ(fsm.fault_mask(), kFaultNone);
    EXPECT_EQ(fsm.mode(), OperatingMode::kOff);

    // OCP fault test
    EXPECT_TRUE(fsm.request_output(true));
    s.v_out_mv = 4800;
    s.i_out_ma = 1400;  // > 1000 + 350 mA tracking OCP
    fsm.step(s);
    fsm.step(s);
    EXPECT_TRUE((fsm.fault_mask() & kFaultOcp) != 0);
    EXPECT_TRUE(!fsm.output_enabled());
    s.i_out_ma = 0;
    EXPECT_TRUE(fsm.clear_faults(s));

    // OTP fault test + hysteresis clear rejection while still hot
    EXPECT_TRUE(fsm.request_output(true));
    s.temp_deci_c = 820;  // 82.0 C >= 80.0 C
    fsm.step(s);
    fsm.step(s);
    EXPECT_TRUE((fsm.fault_mask() & kFaultOtp) != 0);
    s.temp_deci_c = 700;  // Still above 65.0 C hysteresis -> clear rejected!
    EXPECT_TRUE(!fsm.clear_faults(s));
    s.temp_deci_c = 600;  // Cooled below 65.0 C -> clear succeeds
    EXPECT_TRUE(fsm.clear_faults(s));

    // Reverse backfeed current detection (-120 mA)
    EXPECT_TRUE(fsm.request_output(true));
    s.i_out_ma = -120;
    fsm.step(s);
    fsm.step(s);
    EXPECT_TRUE((fsm.fault_mask() & kFaultRevCurrent) != 0);
    s.i_out_ma = 0;
    EXPECT_TRUE(fsm.clear_faults(s));

    // Input UVLO protection (< 4.5 V)
    s.v_in_mv = 3900;
    fsm.step(s);
    fsm.step(s);
    EXPECT_TRUE((fsm.fault_mask() & kFaultUvlo) != 0);
    EXPECT_TRUE(!fsm.clear_faults(s));
    s.v_in_mv = 20000;
    EXPECT_TRUE(fsm.clear_faults(s));

    // Physical red OUTPUT emergency stop latches immediately in 0 ticks
    EXPECT_TRUE(fsm.request_output(true));
    fsm.trigger_physical_estop();
    EXPECT_TRUE((fsm.fault_mask() & kFaultEstop) != 0);
    EXPECT_TRUE(!fsm.output_enabled());
}

void test_protocol_parser_and_formatter() {
    auto c1 = parse_command_line("SET V=12000 I=2500\r\n");
    EXPECT_EQ(c1.type, CommandType::kSet);
    EXPECT_EQ(c1.voltage_mv, 12000u);
    EXPECT_EQ(c1.current_ma, 2500u);

    auto c2 = parse_command_line("  OUT ON  ");
    EXPECT_EQ(c2.type, CommandType::kOutput);
    EXPECT_TRUE(c2.output_on);

    auto c3 = parse_command_line("PRESET 4");
    EXPECT_EQ(c3.type, CommandType::kPreset);
    EXPECT_EQ(c3.preset_index, 4u);

    auto c4 = parse_command_line("CLEAR_FAULT");
    EXPECT_EQ(c4.type, CommandType::kClearFault);

    auto c5 = parse_command_line("RESET_ENERGY");
    EXPECT_EQ(c5.type, CommandType::kResetEnergy);

    auto c6 = parse_command_line("PING");
    EXPECT_EQ(c6.type, CommandType::kPing);

    // Reject out-of-range & malformed commands
    EXPECT_EQ(parse_command_line("SET V=25000 I=1000").type, CommandType::kInvalid);
    EXPECT_EQ(parse_command_line("SET V=5000 I=4500").type, CommandType::kInvalid);
    EXPECT_EQ(parse_command_line("SET V=5000").type, CommandType::kInvalid);
    EXPECT_EQ(parse_command_line("PRESET 5").type, CommandType::kInvalid);
    EXPECT_EQ(parse_command_line("DROP TABLE").type, CommandType::kInvalid);
    EXPECT_EQ(parse_command_line("").type, CommandType::kInvalid);

    TelemetryFrame tf{};
    tf.timestamp_ms = 12400;
    tf.v_set_mv = 12000;
    tf.v_out_mv = 11995;
    tf.i_set_ma = 3000;
    tf.i_out_ma = 1500;
    tf.p_out_mw = 17993;
    tf.energy_mah = 42.5;
    tf.energy_wh = 0.51;
    tf.v_in_mv = 20020;
    tf.temp_deci_c = 412;
    tf.mode = OperatingMode::kCv;
    tf.fault_mask = 0;
    tf.output_enabled = true;
    tf.active_preset = 3;

    const std::string line = format_telemetry_json(tf);
    EXPECT_TRUE(line.find("\"t\":12400") != std::string::npos);
    EXPECT_TRUE(line.find("\"vo\":11995") != std::string::npos);
    EXPECT_TRUE(line.find("\"mode\":\"CV\"") != std::string::npos);
    EXPECT_TRUE(line.find("\"tc\":41.2") != std::string::npos);
    EXPECT_TRUE(line.back() == '\n');

    const std::string ack = format_ack_json("PONG", true);
    EXPECT_TRUE(ack.find("\"ack\":\"PONG\"") != std::string::npos);
    EXPECT_TRUE(ack.find("\"ok\":true") != std::string::npos);
}

}  // namespace

int main() {
    test_tps55288_codec();
    test_ina226_codec();
    test_presets_and_clamping();
    test_energy_meter_integration();
    test_protection_fsm_cv_cc_and_faults();
    test_protocol_parser_and_formatter();

    std::printf("MiniPSU Firmware Host Tests: %d assertions run, %d failed\n", g_tests_run, g_tests_failed);
    return g_tests_failed == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
