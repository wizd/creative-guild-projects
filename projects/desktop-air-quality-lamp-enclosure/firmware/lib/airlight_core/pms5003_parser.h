#pragma once

#include <stddef.h>
#include <stdint.h>

namespace airlight {

struct PmsReading {
  uint16_t pm1_0_cf1 = 0;
  uint16_t pm2_5_cf1 = 0;
  uint16_t pm10_cf1 = 0;
  uint16_t pm1_0_atm = 0;
  uint16_t pm2_5_atm = 0;
  uint16_t pm10_atm = 0;
  uint16_t particles_03 = 0;
  uint16_t particles_05 = 0;
  uint16_t particles_10 = 0;
  uint16_t particles_25 = 0;
  uint16_t particles_50 = 0;
  uint16_t particles_100 = 0;
};

class Pms5003Parser {
 public:
  static constexpr size_t kFrameSize = 32;
  static constexpr uint8_t kHeader1 = 0x42;
  static constexpr uint8_t kHeader2 = 0x4D;
  static constexpr uint16_t kExpectedPayloadLen = 28;

  Pms5003Parser() = default;

  // Feed one UART byte. Returns true and populates `out` when a valid 32-byte frame completes.
  bool feed(uint8_t byte, PmsReading& out);

  void reset();

  uint32_t validFrames() const { return valid_frames_; }
  uint32_t errorFrames() const { return error_frames_; }

  // Build standard 7-byte Plantower control commands (with checksum).
  static void buildActiveModeCmd(uint8_t out_cmd[7]);
  static void buildPassiveModeCmd(uint8_t out_cmd[7]);
  static void buildPassiveReadCmd(uint8_t out_cmd[7]);

 private:
  static uint16_t readBe16(const uint8_t* ptr);
  static void buildCmd(uint8_t cmd, uint16_t data, uint8_t out_cmd[7]);

  uint8_t buf_[kFrameSize] = {};
  size_t index_ = 0;
  uint32_t valid_frames_ = 0;
  uint32_t error_frames_ = 0;
};

}  // namespace airlight
