#include "biassync/network_sync.hpp"

#include <algorithm>
#include <cstring>

namespace biassync {

PacketParseResult DdpProtocol::parse(
    const uint8_t* packet,
    size_t len,
    Rgb* target_buf,
    uint16_t max_leds) {
    PacketParseResult res{};
    if (!packet || !target_buf || len < 10) return res;

    const uint8_t flags = packet[0];
    // Version 1 must be set (bits 6..7 == 0b01 -> 0x40)
    if ((flags & 0xC0U) != 0x40U) return res;

    const bool has_timecode = (flags & 0x10U) != 0;
    const size_t header_len = has_timecode ? 14U : 10U;
    if (len < header_len) return res;

    const uint32_t byte_offset =
        (static_cast<uint32_t>(packet[4]) << 24) |
        (static_cast<uint32_t>(packet[5]) << 16) |
        (static_cast<uint32_t>(packet[6]) << 8) |
        static_cast<uint32_t>(packet[7]);
    const uint16_t data_len = static_cast<uint16_t>((packet[8] << 8) | packet[9]);

    if (len < header_len + data_len || (byte_offset % 3U) != 0) return res;

    const uint32_t start_led = byte_offset / 3U;
    const uint32_t incoming_leds = data_len / 3U;
    if (start_led >= max_leds) return res;

    const uint16_t clamped_leds = static_cast<uint16_t>(
        std::min<uint32_t>(incoming_leds, static_cast<uint32_t>(max_leds) - start_led));

    const uint8_t* payload = packet + header_len;
    for (uint16_t i = 0; i < clamped_leds; ++i) {
        const size_t off = static_cast<size_t>(i) * 3U;
        target_buf[start_led + i] = Rgb{payload[off], payload[off + 1], payload[off + 2]};
    }

    res.valid = true;
    res.push_frame = (flags & 0x01U) != 0;
    res.start_led = static_cast<uint16_t>(start_led);
    res.leds_written = clamped_leds;
    return res;
}

size_t DdpProtocol::encode(
    const Rgb* pixels,
    uint16_t start_led,
    uint16_t led_count,
    uint8_t sequence,
    bool push,
    uint8_t* out,
    size_t out_cap) {
    if (!pixels || !out || led_count == 0) return 0;
    const size_t data_bytes = static_cast<size_t>(led_count) * 3U;
    const size_t total = 10U + data_bytes;
    if (out_cap < total || data_bytes > 0xFFFFU) return 0;

    const uint32_t byte_offset = static_cast<uint32_t>(start_led) * 3U;
    out[0] = static_cast<uint8_t>(0x40U | (push ? 0x01U : 0x00U));
    out[1] = static_cast<uint8_t>(sequence & 0x0FU);
    out[2] = 0x01U;  // RGB 8-bit per channel
    out[3] = 0x01U;  // Default output ID
    out[4] = static_cast<uint8_t>((byte_offset >> 24) & 0xFFU);
    out[5] = static_cast<uint8_t>((byte_offset >> 16) & 0xFFU);
    out[6] = static_cast<uint8_t>((byte_offset >> 8) & 0xFFU);
    out[7] = static_cast<uint8_t>(byte_offset & 0xFFU);
    out[8] = static_cast<uint8_t>((data_bytes >> 8) & 0xFFU);
    out[9] = static_cast<uint8_t>(data_bytes & 0xFFU);

    for (uint16_t i = 0; i < led_count; ++i) {
        const size_t off = 10U + static_cast<size_t>(i) * 3U;
        out[off + 0] = pixels[i].r;
        out[off + 1] = pixels[i].g;
        out[off + 2] = pixels[i].b;
    }
    return total;
}

PacketParseResult E131Protocol::parse(
    const uint8_t* packet,
    size_t len,
    uint16_t base_universe,
    Rgb* target_buf,
    uint16_t max_leds) {
    PacketParseResult res{};
    // Minimum E1.31 packet: 126 bytes header + 1 start code byte
    if (!packet || !target_buf || len < 127U) return res;

    // ACN Packet Identifier at bytes 4..15: "ASC-E1.17\0\0\0"
    static constexpr uint8_t kAcnId[12] = {
        0x41, 0x53, 0x43, 0x2D, 0x45, 0x31, 0x2E, 0x31, 0x37, 0x00, 0x00, 0x00
    };
    if (std::memcmp(packet + 4, kAcnId, 12) != 0) return res;

    // Universe at bytes 113..114 (big-endian)
    const uint16_t universe = static_cast<uint16_t>((packet[113] << 8) | packet[114]);
    if (universe < base_universe) return res;

    // Property value count at bytes 123..124 (includes DMX start code at byte 125)
    const uint16_t prop_count = static_cast<uint16_t>((packet[123] << 8) | packet[124]);
    if (prop_count < 4U || packet[125] != 0x00U) return res;  // DMX start code must be 0x00

    const size_t dmx_slots = std::min<size_t>(prop_count - 1U, len - 126U);
    const uint32_t leds_per_universe = 170U;  // 510 DMX slots / 3 channels
    const uint32_t start_led = static_cast<uint32_t>(universe - base_universe) * leds_per_universe;
    if (start_led >= max_leds) return res;

    const uint32_t incoming_leds = static_cast<uint32_t>(dmx_slots / 3U);
    const uint16_t clamped = static_cast<uint16_t>(
        std::min<uint32_t>(incoming_leds, static_cast<uint32_t>(max_leds) - start_led));

    const uint8_t* dmx = packet + 126;
    for (uint16_t i = 0; i < clamped; ++i) {
        const size_t off = static_cast<size_t>(i) * 3U;
        target_buf[start_led + i] = Rgb{dmx[off], dmx[off + 1], dmx[off + 2]};
    }

    res.valid = true;
    res.push_frame = true;
    res.start_led = static_cast<uint16_t>(start_led);
    res.leds_written = clamped;
    res.universe = universe;
    return res;
}

}  // namespace biassync
