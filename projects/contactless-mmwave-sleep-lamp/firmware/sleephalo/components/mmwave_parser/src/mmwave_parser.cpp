#include "mmwave_parser.hpp"

#include <algorithm>
#include <cstring>

namespace sleephalo {

namespace {

constexpr uint8_t kLdHead[4] = {0xF4, 0xF3, 0xF2, 0xF1};
constexpr uint8_t kLdTail[4] = {0xF8, 0xF7, 0xF6, 0xF5};
constexpr size_t kMaxBufferBytes = 512;

uint16_t read_u16_le(const uint8_t* p) {
  return static_cast<uint16_t>(p[0]) | (static_cast<uint16_t>(p[1]) << 8);
}

uint16_t read_u16_be(const uint8_t* p) {
  return (static_cast<uint16_t>(p[0]) << 8) | static_cast<uint16_t>(p[1]);
}

}  // namespace

void Ld2410bParser::reset() {
  buf_.clear();
  bad_frames_ = 0;
  good_frames_ = 0;
}

size_t Ld2410bParser::feed(const uint8_t* data, size_t len, uint32_t now_ms, std::vector<RadarFrame>& out) {
  if (!data || len == 0) return 0;
  buf_.insert(buf_.end(), data, data + len);
  if (buf_.size() > kMaxBufferBytes) {
    buf_.erase(buf_.begin(), buf_.end() - kMaxBufferBytes);
  }

  size_t decoded = 0;
  while (buf_.size() >= 10) {
    // Synchronize to header F4 F3 F2 F1
    auto it = std::search(buf_.begin(), buf_.end(), std::begin(kLdHead), std::end(kLdHead));
    if (it == buf_.end()) {
      // Keep last 3 bytes in case header splits across chunks
      if (buf_.size() > 3) buf_.erase(buf_.begin(), buf_.end() - 3);
      break;
    }
    if (it != buf_.begin()) {
      buf_.erase(buf_.begin(), it);
    }
    if (buf_.size() < 6) break;

    uint16_t payload_len = read_u16_le(&buf_[4]);
    if (payload_len < 11 || payload_len > 128) {
      ++bad_frames_;
      buf_.erase(buf_.begin(), buf_.begin() + 4);
      continue;
    }

    size_t total_len = 4 + 2 + payload_len + 4;
    if (buf_.size() < total_len) break;

    // Verify tail F8 F7 F6 F5
    if (std::memcmp(&buf_[total_len - 4], kLdTail, 4) != 0) {
      ++bad_frames_;
      buf_.erase(buf_.begin(), buf_.begin() + 4);
      continue;
    }

    const uint8_t* p = &buf_[6];
    uint8_t data_type = p[0];
    uint8_t inner_head = p[1];
    uint8_t inner_tail = p[payload_len - 2];

    if ((data_type != 0x02 && data_type != 0x01) || inner_head != 0xAA || inner_tail != 0x55) {
      ++bad_frames_;
      buf_.erase(buf_.begin(), buf_.begin() + total_len);
      continue;
    }

    uint8_t target_state = p[2];
    uint16_t move_dist = read_u16_le(&p[3]);
    uint8_t move_energy = std::min<uint8_t>(100, p[5]);
    uint16_t stat_dist = read_u16_le(&p[6]);
    uint8_t stat_energy = std::min<uint8_t>(100, p[8]);
    uint16_t detect_dist = read_u16_le(&p[9]);

    RadarFrame f{};
    f.timestamp_ms = now_ms;
    f.source = RadarType::LD2410B_24GHZ;
    f.moving = (target_state & 0x01) != 0;
    f.stationary = (target_state & 0x02) != 0;
    f.present = f.moving || f.stationary;
    f.move_energy = move_energy;
    f.stationary_energy = stat_energy;
    f.distance_cm = detect_dist > 0 ? detect_dist : (f.moving ? move_dist : stat_dist);
    // 24GHz LD2410B does NOT measure breathing BPM directly.
    f.has_respiration = false;
    f.respiration_bpm = 0.0f;
    f.signal_confidence = f.present ? std::max<uint8_t>(move_energy, stat_energy) : 100;

    out.push_back(f);
    ++good_frames_;
    ++decoded;
    buf_.erase(buf_.begin(), buf_.begin() + total_len);
  }
  return decoded;
}

void Mr60bha1Parser::reset() {
  buf_.clear();
  state_ = RadarFrame{};
  state_.source = RadarType::MR60BHA1_60GHZ;
  bad_frames_ = 0;
  good_frames_ = 0;
}

size_t Mr60bha1Parser::feed(const uint8_t* data, size_t len, uint32_t now_ms, std::vector<RadarFrame>& out) {
  if (!data || len == 0) return 0;
  buf_.insert(buf_.end(), data, data + len);
  if (buf_.size() > kMaxBufferBytes) {
    buf_.erase(buf_.begin(), buf_.end() - kMaxBufferBytes);
  }

  size_t decoded = 0;
  while (buf_.size() >= 9) {
    // Sync to 0x53 0x59
    size_t pos = 0;
    bool found = false;
    for (; pos + 1 < buf_.size(); ++pos) {
      if (buf_[pos] == 0x53 && buf_[pos + 1] == 0x59) {
        found = true;
        break;
      }
    }
    if (!found) {
      if (buf_.size() > 1) buf_.erase(buf_.begin(), buf_.end() - 1);
      break;
    }
    if (pos > 0) buf_.erase(buf_.begin(), buf_.begin() + pos);
    if (buf_.size() < 6) break;

    uint16_t payload_len = read_u16_be(&buf_[4]);
    if (payload_len == 0 || payload_len > 64) {
      ++bad_frames_;
      buf_.erase(buf_.begin(), buf_.begin() + 2);
      continue;
    }

    size_t total_len = 6 + payload_len + 3;  // head(2)+ctrl(1)+cmd(1)+len(2)+payload+sum(1)+tail(2)
    if (buf_.size() < total_len) break;

    if (buf_[total_len - 2] != 0x54 || buf_[total_len - 1] != 0x43) {
      ++bad_frames_;
      buf_.erase(buf_.begin(), buf_.begin() + 2);
      continue;
    }

    uint32_t sum = 0;
    const size_t checksum_end = 6u + static_cast<size_t>(payload_len);
    for (size_t i = 0; i < checksum_end; ++i) sum += buf_[i];
    uint8_t expected_sum = static_cast<uint8_t>(sum & 0xFF);
    if (expected_sum != buf_[checksum_end]) {
      ++bad_frames_;
      buf_.erase(buf_.begin(), buf_.begin() + total_len);
      continue;
    }

    uint8_t ctrl = buf_[2];
    uint8_t cmd = buf_[3];
    const uint8_t* p = &buf_[6];

    state_.timestamp_ms = now_ms;
    state_.source = RadarType::MR60BHA1_60GHZ;

    // Presence & body movement control word 0x80
    if (ctrl == 0x80) {
      if (cmd == 0x01 && payload_len >= 1) {
        state_.present = (p[0] != 0);
        if (!state_.present) {
          state_.moving = false;
          state_.stationary = false;
          state_.move_energy = 0;
          state_.stationary_energy = 0;
        }
      } else if (cmd == 0x02 && payload_len >= 1) {
        // 0=none, 1=stationary, 2=active movement
        state_.present = (p[0] != 0);
        state_.stationary = (p[0] == 1);
        state_.moving = (p[0] == 2);
      } else if (cmd == 0x03 && payload_len >= 1) {
        state_.move_energy = std::min<uint8_t>(100, p[0]);
        state_.stationary_energy = state_.present ? std::max<uint8_t>(30, state_.stationary_energy) : 0;
      } else if (cmd == 0x04 && payload_len >= 2) {
        state_.distance_cm = read_u16_be(p);
      }
    }
    // Respiration control word 0x81
    else if (ctrl == 0x81) {
      if (cmd == 0x02 && payload_len >= 1) {
        uint8_t bpm = p[0];
        if (bpm >= 5 && bpm <= 40) {
          state_.has_respiration = true;
          state_.respiration_bpm = static_cast<float>(bpm);
          state_.signal_confidence = 90;
        } else {
          state_.has_respiration = false;
          state_.respiration_bpm = 0.0f;
          state_.signal_confidence = 40;
        }
      }
    }

    out.push_back(state_);
    ++good_frames_;
    ++decoded;
    buf_.erase(buf_.begin(), buf_.begin() + total_len);
  }
  return decoded;
}

}  // namespace sleephalo
