#pragma once

#include <cstdint>
#include <string>
#include <variant>
#include <vector>

namespace pipo {

using OscArg = std::variant<float, int32_t, std::string>;

struct OscMessage {
    std::string address;
    std::vector<OscArg> args;
};

/// Encode an OSC 1.0 message into 4-byte-aligned big-endian UDP payload.
std::vector<uint8_t> encodeOscMessage(const OscMessage& msg);

/// Decode an OSC 1.0 UDP payload into an OscMessage. Returns false on malformed packet.
bool decodeOscMessage(const std::vector<uint8_t>& data, OscMessage& out_msg);

/// Encode multiple OSC messages into an OSC 1.0 `#bundle` packet with NTP timetag.
std::vector<uint8_t> encodeOscBundle(const std::vector<OscMessage>& msgs, uint64_t ntp_timetag = 1ULL);

}  // namespace pipo
