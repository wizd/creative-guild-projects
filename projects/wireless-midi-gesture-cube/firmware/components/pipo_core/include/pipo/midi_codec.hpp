#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace pipo {

struct MidiMessage {
    uint8_t status{0};
    uint8_t data1{0};
    uint8_t data2{0};
    uint8_t length{3};

    static MidiMessage controlChange(uint8_t channel, uint8_t cc, uint8_t value);
    static MidiMessage noteOn(uint8_t channel, uint8_t note, uint8_t velocity);
    static MidiMessage noteOff(uint8_t channel, uint8_t note, uint8_t velocity = 0);
    static MidiMessage pitchBend(uint8_t channel, uint16_t value14);
};

/// Encode one or more MIDI messages into an Apple BLE-MIDI 1.0 GATT notification packet.
std::vector<uint8_t> encodeBleMidiPacket(const std::vector<MidiMessage>& msgs, uint32_t timestamp_ms);

/// Decode an Apple BLE-MIDI 1.0 packet back into MIDI messages and 13-bit timestamp.
bool decodeBleMidiPacket(const std::vector<uint8_t>& packet, std::vector<MidiMessage>& out_msgs, uint16_t& out_ts13);

/// Encode a single MIDI message into a 4-byte USB-MIDI Class-Specific Event Packet.
std::array<uint8_t, 4> encodeUsbMidiPacket(const MidiMessage& msg, uint8_t cable = 0);

/// Decode a 4-byte USB-MIDI Event Packet back into a MidiMessage.
bool decodeUsbMidiPacket(const std::array<uint8_t, 4>& pkt, MidiMessage& out_msg, uint8_t& out_cable);

}  // namespace pipo
