#include "ina228_math.hpp"
#include "pd_protocol.hpp"
#include "telemetry_proto.hpp"

#include <cmath>
#include <cstdlib>
#include <iostream>
#include <vector>

using namespace wattmeter;

namespace {

int g_failures = 0;

void expect_true(bool cond, const char* msg) {
    if (!cond) {
        std::cerr << "[FAIL] " << msg << "\n";
        ++g_failures;
    }
}

void expect_eq_i64(int64_t actual, int64_t expected, const char* msg) {
    if (actual != expected) {
        std::cerr << "[FAIL] " << msg << " (expected " << expected << ", got " << actual << ")\n";
        ++g_failures;
    }
}

void test_ina228_20bit_epr_140w_forward() {
    // 28.000 V: code20 = 28,000,000 / 195.3125 = 143360 (0x23000), left-shifted by 4 -> 0x230000
    const uint32_t raw_vbus = 143360u << 4;
    // +5.000 A across 10mOhm => +50.0 mV = 50,000,000 nV; / 312.5 nV/LSB = 160000 (0x27100)
    const uint32_t raw_vshunt = 160000u << 4;
    // Die temp = 37.5 C => 37.5 * 128 = 4800 (0x12C0)
    const uint16_t raw_temp = 4800u;

    const auto s = decode_ina228_registers(raw_vbus, raw_vshunt, raw_temp, 10000, AdcRange::RANGE_163_84MV);
    expect_eq_i64(s.vbus_uv, 28000000, "INA228 28.000V VBUS exact conversion");
    expect_eq_i64(s.current_ua, 5000000, "INA228 +5.000A forward current conversion");
    expect_eq_i64(s.power_mw, 140000, "INA228 140.000W EPR power calculation");
    expect_eq_i64(s.die_temp_c_x10, 375, "INA228 37.5C die temperature conversion");
    expect_true(s.direction == FlowDirection::FORWARD, "INA228 forward flow detection");
}

void test_ina228_bidirectional_reverse_and_idle() {
    // -3.200 A across 10mOhm => -32.0 mV => code20 = -102400 (20-bit two's complement)
    const uint32_t neg_code20 = static_cast<uint32_t>(-102400) & 0xFFFFFu;
    const uint32_t raw_vbus = (102400u << 4);  // 20.000 V
    const uint32_t raw_vshunt = neg_code20 << 4;
    const auto s = decode_ina228_registers(raw_vbus, raw_vshunt, 3200, 10000, AdcRange::RANGE_163_84MV);
    expect_eq_i64(s.vbus_uv, 20000000, "INA228 20.000V reverse VBUS");
    expect_eq_i64(s.current_ua, -3200000, "INA228 -3.200A reverse signed current");
    expect_eq_i64(s.power_mw, 64000, "INA228 64.000W absolute reverse power");
    expect_true(s.direction == FlowDirection::REVERSE, "INA228 reverse flow detection");

    expect_true(classify_flow_direction(2000) == FlowDirection::IDLE, "INA228 idle deadband (+2mA)");
    expect_true(classify_flow_direction(-2000) == FlowDirection::IDLE, "INA228 idle deadband (-2mA)");
}

void test_ripple_energy_charge_and_cable_impedance() {
    PowerAccumulator acc;
    acc.reset();
    // Simulate 100 Hz stream for 36 seconds (3601 samples) at 20V +/- 25mV ripple (50.0mVpp), 3.0A = 60W
    // Expected energy over 36s (0.01 h): 60W * 0.01h = 0.600 Wh = 600 mWh
    // Expected charge over 36s (0.01 h): 3000mA * 0.01h = 30.0 mAh => 300 (0.1mAh units)
    for (uint32_t i = 0; i <= 3600; ++i) {
        Ina228Sample s{};
        const int32_t ripple_uv = (i % 2 == 0) ? 25000 : -25000;
        s.vbus_uv = static_cast<uint32_t>(20000000 + ripple_uv);
        s.current_ua = 3000000;
        s.power_mw = 60000;
        s.direction = FlowDirection::FORWARD;
        acc.push_sample(i * 10u, s);
    }
    const auto st = acc.stats();
    expect_eq_i64(st.ripple_mvpp_x10, 500, "Ripple peak-to-peak 50.0 mVpp (500 x 0.1mV)");
    expect_eq_i64(st.energy_mwh, 600, "Trapezoidal energy integration 600 mWh");
    expect_eq_i64(st.charge_mah_x10, 300, "Trapezoidal charge integration 30.0 mAh");
    expect_eq_i64(st.peak_power_mw, 60000, "Peak power hold 60W");

    // Cable resistance: 28.000V no-load -> 27.450V at 5.000A => dV = 550mV => 110 mOhm
    const uint16_t r_mohm = estimate_cable_resistance_mohm(28000000, 27450000, 5000000);
    expect_eq_i64(r_mohm, 110, "Cable impedance 110 mOhm calculation");
}

void test_pd31_spr_epr_pdo_decoding() {
    // PD Header: Source_Capabilities (type=1), SpecRev=3.0/3.1 (2), Source role (1), msg_id=3, 5 objects
    const uint16_t hdr_raw = static_cast<uint16_t>((5u << 12) | (3u << 9) | (1u << 8) | (2u << 6) | 1u);
    const auto hdr = parse_pd_header(hdr_raw);
    expect_eq_i64(hdr.msg_type, 1, "PD header Source_Capabilities msg_type");
    expect_eq_i64(hdr.spec_rev, 2, "PD header SpecRev 3.x");
    expect_eq_i64(hdr.num_data_objects, 5, "PD header 5 data objects");
    expect_true(hdr.port_power_role_source, "PD header source role");

    // PDO 1: Fixed 5V / 3A, EPR Mode Capable (bit 23)
    const uint32_t pdo_5v3a = (1u << 23) | (100u << 10) | 300u;
    // PDO 5: Fixed 28V / 5A EPR (28000/50=560, 5000/10=500)
    const uint32_t pdo_28v5a = (560u << 10) | 500u;
    // PDO 6: SPR PPS 3.3V-21.0V / 5.0A (type=3, sub=0, max=210, min=33, curr=100)
    const uint32_t pdo_pps = (3u << 30) | (0u << 28) | (210u << 17) | (33u << 8) | 100u;
    // PDO 8: EPR AVS 15.0V-28.0V / 140W PDP (type=3, sub=1, max=280, min=150, pdp=140)
    const uint32_t pdo_epr_avs = (3u << 30) | (1u << 28) | (280u << 17) | (150u << 8) | 140u;

    const uint32_t raw_list[4] = {pdo_5v3a, pdo_28v5a, pdo_pps, pdo_epr_avs};
    DecodedPdo decoded[4]{};
    const size_t n = decode_source_capabilities(raw_list, 4, decoded, 4, 1);
    expect_eq_i64(static_cast<int64_t>(n), 4, "Decoded 4 PDOs");

    expect_true(decoded[0].type == PdoType::FIXED && decoded[0].epr_capable, "PDO1 Fixed 5V EPR-capable flag");
    expect_eq_i64(decoded[0].max_voltage_mv, 5000, "PDO1 5000 mV");
    expect_eq_i64(decoded[0].max_current_ma, 3000, "PDO1 3000 mA");

    expect_true(decoded[1].type == PdoType::FIXED && decoded[1].epr_capable, "PDO2 Fixed 28V EPR");
    expect_eq_i64(decoded[1].max_voltage_mv, 28000, "PDO2 28000 mV");
    expect_eq_i64(decoded[1].max_current_ma, 5000, "PDO2 5000 mA");
    expect_eq_i64(decoded[1].max_power_mw, 140000, "PDO2 140000 mW");

    expect_true(decoded[2].type == PdoType::PPS_APDO, "PDO3 SPR PPS APDO");
    expect_eq_i64(decoded[2].min_voltage_mv, 3300, "PPS min 3300 mV");
    expect_eq_i64(decoded[2].max_voltage_mv, 21000, "PPS max 21000 mV");
    expect_eq_i64(decoded[2].max_current_ma, 5000, "PPS max 5000 mA");

    expect_true(decoded[3].type == PdoType::EPR_AVS_APDO && decoded[3].epr_capable, "PDO4 EPR AVS APDO");
    expect_eq_i64(decoded[3].min_voltage_mv, 15000, "EPR AVS min 15000 mV");
    expect_eq_i64(decoded[3].max_voltage_mv, 28000, "EPR AVS max 28000 mV");
    expect_eq_i64(decoded[3].max_power_mw, 140000, "EPR AVS 140W PDP");
}

void test_emarker_sop_prime_decoding() {
    // Construct SOP' Discover Identity ACK for a 240W EPR 5A USB4 Gen3 Passive Cable
    // vdos[0]: VDM Header: SVID=0xFF00, Structured=1 (bit 15), ACK=01 (bits 7:6), Cmd=1 (Discover ID)
    const uint32_t vdm_hdr = (0xFF00u << 16) | (1u << 15) | (1u << 6) | 1u;
    // vdos[1]: ID Header VDO: Product Type = 3 (Passive Cable, bits 29:27), VID = 0x2E8A
    const uint32_t id_hdr = (3u << 27) | 0x2E8Au;
    const uint32_t cert_vdo = 0x00001234u;
    // vdos[3]: Product VDO: PID = 0xC240
    const uint32_t prod_vdo = (0xC240u << 16) | 0x0100u;
    // vdos[4]: Cable VDO1: EPR bit11=1, MaxV=3 (50V/48V EPR bits 10:9), Curr=2 (5A bits 6:5), Speed=3 (USB4 Gen3 bits 2:0), Latency=2
    const uint32_t cable_vdo = (2u << 13) | (1u << 11) | (3u << 9) | (2u << 5) | 3u;
    const uint32_t vdos[5] = {vdm_hdr, id_hdr, cert_vdo, prod_vdo, cable_vdo};

    const auto em = decode_emarker_vdos(vdos, 5);
    expect_true(em.present, "E-Marker detected");
    expect_true(!em.is_active_cable, "E-Marker passive cable");
    expect_true(em.epr_capable, "E-Marker EPR capable");
    expect_eq_i64(em.vendor_id, 0x2E8A, "E-Marker VID");
    expect_eq_i64(em.product_id, 0xC240, "E-Marker PID");
    expect_eq_i64(em.max_current_a, 5, "E-Marker 5A rating");
    expect_eq_i64(em.max_voltage_v, 48, "E-Marker 48V EPR rating");
    expect_eq_i64(em.max_power_w, 240, "E-Marker 240W rating");
    expect_true(em.usb_speed == UsbCableSpeed::USB4_GEN3, "E-Marker USB4 Gen3 speed");
}

void test_binary_telemetry_frame_and_stream_resync() {
    TelemetrySampleFrame tx{};
    tx.timestamp_ms = 123450;
    tx.vbus_uv = 27982000;
    tx.current_ua = 4985000;
    tx.power_mw = 139490;
    tx.ripple_mvpp_x10 = 425;
    tx.die_temp_c_x10 = 384;
    tx.energy_mwh = 18420;
    tx.charge_mah_x10 = 6582;
    tx.cc1_mv = 1650;
    tx.cc2_mv = 5020;
    tx.dp_mv = 12;
    tx.dn_mv = 11;
    tx.pd_contract_idx = 5;
    tx.flags = FLAG_EPR_ACTIVE | FLAG_EMARKER_PRESENT | FLAG_CABLE_5A | FLAG_AUX_POWERED;
    tx.cable_mohm = 98;
    tx.seq = 1024;

    const auto encoded = encode_telemetry_frame(tx);
    expect_eq_i64(encoded[0], 0x50, "Magic byte 0 = 0x50 ('P')");
    expect_eq_i64(encoded[1], 0x57, "Magic byte 1 = 0x57 ('W')");

    // Verify direct decode
    TelemetrySampleFrame rx{};
    expect_true(decode_telemetry_frame(encoded.data(), encoded.size(), rx), "Direct telemetry decode PASS");
    expect_eq_i64(rx.vbus_uv, tx.vbus_uv, "Round-trip vbus_uv");
    expect_eq_i64(rx.current_ua, tx.current_ua, "Round-trip current_ua");
    expect_eq_i64(rx.power_mw, tx.power_mw, "Round-trip power_mw");
    expect_eq_i64(rx.cable_mohm, tx.cable_mohm, "Round-trip cable_mohm");
    expect_eq_i64(rx.seq, tx.seq, "Round-trip seq");

    // Verify corrupted byte rejection
    auto corrupted = encoded;
    corrupted[10] ^= 0xFFu;
    expect_true(!decode_telemetry_frame(corrupted.data(), corrupted.size(), rx), "Corrupted CRC16 rejected");

    // Verify stream parser resync after leading garbage bytes including false magic prefix 0x50
    std::vector<uint8_t> stream = {0xAA, 0x50, 0x99, 0x00, 0x50, 0x57, 0x01, 0xFF};
    stream.insert(stream.end(), encoded.begin(), encoded.end());

    TelemetryStreamParser parser;
    bool got_frame = false;
    TelemetrySampleFrame stream_rx{};
    for (uint8_t b : stream) {
        if (parser.feed_byte(b, stream_rx)) {
            got_frame = true;
        }
    }
    expect_true(got_frame, "Stream parser recovered after noise & false magic");
    expect_eq_i64(stream_rx.timestamp_ms, tx.timestamp_ms, "Stream parser decoded exact timestamp_ms");
    expect_eq_i64(stream_rx.power_mw, tx.power_mw, "Stream parser decoded exact power_mw");
}

}  // namespace

int main() {
    test_ina228_20bit_epr_140w_forward();
    test_ina228_bidirectional_reverse_and_idle();
    test_ripple_energy_charge_and_cable_impedance();
    test_pd31_spr_epr_pdo_decoding();
    test_emarker_sop_prime_decoding();
    test_binary_telemetry_frame_and_stream_resync();

    if (g_failures == 0) {
        std::cout << "ALL_FIRMWARE_CORE_TESTS_PASSED (6/6 test suites, 0 failures)\n";
        return EXIT_SUCCESS;
    }
    std::cerr << "FIRMWARE_CORE_TESTS_FAILED: " << g_failures << " assertion(s) failed\n";
    return EXIT_FAILURE;
}
