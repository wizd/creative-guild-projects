#pragma once

#include <cstdint>
#include <string>
#include <vector>
#include "pipo/midi_codec.hpp"
#include "pipo/osc_codec.hpp"

namespace pipo {

struct TransportConfig {
    std::string ble_device_name{"PipoCube-MIDI"};
    std::string osc_target_ip{"255.255.255.255"};
    uint16_t osc_target_port{9000};
    bool enable_ble_midi{true};
    bool enable_usb_midi{true};
    bool enable_wifi_osc{true};
};

class TransportManager {
public:
    bool init(const TransportConfig& cfg);
    void sendMidiBatch(const std::vector<MidiMessage>& msgs, uint32_t timestamp_ms);
    void sendOscBundle(const std::vector<OscMessage>& msgs);

private:
    TransportConfig cfg_{};
    int udp_sock_{-1};
};

}  // namespace pipo
