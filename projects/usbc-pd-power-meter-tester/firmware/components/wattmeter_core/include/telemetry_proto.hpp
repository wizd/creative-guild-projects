#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

namespace wattmeter {

static constexpr uint16_t kTelemetryMagic = 0x5750;  // LE bytes: 0x50, 0x57 ('P','W')
static constexpr uint8_t kTelemetryVersion = 0x01;
static constexpr size_t kTelemetryFrameBytes = 48;

enum class TelemetryMsgType : uint8_t {
    SAMPLE = 0x01,
    PDO_SNAPSHOT = 0x02,
    EMARKER_INFO = 0x03,
};

enum TelemetryFlags : uint8_t {
    FLAG_REVERSE_FLOW = 1u << 0,
    FLAG_EPR_ACTIVE = 1u << 1,
    FLAG_EMARKER_PRESENT = 1u << 2,
    FLAG_CABLE_5A = 1u << 3,
    FLAG_SCREEN_FLIPPED = 1u << 4,
    FLAG_AUX_POWERED = 1u << 5,
};

struct TelemetrySampleFrame {
    uint8_t version = kTelemetryVersion;
    uint8_t msg_type = static_cast<uint8_t>(TelemetryMsgType::SAMPLE);
    uint32_t timestamp_ms = 0;
    uint32_t vbus_uv = 0;
    int32_t current_ua = 0;
    uint32_t power_mw = 0;
    uint16_t ripple_mvpp_x10 = 0;
    int16_t die_temp_c_x10 = 0;
    uint32_t energy_mwh = 0;
    uint32_t charge_mah_x10 = 0;
    uint16_t cc1_mv = 0;
    uint16_t cc2_mv = 0;
    uint16_t dp_mv = 0;
    uint16_t dn_mv = 0;
    uint8_t pd_contract_idx = 0;
    uint8_t flags = 0;
    uint16_t cable_mohm = 0;
    uint16_t seq = 0;
};

uint16_t crc16_ccitt_false(const uint8_t* data, size_t len);

std::array<uint8_t, kTelemetryFrameBytes> encode_telemetry_frame(const TelemetrySampleFrame& frame);
bool decode_telemetry_frame(const uint8_t* buf, size_t len, TelemetrySampleFrame& out_frame);

class TelemetryStreamParser {
public:
    void reset();
    // Feed one byte at a time; returns true when a valid CRC-verified frame is decoded into out_frame.
    bool feed_byte(uint8_t byte, TelemetrySampleFrame& out_frame);

private:
    std::array<uint8_t, kTelemetryFrameBytes> buf_{};
    size_t pos_ = 0;
};

}  // namespace wattmeter
