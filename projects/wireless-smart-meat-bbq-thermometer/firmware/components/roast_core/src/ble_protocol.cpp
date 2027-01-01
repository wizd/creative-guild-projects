#include "ble_protocol.hpp"

#include <algorithm>
#include <cmath>

namespace roast {

namespace {

inline void write_i16_le(uint8_t* dst, int16_t v) {
    dst[0] = static_cast<uint8_t>(v & 0xFF);
    dst[1] = static_cast<uint8_t>((v >> 8) & 0xFF);
}

inline int16_t read_i16_le(const uint8_t* src) {
    return static_cast<int16_t>(static_cast<uint16_t>(src[0]) | (static_cast<uint16_t>(src[1]) << 8));
}

inline void write_i32_le(uint8_t* dst, int32_t v) {
    dst[0] = static_cast<uint8_t>(v & 0xFF);
    dst[1] = static_cast<uint8_t>((v >> 8) & 0xFF);
    dst[2] = static_cast<uint8_t>((v >> 16) & 0xFF);
    dst[3] = static_cast<uint8_t>((v >> 24) & 0xFF);
}

inline int32_t read_i32_le(const uint8_t* src) {
    return static_cast<int32_t>(
        static_cast<uint32_t>(src[0]) |
        (static_cast<uint32_t>(src[1]) << 8) |
        (static_cast<uint32_t>(src[2]) << 16) |
        (static_cast<uint32_t>(src[3]) << 24));
}

inline int16_t quantize_x100(float val) {
    const float clamped = std::clamp(val * 100.0f, -32767.0f, 32767.0f);
    return static_cast<int16_t>(std::lround(clamped));
}

}  // namespace

uint8_t compute_crc8(const uint8_t* data, size_t len) {
    uint8_t crc = 0x00;
    for (size_t i = 0; i < len; ++i) {
        crc ^= data[i];
        for (int b = 0; b < 8; ++b) {
            if (crc & 0x80) {
                crc = static_cast<uint8_t>((crc << 1) ^ 0x07);
            } else {
                crc = static_cast<uint8_t>(crc << 1);
            }
        }
    }
    return crc;
}

void encode_telemetry_frame(const TelemetryPacket& pkt, uint8_t out[kTelemetryFrameBytes]) {
    const int16_t core_q = (pkt.probe_a_fault == ProbeFault::OK) ? quantize_x100(pkt.core_temp_c) : kFaultTempSentinel;
    const int16_t amb_q = (pkt.probe_b_fault == ProbeFault::OK) ? quantize_x100(pkt.ambient_temp_c) : kFaultTempSentinel;

    write_i16_le(out + 0, core_q);
    write_i16_le(out + 2, amb_q);
    write_i16_le(out + 4, quantize_x100(pkt.target_temp_c));
    write_i16_le(out + 6, quantize_x100(pkt.carryover_pull_temp_c));
    write_i32_le(out + 8, pkt.eta_seconds);
    write_i16_le(out + 12, quantize_x100(pkt.slope_c_per_min));
    out[14] = static_cast<uint8_t>(pkt.preset_id);
    out[15] = static_cast<uint8_t>(pkt.cook_state);
    out[16] = static_cast<uint8_t>(pkt.probe_a_fault);
    out[17] = static_cast<uint8_t>(pkt.probe_b_fault);

    uint8_t flags = 0;
    if (pkt.buzzer_muted) flags |= (1u << 0);
    if (pkt.sensor_ktype) flags |= (1u << 1);
    if (pkt.usb_powered) flags |= (1u << 2);
    out[18] = flags;
    out[19] = compute_crc8(out, 19);
}

bool decode_telemetry_frame(const uint8_t in[kTelemetryFrameBytes], TelemetryPacket& out) {
    if (compute_crc8(in, 19) != in[19]) {
        return false;
    }
    const int16_t core_q = read_i16_le(in + 0);
    const int16_t amb_q = read_i16_le(in + 2);
    out.core_temp_c = (core_q == kFaultTempSentinel) ? 0.0f : static_cast<float>(core_q) / 100.0f;
    out.ambient_temp_c = (amb_q == kFaultTempSentinel) ? 0.0f : static_cast<float>(amb_q) / 100.0f;
    out.target_temp_c = static_cast<float>(read_i16_le(in + 4)) / 100.0f;
    out.carryover_pull_temp_c = static_cast<float>(read_i16_le(in + 6)) / 100.0f;
    out.eta_seconds = read_i32_le(in + 8);
    out.slope_c_per_min = static_cast<float>(read_i16_le(in + 12)) / 100.0f;
    out.preset_id = static_cast<PresetId>(in[14]);
    out.cook_state = static_cast<CookState>(in[15]);
    out.probe_a_fault = static_cast<ProbeFault>(in[16]);
    out.probe_b_fault = static_cast<ProbeFault>(in[17]);
    out.buzzer_muted = (in[18] & (1u << 0)) != 0;
    out.sensor_ktype = (in[18] & (1u << 1)) != 0;
    out.usb_powered = (in[18] & (1u << 2)) != 0;
    return true;
}

}  // namespace roast
