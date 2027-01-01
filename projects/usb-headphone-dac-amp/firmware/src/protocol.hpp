#pragma once

#include <cstdint>
#include <vector>

#include "device_state.hpp"

namespace hifidesk {

constexpr std::uint8_t kFrameSync0 = 0xAA;
constexpr std::uint8_t kFrameSync1 = 0x55;

enum class CommandId : std::uint8_t {
  GetStatus = 0x01,
  SetBand = 0x02,
  SetPreamp = 0x03,
  SetCrossfeed = 0x04,
  LoadPreset = 0x05,
  ResetFlat = 0x06,
  AckOk = 0x80,
  AckStatus = 0x81,
  AckError = 0xFF,
};

struct ProtocolFrame {
  CommandId cmd = CommandId::AckError;
  std::vector<std::uint8_t> payload;
};

// CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF)
std::uint16_t crc16Ccitt(const std::uint8_t* data, std::size_t len);

std::vector<std::uint8_t> encodeFrame(CommandId cmd, const std::vector<std::uint8_t>& payload);
bool decodeFrame(const std::vector<std::uint8_t>& raw, ProtocolFrame& out);

// Execute a verified protocol command against DeviceController and produce a response frame.
std::vector<std::uint8_t> handleProtocolFrame(const std::vector<std::uint8_t>& raw, DeviceController& dev);

}  // namespace hifidesk
