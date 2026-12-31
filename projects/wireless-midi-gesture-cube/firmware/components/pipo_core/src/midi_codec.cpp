#include "pipo/midi_codec.hpp"

#include <algorithm>

namespace pipo {

MidiMessage MidiMessage::controlChange(uint8_t channel, uint8_t cc, uint8_t value) {
    return MidiMessage{
        static_cast<uint8_t>(0xB0u | (channel & 0x0Fu)),
        static_cast<uint8_t>(cc & 0x7Fu),
        static_cast<uint8_t>(value & 0x7Fu),
        3,
    };
}

MidiMessage MidiMessage::noteOn(uint8_t channel, uint8_t note, uint8_t velocity) {
    return MidiMessage{
        static_cast<uint8_t>(0x90u | (channel & 0x0Fu)),
        static_cast<uint8_t>(note & 0x7Fu),
        static_cast<uint8_t>(velocity & 0x7Fu),
        3,
    };
}

MidiMessage MidiMessage::noteOff(uint8_t channel, uint8_t note, uint8_t velocity) {
    return MidiMessage{
        static_cast<uint8_t>(0x80u | (channel & 0x0Fu)),
        static_cast<uint8_t>(note & 0x7Fu),
        static_cast<uint8_t>(velocity & 0x7Fu),
        3,
    };
}

MidiMessage MidiMessage::pitchBend(uint8_t channel, uint16_t value14) {
    const uint16_t clamped = std::min<uint16_t>(value14, 16383u);
    return MidiMessage{
        static_cast<uint8_t>(0xE0u | (channel & 0x0Fu)),
        static_cast<uint8_t>(clamped & 0x7Fu),
        static_cast<uint8_t>((clamped >> 7) & 0x7Fu),
        3,
    };
}

std::vector<uint8_t> encodeBleMidiPacket(const std::vector<MidiMessage>& msgs, uint32_t timestamp_ms) {
    std::vector<uint8_t> pkt;
    if (msgs.empty()) {
        return pkt;
    }
    const uint16_t ts13 = static_cast<uint16_t>(timestamp_ms & 0x1FFFu);
    const uint8_t header = static_cast<uint8_t>(0x80u | ((ts13 >> 7) & 0x3Fu));
    const uint8_t ts_low = static_cast<uint8_t>(0x80u | (ts13 & 0x7Fu));

    pkt.reserve(1 + msgs.size() * 4);
    pkt.push_back(header);
    for (const auto& m : msgs) {
        pkt.push_back(ts_low);
        pkt.push_back(m.status);
        if (m.length >= 2) pkt.push_back(m.data1);
        if (m.length >= 3) pkt.push_back(m.data2);
    }
    return pkt;
}

bool decodeBleMidiPacket(const std::vector<uint8_t>& packet, std::vector<MidiMessage>& out_msgs, uint16_t& out_ts13) {
    out_msgs.clear();
    if (packet.size() < 4 || (packet[0] & 0xC0u) != 0x80u) {
        return false;
    }
    const uint16_t ts_high = static_cast<uint16_t>(packet[0] & 0x3Fu);
    uint16_t last_ts_low = 0;

    size_t i = 1;
    while (i < packet.size()) {
        if ((packet[i] & 0x80u) == 0) {
            return false;  // Expected timestamp low byte
        }
        last_ts_low = static_cast<uint16_t>(packet[i] & 0x7Fu);
        ++i;
        if (i >= packet.size() || (packet[i] & 0x80u) == 0) {
            return false;  // Expected MIDI status byte
        }
        const uint8_t status = packet[i++];
        const uint8_t kind = status & 0xF0u;
        uint8_t len = 3;
        if (kind == 0xC0u || kind == 0xD0u) {
            len = 2;
        }
        if (i + (len - 1) > packet.size()) {
            return false;
        }
        MidiMessage m{};
        m.status = status;
        m.length = len;
        m.data1 = packet[i++];
        if (len == 3) {
            m.data2 = packet[i++];
        }
        if ((m.data1 & 0x80u) != 0 || (len == 3 && (m.data2 & 0x80u) != 0)) {
            return false;
        }
        out_msgs.push_back(m);
    }
    out_ts13 = static_cast<uint16_t>((ts_high << 7) | last_ts_low);
    return !out_msgs.empty();
}

std::array<uint8_t, 4> encodeUsbMidiPacket(const MidiMessage& msg, uint8_t cable) {
    const uint8_t cin = static_cast<uint8_t>((msg.status >> 4) & 0x0Fu);
    const uint8_t header = static_cast<uint8_t>(((cable & 0x0Fu) << 4) | cin);
    return std::array<uint8_t, 4>{
        header,
        msg.status,
        msg.length >= 2 ? msg.data1 : uint8_t{0},
        msg.length >= 3 ? msg.data2 : uint8_t{0},
    };
}

bool decodeUsbMidiPacket(const std::array<uint8_t, 4>& pkt, MidiMessage& out_msg, uint8_t& out_cable) {
    out_cable = static_cast<uint8_t>((pkt[0] >> 4) & 0x0Fu);
    const uint8_t cin = static_cast<uint8_t>(pkt[0] & 0x0Fu);
    if (cin < 0x08u || cin > 0x0Eu) {
        return false;
    }
    out_msg.status = pkt[1];
    out_msg.data1 = pkt[2];
    out_msg.data2 = pkt[3];
    out_msg.length = (cin == 0x0Cu || cin == 0x0Du) ? 2 : 3;
    return ((out_msg.status >> 4) & 0x0Fu) == cin;
}

}  // namespace pipo
