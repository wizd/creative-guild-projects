#include "pms5003_parser.h"

namespace airlight {

uint16_t Pms5003Parser::readBe16(const uint8_t* ptr) {
  return static_cast<uint16_t>((static_cast<uint16_t>(ptr[0]) << 8) | ptr[1]);
}

void Pms5003Parser::reset() {
  index_ = 0;
}

bool Pms5003Parser::feed(uint8_t byte, PmsReading& out) {
  if (index_ == 0) {
    if (byte == kHeader1) {
      buf_[0] = byte;
      index_ = 1;
    }
    return false;
  }

  if (index_ == 1) {
    if (byte == kHeader2) {
      buf_[1] = byte;
      index_ = 2;
    } else if (byte == kHeader1) {
      // Consecutive 0x42 bytes: keep sync at header byte 1.
      buf_[0] = kHeader1;
      index_ = 1;
    } else {
      index_ = 0;
    }
    return false;
  }

  buf_[index_++] = byte;

  if (index_ == 4) {
    uint16_t len = readBe16(&buf_[2]);
    if (len != kExpectedPayloadLen) {
      ++error_frames_;
      index_ = (byte == kHeader1) ? 1 : 0;
      if (index_ == 1) {
        buf_[0] = kHeader1;
      }
      return false;
    }
  }

  if (index_ < kFrameSize) {
    return false;
  }

  // Complete 32-byte frame collected: validate checksum over bytes 0..29.
  uint16_t sum = 0;
  for (size_t i = 0; i < kFrameSize - 2; ++i) {
    sum = static_cast<uint16_t>(sum + buf_[i]);
  }
  const uint16_t expected_checksum = readBe16(&buf_[30]);
  index_ = 0;

  if (sum != expected_checksum) {
    ++error_frames_;
    return false;
  }

  out.pm1_0_cf1 = readBe16(&buf_[4]);
  out.pm2_5_cf1 = readBe16(&buf_[6]);
  out.pm10_cf1 = readBe16(&buf_[8]);
  out.pm1_0_atm = readBe16(&buf_[10]);
  out.pm2_5_atm = readBe16(&buf_[12]);
  out.pm10_atm = readBe16(&buf_[14]);
  out.particles_03 = readBe16(&buf_[16]);
  out.particles_05 = readBe16(&buf_[18]);
  out.particles_10 = readBe16(&buf_[20]);
  out.particles_25 = readBe16(&buf_[22]);
  out.particles_50 = readBe16(&buf_[24]);
  out.particles_100 = readBe16(&buf_[26]);

  ++valid_frames_;
  return true;
}

void Pms5003Parser::buildCmd(uint8_t cmd, uint16_t data, uint8_t out_cmd[7]) {
  out_cmd[0] = kHeader1;
  out_cmd[1] = kHeader2;
  out_cmd[2] = cmd;
  out_cmd[3] = static_cast<uint8_t>((data >> 8) & 0xFF);
  out_cmd[4] = static_cast<uint8_t>(data & 0xFF);
  uint16_t sum = 0;
  for (size_t i = 0; i < 5; ++i) {
    sum = static_cast<uint16_t>(sum + out_cmd[i]);
  }
  out_cmd[5] = static_cast<uint8_t>((sum >> 8) & 0xFF);
  out_cmd[6] = static_cast<uint8_t>(sum & 0xFF);
}

void Pms5003Parser::buildActiveModeCmd(uint8_t out_cmd[7]) {
  buildCmd(0xE1, 0x0001, out_cmd);
}

void Pms5003Parser::buildPassiveModeCmd(uint8_t out_cmd[7]) {
  buildCmd(0xE1, 0x0000, out_cmd);
}

void Pms5003Parser::buildPassiveReadCmd(uint8_t out_cmd[7]) {
  buildCmd(0xE2, 0x0000, out_cmd);
}

}  // namespace airlight
