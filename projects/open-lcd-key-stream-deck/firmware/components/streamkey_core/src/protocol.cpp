#include "streamkey/protocol.hpp"

#include <algorithm>

namespace streamkey {

uint16_t crc16_ccitt(const uint8_t* data, size_t len) {
  uint16_t crc = 0xFFFF;
  for (size_t i = 0; i < len; ++i) {
    crc ^= static_cast<uint16_t>(data[i]) << 8;
    for (int bit = 0; bit < 8; ++bit) {
      if (crc & 0x8000) {
        crc = static_cast<uint16_t>((crc << 1) ^ 0x1021);
      } else {
        crc = static_cast<uint16_t>(crc << 1);
      }
    }
  }
  return crc;
}

std::vector<uint8_t> encode_frame(Command cmd, uint8_t seq, const std::vector<uint8_t>& payload) {
  const uint16_t plen = static_cast<uint16_t>(std::min(payload.size(), kMaxPayloadSize));
  std::vector<uint8_t> out;
  out.reserve(kFrameHeaderSize + plen + kFrameCrcSize);
  out.push_back(kFrameMagic0);
  out.push_back(kFrameMagic1);
  out.push_back(kProtocolVersion);
  out.push_back(static_cast<uint8_t>(cmd));
  out.push_back(seq);
  out.push_back(static_cast<uint8_t>(plen & 0xFF));
  out.push_back(static_cast<uint8_t>((plen >> 8) & 0xFF));
  out.insert(out.end(), payload.begin(), payload.begin() + plen);
  const uint16_t crc = crc16_ccitt(out.data() + 2, 5 + plen);
  out.push_back(static_cast<uint8_t>(crc & 0xFF));
  out.push_back(static_cast<uint8_t>((crc >> 8) & 0xFF));
  return out;
}

std::vector<uint8_t> encode_rle565(const std::vector<uint16_t>& pixels) {
  std::vector<uint8_t> out;
  const size_t n = pixels.size();
  size_t i = 0;
  while (i < n) {
    // Detect repeat run of >= 3 identical pixels
    size_t run = 1;
    while (i + run < n && pixels[i + run] == pixels[i] && run < 128) {
      ++run;
    }
    if (run >= 3) {
      out.push_back(static_cast<uint8_t>(0x80 | (run - 1)));
      out.push_back(static_cast<uint8_t>(pixels[i] & 0xFF));
      out.push_back(static_cast<uint8_t>((pixels[i] >> 8) & 0xFF));
      i += run;
    } else {
      // Collect literal run until next >=3 repeat run or 128 pixels
      const size_t lit_start = i;
      size_t lit_len = 0;
      while (i < n && lit_len < 128) {
        if (i + 2 < n && pixels[i] == pixels[i + 1] && pixels[i] == pixels[i + 2]) {
          break;
        }
        ++i;
        ++lit_len;
      }
      if (lit_len == 0) {
        // Fallback single literal
        lit_len = 1;
        ++i;
      }
      out.push_back(static_cast<uint8_t>(lit_len - 1));
      for (size_t k = 0; k < lit_len; ++k) {
        const uint16_t px = pixels[lit_start + k];
        out.push_back(static_cast<uint8_t>(px & 0xFF));
        out.push_back(static_cast<uint8_t>((px >> 8) & 0xFF));
      }
    }
  }
  return out;
}

bool decode_rle565(const uint8_t* data, size_t len, size_t expected_pixels, std::vector<uint16_t>& out_pixels) {
  out_pixels.clear();
  out_pixels.reserve(expected_pixels);
  size_t pos = 0;
  while (pos < len) {
    const uint8_t header = data[pos++];
    const size_t count = static_cast<size_t>(header & 0x7F) + 1;
    if (header & 0x80) {
      if (pos + 2 > len) return false;
      const uint16_t px = static_cast<uint16_t>(data[pos]) | (static_cast<uint16_t>(data[pos + 1]) << 8);
      pos += 2;
      if (out_pixels.size() + count > expected_pixels) return false;
      out_pixels.insert(out_pixels.end(), count, px);
    } else {
      if (pos + count * 2 > len) return false;
      if (out_pixels.size() + count > expected_pixels) return false;
      for (size_t k = 0; k < count; ++k) {
        const uint16_t px = static_cast<uint16_t>(data[pos]) | (static_cast<uint16_t>(data[pos + 1]) << 8);
        pos += 2;
        out_pixels.push_back(px);
      }
    }
  }
  return out_pixels.size() == expected_pixels;
}

std::vector<uint8_t> build_icon_rle_payload(
    uint8_t page_id, uint8_t key_idx, uint16_t width, uint16_t height,
    const std::vector<uint16_t>& pixels) {
  auto rle = encode_rle565(pixels);
  std::vector<uint8_t> payload;
  payload.reserve(6 + rle.size());
  payload.push_back(page_id);
  payload.push_back(key_idx);
  payload.push_back(static_cast<uint8_t>(width & 0xFF));
  payload.push_back(static_cast<uint8_t>((width >> 8) & 0xFF));
  payload.push_back(static_cast<uint8_t>(height & 0xFF));
  payload.push_back(static_cast<uint8_t>((height >> 8) & 0xFF));
  payload.insert(payload.end(), rle.begin(), rle.end());
  return payload;
}

bool parse_icon_rle_payload(
    const std::vector<uint8_t>& payload, IconPacketHeader& hdr, std::vector<uint16_t>& out_pixels) {
  if (payload.size() < 6) return false;
  hdr.page_id = payload[0];
  hdr.key_idx = payload[1];
  hdr.width = static_cast<uint16_t>(payload[2]) | (static_cast<uint16_t>(payload[3]) << 8);
  hdr.height = static_cast<uint16_t>(payload[4]) | (static_cast<uint16_t>(payload[5]) << 8);
  if (hdr.width == 0 || hdr.height == 0 || hdr.width > 128 || hdr.height > 128) return false;
  const size_t expected = static_cast<size_t>(hdr.width) * static_cast<size_t>(hdr.height);
  return decode_rle565(payload.data() + 6, payload.size() - 6, expected, out_pixels);
}

void FrameParser::reset() {
  buf_.clear();
}

std::vector<Frame> FrameParser::feed(const uint8_t* data, size_t len) {
  std::vector<Frame> frames;
  buf_.insert(buf_.end(), data, data + len);

  while (buf_.size() >= 2) {
    if (buf_[0] != kFrameMagic0 || buf_[1] != kFrameMagic1) {
      buf_.erase(buf_.begin());
      ++dropped_bytes_;
      continue;
    }
    if (buf_.size() < kFrameHeaderSize) {
      break;
    }
    const uint8_t ver = buf_[2];
    const uint16_t plen = static_cast<uint16_t>(buf_[5]) | (static_cast<uint16_t>(buf_[6]) << 8);
    if (ver != kProtocolVersion || plen > kMaxPayloadSize) {
      buf_.erase(buf_.begin());
      ++dropped_bytes_;
      continue;
    }
    const size_t total = kFrameHeaderSize + plen + kFrameCrcSize;
    if (buf_.size() < total) {
      break;
    }
    const uint16_t expected_crc = crc16_ccitt(buf_.data() + 2, 5 + plen);
    const uint16_t got_crc =
        static_cast<uint16_t>(buf_[kFrameHeaderSize + plen]) |
        (static_cast<uint16_t>(buf_[kFrameHeaderSize + plen + 1]) << 8);

    if (expected_crc != got_crc) {
      ++crc_errors_;
      buf_.erase(buf_.begin());
      continue;
    }

    Frame f;
    f.version = ver;
    f.cmd = static_cast<Command>(buf_[3]);
    f.seq = buf_[4];
    f.payload.assign(buf_.begin() + kFrameHeaderSize, buf_.begin() + kFrameHeaderSize + plen);
    frames.push_back(std::move(f));
    buf_.erase(buf_.begin(), buf_.begin() + total);
  }
  return frames;
}

} // namespace streamkey
