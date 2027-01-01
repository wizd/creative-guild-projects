#pragma once

#include <cstddef>
#include <cstdint>
#include <vector>

namespace streamkey {

constexpr uint8_t kFrameMagic0 = 0x53; // 'S'
constexpr uint8_t kFrameMagic1 = 0x4B; // 'K'
constexpr uint8_t kProtocolVersion = 0x01;
constexpr size_t kFrameHeaderSize = 7; // magic(2) + ver(1) + cmd(1) + seq(1) + len(2)
constexpr size_t kFrameCrcSize = 2;
constexpr size_t kMaxPayloadSize = 12288; // Supports up to 72x72x2 raw RGB565 icon (10368B) + header

enum class Command : uint8_t {
  Ping = 0x01,
  SetIconRaw = 0x02,
  SetIconRle565 = 0x03,
  SetKeyAction = 0x04,
  SetPage = 0x05,
  SetBrightness = 0x06,
  KeyEvent = 0x10,
  HostActionTrig = 0x11,
  Pong = 0x81,
  Ack = 0x82,
  Nack = 0x83,
};

struct Frame {
  uint8_t version = kProtocolVersion;
  Command cmd = Command::Ping;
  uint8_t seq = 0;
  std::vector<uint8_t> payload;
};

struct IconPacketHeader {
  uint8_t page_id = 0;
  uint8_t key_idx = 0;
  uint16_t width = 72;
  uint16_t height = 72;
};

// CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF, no reflection, xorout 0x0000)
uint16_t crc16_ccitt(const uint8_t* data, size_t len);

// Serialize a complete wire frame with magic header + CRC16
std::vector<uint8_t> encode_frame(Command cmd, uint8_t seq, const std::vector<uint8_t>& payload);

// RLE-RGB565 lossless compression for 16-bit big-endian/little-endian icon streams
// Packet unit:
//   flag byte: bit7 == 1 -> repeat run of (flag & 0x7F) + 1 copies of next 2B pixel (LE)
//   flag byte: bit7 == 0 -> literal run of (flag & 0x7F) + 1 distinct 2B pixels (LE)
std::vector<uint8_t> encode_rle565(const std::vector<uint16_t>& pixels);
bool decode_rle565(const uint8_t* data, size_t len, size_t expected_pixels, std::vector<uint16_t>& out_pixels);

// Helper to pack/unpack SET_ICON_RLE565 payload
std::vector<uint8_t> build_icon_rle_payload(
    uint8_t page_id, uint8_t key_idx, uint16_t width, uint16_t height,
    const std::vector<uint16_t>& pixels);
bool parse_icon_rle_payload(
    const std::vector<uint8_t>& payload, IconPacketHeader& hdr, std::vector<uint16_t>& out_pixels);

// Streaming byte-by-byte frame parser resilient to noise, truncation, and bad CRC
class FrameParser {
 public:
  void reset();
  // Feed incoming bytes; returns all valid decoded frames in order
  std::vector<Frame> feed(const uint8_t* data, size_t len);
  uint32_t crc_error_count() const { return crc_errors_; }
  uint32_t dropped_byte_count() const { return dropped_bytes_; }

 private:
  std::vector<uint8_t> buf_;
  uint32_t crc_errors_ = 0;
  uint32_t dropped_bytes_ = 0;
};

} // namespace streamkey
