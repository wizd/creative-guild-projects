#include <cmath>
#include <cstdlib>
#include <iostream>
#include <string>
#include <vector>

#include "pipo/ahrs.hpp"
#include "pipo/gesture.hpp"
#include "pipo/mapper.hpp"
#include "pipo/midi_codec.hpp"
#include "pipo/osc_codec.hpp"

namespace {

int g_passed = 0;
int g_failed = 0;

void expect(bool cond, const std::string& label) {
    if (cond) {
        ++g_passed;
    } else {
        ++g_failed;
        std::cerr << "[FAIL] " << label << "\n";
    }
}

void expectNear(float actual, float expected, float tol, const std::string& label) {
    if (std::fabs(actual - expected) <= tol) {
        ++g_passed;
    } else {
        ++g_failed;
        std::cerr << "[FAIL] " << label << " (actual=" << actual << ", expected=" << expected
                  << ", tol=" << tol << ")\n";
    }
}

constexpr float kDegToRad = 0.017453292519943295f;

void testMadgwickStaticTiltConvergence() {
    pipo::MadgwickAhrs ahrs(200.0f, 0.15f);
    // Simulate resting tilted +30 deg roll around X: gravity in body frame is (0, sin(30), cos(30))
    const float roll_rad = 30.0f * kDegToRad;
    const float ax = 0.0f;
    const float ay = std::sin(roll_rad);
    const float az = std::cos(roll_rad);

    for (int i = 0; i < 600; ++i) {  // 3 seconds at 200 Hz
        ahrs.update(0.0f, 0.0f, 0.0f, ax, ay, az);
    }
    const auto q = ahrs.quaternion();
    const float norm = std::sqrt(q.w * q.w + q.x * q.x + q.y * q.y + q.z * q.z);
    expectNear(norm, 1.0f, 1e-4f, "Madgwick quaternion remains unit norm");

    const auto e = ahrs.eulerDeg();
    expectNear(e.roll_deg, 30.0f, 1.0f, "Madgwick converges to +30 deg roll");
    expectNear(e.pitch_deg, 0.0f, 1.0f, "Madgwick pitch stays near 0 deg");
}

void testMadgwickPitchAndYawGyroIntegration() {
    pipo::MadgwickAhrs ahrs(200.0f, 0.08f);
    // Rotate yaw at 90 deg/s for 1 second (200 steps) while level (accel = 0,0,1)
    const float gz = 90.0f * kDegToRad;
    for (int i = 0; i < 200; ++i) {
        ahrs.update(0.0f, 0.0f, gz, 0.0f, 0.0f, 1.0f);
    }
    const auto e = ahrs.eulerDeg();
    expectNear(e.yaw_deg, 90.0f, 1.5f, "Madgwick 200Hz yaw integrates 90 deg/s * 1s = 90 deg");
    expectNear(e.roll_deg, 0.0f, 1.0f, "Madgwick roll remains 0 during pure yaw");
    expectNear(e.pitch_deg, 0.0f, 1.0f, "Madgwick pitch remains 0 during pure yaw");
}

void testMahonyBiasRejectionAndPitchConvergence() {
    pipo::MahonyAhrs mahony(200.0f, 2.0f, 0.05f);
    // Simulate resting at -25 deg pitch: gravity vector in body frame is (sin(25), 0, cos(25))
    // Wait: expectedGravity().x = 2(xz - wy) = -sin(pitch), so for pitch=-25 deg, ax = +sin(25)
    const float p_rad = -25.0f * kDegToRad;
    const float ax = -std::sin(p_rad);
    const float ay = 0.0f;
    const float az = std::cos(p_rad);

    for (int i = 0; i < 800; ++i) {
        mahony.update(0.0f, 0.01f, 0.0f, ax, ay, az);  // Small 0.01 rad/s gyro bias rejected by ki
    }
    const auto e = mahony.eulerDeg();
    expectNear(e.pitch_deg, -25.0f, 1.5f, "Mahony converges to -25 deg pitch despite gyro bias");
    expectNear(e.roll_deg, 0.0f, 1.0f, "Mahony roll remains near 0 deg");
}

void testGestureShakeFlickAndFsr() {
    pipo::GestureEngine engine;
    const pipo::Quaternion level{1.0f, 0.0f, 0.0f, 0.0f};

    // At rest: accel=(0,0,1), fsr=50 (< tare 60) -> zero linear accel, zero pressure
    auto st = engine.update({0.0f, 0.0f, 1.0f}, level, 50, 100);
    expectNear(st.linear_accel_g, 0.0f, 1e-4f, "Resting gravity removal yields 0 linear accel");
    expectNear(st.fsr_pressure, 0.0f, 1e-4f, "Resting FSR below tare yields 0 pressure");
    expect(!st.flick_triggered, "No flick at rest");
    expect(!st.pad_active, "Pad inactive at rest");

    // Strong shake impulse (2.0g lateral) -> flick triggers & shake envelope rises
    st = engine.update({2.0f, 0.0f, 1.0f}, level, 50, 105);
    expectNear(st.linear_accel_g, 2.0f, 1e-3f, "2.0g lateral accel isolated cleanly");
    expect(st.flick_triggered, "Flick triggers above 1.6g threshold");
    expect(st.shake_level > 0.75f, "Shake envelope rises on 2.0g impulse");

    // Immediate second impulse within 180ms cooldown must NOT re-trigger flick
    auto st2 = engine.update({2.2f, 0.0f, 1.0f}, level, 50, 150);
    expect(!st2.flick_triggered, "Flick cooldown suppresses double trigger");

    // Press FSR hard (raw=3000) for several samples -> pad note-on with high velocity
    bool got_note_on = false;
    uint8_t note_vel = 0;
    for (int i = 0; i < 8; ++i) {
        auto sp = engine.update({0.0f, 0.0f, 1.0f}, level, 3000, 300 + i * 5);
        if (sp.pad_note_on) {
            got_note_on = true;
            note_vel = sp.pad_velocity;
        }
    }
    expect(got_note_on, "FSR press fires pad_note_on");
    expect(note_vel >= 80 && note_vel <= 127, "Hard FSR press produces high MIDI velocity");

    // Release FSR -> pad_note_off fires after crossing hysteresis off threshold
    bool got_note_off = false;
    for (int i = 0; i < 20; ++i) {
        auto sr = engine.update({0.0f, 0.0f, 1.0f}, level, 40, 400 + i * 5);
        if (sr.pad_note_off) got_note_off = true;
    }
    expect(got_note_off, "FSR release fires pad_note_off with hysteresis");
}

void testCurveAndDeadzoneMapper() {
    // 1. Bipolar linear with 10% deadzone
    pipo::AxisMappingConfig cfg;
    cfg.bipolar = true;
    cfg.in_min = -90.0f;
    cfg.in_max = 90.0f;
    cfg.deadzone = 0.10f;
    cfg.shape = pipo::CurveShape::Linear;
    cfg.out_min = 0;
    cfg.out_max = 127;
    cfg.hysteresis = 2;

    expectNear(pipo::evaluateCurve(0.0f, cfg), 0.5f, 1e-5f, "Bipolar center maps to 0.5");
    expectNear(pipo::evaluateCurve(5.0f, cfg), 0.5f, 1e-5f, "Inside +deadzone (+5 deg < 9 deg) stays pinned at 0.5");
    expectNear(pipo::evaluateCurve(-8.5f, cfg), 0.5f, 1e-5f, "Inside -deadzone (-8.5 deg) stays pinned at 0.5");
    expectNear(pipo::evaluateCurve(90.0f, cfg), 1.0f, 1e-5f, "Bipolar +max maps to 1.0");
    expectNear(pipo::evaluateCurve(-90.0f, cfg), 0.0f, 1e-5f, "Bipolar -max maps to 0.0");

    // 2. Unipolar exponential + invert
    pipo::AxisMappingConfig ucfg;
    ucfg.bipolar = false;
    ucfg.in_min = 0.0f;
    ucfg.in_max = 1.0f;
    ucfg.deadzone = 0.20f;
    ucfg.shape = pipo::CurveShape::Exponential;
    ucfg.exponent = 2.0f;
    expectNear(pipo::evaluateCurve(0.15f, ucfg), 0.0f, 1e-5f, "Unipolar inside deadzone returns 0.0");
    // At raw=0.60, active=(0.60-0.20)/0.80=0.50 -> 0.50^2 = 0.25
    expectNear(pipo::evaluateCurve(0.60f, ucfg), 0.25f, 1e-5f, "Unipolar exponential curve exact");
    ucfg.invert = true;
    expectNear(pipo::evaluateCurve(0.60f, ucfg), 0.75f, 1e-5f, "Inverted unipolar exponential exact");

    // 3. Stepped curve (5 steps: 0, 0.25, 0.5, 0.75, 1.0)
    pipo::AxisMappingConfig scfg;
    scfg.bipolar = false;
    scfg.in_min = 0.0f;
    scfg.in_max = 1.0f;
    scfg.deadzone = 0.0f;
    scfg.shape = pipo::CurveShape::Stepped;
    scfg.steps = 5;
    expectNear(pipo::evaluateCurve(0.24f, scfg), 0.25f, 1e-5f, "Stepped 5-level quantizer snaps 0.24 -> 0.25");

    // 4. S-Curve monotonicity & midpoint
    scfg.shape = pipo::CurveShape::SCurve;
    expectNear(pipo::evaluateCurve(0.5f, scfg), 0.5f, 1e-5f, "S-curve midpoint exact 0.5");
    expect(pipo::evaluateCurve(0.25f, scfg) < 0.25f, "S-curve gentle slope near 0");
    expect(pipo::evaluateCurve(0.75f, scfg) > 0.75f, "S-curve gentle slope near 1");

    // 5. Hysteresis suppression in AxisMapper
    pipo::AxisMapper mapper(cfg);
    auto m1 = mapper.process(0.0f);
    expect(m1.midi_changed && m1.midi_cc_val == 64, "Initial CC emit at center=64");
    auto m2 = mapper.process(10.0f);  // Very tiny move beyond deadzone -> delta < hysteresis(2)
    expect(!m2.midi_changed, "Hysteresis suppresses tiny 1-step jitter");
    auto m3 = mapper.process(90.0f);
    expect(m3.midi_changed && m3.midi_cc_val == 127, "Large move emits CC=127");
}

void testBleAndUsbMidiCodecs() {
    const std::vector<pipo::MidiMessage> msgs = {
        pipo::MidiMessage::controlChange(2, 74, 99),
        pipo::MidiMessage::noteOn(0, 60, 112),
        pipo::MidiMessage::noteOff(0, 60, 0),
    };
    const uint32_t ts_ms = 5432;
    const auto ble_pkt = pipo::encodeBleMidiPacket(msgs, ts_ms);
    expect(ble_pkt.size() == 1 + 3 * 4, "BLE-MIDI 3-message packet length == 13 bytes");
    expect((ble_pkt[0] & 0xC0u) == 0x80u, "BLE-MIDI header top bits 10b");

    std::vector<pipo::MidiMessage> decoded;
    uint16_t decoded_ts = 0;
    expect(pipo::decodeBleMidiPacket(ble_pkt, decoded, decoded_ts), "BLE-MIDI decode succeeds");
    expect(decoded_ts == (ts_ms & 0x1FFFu), "BLE-MIDI 13-bit timestamp round-trip exact");
    expect(decoded.size() == 3, "BLE-MIDI decoded 3 messages");
    expect(decoded[0].status == 0xB2 && decoded[0].data1 == 74 && decoded[0].data2 == 99, "BLE-MIDI CC ch3 #74=99 exact");
    expect(decoded[1].status == 0x90 && decoded[1].data1 == 60 && decoded[1].data2 == 112, "BLE-MIDI NoteOn C4 vel 112 exact");

    // USB-MIDI 4-byte CIN round-trip
    const auto usb_pkt = pipo::encodeUsbMidiPacket(msgs[0], 1);
    expect(usb_pkt[0] == 0x1B && usb_pkt[1] == 0xB2 && usb_pkt[2] == 74 && usb_pkt[3] == 99, "USB-MIDI CIN packet bytes exact");
    pipo::MidiMessage usb_out{};
    uint8_t cable = 0;
    expect(pipo::decodeUsbMidiPacket(usb_pkt, usb_out, cable), "USB-MIDI decode succeeds");
    expect(cable == 1 && usb_out.status == 0xB2 && usb_out.data2 == 99, "USB-MIDI round-trip exact");
}

void testOscCodecAndBundle() {
    pipo::OscMessage msg;
    msg.address = "/pipo/quat";
    msg.args = {0.7071f, 0.0f, 0.7071f, -0.125f};
    const auto bytes = pipo::encodeOscMessage(msg);
    expect((bytes.size() % 4) == 0, "OSC packet is 4-byte aligned");
    // "/pipo/quat" = 10 chars + NUL + 1 pad = 12; ",ffff" = 5 chars + NUL + 2 pad = 8; 4 floats = 16 -> 36 bytes
    expect(bytes.size() == 36, "OSC /pipo/quat ,ffff payload exact 36 bytes");

    pipo::OscMessage dec;
    expect(pipo::decodeOscMessage(bytes, dec), "OSC decode succeeds");
    expect(dec.address == "/pipo/quat" && dec.args.size() == 4, "OSC address & arg count preserved");
    expectNear(std::get<float>(dec.args[0]), 0.7071f, 1e-5f, "OSC float arg[0] round-trip exact");
    expectNear(std::get<float>(dec.args[3]), -0.125f, 1e-5f, "OSC float arg[3] negative round-trip exact");

    // Int + String OSC message
    pipo::OscMessage meta{"/pipo/preset", {int32_t{3}, std::string{"acid"}}};
    const auto mbytes = pipo::encodeOscMessage(meta);
    pipo::OscMessage mdec;
    expect(pipo::decodeOscMessage(mbytes, mdec), "OSC int+string decode succeeds");
    expect(std::get<int32_t>(mdec.args[0]) == 3 && std::get<std::string>(mdec.args[1]) == "acid", "OSC int+string values exact");

    // Bundle framing check
    const auto bundle = pipo::encodeOscBundle({msg, meta}, 1ULL);
    expect(bundle.size() > 16 && std::string(reinterpret_cast<const char*>(bundle.data()), 7) == "#bundle", "OSC bundle starts with #bundle");
    expect((bundle.size() % 4) == 0, "OSC bundle 4-byte aligned");
}

}  // namespace

int main() {
    testMadgwickStaticTiltConvergence();
    testMadgwickPitchAndYawGyroIntegration();
    testMahonyBiasRejectionAndPitchConvergence();
    testGestureShakeFlickAndFsr();
    testCurveAndDeadzoneMapper();
    testBleAndUsbMidiCodecs();
    testOscCodecAndBundle();

    std::cout << "PipoCube pipo_core C++17 unit tests: " << g_passed << " passed, " << g_failed << " failed.\n";
    return g_failed == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
