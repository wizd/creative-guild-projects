#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <optional>
#include <string>
#include <vector>

#include "mesh_crypto.hpp"

namespace meshdeck::protocol {

constexpr uint8_t kFrameMagic = 0x4D;  // 'M'
constexpr uint8_t kProtocolVersion = 1;
constexpr std::size_t kHeaderSize = 20;
constexpr std::size_t kMaxPlaintextSize = 200;
constexpr std::size_t kMaxFrameSize = kHeaderSize + kMaxPlaintextSize + crypto::kMacTagSize;
constexpr uint32_t kBroadcastId = 0xFFFFFFFFU;

enum class MsgType : uint8_t {
  Chat = 0,
  Beacon = 1,
  Ack = 2,
  Sos = 3,
};

struct FrameHeader {
  uint8_t version = kProtocolVersion;
  MsgType msg_type = MsgType::Chat;
  bool is_sos = false;
  bool ack_req = false;
  uint32_t origin_id = 0;
  uint32_t dest_id = kBroadcastId;
  uint32_t msg_id = 0;
  uint8_t hop_limit = 3;
  uint8_t hop_start = 3;
  uint16_t channel_hash = 0;
  uint16_t payload_len = 0;
};

struct DecodedFrame {
  FrameHeader header;
  std::vector<uint8_t> plaintext;
};

struct NodeBeacon {
  int32_t lat_e7 = 0;     // latitude * 1e7
  int32_t lon_e7 = 0;     // longitude * 1e7
  int16_t alt_m = 0;      // altitude meters
  uint8_t battery_pct = 100;
  uint8_t flags = 0;
  std::string callsign;   // max 12 ASCII chars
};

struct DeviceConfig {
  uint32_t node_id = 0x4D440001U;
  std::string callsign = "MD55-01";
  std::string region = "EU868";   // ISM433, CN470, EU868, US915, AS923
  uint32_t freq_hz = 869525000U;
  uint8_t sf = 9;                 // 7..12
  uint16_t bw_khz = 125;          // 125, 250, 500
  uint8_t cr = 5;                 // 5..8 -> 4/5..4/8
  int8_t tx_power_dbm = 14;       // 2..22
  uint8_t max_hops = 3;           // 1..7
  uint16_t beacon_interval_s = 120;
  uint16_t sleep_timeout_s = 60;
  std::string channel_name = "PRIMARY";
  std::array<uint8_t, crypto::kAes256KeySize> psk{};
};

// Binary frame encode/decode (AES-256-CTR + HMAC-SHA256)
std::optional<std::vector<uint8_t>> encode_frame(
    const FrameHeader& hdr,
    const uint8_t* plaintext,
    std::size_t plaintext_len,
    const crypto::ChannelKeys& keys);

// Parse unencrypted header (used for relay / channel filtering before decrypt)
std::optional<FrameHeader> parse_header(const uint8_t* wire, std::size_t wire_len);

// Decrement hop_limit in-place without invalidating HMAC tag
bool decrement_wire_hop_limit(std::vector<uint8_t>& wire);

// Verify HMAC-SHA256 tag (constant time) and decrypt payload with AES-256-CTR
std::optional<DecodedFrame> decode_and_verify_frame(
    const uint8_t* wire,
    std::size_t wire_len,
    const crypto::ChannelKeys& keys);

// Node beacon payload helpers
std::vector<uint8_t> encode_beacon(const NodeBeacon& b);
std::optional<NodeBeacon> decode_beacon(const uint8_t* data, std::size_t len);

// Hex helpers for 256-bit PSK serialization
std::string bytes_to_hex(const uint8_t* data, std::size_t len);
bool hex_to_bytes(const std::string& hex, uint8_t* out, std::size_t expected_len);

// WebSerial JSON line protocol helpers
std::string serialize_config_json(const DeviceConfig& cfg);
bool apply_set_config_json(const std::string& json_line, DeviceConfig& cfg, std::string& err);
std::string handle_serial_command(
    const std::string& json_line,
    DeviceConfig& cfg,
    const std::string& neighbors_json,
    std::string* out_send_text = nullptr,
    bool* out_send_sos = nullptr);

}  // namespace meshdeck::protocol
