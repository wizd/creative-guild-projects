#include "ir_hub_core.hpp"
#include "ir_protocols.hpp"

#include <cmath>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

using namespace irhub;

namespace {

int g_passed = 0;

void expect(bool cond, const std::string& msg) {
    if (!cond) {
        throw std::runtime_error("ASSERTION FAILED: " + msg);
    }
}

// Simulate realistic VS1838B optical receiver pulse jitter (+8% on marks, -7% on spaces)
std::vector<IrSymbol> apply_jitter(const std::vector<IrSymbol>& syms, double mark_scale = 1.08, double space_scale = 0.93) {
    std::vector<IrSymbol> out;
    out.reserve(syms.size());
    for (const auto& s : syms) {
        out.push_back({
            static_cast<uint16_t>(std::round(s.mark_us * mark_scale)),
            static_cast<uint16_t>(std::round(s.space_us * space_scale)),
        });
    }
    return out;
}

void run_test(const std::string& name, void (*fn)()) {
    fn();
    ++g_passed;
    std::cout << "[PASS] " << name << "\n";
}

void test_nec_standard_extended_and_repeat() {
    // 1. Standard 8-bit address NEC (e.g., Living Room TV Power)
    IrFrame f;
    f.protocol = IrProtocol::NEC;
    f.address = 0x04;
    f.command = 0x08;
    auto syms = IrCodec::encode(f);
    expect(syms.size() == 34, "NEC must encode to 34 RMT symbols");
    expect(IrCodec::default_carrier_hz(IrProtocol::NEC) == 38000, "NEC carrier 38kHz");

    auto dec = IrCodec::decode(apply_jitter(syms));
    expect(dec.protocol == IrProtocol::NEC, "NEC decode protocol mismatch");
    expect(dec.address == 0x04 && dec.command == 0x08, "NEC standard addr/cmd mismatch");

    // 2. Extended 16-bit address NEC (e.g., Roku / FireTV / Apple TV)
    IrFrame ext;
    ext.protocol = IrProtocol::NEC;
    ext.address = 0xC7EA;
    ext.command = 0x17;
    auto ext_dec = IrCodec::decode(apply_jitter(IrCodec::encode(ext), 0.92, 1.09));
    expect(ext_dec.protocol == IrProtocol::NEC, "Extended NEC decode protocol mismatch");
    expect(ext_dec.address == 0xC7EA && ext_dec.command == 0x17, "Extended NEC addr/cmd mismatch");

    // 3. NEC Repeat frame
    IrFrame rep;
    rep.protocol = IrProtocol::NEC_REPEAT;
    auto rep_dec = IrCodec::decode(apply_jitter(IrCodec::encode(rep)));
    expect(rep_dec.protocol == IrProtocol::NEC_REPEAT, "NEC repeat decode mismatch");

    // 4. Corrupted inverse byte must be rejected (not decoded as NEC)
    IrFrame bad;
    bad.protocol = IrProtocol::NEC;
    bad.raw_value = 0x12345678;  // cmd=0x34, inv=0x12 (0x34^0x12 != 0xFF)
    auto bad_dec = IrCodec::decode(IrCodec::encode(bad));
    expect(bad_dec.protocol != IrProtocol::NEC, "Corrupted NEC inverse byte must fail validation");
}

void test_sony_sirc_12_15_20_bit() {
    expect(IrCodec::default_carrier_hz(IrProtocol::SONY_SIRC) == 40000, "Sony SIRC carrier 40kHz");
    for (uint8_t bits : {12, 15, 20}) {
        IrFrame f;
        f.protocol = IrProtocol::SONY_SIRC;
        f.bits = bits;
        f.address = (bits == 12) ? 0x01 : (bits == 15 ? 0x55 : 0x1A2B);
        f.command = 0x15;  // Power toggle
        auto syms = IrCodec::encode(f);
        expect(syms.size() == static_cast<size_t>(bits + 1), "Sony symbol count mismatch");
        auto dec = IrCodec::decode(apply_jitter(syms, 1.06, 0.94));
        expect(dec.protocol == IrProtocol::SONY_SIRC, "Sony decode protocol mismatch");
        expect(dec.bits == bits, "Sony decoded bit count mismatch");
        expect(dec.address == f.address && dec.command == f.command, "Sony addr/cmd mismatch");
    }
}

void test_rc5_manchester_and_toggle() {
    expect(IrCodec::default_carrier_hz(IrProtocol::RC5) == 36000, "RC5 carrier 36kHz");
    for (bool toggle : {false, true}) {
        for (uint32_t cmd : {0x0Cu, 0x52u}) {  // Standard cmd + extended >63 cmd
            IrFrame f;
            f.protocol = IrProtocol::RC5;
            f.address = 0x05;
            f.command = cmd;
            f.toggle = toggle;
            auto syms = IrCodec::encode(f);
            auto dec = IrCodec::decode(apply_jitter(syms, 1.05, 0.96));
            expect(dec.protocol == IrProtocol::RC5, "RC5 decode protocol mismatch");
            expect(dec.address == 0x05 && dec.command == cmd && dec.toggle == toggle, "RC5 fields mismatch");
        }
    }
}

void test_rc6_mode0_and_trailer_toggle() {
    expect(IrCodec::default_carrier_hz(IrProtocol::RC6) == 36000, "RC6 carrier 36kHz");
    for (bool toggle : {false, true}) {
        IrFrame f;
        f.protocol = IrProtocol::RC6;
        f.address = 0x00;
        f.command = 0x0C;
        f.toggle = toggle;
        auto syms = IrCodec::encode(f);
        auto dec = IrCodec::decode(apply_jitter(syms, 1.04, 0.96));
        expect(dec.protocol == IrProtocol::RC6, "RC6 decode protocol mismatch");
        expect(dec.address == 0x00 && dec.command == 0x0C && dec.toggle == toggle, "RC6 fields mismatch");
    }
}

void test_samsung32() {
    IrFrame f;
    f.protocol = IrProtocol::SAMSUNG32;
    f.address = 0x07;
    f.command = 0x02;  // Power
    auto syms = IrCodec::encode(f);
    auto dec = IrCodec::decode(apply_jitter(syms, 0.94, 1.07));
    expect(dec.protocol == IrProtocol::SAMSUNG32, "Samsung32 decode protocol mismatch");
    expect(dec.address == 0x07 && dec.command == 0x02, "Samsung32 addr/cmd mismatch");
}

void test_ac_long_frame_raw_and_compact_rle() {
    // Construct realistic 160-symbol (320-edge) Daikin/Gree-style AC burst with glitch spikes
    std::vector<IrSymbol> ac_burst;
    ac_burst.push_back({40, 20});      // Sub-120us ambient light glitch -> must be filtered!
    ac_burst.push_back({3400, 1700});  // AC Header
    for (int i = 0; i < 158; ++i) {
        bool bit = ((i * 7 + 3) % 5) < 2;
        ac_burst.push_back({450, static_cast<uint16_t>(bit ? 1300 : 450)});
    }
    ac_burst.push_back({450, 25000});  // Stop burst

    auto dec = IrCodec::decode(ac_burst);
    expect(dec.protocol == IrProtocol::AC_RAW, "Long AC burst must decode as AC_RAW");
    expect(dec.raw_symbols.size() == 160, "Glitch filter must strip 40us spike leaving 160 symbols");

    std::string compact = IrCodec::encode_raw_compact(dec.raw_symbols, 38000);
    expect(compact.rfind("RAW:38000:", 0) == 0, "Compact RAW header mismatch");
    expect(compact.size() < 1200, "RLE compact format must stay concise (<1.2KB for 320 edges)");

    auto restored = IrCodec::decode_raw_compact(compact);
    expect(restored.has_value(), "Compact RAW decode failed");
    expect(restored->raw_symbols.size() == 160, "Restored AC_RAW symbol count mismatch");
    expect(restored->raw_symbols[0].mark_us == 3400 && restored->raw_symbols[0].space_us == 1700,
           "Restored AC_RAW header timing mismatch");
}

void test_sht40_crc8_and_conversion() {
    // Known Sensirion datasheet check: 0xBEEF -> CRC8 must be 0x92
    expect(IrCodec::sht40_crc8(0xBE, 0xEF) == 0x92, "SHT40 CRC-8 polynomial 0x31 check failed");

    // Construct valid reading: ~25.0°C (raw_t = 26214 = 0x6666), ~50.0%RH (raw_rh = 29360 = 0x72B0)
    uint8_t packet[6] = {
        0x66, 0x66, IrCodec::sht40_crc8(0x66, 0x66),
        0x72, 0xB0, IrCodec::sht40_crc8(0x72, 0xB0),
    };
    auto r = IrCodec::decode_sht40_bytes(packet);
    expect(r.crc_ok, "Valid SHT40 packet must pass CRC");
    expect(std::fabs(r.temperature_c - 25.0f) < 0.1f, "SHT40 temperature conversion mismatch");
    expect(std::fabs(r.humidity_rh - 50.0f) < 0.1f, "SHT40 humidity conversion mismatch");

    packet[5] ^= 0x01;  // Flip 1 bit in RH CRC
    auto bad = IrCodec::decode_sht40_bytes(packet);
    expect(!bad.crc_ok, "Corrupted SHT40 CRC must be rejected");
}

void test_scene_macro_scheduler_and_daily_timer() {
    MacroScheduler sched;
    SceneMacro movie;
    movie.id = "movie_night";
    movie.name = "观影模式 Movie Night";
    movie.schedule_enabled = true;
    movie.schedule_hour = 20;
    movie.schedule_minute = 30;
    movie.steps = {
        {"TV Power ON", {IrProtocol::NEC, 0x04, 0x08, 0, 32, false, 38000, {}}, 1500},
        {"TV Switch HDMI2", {IrProtocol::NEC, 0x04, 0x5A, 0, 32, false, 38000, {}}, 300},
        {"Dim LED Strip OFF", {IrProtocol::NEC, 0x00, 0x40, 0, 32, false, 38000, {}}, 0},
    };
    sched.register_macro(movie);

    // Daily schedule triggers once at 20:30, does not double-fire within same minute
    expect(sched.check_daily_schedule(20, 29, 1000) == 0, "Should not trigger before schedule");
    expect(sched.check_daily_schedule(20, 30, 1000) == 1, "Should trigger at 20:30");
    expect(sched.check_daily_schedule(20, 30, 1200) == 0, "Should not double-trigger same minute");

    std::vector<std::string> fired;
    auto cb = [&](const IrFrame&, const std::string& lbl) { fired.push_back(lbl); };

    expect(sched.tick(1000, cb) == 1 && fired.size() == 1 && fired[0] == "TV Power ON", "Step 1 at t=1000ms");
    expect(sched.tick(2499, cb) == 0, "Step 2 must wait full 1500ms");
    expect(sched.tick(2500, cb) == 1 && fired[1] == "TV Switch HDMI2", "Step 2 at t=2500ms");
    expect(sched.tick(2800, cb) == 1 && fired[2] == "Dim LED Strip OFF", "Step 3 at t=2800ms");
    expect(sched.pending_count() == 0, "Macro queue must be empty after completion");
}

void test_sht40_climate_hysteresis_and_cooldown() {
    ClimateRule rule;
    rule.enabled = true;
    rule.cool_on_temp_c = 27.5f;
    rule.cool_off_temp_c = 24.0f;
    rule.cooldown_ms = 60000;
    rule.cool_on_frame = {IrProtocol::NEC, 0x20, 0xA1, 0, 32, false, 38000, {}};
    rule.ac_off_frame = {IrProtocol::NEC, 0x20, 0xA0, 0, 32, false, 38000, {}};

    ClimateAutomationEngine eng(rule);
    IrFrame tx;

    expect(eng.evaluate(26.0f, 10000, &tx) == ClimateAction::NONE, "Inside deadband should do nothing");
    expect(eng.evaluate(27.6f, 20000, &tx) == ClimateAction::COOL_ON, "Above upper threshold must trigger COOL_ON");
    expect(tx.command == 0xA1 && eng.ac_is_cooling(), "COOL_ON frame & state mismatch");

    // Immediately drops to 23.0C within cooldown -> blocked!
    expect(eng.evaluate(23.0f, 50000, &tx) == ClimateAction::NONE, "Cooldown must prevent rapid cycling");
    // After 60s cooldown -> triggers AC_OFF!
    expect(eng.evaluate(23.5f, 85000, &tx) == ClimateAction::AC_OFF, "Below lower threshold after cooldown must AC_OFF");
    expect(tx.command == 0xA0 && !eng.ac_is_cooling(), "AC_OFF frame & state mismatch");
}

void test_home_assistant_mqtt_discovery() {
    SceneMacro movie;
    movie.id = "movie_night";
    movie.name = "Movie Night";
    auto msgs = HaDiscoveryBuilder::build_all("hub01", "Living Room IR Hub", "1.0.0", {"tv_power", "ac_cool_25"}, {movie});
    // 2 sensors + 1 switch + 1 climate + 2 buttons + 1 macro = 7 entities
    expect(msgs.size() == 7, "Expected 7 HA MQTT discovery payloads");
    expect(msgs[0].topic == "homeassistant/sensor/irhub_hub01_temp/config", "HA temp sensor topic mismatch");
    expect(msgs[0].payload_json.find("\"device_class\":\"temperature\"") != std::string::npos, "HA temp class missing");
    expect(msgs[3].topic == "homeassistant/climate/irhub_hub01_ac/config", "HA climate topic mismatch");
    expect(msgs[6].topic == "homeassistant/button/irhub_hub01_macro_movie_night/config", "HA macro topic mismatch");
}

}  // namespace

