#include "transports.hpp"

#include <arpa/inet.h>
#include <sys/socket.h>
#include <cstring>
#include "esp_log.h"

namespace pipo {

namespace {
constexpr const char* kTag = "transports";
// Standard Apple BLE-MIDI 1.0 Service & I/O Characteristic UUIDs
[[maybe_unused]] constexpr const char* kBleMidiServiceUuid = "03B80E5A-EDE8-4B33-A751-6CE34EC4C700";
[[maybe_unused]] constexpr const char* kBleMidiCharUuid    = "7772E5DB-3868-4112-A1A9-F2669D106BF3";
}  // namespace

bool TransportManager::init(const TransportConfig& cfg) {
    cfg_ = cfg;
    if (cfg_.enable_wifi_osc) {
        udp_sock_ = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
        if (udp_sock_ >= 0) {
            int broadcast = 1;
            setsockopt(udp_sock_, SOL_SOCKET, SO_BROADCAST, &broadcast, sizeof(broadcast));
        } else {
            ESP_LOGW(kTag, "UDP socket unavailable until Wi-Fi is provisioned");
        }
    }
    ESP_LOGI(kTag, "Transports ready (BLE-MIDI=%d, USB-MIDI=%d, WiFi-OSC=%d:%u)",
             cfg_.enable_ble_midi, cfg_.enable_usb_midi, cfg_.enable_wifi_osc, cfg_.osc_target_port);
    return true;
}

void TransportManager::sendMidiBatch(const std::vector<MidiMessage>& msgs, uint32_t timestamp_ms) {
    if (msgs.empty()) return;

    if (cfg_.enable_ble_midi) {
        const auto ble_pkt = encodeBleMidiPacket(msgs, timestamp_ms);
        // Hook to NimBLE GATT notify on kBleMidiCharUuid handle when peer subscribed
        (void)ble_pkt;
    }

    if (cfg_.enable_usb_midi) {
        for (const auto& m : msgs) {
            const auto usb_pkt = encodeUsbMidiPacket(m, 0);
            // Hook to tud_midi_packet_write(usb_pkt.data()) when TinyUSB mounted
            (void)usb_pkt;
        }
    }
}

void TransportManager::sendOscBundle(const std::vector<OscMessage>& msgs) {
    if (!cfg_.enable_wifi_osc || udp_sock_ < 0 || msgs.empty()) return;
    const auto payload = encodeOscBundle(msgs, 1ULL);
    sockaddr_in dest{};
    dest.sin_family = AF_INET;
    dest.sin_port = htons(cfg_.osc_target_port);
    inet_aton(cfg_.osc_target_ip.c_str(), &dest.sin_addr);
    sendto(udp_sock_, payload.data(), payload.size(), 0,
           reinterpret_cast<const sockaddr*>(&dest), sizeof(dest));
}

}  // namespace pipo
