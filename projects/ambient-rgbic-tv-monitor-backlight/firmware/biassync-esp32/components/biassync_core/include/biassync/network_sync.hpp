#pragma once

#include "biassync/types.hpp"
#include <cstddef>
#include <cstdint>

namespace biassync {

constexpr uint16_t kDdpPort = 4048;
constexpr uint16_t kE131Port = 5568;

struct PacketParseResult {
    bool valid = false;
    bool push_frame = false;
    uint16_t start_led = 0;
    uint16_t leds_written = 0;
    uint16_t universe = 0;
};

// Distributed Display Protocol (DDP, UDP port 4048) parser & encoder.
// Standard 10-byte header:
//   [0] flags (bit 6 = ver 1 -> 0x40, bit 0 = PUSH -> 0x01)
//   [1] sequence & flags
//   [2] data type (0x01 = RGB 24-bit)
//   [3] output ID (0x01 default)
//   [4..7] big-endian byte offset
//   [8..9] big-endian payload length in bytes
class DdpProtocol {
public:
    static PacketParseResult parse(
        const uint8_t* packet,
        size_t len,
        Rgb* target_buf,
        uint16_t max_leds);

    static size_t encode(
        const Rgb* pixels,
        uint16_t start_led,
        uint16_t led_count,
        uint8_t sequence,
        bool push,
        uint8_t* out,
        size_t out_cap);
};

// E1.31 (sACN, UDP port 5568) lightweight DMX-over-Ethernet parser.
// Validates ACN Packet Identifier ("ASC-E1.17\0\0\0"), universe, and DMX start code 0x00.
class E131Protocol {
public:
    static PacketParseResult parse(
        const uint8_t* packet,
        size_t len,
        uint16_t base_universe,
        Rgb* target_buf,
        uint16_t max_leds);
};

}  // namespace biassync