int main() {
    try {
        run_test("NEC standard, extended 16-bit, repeat, and bad-inverse rejection", test_nec_standard_extended_and_repeat);
        run_test("Sony SIRC 12/15/20-bit @ 40kHz with receiver jitter", test_sony_sirc_12_15_20_bit);
        run_test("Philips RC5 14-bit Manchester + toggle + extended cmd @ 36kHz", test_rc5_manchester_and_toggle);
        run_test("Philips RC6 Mode 0 20-bit Manchester + double trailer @ 36kHz", test_rc6_mode0_and_trailer_toggle);
        run_test("Samsung32 38kHz encode/decode with jitter", test_samsung32);
        run_test("AC Long-Frame RAW (320 edges) glitch filter & compact RLE round-trip", test_ac_long_frame_raw_and_compact_rle);
        run_test("Sensirion SHT40 CRC-8 (0x31) & T/RH physical unit conversion", test_sht40_crc8_and_conversion);
        run_test("Timed Scene Macro Scheduler & daily HH:MM trigger", test_scene_macro_scheduler_and_daily_timer);
        run_test("SHT40 AC Climate Hysteresis & Anti-Short-Cycling Cooldown", test_sht40_climate_hysteresis_and_cooldown);
        run_test("Home Assistant MQTT Auto-Discovery payload generation", test_home_assistant_mqtt_discovery);
        std::cout << "\nALL " << g_passed << " C++17 FIRMWARE UNIT TESTS PASSED.\n";
        return 0;
    } catch (const std::exception& e) {
        std::cerr << "[FAIL] " << e.what() << "\n";
        return 1;
    }
}
