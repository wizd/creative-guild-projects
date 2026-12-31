#pragma once

#include <cstddef>
#include <cstdint>
#include <vector>

namespace sleephalo {

enum class RadarType : uint8_t {
  LD2410B_24GHZ = 0,
  MR60BHA1_60GHZ = 1,
};

struct RadarFrame {
  uint32_t timestamp_ms = 0;
  RadarType source = RadarType::LD2410B_24GHZ;
  bool present = false;
  bool moving = false;
  bool stationary = false;
  uint16_t distance_cm = 0;
  uint8_t move_energy = 0;        // 0..100
  uint8_t stationary_energy = 0;  // 0..100
  // Scientific honesty: 24GHz LD2410B NEVER fabricates respiration_bpm.
  // Only 60GHz MR60BHA1 populates has_respiration = true.
  bool has_respiration = false;
  float respiration_bpm = 0.0f;
  uint8_t signal_confidence = 0;  // 0..100
};

/**
 * Streaming binary frame parser for HLK-LD2410B (24 GHz presence & micro-motion radar).
 * Frame format: F4 F3 F2 F1 <len_lo> <len_hi> <payload...> F8 F7 F6 F5
 * Payload (normal/engineering): <type:0x02|0x01> 0xAA <target_state>
 *   <move_dist:u16le> <move_energy:u8> <stat_dist:u16le> <stat_energy:u8> <detect_dist:u16le> ... 0x55 0x00
 */
class Ld2410bParser {
 public:
  void reset();
  // Feed arbitrary byte slice; appends all decoded valid frames into `out`.
  size_t feed(const uint8_t* data, size_t len, uint32_t now_ms, std::vector<RadarFrame>& out);
  uint32_t bad_frames() const { return bad_frames_; }
  uint32_t good_frames() const { return good_frames_; }

 private:
  std::vector<uint8_t> buf_;
  uint32_t bad_frames_ = 0;
  uint32_t good_frames_ = 0;
};

/**
 * Streaming binary frame parser for MR60BHA1 (60 GHz breathing & presence radar).
 * Frame format: 0x53 0x59 <ctrl> <cmd> <len_hi> <len_lo> <payload...> <sum8> 0x54 0x43
 * Checksum = lower 8 bits of sum of bytes from 0x53 through end of payload.
 */
class Mr60bha1Parser {
 public:
  void reset();
  size_t feed(const uint8_t* data, size_t len, uint32_t now_ms, std::vector<RadarFrame>& out);
  uint32_t bad_frames() const { return bad_frames_; }
  uint32_t good_frames() const { return good_frames_; }

 private:
  std::vector<uint8_t> buf_;
  RadarFrame state_{};
  uint32_t bad_frames_ = 0;
  uint32_t good_frames_ = 0;
};

}  // namespace sleephalo
