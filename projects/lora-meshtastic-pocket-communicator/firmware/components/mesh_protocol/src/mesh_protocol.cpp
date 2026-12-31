#include "mesh_protocol.hpp"

#include <algorithm>
#include <cctype>
#include <cstdio>
#include <cstring>
#include <sstream>

namespace meshdeck::protocol {

namespace {

inline void put_u16_le(uint8_t* p, uint16_t v) {
  p[0] = static_cast<uint8_t>(v & 0xffU);
  p[1] = static_cast<uint8_t>((v >> 8U) & 0xffU);
}

inline void put_u32_le(uint8_t* p, uint32_t v) {
  p[0] = static_cast<uint8_t>(v & 0xffU);
  p[1] = static_cast<uint8_t>((v >> 8U) & 0xffU);
  p[2] = static_cast<uint8_t>((v >> 16U) & 0xffU);
  p[3] = static_cast<uint8_t>((v >> 24U) & 0xffU);
}

inline uint16_t get_u16_le(const uint8_t* p) {
  return static_cast<uint16_t>(p[0] | (static_cast<uint16_t>(p[1]) << 8U));
}

inline uint32_t get_u32_le(const uint8_t* p) {
  return static_cast<uint32_t>(p[0]) |
         (static_cast<uint32_t>(p[1]) << 8U) |
         (static_cast<uint32_t>(p[2]) << 16U) |
         (static_cast<uint32_t>(p[3]) << 24U);
}

std::array<uint8_t, crypto::kAesBlockSize> build_ctr_iv(const FrameHeader& hdr) {
  std::array<uint8_t, crypto::kAesBlockSize> iv{};
  put_u32_le(iv.data() + 0, hdr.origin_id);
  put_u32_le(iv.data() + 4, hdr.msg_id);
  put_u16_le(iv.data() + 8, hdr.channel_hash);
  iv[10] = static_cast<uint8_t>(hdr.msg_type);
  iv[11] = hdr.is_sos ? 1U : 0U;
  // bytes 12..15 remain 0x00000000 initial big-endian block counter
  return iv;
}

// Compute MAC over immutable header bytes (skip byte 14 = hop_limit) + ciphertext
std::array<uint8_t, crypto::kMacTagSize> compute_frame_tag(
    const uint8_t* wire,
    std::size_t payload_len,
    const crypto::ChannelKeys& keys) {
  std::vector<uint8_t> mac_input;
  mac_input.reserve((kHeaderSize - 1) + payload_len);
  mac_input.insert(mac_input.end(), wire, wire + 14);
  mac_input.insert(mac_input.end(), wire + 15, wire + kHeaderSize + payload_len);
  auto full = crypto::hmac_sha256(
      keys.mac_key.data(), keys.mac_key.size(), mac_input.data(), mac_input.size());
  std::array<uint8_t, crypto::kMacTagSize> tag{};
  std::memcpy(tag.data(), full.data(), crypto::kMacTagSize);
  return tag;
}

std::string json_escape(const std::string& s) {
  std::string out;
  out.reserve(s.size() + 4);
  for (char c : s) {
    if (c == '"' || c == '\\') out.push_back('\\');
    if (static_cast<unsigned char>(c) >= 0x20) out.push_back(c);
  }
  return out;
}

bool extract_json_string(const std::string& json, const std::string& key, std::string& out) {
  std::string pat = "\"" + key + "\"";
  auto pos = json.find(pat);
  if (pos == std::string::npos) return false;
  pos = json.find(':', pos + pat.size());
  if (pos == std::string::npos) return false;
  pos = json.find('"', pos + 1);
  if (pos == std::string::npos) return false;
  ++pos;
  std::string val;
  while (pos < json.size()) {
    char c = json[pos++];
    if (c == '\\' && pos < json.size()) {
      val.push_back(json[pos++]);
      continue;
    }
    if (c == '"') {
      out = val;
      return true;
    }
    val.push_back(c);
  }
  return false;
}

bool extract_json_int(const std::string& json, const std::string& key, int64_t& out) {
  std::string pat = "\"" + key + "\"";
  auto pos = json.find(pat);
  if (pos == std::string::npos) return false;
  pos = json.find(':', pos + pat.size());
  if (pos == std::string::npos) return false;
  ++pos;
  while (pos < json.size() && std::isspace(static_cast<unsigned char>(json[pos]))) ++pos;
  if (pos >= json.size()) return false;
  char* endp = nullptr;
  long long v = std::strtoll(json.c_str() + pos, &endp, 10);
  if (endp == json.c_str() + pos) return false;
  out = static_cast<int64_t>(v);
  return true;
}

bool extract_json_bool(const std::string& json, const std::string& key, bool& out) {
  std::string pat = "\"" + key + "\"";
  auto pos = json.find(pat);
  if (pos == std::string::npos) return false;
  pos = json.find(':', pos + pat.size());
  if (pos == std::string::npos) return false;
  ++pos;
  while (pos < json.size() && std::isspace(static_cast<unsigned char>(json[pos]))) ++pos;
  if (json.compare(pos, 4, "true") == 0) {
    out = true;
    return true;
  }
  if (json.compare(pos, 5, "false") == 0) {
    out = false;
    return true;
  }
  return false;
}

}  // namespace

std::optional<std::vector<uint8_t>> encode_frame(
    const FrameHeader& hdr,
    const uint8_t* plaintext,
    std::size_t plaintext_len,
    const crypto::ChannelKeys& keys) {
  if (plaintext_len > kMaxPlaintextSize || hdr.hop_limit > 7 || hdr.hop_start > 7) {
    return std::nullopt;
  }
  FrameHeader h = hdr;
  h.channel_hash = keys.channel_hash;
  h.payload_len = static_cast<uint16_t>(plaintext_len);

  std::vector<uint8_t> wire(kHeaderSize + plaintext_len + crypto::kMacTagSize, 0);
  wire[0] = kFrameMagic;
  wire[1] = static_cast<uint8_t>(
      ((h.version & 0x0FU) << 4U) |
      (h.is_sos ? 0x08U : 0x00U) |
      (h.ack_req ? 0x04U : 0x00U) |
      (static_cast<uint8_t>(h.msg_type) & 0x03U));
  put_u32_le(wire.data() + 2, h.origin_id);
  put_u32_le(wire.data() + 6, h.dest_id);
  put_u32_le(wire.data() + 10, h.msg_id);
  wire[14] = h.hop_limit;
  wire[15] = h.hop_start;
  put_u16_le(wire.data() + 16, h.channel_hash);
  put_u16_le(wire.data() + 18, h.payload_len);

  if (plaintext_len > 0 && plaintext != nullptr) {
    auto iv = build_ctr_iv(h);
    crypto::aes256_ctr_xcrypt(
        keys.enc_key, iv, plaintext, wire.data() + kHeaderSize, plaintext_len);
  }
  auto tag = compute_frame_tag(wire.data(), plaintext_len, keys);
  std::memcpy(wire.data() + kHeaderSize + plaintext_len, tag.data(), tag.size());
  return wire;
}

std::optional<FrameHeader> parse_header(const uint8_t* wire, std::size_t wire_len) {
  if (wire == nullptr || wire_len < kHeaderSize + crypto::kMacTagSize) {
    return std::nullopt;
  }
  if (wire[0] != kFrameMagic) return std::nullopt;
  FrameHeader h{};
  h.version = static_cast<uint8_t>((wire[1] >> 4U) & 0x0FU);
  if (h.version != kProtocolVersion) return std::nullopt;
  h.is_sos = (wire[1] & 0x08U) != 0;
  h.ack_req = (wire[1] & 0x04U) != 0;
  h.msg_type = static_cast<MsgType>(wire[1] & 0x03U);
  h.origin_id = get_u32_le(wire + 2);
  h.dest_id = get_u32_le(wire + 6);
  h.msg_id = get_u32_le(wire + 10);
  h.hop_limit = wire[14];
  h.hop_start = wire[15];
  h.channel_hash = get_u16_le(wire + 16);
  h.payload_len = get_u16_le(wire + 18);
  if (h.payload_len > kMaxPlaintextSize) return std::nullopt;
  if (wire_len != kHeaderSize + h.payload_len + crypto::kMacTagSize) return std::nullopt;
  return h;
}

bool decrement_wire_hop_limit(std::vector<uint8_t>& wire) {
  if (wire.size() < kHeaderSize + crypto::kMacTagSize) return false;
  if (wire[14] == 0) return false;
  --wire[14];
  return true;
}

std::optional<DecodedFrame> decode_and_verify_frame(
    const uint8_t* wire,
    std::size_t wire_len,
    const crypto::ChannelKeys& keys) {
  auto hdr = parse_header(wire, wire_len);
  if (!hdr.has_value()) return std::nullopt;
  if (hdr->channel_hash != keys.channel_hash) return std::nullopt;

  auto expected_tag = compute_frame_tag(wire, hdr->payload_len, keys);
  const uint8_t* wire_tag = wire + kHeaderSize + hdr->payload_len;
  if (!crypto::ct_equal(expected_tag.data(), wire_tag, crypto::kMacTagSize)) {
    return std::nullopt;
  }

  DecodedFrame out{};
  out.header = *hdr;
  out.plaintext.resize(hdr->payload_len);
  if (hdr->payload_len > 0) {
    auto iv = build_ctr_iv(*hdr);
    crypto::aes256_ctr_xcrypt(
        keys.enc_key, iv, wire + kHeaderSize, out.plaintext.data(), hdr->payload_len);
  }
  return out;
}

std::vector<uint8_t> encode_beacon(const NodeBeacon& b) {
  std::vector<uint8_t> out(24, 0);
  put_u32_le(out.data() + 0, static_cast<uint32_t>(b.lat_e7));
  put_u32_le(out.data() + 4, static_cast<uint32_t>(b.lon_e7));
  put_u16_le(out.data() + 8, static_cast<uint16_t>(b.alt_m));
  out[10] = b.battery_pct;
  out[11] = b.flags;
  std::size_t n = std::min<std::size_t>(12, b.callsign.size());
  std::memcpy(out.data() + 12, b.callsign.data(), n);
  return out;
}

std::optional<NodeBeacon> decode_beacon(const uint8_t* data, std::size_t len) {
  if (data == nullptr || len < 24) return std::nullopt;
  NodeBeacon b{};
  b.lat_e7 = static_cast<int32_t>(get_u32_le(data + 0));
  b.lon_e7 = static_cast<int32_t>(get_u32_le(data + 4));
  b.alt_m = static_cast<int16_t>(get_u16_le(data + 8));
  b.battery_pct = data[10];
  b.flags = data[11];
  std::size_t clen = 0;
  while (clen < 12 && data[12 + clen] != '\0') ++clen;
  b.callsign.assign(reinterpret_cast<const char*>(data + 12), clen);
  return b;
}

std::string bytes_to_hex(const uint8_t* data, std::size_t len) {
  static constexpr char kHex[] = "0123456789abcdef";
  std::string out;
  out.reserve(len * 2);
  for (std::size_t i = 0; i < len; ++i) {
    out.push_back(kHex[(data[i] >> 4U) & 0x0FU]);
    out.push_back(kHex[data[i] & 0x0FU]);
  }
  return out;
}

bool hex_to_bytes(const std::string& hex, uint8_t* out, std::size_t expected_len) {
  if (hex.size() != expected_len * 2) return false;
  auto nib = [](char c) -> int {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
  };
  for (std::size_t i = 0; i < expected_len; ++i) {
    int hi = nib(hex[i * 2]);
    int lo = nib(hex[i * 2 + 1]);
    if (hi < 0 || lo < 0) return false;
    out[i] = static_cast<uint8_t>((hi << 4) | lo);
  }
  return true;
}

std::string serialize_config_json(const DeviceConfig& cfg) {
  auto keys = crypto::derive_channel_keys(cfg.psk, cfg.channel_name);
  std::ostringstream os;
  os << "{"
     << "\"node_id\":" << cfg.node_id
     << ",\"callsign\":\"" << json_escape(cfg.callsign) << "\""
     << ",\"region\":\"" << json_escape(cfg.region) << "\""
     << ",\"freq_hz\":" << cfg.freq_hz
     << ",\"sf\":" << static_cast<int>(cfg.sf)
     << ",\"bw_khz\":" << cfg.bw_khz
     << ",\"cr\":" << static_cast<int>(cfg.cr)
     << ",\"tx_power_dbm\":" << static_cast<int>(cfg.tx_power_dbm)
     << ",\"max_hops\":" << static_cast<int>(cfg.max_hops)
     << ",\"beacon_interval_s\":" << cfg.beacon_interval_s
     << ",\"sleep_timeout_s\":" << cfg.sleep_timeout_s
     << ",\"channel_name\":\"" << json_escape(cfg.channel_name) << "\""
     << ",\"channel_hash\":" << keys.channel_hash
     << ",\"psk_hex\":\"" << bytes_to_hex(cfg.psk.data(), cfg.psk.size()) << "\""
     << "}";
  return os.str();
}

bool apply_set_config_json(const std::string& json_line, DeviceConfig& cfg, std::string& err) {
  DeviceConfig next = cfg;
  std::string s;
  int64_t iv = 0;
  if (extract_json_string(json_line, "callsign", s)) {
    if (s.empty() || s.size() > 12) { err = "callsign must be 1..12 chars"; return false; }
    next.callsign = s;
  }
  if (extract_json_string(json_line, "region", s)) {
    if (s != "ISM433" && s != "CN470" && s != "EU868" && s != "US915" && s != "AS923") {
      err = "unsupported region"; return false;
    }
    next.region = s;
  }
  if (extract_json_int(json_line, "freq_hz", iv)) {
    if (iv < 410000000 || iv > 960000000) { err = "freq_hz out of SX1262 range"; return false; }
    next.freq_hz = static_cast<uint32_t>(iv);
  }
  if (extract_json_int(json_line, "sf", iv)) {
    if (iv < 7 || iv > 12) { err = "sf must be 7..12"; return false; }
    next.sf = static_cast<uint8_t>(iv);
  }
  if (extract_json_int(json_line, "bw_khz", iv)) {
    if (iv != 125 && iv != 250 && iv != 500) { err = "bw_khz must be 125/250/500"; return false; }
    next.bw_khz = static_cast<uint16_t>(iv);
  }
  if (extract_json_int(json_line, "cr", iv)) {
    if (iv < 5 || iv > 8) { err = "cr must be 5..8"; return false; }
    next.cr = static_cast<uint8_t>(iv);
  }
  if (extract_json_int(json_line, "tx_power_dbm", iv)) {
    if (iv < 2 || iv > 22) { err = "tx_power_dbm must be 2..22"; return false; }
    next.tx_power_dbm = static_cast<int8_t>(iv);
  }
  if (extract_json_int(json_line, "max_hops", iv)) {
    if (iv < 1 || iv > 7) { err = "max_hops must be 1..7"; return false; }
    next.max_hops = static_cast<uint8_t>(iv);
  }
  if (extract_json_int(json_line, "beacon_interval_s", iv)) {
    if (iv < 10 || iv > 3600) { err = "beacon_interval_s must be 10..3600"; return false; }
    next.beacon_interval_s = static_cast<uint16_t>(iv);
  }
  if (extract_json_int(json_line, "sleep_timeout_s", iv)) {
    if (iv < 10 || iv > 3600) { err = "sleep_timeout_s must be 10..3600"; return false; }
    next.sleep_timeout_s = static_cast<uint16_t>(iv);
  }
  if (extract_json_string(json_line, "channel_name", s)) {
    if (s.empty() || s.size() > 16) { err = "channel_name must be 1..16 chars"; return false; }
    next.channel_name = s;
  }
  if (extract_json_string(json_line, "psk_hex", s)) {
    if (!hex_to_bytes(s, next.psk.data(), next.psk.size())) {
      err = "psk_hex must be 64 hex chars (256-bit)"; return false;
    }
  }
  cfg = next;
  return true;
}

std::string handle_serial_command(
    const std::string& json_line,
    DeviceConfig& cfg,
    const std::string& neighbors_json,
    std::string* out_send_text,
    bool* out_send_sos) {
  std::string cmd;
  if (!extract_json_string(json_line, "cmd", cmd)) {
    return "{\"ok\":false,\"error\":\"missing cmd\"}";
  }
  if (cmd == "PING") {
    return "{\"ok\":true,\"type\":\"PONG\",\"data\":{\"fw\":\"meshdeck-1.0.0\",\"hw\":\"MD55-A\"}}";
  }
  if (cmd == "GET_CONFIG") {
    return "{\"ok\":true,\"type\":\"CONFIG\",\"data\":" + serialize_config_json(cfg) + "}";
  }
  if (cmd == "SET_CONFIG") {
    std::string err;
    if (!apply_set_config_json(json_line, cfg, err)) {
      return "{\"ok\":false,\"error\":\"" + json_escape(err) + "\"}";
    }
    return "{\"ok\":true,\"type\":\"CONFIG\",\"data\":" + serialize_config_json(cfg) + "}";
  }
  if (cmd == "GET_NEIGHBORS") {
    return "{\"ok\":true,\"type\":\"NEIGHBORS\",\"data\":" + neighbors_json + "}";
  }
  if (cmd == "SEND_MSG") {
    std::string text;
    if (!extract_json_string(json_line, "text", text) || text.empty() || text.size() > kMaxPlaintextSize) {
      return "{\"ok\":false,\"error\":\"invalid text length\"}";
    }
    bool sos = false;
    extract_json_bool(json_line, "sos", sos);
    if (out_send_text) *out_send_text = text;
    if (out_send_sos) *out_send_sos = sos;
    return "{\"ok\":true,\"type\":\"QUEUED\",\"data\":{\"bytes\":" + std::to_string(text.size()) +
           ",\"sos\":" + (sos ? "true" : "false") + "}}";
  }
  return "{\"ok\":false,\"error\":\"unknown cmd\"}";
}

}  // namespace meshdeck::protocol
