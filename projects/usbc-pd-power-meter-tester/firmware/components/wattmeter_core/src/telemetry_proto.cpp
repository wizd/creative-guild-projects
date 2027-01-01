#include "telemetry_proto.hpp"

#include <cstring>

namespace wattmeter {

namespace {

void write_u16_le(uint8_t* p, uint16_t v) {
    p[0] = static_cast<uint8_t>(v & 0xFFu);
    p[1] = static_cast<uint8_t>((v >> 8) & 0xFFu);
}

void write_u32_le(uint8_t* p, uint32_t v) {
    p[0] = static_cast<uint8_t>(v & 0xFFu);
    p[1] = static_cast<uint8_t>((v >> 8) & 0xFFu);
    p[2] = static_cast<uint8_t>((v >> 16) & 0xFFu);
    p[3] = static_cast<uint8_t>((v >> 24) & 0xFFu);
}

uint16_t read_u16_le(const uint8_t* p) {
    return static_cast<uint16_t>(p[0]) | (static_cast<uint16_t>(p[1]) << 8);
}

uint32_t read_u32_le(const uint8_t* p) {
    return static_cast<uint32_t>(p[0]) |
           (static_cast<uint32_t>(p[1]) << 8) |
           (static_cast<uint32_t>(p[2]) << 16) |
           (static_cast<uint32_t>(p[3]) << 24);
}

}  // namespace

uint16_t crc16_ccitt_false(const uint8_t* data, size_t len) {
    uint16_t crc = 0xFFFFu;
    for (size_t i = 0; i < len; ++i) {
        crc ^= static_cast<uint16_t>(data[i]) << 8;
        for (int b = 0; b < 8; ++b) {
            if (crc & 0x8000u) {
                crc = static_cast<uint16_t>((crc << 1) ^ 0x1021u);
            } else {
                crc = static_cast<uint16_t>(crc << 1);
            }
        }
    }
    return crc;
}

std::array<uint8_t, kTelemetryFrameBytes> encode_telemetry_frame(const TelemetrySampleFrame& frame) {
    std::array<uint8_t, kTelemetryFrameBytes> out{};
    write_u16_le(&out[0], kTelemetryMagic);
    out[2] = frame.version;
    out[3] = frame.msg_type;
    write_u32_le(&out[4], frame.timestamp_ms);
    write_u32_le(&out[8], frame.vbus_uv);
    write_u32_le(&out[12], static_cast<uint32_t>(frame.current_ua));
    write_u32_le(&out[16], frame.power_mw);
    write_u16_le(&out[20], frame.ripple_mvpp_x10);
    write_u16_le(&out[22], static_cast<uint16_t>(frame.die_temp_c_x10));
    write_u32_le(&out[24], frame.energy_mwh);
    write_u32_le(&out[28], frame.charge_mah_x10);
    write_u16_le(&out[32], frame.cc1_mv);
    write_u16_le(&out[34], frame.cc2_mv);
    write_u16_le(&out[36], frame.dp_mv);
    write_u16_le(&out[38], frame.dn_mv);
    out[40] = frame.pd_contract_idx;
    out[41] = frame.flags;
    write_u16_le(&out[42], frame.cable_mohm);
    write_u16_le(&out[44], frame.seq);
    const uint16_t crc = crc16_ccitt_false(out.data(), 46);
    write_u16_le(&out[46], crc);
    return out;
}

bool decode_telemetry_frame(const uint8_t* buf, size_t len, TelemetrySampleFrame& out_frame) {
    if (!buf || len < kTelemetryFrameBytes) {
        return false;
    }
    if (read_u16_le(&buf[0]) != kTelemetryMagic) {
        return false;
    }
    if (buf[2] != kTelemetryVersion) {
        return false;
    }
    const uint16_t expected_crc = crc16_ccitt_false(buf, 46);
    const uint16_t actual_crc = read_u16_le(&buf[46]);
    if (expected_crc != actual_crc) {
        return false;
    }

    out_frame.version = buf[2];
    out_frame.msg_type = buf[3];
    out_frame.timestamp_ms = read_u32_le(&buf[4]);
    out_frame.vbus_uv = read_u32_le(&buf[8]);
    out_frame.current_ua = static_cast<int32_t>(read_u32_le(&buf[12]));
    out_frame.power_mw = read_u32_le(&buf[16]);
    out_frame.ripple_mvpp_x10 = read_u16_le(&buf[20]);
    out_frame.die_temp_c_x10 = static_cast<int16_t>(read_u16_le(&buf[22]));
    out_frame.energy_mwh = read_u32_le(&buf[24]);
    out_frame.charge_mah_x10 = read_u32_le(&buf[28]);
    out_frame.cc1_mv = read_u16_le(&buf[32]);
    out_frame.cc2_mv = read_u16_le(&buf[34]);
    out_frame.dp_mv = read_u16_le(&buf[36]);
    out_frame.dn_mv = read_u16_le(&buf[38]);
    out_frame.pd_contract_idx = buf[40];
    out_frame.flags = buf[41];
    out_frame.cable_mohm = read_u16_le(&buf[42]);
    out_frame.seq = read_u16_le(&buf[44]);
    return true;
}

void TelemetryStreamParser::reset() {
    pos_ = 0;
}

bool TelemetryStreamParser::feed_byte(uint8_t byte, TelemetrySampleFrame& out_frame) {
    if (pos_ == 0) {
        if (byte == static_cast<uint8_t>(kTelemetryMagic & 0xFFu)) {
            buf_[pos_++] = byte;
        }
        return false;
    }
    if (pos_ == 1) {
        if (byte == static_cast<uint8_t>((kTelemetryMagic >> 8) & 0xFFu)) {
            buf_[pos_++] = byte;
        } else if (byte == static_cast<uint8_t>(kTelemetryMagic & 0xFFu)) {
            buf_[0] = byte;
            pos_ = 1;
        } else {
            pos_ = 0;
        }
        return false;
    }

    buf_[pos_++] = byte;
    if (pos_ < kTelemetryFrameBytes) {
        return false;
    }

    if (decode_telemetry_frame(buf_.data(), kTelemetryFrameBytes, out_frame)) {
        pos_ = 0;
        return true;
    }

    // CRC failed: resynchronize by scanning for next magic byte inside buffer
    size_t shift = 1;
    while (shift < kTelemetryFrameBytes) {
        if (buf_[shift] == static_cast<uint8_t>(kTelemetryMagic & 0xFFu)) {
            break;
        }
        ++shift;
    }
    const size_t remain = kTelemetryFrameBytes - shift;
    if (remain > 0) {
        std::memmove(buf_.data(), buf_.data() + shift, remain);
    }
    pos_ = remain;
    return false;
}

}  // namespace wattmeter
